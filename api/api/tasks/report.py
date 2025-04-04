import datetime
import json
import math
import os
import time
from typing import List
import logging

import numpy as np
import requests
from sqlalchemy.orm import Session
import pandas as pd

from api.db.crud import create_statement, create_transactions, update_statement_status
from api.db.dto import ReportFileIn
from api.db.schemas import StatementCreate, TransactionCreate
from api.utils.helpers import convert_to_bank_group
from api.utils.statement.converters import type_2_bolon_danshoorond
from api.utils.statement.excel import determine_bank_type, excel_turning
from api.utils.statement.validations import get_file_type, validate_from_disk
from api.utils.statement.identifier import PDFStatementIdentifier
from api.utils.statement.factory import StatementConverterFactory


logger = logging.getLogger(__name__)


def notify(webhook_url, json_body):
    headers = {"Content-Type": "application/json"}

    try_count = 0
    while try_count < 3:
        try:
            response = requests.post(
                webhook_url, headers=headers, data=json.dumps(json_body)
            )
            response.raise_for_status()  # Raise an exception for HTTP errors
            logger.info(
                f"POST request to {webhook_url} successful. Status code: {response.status_code}. Statement ID: {json_body.get('statement_id', 'None')}"
            )
            break
        except requests.exceptions.RequestException as e:
            logger.error(
                f"Failed to send POST request to {webhook_url}. Error: {e}. Statement ID: {json_body.get('statement_id', 'None')}"
            )
            try_count += 1
            if try_count < 3:
                logger.info("Retrying in 5 minutes...")
                time.sleep(300)  # Wait for 5 minutes before retrying

    if try_count == 3:
        logger.info(
            f"Failed to send POST request to {webhook_url} after 3 attempts. Statement ID: {json_body.get('statement_id', 'None')}"
        )


def process_report(
    file_paths: List[ReportFileIn],
    name: str,
    business_type: str,
    statement_id: id,
    returnurl: str,
    db: Session,
):
    logger.info("Processing report...")

    try:
        identifier = PDFStatementIdentifier()
        dfs = []

        for file_path in file_paths:
            try:
                content_type = get_file_type(file_path.file_path)
                logger.info(f"File type: {content_type}")
                if (content_type == "application/pdf") or (
                    content_type == "application/octet-stream"
                ):
                    bank_type = identifier.identify(file_path.file_path)
                    if bank_type == "unknown" and file_path.bank is not None:
                        bank_type = file_path.bank

                    logger.info(
                        f"Identified bank type: {bank_type} for file: {file_path}"
                    )
                    converter = StatementConverterFactory.get_converter(bank_type)
                    df = converter.convert(file_path.file_path)
                    dfs.append(df)
                elif (
                    (
                        content_type
                        == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                    )
                    or (content_type == "application/vnd.ms-excel")
                    or (content_type == "text/csv")
                ):
                    bank_type = determine_bank_type(file_path.file_path, content_type)
                    logger.info(
                        f"Identified bank type: {bank_type} for file: {file_path}"
                    )
                    df = excel_turning(file_path.file_path, content_type)
                    if df is not None:
                        dfs.append(df)
                else:
                    logger.warning(
                        f"Unsupported file type: {content_type} for file: {file_path}"
                    )
            except Exception as e:
                logger.error(f"Error processing file {file_path}: {str(e)}")
                raise

        combined_df = pd.concat(dfs, ignore_index=True)
        df = type_2_bolon_danshoorond(combined_df)
        # logger.info("df %s", df.iloc[[0]])

        # Standardize column names
        df = df.rename(
            columns={
                "datetime_column": "txn_date",
                "description": "txn_description",
                "txn_amount": "txn_amount",
                "transaction_type": "txn_self",
                "type_1": "txn_type",
                "type_2": "txn_label",
                "balance": "balance",
                "transfer_account": "transfer_acc_no",
                "transfer_account_name": "transfer_acc_name",
                "branch_no": "branch_no",
                "bank_name": "bank",
                "user_account_no": "user_account_no",
                "last_name": "last_name",
                "first_name": "first_name",
                "datetime_error": "date_error",
                "numeric_error": "amount_error",
                "income_orig": "income_orig",
                "expense_orig": "expense_orig",
            }
        )

        # Add statement ID and convert types
        df = df.assign(statement_id=statement_id)
        df["transfer_acc_no"] = df["transfer_acc_no"].fillna(value=0).astype(str)
        df["branch_no"] = df["branch_no"].astype(str)
        df["user_account_no"] = df["user_account_no"].astype(str)
        df["income_orig"] = df["income_orig"].fillna(0).astype(str)
        df["expense_orig"] = df["expense_orig"].fillna(0).astype(str)
        df["txn_date"] = df["txn_date"].fillna(datetime.datetime.now())
        df["txn_label"] = df["txn_label"].fillna("Unknown")

        # Split into chunks and save to database
        list_df = np.array_split(df, math.ceil(len(df) / 1000))
        counter = 0
        for d in list_df:
            transaction_data = [
                TransactionCreate(**x) for x in d.to_dict(orient="records")
            ]
            create_transactions(db, transaction_data, statement_id)
            logger.info(
                f"Successfully inserted transactions: rows from {counter} to {counter + len(d)}"
            )
            counter += len(d)

        # Update statement status
        update_statement_status(db, statement_id, "PROCESSED")
        logger.info(f"Successfully updated statement. ID: {statement_id}")
        logger.info(f"Report processed: {name} - {business_type}")

        # Clean up files
        for f_path in file_paths:
            logger.info(f"Removing file: {f_path}")
            os.remove(f_path.file_path)

        # Send notification
        if returnurl:
            notify(
                returnurl,
                {
                    "statement_id": statement_id,
                    "status": "PROCESSED",
                },
            )
        else:
            logger.error("No returnurl provided. Skipping notification.")

    except Exception as e:
        logger.exception("Error processing report: %s", e)
        update_statement_status(db, statement_id, "FAILED")
        logger.error(f"Failed to process report: ID - {statement_id}")

        if returnurl:
            notify(
                returnurl,
                {
                    "statement_id": statement_id,
                    "status": "FAILED",
                },
            )
        else:
            logger.error("No returnurl provided. Skipping notification.")

    return


