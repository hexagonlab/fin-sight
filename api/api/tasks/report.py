import asyncio
from typing import List
from fastapi import UploadFile

from api.utils.statement.validations import validate_pdf
from ..supabase.client import supabase


async def process_report(files: List[UploadFile], name: str, businessType: str, statement_id: id):

    print("Processing report...")

    for f in files:
        print(f"Processing file: {f.filename}")

        await asyncio.sleep(10)

        validated = validate_pdf(f)

    res = supabase.table("statements").update({"status": "PROCESSED"}).eq("id", statement_id).execute()

    statement_id = res.data[0]["id"]
    print(f"Succesfully updated statement. ID: {statement_id}")

    print(f"Report processed: {name} - {businessType}")

    return

def create_report(files: List[UploadFile], name: str, businessType: str, user_uuid: str):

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
        "business_type": businessType,
        "status": "PROCESSING",
        "user_id": user_uuid,
        "files": jsonb_files
    }

    res = supabase.table("statements").insert(insert_data).execute()

    statement_id = res.data[0]["id"]
    print(f"Succesfully inserted statement. ID: {statement_id}")
    
    print(f"Report created: {name} - {businessType}")

    return statement_id