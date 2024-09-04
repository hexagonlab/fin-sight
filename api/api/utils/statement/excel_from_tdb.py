import re

import numpy as np
import pandas as pd


def excel_from_tdb(excel_path):
    df = pd.read_excel(excel_path)
    df = df.rename(
        columns={
            "Гүйлгээний огноо": "txn_date",
            "Салбарын №": "branch_no",
            "Салбарын №": "branch_no",
            "Харьцсан данс": "transfer_account",
            "Журнал №": "journal_ID",
            "Цаг": "txn_time",
            "Орлого": "income",
            "Тооцох огноо": "date",
            "Зарлага": "expense",
            "Үлдэгдэл": "balance",
            "Хуулганы агуулга": "description",
            "tnx_date": "txn_date",
            "branch_ID": "branch_no",
            "transferred_account": "transfer_account",
            "time": "txn_time",
            "income": "income",
            "outcome": "expense",
            "balance": "balance",
            "text": "description",
        }
    )
    df["datetime_column"] = pd.to_datetime(
        df["txn_date"].astype(str) + " " + df["txn_time"], errors="coerce"
    )
    df["income"] = df["income"].fillna(0)
    df["expense"] = df["expense"].fillna(0)
    df["txn_amount"] = df["income"] + df["expense"]
    df["type_1"] = np.where(df["txn_amount"] <= 0, "Expense", "Income")
    df["txn_amount"] = df["txn_amount"].apply(lambda x: x if x > 0 else x * -1)
    df = df.drop(
        columns=[
            "№",
            "journal_ID",
            "date",
            "txn_date",
            "txn_time",
            "income",
            "expense",
        ],
        errors="ignore",
    )
    df["transfer_account_name"] = np.nan
    desired_columns = [
        "datetime_column",
        "branch_no",
        "transfer_account",
        "transfer_account_name",
        "description",
        "balance",
        "txn_amount",
        "type_1",
    ]
    df = df[desired_columns]
    cleaned_df = df
    cleaned_df["transfer_account"].fillna(0, inplace=True)
    cleaned_df["transfer_account_name"] = cleaned_df["transfer_account_name"].astype(
        str
    )
    cleaned_df["description"] = cleaned_df["description"].astype(str)
    cleaned_df["transfer_account"] = cleaned_df["transfer_account"].replace("", "0")
    cleaned_df["transfer_account"] = (
        pd.to_numeric(cleaned_df["transfer_account"], errors="coerce")
        .fillna(0)
        .astype(int)
    )

    def is_valid_account_number(s):
        if len(s) == 10 and s.isdigit() and s.startswith("5"):
            return True
        else:
            return False

    def update_transfer_account_and_description(description, transfer_account):
        words = description.split()
        if len(words) > 0:
            last_word = words[-1]
            if is_valid_account_number(last_word):
                return last_word, " ".join(words[:-1])
        return transfer_account, description

    def process_description(description):
        match = re.search(r"(?<=\s)\d{10}(?=\s)|(?<=\s)\d{12}(?=\s)", description)
        if match:
            return match.group()
        return None

    def extract_transfer_account_name(description):
        if "ХААНААС:" in description:
            words = description.split()
            if "ХААНААС:" in words:
                index = words.index("ХААНААС:") + 1
                while index < len(words) and not words[index].isalpha():
                    index += 1
                if index < len(words):
                    return " ".join(words[index : index + 2])
        return None

    cleaned_df["transfer_account"], cleaned_df["description"] = zip(
        *cleaned_df.apply(
            lambda row: update_transfer_account_and_description(
                row["description"], row["transfer_account"]
            ),
            axis=1,
        )
    )
    cleaned_df["transfer_account"] = cleaned_df["transfer_account"].astype(int)
    cleaned_df["transfer_account_new"] = cleaned_df["description"].apply(
        process_description
    )
    cleaned_df["transfer_account"] = cleaned_df.apply(
        lambda x: (
            x["transfer_account_new"]
            if x["transfer_account_new"]
            else x["transfer_account"]
        ),
        axis=1,
    )
    cleaned_df["description"] = cleaned_df.apply(
        lambda x: (
            re.sub(
                r"(?<=\s)\d{10}(?=\s)|(?<=\s)\d{12}(?=\s)", "", x["description"]
            ).strip()
            if x["transfer_account_new"]
            else x["description"]
        ),
        axis=1,
    )
    cleaned_df.drop(columns=["transfer_account_new"], inplace=True)
    cleaned_df["transfer_account"] = cleaned_df["transfer_account"].astype(int)
    cleaned_df["new_transfer_account_name"] = cleaned_df["description"].apply(
        extract_transfer_account_name
    )
    cleaned_df["transfer_account_name"] = cleaned_df.apply(
        lambda row: (
            row["new_transfer_account_name"]
            if row["new_transfer_account_name"]
            else row["transfer_account_name"]
        ),
        axis=1,
    )
    cleaned_df["description"] = cleaned_df["description"].apply(
        lambda desc: desc.replace("ХААНААС: ", "") if "ХААНААС: " in desc else desc
    )
    cleaned_df.drop(columns=["new_transfer_account_name"], inplace=True)
    cleaned_df["transfer_account_name"] = cleaned_df[
        "transfer_account_name"
    ].str.upper()
    cleaned_df["user_account_no"] = np.nan
    cleaned_df["last_name"] = np.nan
    cleaned_df["first_name"] = np.nan
    cleaned_df["bank_name"] = "ХААН БАНК"
    cleaned_df["balance"] = cleaned_df["balance"].astype("float32")
    cleaned_df["user_account_no"] = cleaned_df["user_account_no"].replace(
        [np.inf, -np.inf], np.nan
    )
    cleaned_df["user_account_no"].fillna(0, inplace=True)
    cleaned_df["user_account_no"] = cleaned_df["user_account_no"].astype("int64")
    cleaned_df["last_name"] = cleaned_df["last_name"].astype(str)
    cleaned_df["first_name"] = cleaned_df["first_name"].astype(str)
    return cleaned_df
