from typing import Dict
from ...supabase.client import supabase
import pandas as pd

def insert_statement(current_user: Dict, file_name: str, df: pd.DataFrame):
    

    statement_id = None
    try:
        response = supabase.table("statements").insert({
            "file_name": file_name,
            "user_id": current_user["uuid"],
        }).execute()

        statement_id = response.data[0]["id"]

        print(f"Succesfully inserted statement: {statement_id}")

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

        return statement_id
    except Exception as e:
        print(str(e))
        return None
    
    
    