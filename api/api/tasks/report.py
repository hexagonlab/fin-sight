import asyncio
from typing import List
from fastapi import UploadFile
import numpy as np

from api.utils.statement.converters import golomt_convert, kb_ib_convert, kb_kiosk_convert, tdb_process_pdf, xac_ib_convert
from api.utils.statement.validations import validate_pdf
from ..supabase.client import supabase


def process_report(files: List[UploadFile], name: str, business_type: str, statement_id: id):

    print("Processing report...")

    try:

        for f in files:
            print(f"Processing file: {f.filename}")

            # TODO: Process the file

            validated = validate_pdf(f)

            print(f"Validation result: {validated.valid} - {validated.data.bank}")

            if not validated.valid:
                raise Exception(f"Failed to validate file: {f.filename}")
            
            bank = validated.data.bank

            df = None

            if bank == "kb_ib":
                df = kb_ib_convert(f.file)
            elif bank == "kb_kiosk":
                df = kb_kiosk_convert(f.file)
            elif bank == "golomt":
                df = golomt_convert(f.file)
            elif bank == "xac":
                df = xac_ib_convert(f.file)
            elif bank == "tdb" or bank == "tdb_qr":
                df = tdb_process_pdf(f.file)
            
            # clean df to serializable dictionary
            df = df.replace(np.nan, '', regex=True)
            df["datetime_column"] = df["datetime_column"].dt.strftime('%Y-%m-%d %H:%M:%S')
            df = df.assign(bank=bank)

            # replace df columns with the correct column names
            df = df.rename(columns={
                "datetime_column": "txn_date",
                "description": "txn_description",
                "txn_amount": "txn_amount",
                "type_1": "txn_type",
                "type_2": "txn_label",
                "balance": "balance",
                "transfer_account": "transfer_acc_no",
                "transfer_account_name": "transfer_acc_name",
                "branch_no": "branch_no",
                "bank": "bank",
            })

            df = df.assign(statement_id=statement_id)

            response = supabase.table("transactions").insert(df.to_dict(orient='records')).execute()

            print(f"Succesfully inserted transactions: {response.count} rows")

        res = supabase.table("statements").update({"status": "PROCESSED"}).eq("id", statement_id).execute()

        statement_id = res.data[0]["id"]
        print(f"Succesfully updated statement. ID: {statement_id}")

        print(f"Report processed: {name} - {business_type}")
    
    except Exception as e:
        print(str(e))
        res = supabase.table("statements").update({"status": "FAILED"}).eq("id", statement_id).execute()
        print(f"Failed to process report: {name} - {business_type}")

    return

def create_report(files: List[UploadFile], name: str, business_type: str, user_uuid: str):

    print("Creating report...")

    jsonb_files = []
    for f in files:
        print(f"Processing file: {f.filename}")

        validated = validate_pdf(f)

        tmp = {
            "file_name": f.filename,
            "bank": validated.data.bank,
            "start_date": validated.data.start_date,
            "end_date": validated.data.end_date,
        }
        jsonb_files.append(tmp)

    insert_data = {
        "name": name,
        "business_type": business_type,
        "status": "PROCESSING",
        "user_id": user_uuid,
        "files": jsonb_files
    }

    res = supabase.table("statements").insert(insert_data).execute()

    statement_id = res.data[0]["id"]
    print(f"Succesfully inserted statement. ID: {statement_id}")
    
    print(f"Report created: {name} - {business_type}")

    return statement_id