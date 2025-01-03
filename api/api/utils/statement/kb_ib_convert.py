import re

import numpy as np
import pandas as pd
import tabula

from api.utils.statement.helper import count_pdf_pages


def kb_ib_convert(pdf_path):
    dfs = []
    number_of_pages = count_pdf_pages(pdf_path)
    for page_number in range(1, number_of_pages + 1):
        if page_number == 1:
            df = tabula.read_pdf(
                pdf_path,
                pages=page_number,
                stream=True,
                encoding="utf-8",
                pandas_options={"header": None},
                area=(160.00, 0.00, 1200.00, 820.00),
                multiple_tables=True,
                silent=True,
            )
            if len(df) > 0:
                df[0] = df[0].iloc[:-1]
        else:
            df = tabula.read_pdf(
                pdf_path,
                pages=page_number,
                stream=True,
                encoding="utf-8",
                pandas_options={"header": None},
                area=(35.00, 0.00, 1200.00, 820.00),
                multiple_tables=True,
                silent=True,
            )
            if len(df) > 0:
                df[0] = df[0].iloc[1:-1]
        if df is not None:
            dfs.extend(df)
    final_df = pd.concat(dfs, ignore_index=True)
    final_df.rename(
        columns={i: f"column{i+1}" for i in range(len(final_df.columns))}, inplace=True
    )

    def combine_rows(df):
        result = []
        temp_row = None
        for index, row in df.iterrows():
            if pd.notna(row["column1"]):
                if temp_row is not None:
                    result.append(temp_row)
                temp_row = row.copy()
            else:
                if not row.empty:
                    for col in df.columns:
                        if pd.notna(row[col]):
                            if pd.notna(temp_row[col]):
                                temp_row[col] += " " + row[col]
                            else:
                                temp_row[col] = row[col]
        result.append(temp_row)
        return pd.DataFrame(result)

    cleaned_df = combine_rows(final_df)
    cleaned_df = cleaned_df.rename(
        columns={
            "column1": "datetime_column",
            "column2": "branch_no",
            "column4": "expense",
            "column5": "income",
            "column6": "balance",
            "column7": "description",
            "column8": "transfer_account",
        }
    )
    cleaned_df["datetime_column"] = cleaned_df["datetime_column"].str.replace(
        r"\b(2[4-9]|[3-9][0-9]):([6-9][0-9])\b", "00:00", regex=True
    )
    cleaned_df["datetime_column"] = pd.to_datetime(
        cleaned_df["datetime_column"], format="%Y/%m/%d  %H:%M", errors="coerce")
    cleaned_df = cleaned_df.dropna(subset=["datetime_column"])
    cleaned_df["income"] = cleaned_df["income"].astype(str).str.replace(",", "").astype(float)
    cleaned_df["expense"] = cleaned_df["expense"].astype(str).str.replace(",", "").astype(float)
    cleaned_df["branch_no"].fillna(0, inplace=True)
    cleaned_df["branch_no"] = cleaned_df["branch_no"].astype(int)
    cleaned_df["transfer_account"].fillna(0, inplace=True)
    cleaned_df["income"].fillna(0, inplace=True)
    cleaned_df["expense"].fillna(0, inplace=True)
    cleaned_df["transfer_account"] = cleaned_df["transfer_account"].astype(int)
    cleaned_df["txn_amount"] = cleaned_df["income"] + cleaned_df["expense"]
    cleaned_df["type_1"] = np.where(cleaned_df["txn_amount"] <= 0, "Expense", "Income")
    cleaned_df["txn_amount"] = cleaned_df["txn_amount"].apply(
        lambda x: x if x > 0 else x * -1
    )
    columns_to_drop = [
        "column3",
        "income",
        "expense",
    ]
    cleaned_df.drop(columns=columns_to_drop, inplace=True)
    cleaned_df["transfer_account_name"] = np.nan
    cleaned_df["transfer_account_name"] = cleaned_df["transfer_account_name"].astype(
        str
    )
    cleaned_df["balance"] = (
        cleaned_df["balance"].apply(lambda x: str(x).replace(",", "")).astype("float32")
    )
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
    cleaned_df = cleaned_df[desired_columns]
    cleaned_df["datetime_column"] = pd.to_datetime(
        cleaned_df["datetime_column"], errors="coerce"
    )
    cleaned_df["datetime_column"] = cleaned_df["datetime_column"].apply(
        lambda x: x if pd.notnull(x) else pd.NaT
    )
    cleaned_df["datetime_column"] = cleaned_df["datetime_column"].fillna(method="ffill")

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
        if "ХААНААС: " in description:
            words = description.split()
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
    cleaned_df.drop(columns=["new_transfer_account_name"], inplace=True)
    cleaned_df["transfer_account_name"] = cleaned_df[
        "transfer_account_name"
    ].str.upper()
    constant_values_df = tabula.read_pdf(
        pdf_path,
        pages=1,
        stream=True,
        encoding="utf-8",
        pandas_options={"header": None},
        area=(0.00, 00.00, 150.00, 820.00),
        multiple_tables=True,
        silent=True,
    )
    df_constant_values = pd.concat(constant_values_df, ignore_index=True)
    user_name = df_constant_values.iloc[2, 1]
    name_parts = user_name.split(" ")
    if len(name_parts) > 2:
        first_name = user_name
        last_name = "Байгууллага"
    elif len(name_parts) == 1:
        first_name = name_parts[0]
        last_name = "Байгууллага"
    else:
        first_name, last_name = name_parts
    def find_account_number(cleaned_df):
        for row in cleaned_df.values.flatten():
            if isinstance(row, str):
                match = re.search(r'\b\d{10}\b', row)
                if match:
                    return match.group()
    account_number = find_account_number(df_constant_values)
    cleaned_df["user_account_no"] = account_number
    cleaned_df["last_name"] = last_name
    cleaned_df["first_name"] = first_name
    cleaned_df["bank_name"] = "ХААН БАНК"
    cleaned_df["user_account_no"] = cleaned_df["user_account_no"].astype("int64")
    return cleaned_df

