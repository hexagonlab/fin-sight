import re

import numpy as np
import pandas as pd
import tabula

from api.utils.statement.helper import count_pdf_pages


def kb_kiosk_convert(pdf_path):
    number_of_pages = count_pdf_pages(pdf_path)

    dfs = []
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
                area=(0.00, 0.00, 1200.00, 820.00),
                multiple_tables=True,
                silent=True,
            )
            if len(df) > 0:
                df[0] = df[0].iloc[:-1]

        if df is not None:
            dfs.extend(df)

    final_df = pd.concat(dfs, ignore_index=True)
    final_df.rename(
        columns={i: f"column{i+1}" for i in range(len(final_df.columns))}, inplace=True
    )
    delete_niit_dun_row = final_df[final_df["column1"] == "Нийт дүн"].index

    if not delete_niit_dun_row.empty:
        delete_niit_dun_row = delete_niit_dun_row[0]
        delete_rows_after_niit_dun = final_df.iloc[:delete_niit_dun_row].reset_index(
            drop=True
        )
    else:
        delete_rows_after_niit_dun = final_df.copy()

    df = delete_rows_after_niit_dun

    def is_date(string):
        date_pattern = re.compile(r"^(0[1-9]|1[0-2])/([0-2][0-9]|3[0-1])/\d{4}$")
        return bool(date_pattern.match(str(string)))

    def merge_columns(row):
        if is_date(row["column2"]):
            row["column1"] = f"{row['column1']} {row['column2']}"
            row["column2"] = np.nan
        return row

    df1 = df.apply(merge_columns, axis=1)
    df1[["column1_1", "column1_2"]] = df1["column1"].str.split(" ", n=1, expand=True)
    df1["column1_2"] = pd.to_datetime(
        df1["column1_2"], errors="coerce", infer_datetime_format=True
    )
    df1["column1_2"] = df1["column1_2"].dt.date

    df1["column6"] = df1["column6"].fillna("")
    df1["column5"] = df1["column5"].fillna("")
    df1["column7"] = df1["column7"].fillna("")

    def merge_rows6(input_table):
        merged_rows = [False] * len(input_table)
        for i in range(1, len(input_table) - 1):
            prev_val = input_table.loc[i - 1, "column1_2"]
            next_val = input_table.loc[i + 1, "column1_2"]
            if pd.isna(prev_val) and pd.isna(next_val) and not merged_rows[i - 1]:
                input_table.loc[i, "column6"] = (
                    str(input_table.loc[i - 1, "column6"])
                    + str(input_table.loc[i, "column6"])
                    + str(input_table.loc[i + 1, "column6"])
                )
                merged_rows[i - 1] = True
                merged_rows[i] = True
                merged_rows[i + 1] = True
        return input_table

    def merge_rows5(input_table):
        merged_rows = [False] * len(input_table)
        for i in range(1, len(input_table) - 1):
            prev_val = input_table.loc[i - 1, "column1_2"]
            next_val = input_table.loc[i + 1, "column1_2"]
            if pd.isna(prev_val) and pd.isna(next_val) and not merged_rows[i - 1]:
                input_table.loc[i, "column5"] = (
                    str(input_table.loc[i - 1, "column5"])
                    + str(input_table.loc[i, "column5"])
                    + str(input_table.loc[i + 1, "column5"])
                )
                merged_rows[i - 1] = True
                merged_rows[i] = True
                merged_rows[i + 1] = True
        return input_table

    def merge_rows7(input_table):
        merged_rows = [False] * len(input_table)
        for i in range(1, len(input_table) - 1):
            prev_val = input_table.loc[i - 1, "column1_2"]
            next_val = input_table.loc[i + 1, "column1_2"]
            if pd.isna(prev_val) and pd.isna(next_val) and not merged_rows[i - 1]:
                input_table.loc[i, "column7"] = (
                    str(input_table.loc[i - 1, "column7"])
                    + str(input_table.loc[i, "column7"])
                    + str(input_table.loc[i + 1, "column7"])
                )
                merged_rows[i - 1] = True
                merged_rows[i] = True
                merged_rows[i + 1] = True
        return input_table

    output_table1 = merge_rows5(df1.copy())
    output_table2 = merge_rows6(output_table1.copy())
    output_table3 = merge_rows7(output_table2.copy())
    df_cleaned1 = output_table3.dropna(subset=["column1_1"])
    df_cleaned2 = df_cleaned1.drop(columns=["column1"])

    def shift_values(row):
        if pd.isna(row["column2"]):
            row["column2"] = row["column3"]
            row["column3"] = row["column4"]
            row["column4"] = row["column5"]
            row["column5"] = row["column6"]
            row["column6"] = row["column7"]
            row["column7"] = np.nan
        return row

    df_cleaned3 = df_cleaned2.apply(shift_values, axis=1)
    df_cleaned4 = df_cleaned3

    def is_time_format(value):
        if isinstance(value, str) and value.strip() == "":
            return False
        try:
            pd.to_datetime(value, format="%H:%M")
            return True
        except ValueError:
            return False

    for index, row in df_cleaned4.iterrows():
        if not is_time_format(row["column5"]):
            df_cleaned4.at[index, "column11"] = row["column10"]
            df_cleaned4.at[index, "column10"] = row["column9"]
            df_cleaned4.at[index, "column9"] = row["column8"]
            df_cleaned4.at[index, "column8"] = row["column7"]
            df_cleaned4.at[index, "column7"] = row["column6"]
            df_cleaned4.at[index, "column6"] = row["column5"]
            df_cleaned4.at[index, "column5"] = row["column4"]
            df_cleaned4.at[index, "column4"] = ""

    df_cleaned5 = df_cleaned4.drop(columns=["column7"])

    def process_columns(row):
        if pd.isna(row["column3"]):
            return row
        else:
            values = str(row["column3"]).split()
            if len(values) == 2:
                row["column3"] = values[0]
                row["column4"] = values[1]
            elif len(values) > 2:
                row["column3"] = values[0]
                row["column4"] = " ".join(values[1:])
        return row

    df_cleaned6 = df_cleaned5.apply(process_columns, axis=1)

    cleaned_df = df_cleaned6
    cleaned_df["column1_2"] = cleaned_df["column1_2"].astype(str)
    cleaned_df["datetime_column"] = pd.to_datetime(
        cleaned_df["column1_2"] + " " + cleaned_df["column5"], format="%Y-%m-%d %H:%M"
    )
    cleaned_df.drop(
        columns=["column1_2", "column5", "column1_1", "column3"], inplace=True
    )
    cleaned_df = cleaned_df.rename(
        columns={
            "datetime_column": "datetime_column",
            "column2": "branch_no",
            "column9": "expense",
            "column8": "income",
            "column10": "balance",
            "column6": "description",
            "column4": "transfer_account",
        }
    )

    cleaned_df["datetime_column"] = pd.to_datetime(
        cleaned_df["datetime_column"], format="%Y/%m/%d %H:%M"
    )
    cleaned_df["branch_no"] = cleaned_df["branch_no"].astype(int)
    cleaned_df["transfer_account"].fillna(0, inplace=True)
    cleaned_df["income"] = cleaned_df["income"].replace("", "0")
    cleaned_df["expense"] = cleaned_df["expense"].replace("", "0")
    cleaned_df["income"] = cleaned_df["income"].str.replace(",", "").astype(float)
    cleaned_df["expense"] = cleaned_df["expense"].str.replace(",", "").astype(float)
    cleaned_df["income"].fillna(0, inplace=True)
    cleaned_df["expense"].fillna(0, inplace=True)
    cleaned_df["transfer_account"] = cleaned_df["transfer_account"].replace("", "0")
    cleaned_df["transfer_account"] = (
        pd.to_numeric(cleaned_df["transfer_account"], errors="coerce")
        .fillna(0)
        .astype(int)
    )
    cleaned_df["txn_amount"] = cleaned_df["income"] + cleaned_df["expense"]
    cleaned_df["type_1"] = np.where(cleaned_df["txn_amount"] <= 0, "Expense", "Income")
    cleaned_df["txn_amount"] = cleaned_df["txn_amount"].apply(
        lambda x: x if x > 0 else x * -1
    )
    columns_to_drop = [
        "column11",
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
    user_name = df_constant_values.iloc[0, 0]
    user_name = user_name.replace("Харилцагчийн нэр: ", "")
    last_name, first_name = user_name.split(" ")
    account_number = df_constant_values.iloc[4, 0]
    account_number = account_number.replace("Дансны дугаар: ", "")

    cleaned_df["user_account_no"] = account_number
    cleaned_df["last_name"] = last_name
    cleaned_df["first_name"] = first_name
    cleaned_df["bank_name"] = "ХААН БАНК"
    cleaned_df["user_account_no"] = cleaned_df["user_account_no"].astype("int64")

    dfs = cleaned_df
    return dfs
