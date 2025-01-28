import re

import numpy as np
import pandas as pd
import tabula

from api.utils.statement.helper import count_pdf_pages


import pandas as pd
import numpy as np
import tabula
import re

# Same helper
def safe_convert_datetime(df, col_name, date_format="%Y/%m/%d  %H:%M"):
    rows_to_drop = []
    converted_values = []
    for idx, val in df[col_name].items():
        try:
            val_str = str(val)
            converted_val = pd.to_datetime(val_str, format=date_format)
            converted_values.append(converted_val.strftime("%Y-%m-%d %H:%M:%S"))
        except:
            rows_to_drop.append(idx)
            converted_values.append(None)
    df[col_name] = converted_values
    if rows_to_drop:
        df.drop(rows_to_drop, inplace=True)
    df.reset_index(drop=True, inplace=True)
    return df
# Same helper
def safe_convert_float(df, col_name):
    rows_to_drop = []
    converted_values = []
    for idx, val in df[col_name].items():
        try:
            if pd.isna(val):
                converted_values.append(np.nan)
            else:
                val_str = str(val).replace(",", "")
                converted_values.append(float(val_str))
        except:
            rows_to_drop.append(idx)
            converted_values.append(None)
    df[col_name] = converted_values
    if rows_to_drop:
        df.drop(rows_to_drop, inplace=True)
    df.reset_index(drop=True, inplace=True)
    return df
# Same helper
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
    final_df.rename(columns={i: f"column{i+1}" for i in range(len(final_df.columns))}, inplace=True)
    final_df = combine_rows(final_df)
    final_df = final_df.rename(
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
    final_df["datetime_column"] = final_df["datetime_column"].str.replace(
        r"\b(2[4-9]|[3-9][0-9]):([6-9][0-9])\b", "00:00", regex=True
    )
    final_df = safe_convert_datetime(final_df, "datetime_column", date_format="%Y/%m/%d  %H:%M")
    if final_df.empty:
        return final_df
    final_df["income"] = final_df["income"].fillna(0).astype(str)
    final_df = safe_convert_float(final_df, "income")
    if final_df.empty:
        return final_df
    final_df["expense"] = final_df["expense"].fillna(0).astype(str)
    final_df = safe_convert_float(final_df, "expense")
    if final_df.empty:
        return final_df
    final_df["branch_no"] = final_df["branch_no"].fillna(0)
    try:
        final_df["branch_no"] = final_df["branch_no"].astype(int)
    except:
        final_df["branch_no"] = np.where(
            pd.to_numeric(final_df["branch_no"], errors="coerce").isna(), 0, final_df["branch_no"]
        ).astype(int)
    final_df["transfer_account"] = final_df["transfer_account"].fillna(0)
    try:
        final_df["transfer_account"] = final_df["transfer_account"].astype(int)
    except:
        final_df["transfer_account"] = np.where(
            pd.to_numeric(final_df["transfer_account"], errors="coerce").isna(), 0, final_df["transfer_account"]
        ).astype(int)
    final_df["txn_amount"] = final_df["income"] + final_df["expense"]
    final_df["type_1"] = np.where(final_df["txn_amount"] <= 0, "Expense", "Income")
    final_df["txn_amount"] = final_df["txn_amount"].apply(lambda x: x if x > 0 else x * -1)
    columns_to_drop = ["column3", "income", "expense"]
    for col in columns_to_drop:
        if col in final_df.columns:
            final_df.drop(columns=[col], inplace=True)
    final_df["transfer_account_name"] = np.nan
    final_df["transfer_account_name"] = final_df["transfer_account_name"].astype(str)
    final_df["balance"] = final_df["balance"].fillna("0").astype(str)
    final_df = safe_convert_float(final_df, "balance")
    if final_df.empty:
        return final_df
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
    final_df = final_df[desired_columns]
    final_df = safe_convert_datetime(final_df, "datetime_column", date_format="%Y-%m-%d %H:%M:%S")
    if final_df.empty:
        return final_df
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
    final_df["transfer_account"], final_df["description"] = zip(
        *final_df.apply(
            lambda row: update_transfer_account_and_description(row["description"], row["transfer_account"]),
            axis=1,
        )
    )
    final_df["transfer_account"] = final_df["transfer_account"].astype(str)
    final_df["transfer_account_new"] = final_df["description"].apply(process_description)
    final_df["transfer_account"] = final_df.apply(
        lambda x: x["transfer_account_new"] if x["transfer_account_new"] else x["transfer_account"],
        axis=1,
    )
    final_df["description"] = final_df.apply(
        lambda x: re.sub(r"(?<=\s)\d{10}(?=\s)|(?<=\s)\d{12}(?=\s)", "", x["description"]).strip()
        if x["transfer_account_new"]
        else x["description"],
        axis=1,
    )
    final_df.drop(columns=["transfer_account_new"], inplace=True)
    final_df["transfer_account"] = final_df["transfer_account"].fillna("0")
    try:
        final_df["transfer_account"] = final_df["transfer_account"].astype(int)
    except:
        final_df["transfer_account"] = np.where(
            pd.to_numeric(final_df["transfer_account"], errors="coerce").isna(), 0, final_df["transfer_account"]
        ).astype(int)
    final_df["new_transfer_account_name"] = final_df["description"].apply(extract_transfer_account_name)
    final_df["transfer_account_name"] = final_df.apply(
        lambda row: row["new_transfer_account_name"] if row["new_transfer_account_name"] else row["transfer_account_name"],
        axis=1,
    )
    final_df["description"] = final_df["description"].apply(
        lambda desc: desc.replace("ХААНААС: ", "") if "ХААНААС: " in desc else desc
    )
    final_df.drop(columns=["new_transfer_account_name"], inplace=True)
    final_df["transfer_account_name"] = final_df["transfer_account_name"].str.upper()
    constant_values_df = tabula.read_pdf(
        pdf_path,
        pages=1,
        stream=True,
        encoding="utf-8",
        pandas_options={"header": None},
        area=(0.00, 0.00, 150.00, 820.00),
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
                match = re.search(r"\b\d{10}\b", row)
                if match:
                    return match.group()
    account_number = find_account_number(df_constant_values)
    final_df["user_account_no"] = account_number
    final_df["last_name"] = last_name
    final_df["first_name"] = first_name
    final_df["bank_name"] = "ХААН БАНК"
    try:
        final_df["user_account_no"] = final_df["user_account_no"].astype("int64")
    except:
        pass
    return final_df