def swap_names(name_string):
    """Swaps the first and last name in a given string.

    Args:
      name_string: A string containing the first and last name separated by a space.

    Returns:
      A string with the last name and first name swapped, separated by a space.
    """

    names = name_string.split()
    if len(names) != 2:
        return name_string  # Handle invalid input
    return f"{names[1]} {names[0]}"


def create_report(
    file_paths: List[ReportFileIn],
    name: str,
    business_type: str,
    user_uuid: str,
    db: Session,
):
    logger.info("Creating report...")

    jsonb_files = []
    username_set = set()
    for f_path in file_paths:
        logger.info(f"Processing file: {f_path}")

        validated = validate_from_disk(f_path.file_path)
        if not validated.valid:
            tmp = {
                "file_name": f_path.file_path,
                "is_valid": False,
                "message": validated.message,
                "bank": convert_to_bank_group(f_path.bank),
                "start_date": validated.data.start_date,
                "end_date": validated.data.end_date,
                "pages": validated.data.pages,
                "account_number": validated.data.account_number,
                "account_name": validated.data.username,
            }
            jsonb_files.append(tmp)
            continue

        name_string = validated.data.username.lower().replace("-", "")

        if swap_names(name_string) not in username_set:
            username_set.add(name_string)

        tmp = {
            "is_valid": True,
            "file_name": f_path.file_path,
            "message": validated.message,
            "bank": convert_to_bank_group(validated.data.bank),
            "start_date": validated.data.start_date,
            "end_date": validated.data.end_date,
            "pages": validated.data.pages,
            "account_number": validated.data.account_number,
            "account_name": validated.data.username,
        }
        jsonb_files.append(tmp)

    logger.info(username_set)
    if len(username_set) > 1:
        raise Exception(
            "Олон харилцагчийн хуулга оруулсан байна. Зөвхөн 1 харилцагчийн хуулгууд оруулна уу"
        )

    insert_data = {
        "name": name,
        "business_type": business_type,
        "status": "PROCESSING",
        "files": jsonb_files,
    }

    statement_data = StatementCreate(**insert_data)

    new_statement = create_statement(db, statement_data, user_uuid)

    logger.info(f"Succesfully inserted statement. ID: {new_statement.id}")
    logger.info(f"Report created: {name} - {business_type}")

    return new_statement.id
