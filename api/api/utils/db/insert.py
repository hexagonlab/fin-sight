import pandas as pd

from ...supabase.client import supabase


def insert_statement(user_uuid: str, file_name: str, df: pd.DataFrame):

    statement_id = None
    try:
        response = (
            supabase.table("statements")
            .insert(
                {
                    "file_name": file_name,
                    "user_id": user_uuid,
                }
            )
            .execute()
        )

        statement_id = response.data[0]["id"]

        print(f"Succesfully inserted statement: {statement_id}")

        # replace df columns with the correct column names
        df = df.rename(
            columns={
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
            }
        )

        df = df.assign(statement_id=statement_id)

        response = (
            supabase.table("transactions")
            .insert(df.to_dict(orient="records"))
            .execute()
        )

        print(f"Succesfully inserted transactions: {response.count} rows")

        return statement_id
    except Exception as e:
        print(str(e))
        return None


def get_raw_statement(user_id: str, statement_id: int):
    content = {
        "statement": None
    }
    res = (
            supabase.table("statements")
            .select("*, transactions(*)")
            .eq("id", statement_id)
            .eq("user_id", user_id)
            .maybe_single()
            .execute()
        )
    if res:
        content["statement"] = res.data
    return content


def get_label_summary(user_id: str, statement_id: int):
    content = {
        "expenses": [],
        "incomes": []
    }

    res = (
            supabase.table("label_summary")
            .select("*")
            .eq("statement_id", statement_id)
            .eq("txn_type", "Expense")
            .eq("user_id", user_id)
            .order("txn_year", desc=False)
            .order("txn_month", desc=False)
            .execute()
        )
    if res:
        content["expenses"] = res.data

    res = (
            supabase.table("label_summary")
            .select("*")
            .eq("statement_id", statement_id)
            .eq("txn_type", "Income")
            .eq("user_id", user_id)
            .order("txn_year", desc=False)
            .order("txn_month", desc=False)
            .execute()
        )
    if res:
        content["incomes"] = res.data
    return content


def get_transaction_date_range(user_id: str, statement_id: int):
    content = {
        "transaction_date_range": None
    }
    res = (
            supabase.table("transaction_date_range")
            .select("min_txn_date, max_txn_date")
            .eq("statement_id", statement_id)
            .eq("user_id", user_id)
            .maybe_single()
            .execute()
        )
    if res:
        content["transaction_date_range"] = res.data
    return content


def get_bank_accounts(user_id: str, statement_id: int):
    content = {
        "bank_accounts": []
    }
    res = (
            supabase.table("bank_accounts")
            .select("bank, user_account_no, last_name, first_name")
            .eq("statement_id", statement_id)
            .eq("user_id", user_id)
            .execute()
        )
    if res:
        content["bank_accounts"] = res.data
    return content


def get_frequency(statement_id: int):
    content = {
        "expense_frequency": [],
        "income_frequency": []
    }

    res = supabase.table("expense_frequency").select("*").eq("statement_id", statement_id).order("transaction_frequency", desc=True).execute()
    if res:
        content["expense_frequency"] = res.data

    res = supabase.table("income_frequency").select("*").eq("statement_id", statement_id).order("transaction_frequency", desc=True).execute()
    if res:
        content["income_frequency"] = res.data
    return content
