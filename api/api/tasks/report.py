import math
from typing import List

import numpy as np
from fastapi import UploadFile

from api.utils.helpers import convert_to_bank_group
from api.utils.statement.converters import run_convertors
from api.utils.statement.validations import validate_pdf

from ..supabase.client import supabase


def process_report(
    files: List[UploadFile], name: str, business_type: str, statement_id: id
):

    print("Processing report...")

    try:
        pdf_files = [f.file for f in files]

        df = run_convertors(pdf_files)
        # replace df columns with the correct column names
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
            }
        )

        df = df.assign(statement_id=statement_id)

        list_df = np.array_split(df, math.ceil(len(df) / 1000))

        counter = 0
        for d in list_df:
            supabase.table("transactions").insert(d.to_dict(orient="records")).execute()
            print(
                f"Succesfully inserted transactions: rows from {counter} to {counter + len(d)} transactions"
            )
            counter += len(d)

        res = (
            supabase.table("statements")
            .update({"status": "PROCESSED"})
            .eq("id", statement_id)
            .execute()
        )

        statement_id = res.data[0]["id"]
        print(f"Succesfully updated statement. ID: {statement_id}")

        print(f"Report processed: {name} - {business_type}")

    except Exception as e:
        print(str(e))
        supabase.table("statements").update({"status": "FAILED"}).eq(
            "id", statement_id
        ).execute()
        print(f"Failed to process report: {name} - {business_type}")

    return


def create_report(
    files: List[UploadFile], name: str, business_type: str, user_uuid: str
):

    print("Creating report...")

    jsonb_files = []
    username_set = set()
    for f in files:
        print(f"Processing file: {f.filename}")

        validated = validate_pdf(f)
        username_set.add(validated.data.username)

        tmp = {
            "file_name": f.filename,
            "bank": convert_to_bank_group(validated.data.bank),
            "start_date": validated.data.start_date,
            "end_date": validated.data.end_date,
        }
        jsonb_files.append(tmp)

    if len(username_set) != 1:
        raise Exception(
            "Олон харилцагчийн хуулга оруулсан байна. Зөвхөн 1 харилцагчийн хуулгууд оруулна уу"
        )

    insert_data = {
        "name": name,
        "business_type": business_type,
        "status": "PROCESSING",
        "user_id": user_uuid,
        "files": jsonb_files,
    }

    res = supabase.table("statements").insert(insert_data).execute()

    statement_id = res.data[0]["id"]
    print(f"Succesfully inserted statement. ID: {statement_id}")

    print(f"Report created: {name} - {business_type}")

    return statement_id
