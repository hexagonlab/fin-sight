import re

import numpy as np
import pandas as pd
import PyPDF2
import tabula
from pandasql import sqldf


def label_type(row):
    if isinstance(row["description"], str) and "ШИМТГЭЛ" in row["description"].upper():
        return "fee"
    elif isinstance(row["description"], str) and row["description"] in [
        "Хуулга хэвлэсний хураамж",
        "Ухаалаг банкны гүйлгээний хураамж",
        "Данс хөтөлсний хураамж",
        "Ухаалаг мэдээ үйлчилгээний хураамж",
        "Интернэт банкаар хийсэн гүйлгээний хураамж",
        "Ухаалаг банкны үйлчилгээний хураамж",
        "Интернэт банкны гүйлгээний хураамж",
        "АТМ-Н БЭЛЭН МӨНГӨНИЙ ХУРААМЖ",
        "Киоск-р хийсэн гүйлгээний хураамж",
        "КАРТЫН ШИЛЖҮҮЛГИЙН ХУРААМЖ",
        "Мобайл банкны гүйлгээний хураамж",
        "Шилжүүлгийн гүйлгээний хураамж",
        "Апп-р хийсэн гүйлгээний хураамж",
    ]:
        return "fee"
    elif isinstance(row["description"], str) and (
        "КАРТЫН ЖИЛИЙН ХУРААМЖ" in row["description"]
        or "ХАДГАЛАМЖ/ДАНС/ХОЛ/ХУРААМЖ" in row["description"]
    ):
        return "fee"
    elif row["type_1"] == "Income":
        return "Other Income"
    elif row["type_1"] == "Expense":
        return "Other Expense"
    else:
        return row["type_1"]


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


def extract_transfer_account_name(description):
    if isinstance(description, float):
        return None  # Return None if the description is not a string
    if "ХААНААС: " in description:
        words = description.split()
        index = words.index("ХААНААС:") + 1
        while index < len(words) and not words[index].isalpha():
            index += 1
            if index < len(words):
                return " ".join(words[index : index + 2])
    return None


def count_pdf_pages(pdf):
    pdf_reader = PyPDF2.PdfReader(pdf)
    num_pages = len(pdf_reader.pages)

    print(f"Number of pages in the PDF: {num_pages}")
    return num_pages


def kb_ib_convert(pdf_path):
    # Initialize an empty list to store DataFrames
    dfs = []

    number_of_pages = count_pdf_pages(pdf_path)

    # Iterate over each page of the PDF
    for page_number in range(1, number_of_pages + 1):
        if page_number == 1:

            # For the first page, specify the area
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
            # Delete the last row of the first page
            if len(df) > 0:
                df[0] = df[0].iloc[:-1]
        else:
            # For other pages, extract the whole page by default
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
            # Delete the first and last rows of other pages
            if len(df) > 0:
                df[0] = df[0].iloc[1:-1]

        # Check if df is not None before appending
        if df is not None:
            dfs.extend(df)

    # Concatenate all DataFrames into a single DataFrame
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
                                temp_row[col] += (
                                    " " + row[col]
                                )  # Concatenate values with space separation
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

    cleaned_df["datetime_column"] = cleaned_df["datetime_column"].astype(str)
    cleaned_df["datetime_column"] = cleaned_df["datetime_column"].str.replace(
        r"\b(2[4-9]|[3-9][0-9]):([6-9][0-9])\b", "00:00", regex=True
    )

    cleaned_df["datetime_column"] = pd.to_datetime(
        cleaned_df["datetime_column"], format="%Y/%m/%d  %H:%M"
    )

    cleaned_df["income"] = cleaned_df["income"].astype(str)
    cleaned_df["income"] = cleaned_df["income"].str.replace(",", "").astype(float)
    cleaned_df["expense"] = cleaned_df["expense"].astype(str)
    cleaned_df["expense"] = cleaned_df["expense"].str.replace(",", "").astype(float)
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

    # Define a function to check if a string is a valid account number
    def is_valid_account_number(s):
        if len(s) == 10 and s.isdigit() and s.startswith("5"):
            return True
        else:
            return False

    # Function to split description and update transfer_account if the condition is met
    def update_transfer_account_and_description(description, transfer_account):
        words = description.split()
        if len(words) > 0:
            last_word = words[-1]
            if is_valid_account_number(last_word):
                return last_word, " ".join(words[:-1])
        return transfer_account, description

    # Function to process description column
    def process_description(description):
        match = re.search(r"(?<=\s)\d{10}(?=\s)|(?<=\s)\d{12}(?=\s)", description)
        if match:
            return match.group()
        return None

    # Function to extract desired words from description
    def extract_transfer_account_name(description):
        if "ХААНААС: " in description:
            words = description.split()
            index = words.index("ХААНААС:") + 1
            while index < len(words) and not words[index].isalpha():
                index += 1
            if index < len(words):
                return " ".join(words[index : index + 2])
        return None

    # Apply the function to the DataFrame
    cleaned_df["transfer_account"], cleaned_df["description"] = zip(
        *cleaned_df.apply(
            lambda row: update_transfer_account_and_description(
                row["description"], row["transfer_account"]
            ),
            axis=1,
        )
    )
    cleaned_df["transfer_account"] = cleaned_df["transfer_account"].astype(int)
    # Apply the process_description function to description column
    cleaned_df["transfer_account_new"] = cleaned_df["description"].apply(
        process_description
    )
    # Replace transfer_account values only where condition is met
    cleaned_df["transfer_account"] = cleaned_df.apply(
        lambda x: (
            x["transfer_account_new"]
            if x["transfer_account_new"]
            else x["transfer_account"]
        ),
        axis=1,
    )
    # Clean the description column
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
    # Drop the temporary column
    cleaned_df.drop(columns=["transfer_account_new"], inplace=True)
    cleaned_df["transfer_account"] = cleaned_df["transfer_account"].astype(int)

    # Apply the function to create a new column 'new_transfer_account_name'
    cleaned_df["new_transfer_account_name"] = cleaned_df["description"].apply(
        extract_transfer_account_name
    )

    # Update 'transfer_account_name' column and remove the extracted part from 'description'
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

    # Drop 'new_transfer_account_name' column
    cleaned_df.drop(columns=["new_transfer_account_name"], inplace=True)

    # Update 'transfer_account_name' column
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
    first_name, last_name = user_name.split(" ")
    account_number = df_constant_values.iloc[3, 1]
    account_number = account_number.replace(" (MNT)", "")
    cleaned_df["user_account_no"] = account_number
    cleaned_df["last_name"] = last_name
    cleaned_df["first_name"] = first_name
    cleaned_df["bank_name"] = "ХААН БАНК"
    cleaned_df["user_account_no"] = cleaned_df["user_account_no"].astype("int64")

    # label type_2 column
    # cleaned_df['type_2'] = cleaned_df.apply(label_type, axis=1)
    # cleaned_df['type_2'] = cleaned_df.apply(update_type, axis=1)

    return cleaned_df


def xac_ib_convert(pdf_path):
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
                                temp_row[col] += (
                                    " " + row[col]
                                )  # Concatenate values with space separation
                            else:
                                temp_row[col] = row[col]
        result.append(temp_row)
        return pd.DataFrame(result)

    number_of_pages = count_pdf_pages(pdf_path)
    dfs = []

    # Iterate over each page of the PDF
    for page_number in range(1, number_of_pages + 1):
        if page_number == 1:
            # For the first page, specify the area
            df = tabula.read_pdf(
                pdf_path,
                pages=page_number,
                stream=True,
                encoding="utf-8",
                pandas_options={"header": None},
                area=(195.00, 0.00, 1200.00, 820.00),
                multiple_tables=True,
                silent=True,
            )
        else:
            if page_number == number_of_pages:
                # For the last page, remove the last 3 rows
                df = tabula.read_pdf(
                    pdf_path,
                    pages=page_number,
                    stream=True,
                    encoding="utf-8",
                    pandas_options={"header": None},
                    area=(80.00, 0.00, 1200.00, 820.00),
                    multiple_tables=True,
                    silent=True,
                )
                if len(df) > 0:
                    df[0] = df[0].iloc[:-3]
            elif page_number <= number_of_pages:
                # For other pages within the range of existing pages, extract the whole page by default
                df = tabula.read_pdf(
                    pdf_path,
                    pages=page_number,
                    stream=True,
                    encoding="utf-8",
                    pandas_options={"header": None},
                    area=(80.00, 0.00, 1200.00, 820.00),
                    multiple_tables=True,
                    silent=True,
                )

        # Check if df is not None before appending
        if df is not None:
            dfs.extend(df)

    # Concatenate all DataFrames into a single DataFrame
    final_df = pd.concat(dfs, ignore_index=True)
    final_df.rename(
        columns={i: f"column{i+1}" for i in range(len(final_df.columns))}, inplace=True
    )
    # 1 huudas huulga bol 3 row ustga
    if number_of_pages == 1:
        final_df = final_df.iloc[:-3]

    cleaned_df = combine_rows(final_df)

    # Creating masks for rows where values are moved from column6 to column7
    mask_column5 = cleaned_df["column6"].isna() & cleaned_df["column5"].notna()

    # Moving values from column6 to column7
    cleaned_df.loc[mask_column5, "column6"] = cleaned_df.loc[mask_column5, "column5"]
    # Filling NaN values in column6 only for the rows where values are moved
    cleaned_df.loc[mask_column5, "column5"] = np.nan

    cleaned_df["column5"] = cleaned_df["column5"].fillna(0)
    cleaned_df["column6"] = cleaned_df["column6"].fillna(0)
    cleaned_df["column7"] = cleaned_df["column7"].fillna(0)
    columns_to_fillna = ["column5", "column6", "column7"]
    cleaned_df[columns_to_fillna] = cleaned_df[columns_to_fillna].replace("-", "0")
    cleaned_df["column5"] = cleaned_df["column5"].str.replace(",", "").astype(float)
    cleaned_df["column7"] = cleaned_df["column7"].str.replace(",", "").astype(float)
    cleaned_df["column6"] = (
        cleaned_df["column6"].str.replace("-", "").str.replace(",", "").astype(float)
    )
    cleaned_df["column5"] = cleaned_df["column5"].fillna(0)

    cleaned_df["transfer_account"] = cleaned_df["column3"].apply(
        lambda x: x.split("БАНК-")[1] if "БАНК-" in x else ""
    )
    cleaned_df["transfer_account_name"] = cleaned_df.apply(
        lambda row: (
            " ".join(row["column3"].split()[:2]) if "БАНК-" in row["column3"] else ""
        ),
        axis=1,
    )

    cleaned_df = cleaned_df.rename(
        columns={
            "column1": "datetime_column",
            "column2": "description",
            "column3": "branch_no",
            "column5": "income",
            "column6": "expense",
            "column7": "balance",
        }
    )
    cleaned_df["type_1"] = np.where(
        cleaned_df["income"] == 0,
        "Expense",
        np.where(cleaned_df["expense"] == 0, "Income", "Income"),
    )
    cleaned_df["txn_amount"] = cleaned_df["income"] + cleaned_df["expense"]
    columns_to_drop = ["column4", "income", "expense"]
    cleaned_df.drop(columns=columns_to_drop, inplace=True)
    cleaned_df["datetime_column"] = pd.to_datetime(
        cleaned_df["datetime_column"], format="%Y-%m-%d"
    )
    cleaned_df["balance"] = (
        cleaned_df["balance"].apply(lambda x: str(x).replace(",", "")).astype("float32")
    )
    cleaned_df["transfer_account_name"].replace("", float("nan"), inplace=True)
    cleaned_df["transfer_account"].replace("", "0", inplace=True)
    cleaned_df["transfer_account"] = cleaned_df["transfer_account"].astype(int)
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

    # Update 'transfer_account_name' column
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
    user_name = df_constant_values.iloc[1, 1]
    first_name, last_name = user_name.split(" ")
    account_number = df_constant_values.iloc[3, 1]
    cleaned_df["user_account_no"] = account_number
    cleaned_df["last_name"] = last_name
    cleaned_df["first_name"] = first_name
    cleaned_df["bank_name"] = "ХАС БАНК"

    # label type_2 column
    # cleaned_df['type_2'] = cleaned_df.apply(label_type, axis=1)
    # cleaned_df['type_2'] = cleaned_df.apply(update_type, axis=1)

    return cleaned_df


def golomt_convert(pdf_path):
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
                area=(205.00, 0.00, 1200.00, 850.00),
                multiple_tables=True,
                silent=True,
            )
        else:
            df = tabula.read_pdf(
                pdf_path,
                pages=page_number,
                stream=True,
                encoding="utf-8",
                pandas_options={"header": None},
                area=(33.00, 0.00, 1200.00, 850.00),
                multiple_tables=True,
                silent=True,
            )

        if df is not None:
            for table in df:
                if not table.empty:
                    table = table.iloc[:-1]  # Remove the last row
                    dfs.append(table)

    final_df = pd.concat(dfs, ignore_index=True)
    final_df.rename(
        columns={i: f"column{i+1}" for i in range(len(final_df.columns))}, inplace=True
    )

    # Find the index of the row containing "ЭЦСИЙН ҮЛДЭГДЭЛ"
    index_to_keep = final_df[final_df["column3"] == "ЭЦСИЙН ҮЛДЭГДЭЛ"].index[0]

    # Keep all rows up to and including the row with "ЭЦСИЙН ҮЛДЭГДЭЛ"
    final_df = final_df.iloc[: index_to_keep + 1]

    # Function to split the values in column2
    def split_column2(value):
        if pd.isna(value):
            return value, np.nan
        elif "ЗАРЛАГА" in value:
            return value.replace("ЗАРЛАГА", "").strip(), "ЗАРЛАГА"
        elif "ОРЛОГО" in value:
            return value.replace("ОРЛОГО", "").strip(), "ОРЛОГО"
        else:
            return value, np.nan

    # Apply the function to the DataFrame
    final_df[["column2", "column5"]] = final_df["column2"].apply(
        lambda x: pd.Series(split_column2(x))
    )
    final_df = final_df.rename(
        columns={
            "column1": "column1",
            "column2": "column2",
            "column3": "column4",
            "column5": "column3",
        }
    )

    if "column5" in final_df.columns:
        final_df[["column4", "column5"]] = final_df[["column4", "column5"]].fillna("")
        final_df["column6"] = final_df["column4"] + "" + final_df["column5"]
        final_df.drop(["column4", "column5"], axis=1, inplace=True)
    else:
        final_df[["column4"]] = final_df[["column4"]].fillna("")
        final_df["column6"] = final_df["column4"]
        final_df.drop(["column4"], axis=1, inplace=True)

    values_to_drop = [
        "ӨДРИЙН ОРЛОГО",
        "ӨДРИЙН ЗАРЛАГА",
        "ӨДРИЙН ҮЛДЭГДЭЛ",
        "НИЙТ ОРЛОГО",
        "НИЙТ ЗАРЛАГА",
    ]
    pattern = r"\b(?:{})\b".format("|".join(map(re.escape, values_to_drop)))
    final_df = final_df[~final_df["column6"].str.contains(pattern)]

    filtered_row1 = final_df[final_df["column6"] == "ЭХНИЙ ҮЛДЭГДЭЛ"]
    filtered_row2 = final_df[final_df["column6"] == "ЭЦСИЙН ҮЛДЭГДЭЛ"]

    beginning_balance = (
        filtered_row1["column2"].iloc[0] if not filtered_row1.empty else None
    )
    ending_balance = (
        filtered_row2["column2"].iloc[0] if not filtered_row2.empty else None
    )

    final_df = final_df.drop(final_df.index[0])
    final_df = final_df.drop(final_df.index[-1])
    final_df["column1"] = final_df["column1"].fillna(method="ffill")
    final_df["column6"] = final_df["column6"].replace("", np.nan)
    final_df.dropna(subset=["column2", "column3", "column6"], how="all", inplace=True)

    nan_rows = final_df[(final_df["column2"].isna()) & (final_df["column3"].isna())]
    final_df.loc[nan_rows.index, "column1"] = np.nan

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
            "column2": "txn_amount",
            "column3": "type_1",
            "column6": "description",
        }
    )

    replace_dict = {"ОРЛОГО": "Income", "ЗАРЛАГА": "Expense"}
    cleaned_df["type_1"] = cleaned_df["type_1"].replace(replace_dict)
    # vgbhdsjncdovifndjvsflmknjbhd
    cleaned_df["datetime_column"] = pd.to_datetime(
        cleaned_df["datetime_column"], format="%Y-%m-%d"
    )
    cleaned_df["datetime_column"] = cleaned_df["datetime_column"].dt.strftime(
        "%Y-%m-%d %H:%M:%S"
    )
    # cleaned_df['datetime_column'] = pd.to_datetime(cleaned_df['datetime_column'], format='%Y-%m-%d %H:%M:%S')
    cleaned_df["txn_amount"] = (
        cleaned_df["txn_amount"].str.replace(",", "").astype(float)
    )

    cleaned_df = cleaned_df.assign(
        balance=np.nan,
        transfer_account=np.nan,
        transfer_account_name=np.nan,
        branch_no=np.nan,
    )

    beginning_balance = float(beginning_balance.replace(",", ""))
    ending_balance = float(ending_balance.replace(",", ""))

    first_row_index = cleaned_df.index[0]
    type_1_first_row = cleaned_df.at[first_row_index, "type_1"]

    if type_1_first_row == "Expense":
        cleaned_df.at[first_row_index, "balance"] = (
            beginning_balance - cleaned_df.at[first_row_index, "txn_amount"]
        )
    elif type_1_first_row == "Income":
        cleaned_df.at[first_row_index, "balance"] = (
            beginning_balance + cleaned_df.at[first_row_index, "txn_amount"]
        )

    previous_balance = cleaned_df.at[cleaned_df.index[0], "balance"]

    for index, row in cleaned_df.iloc[1:].iterrows():
        if row["type_1"] == "Expense":
            previous_balance -= row["txn_amount"]
        elif row["type_1"] == "Income":
            previous_balance += row["txn_amount"]

        cleaned_df.at[index, "balance"] = previous_balance

    cleaned_df["transfer_account"] = cleaned_df["transfer_account"].fillna(0)
    cleaned_df["transfer_account"] = cleaned_df["transfer_account"].astype(int)
    cleaned_df["branch_no"] = cleaned_df["branch_no"].fillna(0)
    cleaned_df["branch_no"] = cleaned_df["branch_no"].astype(int)
    cleaned_df["transfer_account_name"] = cleaned_df["transfer_account_name"].astype(
        str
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

    # Update 'transfer_account_name' column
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
        area=(0.00, 00.00, 170.00, 820.00),
        multiple_tables=True,
        silent=True,
    )
    df_constant_values = pd.concat(constant_values_df, ignore_index=True)
    user_name = df_constant_values.iloc[5, 1]
    account_number = df_constant_values.iloc[4, 1]
    account_number = re.sub(r"\D", "", account_number)
    last_name, first_name = user_name.split(" ")
    cleaned_df["user_account_no"] = account_number
    cleaned_df["last_name"] = last_name
    cleaned_df["first_name"] = first_name
    cleaned_df["bank_name"] = "ГОЛОМТ БАНК"
    cleaned_df["user_account_no"] = cleaned_df["user_account_no"].astype("int64")

    # label type_2 column
    # cleaned_df['type_2'] = cleaned_df.apply(label_type, axis=1)
    # cleaned_df['type_2'] = cleaned_df.apply(update_type, axis=1)

    return cleaned_df


def tdb_web_convert(pdf_path):
    dfs = tabula.read_pdf(
        pdf_path,
        pages="all",
        stream=True,
        encoding="utf-8",
        pandas_options={"header": None},
        multiple_tables=True,
        guess=False,
        silent=True,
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
                                temp_row[col] = f"{temp_row[col]}, {row[col]}"
                            else:
                                temp_row[col] = row[col]
        result.append(temp_row)
        return pd.DataFrame(result)

    # Processing individual dataframes
    concatenated_dfs = []

    for df in dfs:
        df.drop([0, df.index[-1]], inplace=True)
    dfs[-1].drop(df.index[-1], inplace=True)

    dfs_dict = {}
    for df in dfs:
        num_columns = df.shape[1]
        if num_columns not in dfs_dict:
            dfs_dict[num_columns] = [df]
        else:
            dfs_dict[num_columns].append(df)

    for num_columns, dfs_list in dfs_dict.items():
        if len(dfs_list) > 1:
            concatenated_df = pd.concat(dfs_list, ignore_index=True)
            concatenated_dfs.append(concatenated_df)

    # Naming and cleaning dataframes
    df_names = {}
    for i, df in enumerate(concatenated_dfs):
        df_names[f"df{i+1}"] = df

    merged_dfs = []
    for name, df in df_names.items():
        column_names = [f"column{i+1}" for i in range(len(df.columns))]
        df.columns = column_names
        cleaned_df = combine_rows(df)

        if name == "df1":

            mask1 = cleaned_df["column2"].str.contains("AM|PM")
            cleaned_df.loc[mask1, "column1"] += " " + cleaned_df.loc[mask1, "column2"]
            cleaned_df.loc[mask1, "column2"] = cleaned_df.loc[mask1, "column3"]
            cleaned_df.loc[mask1, "column3"] = cleaned_df.loc[mask1, "column4"]
            cleaned_df.loc[mask1, "column4"] = np.nan
            mask_nan = cleaned_df["column5"].isna()
            cleaned_df.loc[mask_nan, "column5"] = cleaned_df.loc[mask_nan, "column6"]
            cleaned_df.loc[mask_nan, "column6"] = np.nan
            cleaned_df = cleaned_df.dropna(axis=1, how="all")
            mask_nan1 = cleaned_df["column7"].isna()
            cleaned_df.loc[mask_nan1, "column7"] = cleaned_df.loc[mask_nan1, "column8"]
            cleaned_df.loc[mask_nan1, "column8"] = np.nan
            cleaned_df.rename(
                columns={
                    "column1": "date",
                    "column2": "branch_no",
                    "column3": "income",
                    "column5": "expense",
                    "column7": "currency",
                    "column8": "trf_acct_no",
                    "column9": "trf_acct_name",
                    "column10": "balance",
                    "column11": "txn_description",
                },
                inplace=True,
            )
        elif name == "df2":

            for index, row in cleaned_df.iterrows():
                if not pd.isnull(row["column2"]):
                    cleaned_df.at[index, "column1"] += " " + str(row["column2"])
                    cleaned_df.at[index, "column2"] = np.nan
                if pd.isnull(row["column6"]):
                    cleaned_df.at[index, "column6"] = row["column7"]
                    cleaned_df.at[index, "column7"] = np.nan
            for index, row in cleaned_df.iterrows():
                if pd.isnull(row["column7"]):
                    cleaned_df.at[index, "column7"] = row["column8"]
                    cleaned_df.at[index, "column8"] = np.nan
            for index, row in cleaned_df.iterrows():
                if pd.isnull(row["column12"]):
                    cleaned_df.at[index, "column12"] = row["column11"]
                    cleaned_df.at[index, "column11"] = np.nan
            for index, row in cleaned_df.iterrows():
                if pd.isnull(row["column11"]):
                    cleaned_df.at[index, "column11"] = row["column10"]
                    cleaned_df.at[index, "column10"] = np.nan
            for index, row in cleaned_df.iterrows():
                if pd.isnull(row["column8"]):
                    cleaned_df.at[index, "column8"] = row["column9"]
                    cleaned_df.at[index, "column9"] = np.nan
            for index, row in cleaned_df.iterrows():
                if pd.isnull(row["column9"]):
                    cleaned_df.at[index, "column9"] = row["column10"]
                    cleaned_df.at[index, "column10"] = np.nan
            cleaned_df = cleaned_df.dropna(axis=1, how="all")
            cleaned_df.rename(
                columns={
                    "column1": "date",
                    "column3": "branch_no",
                    "column4": "income",
                    "column6": "expense",
                    "column7": "currency",
                    "column8": "trf_acct_no",
                    "column9": "trf_acct_name",
                    "column11": "balance",
                    "column12": "txn_description",
                },
                inplace=True,
            )
        elif name == "df3":

            for index, row in cleaned_df.iterrows():
                if not pd.isnull(row["column2"]):
                    cleaned_df.at[index, "column1"] += " " + str(row["column2"])
                    cleaned_df.at[index, "column2"] = np.nan
            for index, row in cleaned_df.iterrows():
                if pd.isnull(row["column6"]):
                    cleaned_df.at[index, "column6"] = row["column7"]
                    cleaned_df.at[index, "column7"] = np.nan
            cleaned_df = cleaned_df.dropna(axis=1, how="all")
            cleaned_df.rename(
                columns={
                    "column1": "date",
                    "column3": "branch_no",
                    "column4": "income",
                    "column6": "expense",
                    "column8": "currency",
                    "column9": "trf_acct_no",
                    "column10": "trf_acct_name",
                    "column11": "balance",
                    "column12": "txn_description",
                },
                inplace=True,
            )

        merged_dfs.append(cleaned_df)

    merged_df = pd.concat(merged_dfs, ignore_index=True)

    merged_df["date"] = pd.to_datetime(merged_df["date"], format="%Y.%m.%d %I:%M:%S%p")
    merged_df["income"] = merged_df["income"].str.replace(",", "").astype(float)
    merged_df["expense"] = merged_df["expense"].str.replace(",", "").astype(float)
    merged_df["type_1"] = np.where(
        merged_df["income"] == 0,
        "Expense",
        np.where(merged_df["expense"] == 0, "Income", "Other"),
    )

    merged_df["txn_amount"] = merged_df["income"] + merged_df["expense"]
    merged_df = merged_df.drop(columns=["income", "expense", "currency"])
    merged_df["trf_acct_no"] = merged_df["trf_acct_no"].astype(str)
    numeric_mask = merged_df["trf_acct_no"].str.isnumeric()

    split_values = merged_df["trf_acct_no"].str.split(" ", n=1, expand=True)
    merged_df["trf_acct_name"] = (
        merged_df["trf_acct_name"] + " " + split_values[1].fillna("")
    )
    merged_df.loc[~numeric_mask, "trf_acct_no"] = split_values[0]

    def is_float(s):
        try:
            float(s)
            return True
        except ValueError:
            return False

    non_numeric_mask = ~merged_df["trf_acct_no"].apply(is_float)

    def update_trf_acct_name(row):
        if non_numeric_mask[row.name]:
            if pd.isna(row["trf_acct_no"]):
                return row["trf_acct_name"]
            else:
                return "{} {}".format(row["trf_acct_name"], row["trf_acct_no"])
        else:
            return row["trf_acct_name"]

    merged_df["trf_acct_name"] = merged_df.apply(update_trf_acct_name, axis=1)
    merged_df.loc[non_numeric_mask, "trf_acct_no"] = np.nan
    merged_df["trf_acct_no"] = pd.to_numeric(merged_df["trf_acct_no"], errors="coerce")
    merged_df["trf_acct_no"].fillna(0, inplace=True)
    merged_df["trf_acct_no"] = merged_df["trf_acct_no"].astype(str)
    merged_df["balance"] = merged_df["balance"].str.replace(",", "").astype("float32")
    merged_df = merged_df.rename(
        columns={
            "date": "datetime_column",
            "trf_acct_no": "transfer_account",
            "trf_acct_name": "transfer_account_name",
            "txn_description": "description",
        }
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
    merged_df = merged_df[desired_columns]

    # Update 'transfer_account_name' column
    merged_df["new_transfer_account_name"] = merged_df["description"].apply(
        extract_transfer_account_name
    )
    merged_df["transfer_account_name"] = merged_df.apply(
        lambda row: (
            row["new_transfer_account_name"]
            if row["new_transfer_account_name"]
            else row["transfer_account_name"]
        ),
        axis=1,
    )
    merged_df.drop(columns=["new_transfer_account_name"], inplace=True)
    merged_df["transfer_account_name"] = merged_df["transfer_account_name"].str.upper()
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
    user_name = df_constant_values.iloc[2, 0]
    account_number = df_constant_values.iloc[3, 0]
    match2 = re.search(r"Харилцагч:\s*(\S+)\s*(\S+)\s*\(\d+\)", user_name)
    if match2:
        first_name = match2.group(1)
        last_name = match2.group(2)

    # Extracting account number using regex
    match1 = re.search(r"\b\d+\b", account_number)
    if match1:
        account_number = match1.group(0)

    merged_df["user_account_no"] = account_number
    merged_df["last_name"] = last_name
    merged_df["first_name"] = first_name
    merged_df["bank_name"] = "ХУДАЛДАА ХӨГЖЛИЙН БАНК"
    merged_df["user_account_no"] = merged_df["user_account_no"].astype("int64")

    # label type_2 column
    # merged_df['type_2'] = merged_df.apply(label_type, axis=1)
    # merged_df['type_2'] = merged_df.apply(update_type, axis=1)

    return merged_df


def tdb_qr_convert(pdf):
    number_of_pages = count_pdf_pages(pdf)
    dfs = []

    for page_number in range(1, number_of_pages + 1):
        if page_number == 1:
            df = tabula.read_pdf(
                pdf,
                pages=page_number,
                stream=True,
                encoding="utf-8",
                pandas_options={"header": None},
                area=(190.00, 0.00, 1200.00, 820.00),
                multiple_tables=True,
                silent=True,
            )
        else:
            if page_number == number_of_pages:
                df = tabula.read_pdf(
                    pdf,
                    pages=page_number,
                    stream=True,
                    encoding="utf-8",
                    pandas_options={"header": None},
                    area=(20.00, 0.00, 1200.00, 820.00),
                    multiple_tables=True,
                    silent=True,
                )
                if len(df) > 0:
                    df[0] = df[0].iloc[:-13]
            elif page_number <= number_of_pages:
                df = tabula.read_pdf(
                    pdf,
                    pages=page_number,
                    stream=True,
                    encoding="utf-8",
                    pandas_options={"header": None},
                    area=(80.00, 0.00, 1200.00, 820.00),
                    multiple_tables=True,
                    silent=True,
                )

        if df is not None:
            dfs.extend(df)

    final_df = pd.concat(dfs, ignore_index=True)
    final_df.rename(
        columns={i: f"column{i+1}" for i in range(len(final_df.columns))}, inplace=True
    )

    # Define a function to check if a value can be converted to float
    def is_float(value):
        try:
            float(value.replace(",", ""))
            return True
        except ValueError:
            return False

    # Check if values in column6 can be converted to float
    is_float_value = final_df["column6"].apply(
        lambda x: isinstance(x, str) and is_float(x)
    )

    # Move float values from column6 to column7
    final_df.loc[is_float_value, "column7"] = final_df.loc[is_float_value, "column6"]

    # Set the moved values in column6 to NaN
    final_df.loc[is_float_value, "column6"] = np.nan

    final_df["column6"] = final_df["column6"].astype(str)

    # Check if values in column6 consist of two words separated by space
    is_two_words = final_df["column6"].apply(
        lambda x: isinstance(x, str) and len(x.split()) == 2
    )

    # Move second word from column6 to column7
    final_df.loc[is_two_words, "column7"] = final_df.loc[is_two_words, "column6"].apply(
        lambda x: x.split()[1]
    )
    # Remove the second word from column6
    final_df.loc[is_two_words, "column6"] = final_df.loc[is_two_words, "column6"].apply(
        lambda x: x.split()[0]
    )

    final_df["column6"] = final_df["column6"].replace("nan", np.nan)

    def combine_rows(df):
        result = []
        temp_row = None

        for index, row in df.iterrows():
            if pd.notna(row["column7"]):
                if temp_row is not None:
                    result.append(temp_row)
                temp_row = row.copy()
            else:
                if not row.empty:
                    for col in df.columns:
                        if pd.notna(row[col]):
                            if pd.notna(temp_row[col]):
                                temp_row[col] = (
                                    str(temp_row[col]) + " " + str(row[col])
                                )  # Convert to strings before concatenating
                            else:
                                temp_row[col] = row[col]
        result.append(temp_row)
        return pd.DataFrame(result)

    cleaned_df = combine_rows(final_df)

    cleaned_df = cleaned_df.rename(
        columns={
            "column1": "datetime_column",
            "column8": "description",
            "column6": "transfer_account",
            "column2": "branch_no",
            "column3": "income",
            "column4": "expense",
            "column7": "balance",
        }
    )

    # Convert 'transfer_account' column to numeric (float), coerce errors to NaN
    cleaned_df["transfer_account"] = pd.to_numeric(
        cleaned_df["transfer_account"], errors="coerce"
    )

    # Replace NaN values with 0 and convert to integers
    cleaned_df["transfer_account"] = (
        cleaned_df["transfer_account"].fillna(0).astype(int)
    )

    cleaned_df["type_1"] = np.where(
        cleaned_df["income"] == 0,
        "Expense",
        np.where(cleaned_df["expense"] == 0, "Income", "Other"),
    )

    cleaned_df["txn_amount"] = cleaned_df["income"] + cleaned_df["expense"]

    columns_to_drop = ["income", "expense", "column5"]
    cleaned_df.drop(columns=columns_to_drop, inplace=True)

    # Convert 'datetime_column' to datetime format
    cleaned_df["datetime_column"] = pd.to_datetime(cleaned_df["datetime_column"])

    cleaned_df["transfer_account_name"] = float("nan")

    cleaned_df["balance"] = cleaned_df["balance"].str.replace(",", "").astype(float)

    cleaned_df["transfer_account_name"] = cleaned_df["transfer_account_name"].astype(
        str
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

    # Update 'transfer_account_name' column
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
        pdf,
        pages=1,
        stream=True,
        encoding="utf-8",
        pandas_options={"header": None},
        area=(0.00, 00.00, 150.00, 820.00),
        multiple_tables=True,
        silent=True,
    )
    df_constant_values = pd.concat(constant_values_df, ignore_index=True)
    df_constant_values
    user_name = df_constant_values.iloc[5, 0]
    account_number = df_constant_values.iloc[6, 0]
    match3 = re.search(r"Харилцагч:\s*(\S+)\s*(\S+)\s*\(\d+\)", user_name)
    if match3:
        first_name = match3.group(1)
        last_name = match3.group(2)
        # Extracting account number using regex
        match4 = re.search(r"Дансны дугаар:\s*(\d+)", account_number)
    if match4:
        account_number = match4.group(1)

    cleaned_df["user_account_no"] = account_number
    cleaned_df["last_name"] = last_name
    cleaned_df["first_name"] = first_name
    cleaned_df["bank_name"] = "ХУДАЛДАА ХӨГЖЛИЙН БАНК"
    cleaned_df["user_account_no"] = cleaned_df["user_account_no"].astype("int64")

    # label type_2 column
    # cleaned_df['type_2'] = cleaned_df.apply(label_type, axis=1)
    # cleaned_df['type_2'] = cleaned_df.apply(update_type, axis=1)

    return cleaned_df


def tdb_convert_extra_1(pdf_path):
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
                                temp_row[col] = (
                                    str(temp_row[col]) + " " + str(row[col])
                                )  # Concatenate values when combining rows
                            else:
                                temp_row[col] = row[col]
        result.append(temp_row)
        return pd.DataFrame(result)

    def concatenate_columns(row):
        if pd.notna(row["column2"]):
            return row["column1"] + " " + str(row["column2"])
        else:
            return row["column1"]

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
                area=(156.00, 0.00, 1200.00, 820.00),
                multiple_tables=True,
                silent=True,
            )
        else:
            if page_number == number_of_pages:
                df = tabula.read_pdf(
                    pdf_path,
                    pages=page_number,
                    stream=True,
                    encoding="utf-8",
                    pandas_options={"header": None},
                    area=(40.00, 0.00, 1200.00, 820.00),
                    multiple_tables=True,
                    silent=True,
                )
                if len(df) > 0:
                    df[0] = df[0].iloc[:-2]
            elif page_number <= number_of_pages:
                df = tabula.read_pdf(
                    pdf_path,
                    pages=page_number,
                    stream=True,
                    encoding="utf-8",
                    pandas_options={"header": None},
                    area=(40.00, 0.00, 1200.00, 820.00),
                    multiple_tables=True,
                    silent=True,
                )
        if df is not None:
            dfs.extend(df)
    final_df = pd.concat(dfs, ignore_index=True)
    final_df.rename(
        columns={i: f"column{i+1}" for i in range(len(final_df.columns))}, inplace=True
    )
    cleaned_df = combine_rows(final_df)
    cleaned_df["column1"] = cleaned_df.apply(concatenate_columns, axis=1)
    cleaned_df = cleaned_df.rename(
        columns={
            "column1": "datetime_column",
            "column10": "description",
            "column7": "transfer_account",
            "column8": "transfer_account_name",
            "column3": "branch_no",
            "column4": "income",
            "column5": "expense",
            "column9": "balance",
        }
    )
    # Step 1: Make a copy of the 'balance' column to 'balance_cleaned'
    cleaned_df["balance_cleaned"] = cleaned_df["balance"]

    # Step 2: Remove commas and try converting 'balance' to float
    cleaned_df["balance"] = cleaned_df["balance"].apply(
        lambda x: x.replace(",", "") if isinstance(x, str) else x
    )
    cleaned_df["balance"] = pd.to_numeric(cleaned_df["balance"], errors="coerce")

    # Step 3: Identify rows where conversion failed
    conversion_failed = cleaned_df["balance"].isnull()
    cleaned_df.loc[conversion_failed, "balance"] = cleaned_df.loc[
        conversion_failed, "transfer_account_name"
    ]
    cleaned_df["description"] = cleaned_df["description"].fillna(
        cleaned_df["balance_cleaned"]
    )
    cleaned_df.loc[conversion_failed, "transfer_account_name"] = ""
    # Step 6: Drop the 'balance_cleaned' column as it's no longer needed
    cleaned_df.drop(columns=["balance_cleaned"], inplace=True)
    cleaned_df["transfer_account"] = cleaned_df["transfer_account"].astype(str)
    numeric_mask = cleaned_df["transfer_account"].str.isnumeric()
    split_values = cleaned_df["transfer_account"].str.split(" ", n=1, expand=True)
    cleaned_df["transfer_account_name"] = (
        cleaned_df["transfer_account_name"] + " " + split_values[1].fillna("")
    )
    cleaned_df.loc[~numeric_mask, "transfer_account"] = split_values[0]
    cleaned_df["transfer_account"] = pd.to_numeric(
        cleaned_df["transfer_account"], errors="coerce"
    )
    cleaned_df["transfer_account"] = (
        cleaned_df["transfer_account"].fillna(0).astype(int)
    )

    cleaned_df["income"] = cleaned_df["income"].str.replace(",", "")
    cleaned_df["expense"] = cleaned_df["expense"].str.replace(",", "")

    cleaned_df["income"] = pd.to_numeric(cleaned_df["income"], errors="coerce")
    cleaned_df["expense"] = pd.to_numeric(cleaned_df["expense"], errors="coerce")
    cleaned_df["income"].fillna(0, inplace=True)
    cleaned_df["expense"].fillna(0, inplace=True)
    cleaned_df["type_1"] = np.where(
        cleaned_df["income"] == 0,
        "Expense",
        np.where(cleaned_df["expense"] == 0, "Income", "Other"),
    )

    cleaned_df["txn_amount"] = cleaned_df["income"] + cleaned_df["expense"]
    cleaned_df["balance"] = cleaned_df["balance"].str.replace(",", "").astype(float)
    columns_to_drop = ["income", "expense", "column2", "column11", "column6"]
    cleaned_df.drop(columns=columns_to_drop, inplace=True)
    cleaned_df["datetime_column"] = pd.to_datetime(cleaned_df["datetime_column"])
    cleaned_df["transfer_account_name"] = cleaned_df["transfer_account_name"].astype(
        str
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

    # Update 'transfer_account_name' column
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
    user_name = df_constant_values.iloc[2, 0]
    account_number = df_constant_values.iloc[3, 0]
    match5 = re.search(r"Харилцагч:\s*(\S+)\s*(\S+)\s*\(\d+\)", user_name)
    if match5:
        first_name = match5.group(1)
        last_name = match5.group(2)
    match6 = re.search(r"Дансны дугаар:\s*(\d+)", account_number)
    if match6:
        account_number = match6.group(1)

    cleaned_df["user_account_no"] = account_number
    cleaned_df["last_name"] = last_name
    cleaned_df["first_name"] = first_name
    cleaned_df["bank_name"] = "ХУДАЛДАА ХӨГЖЛИЙН БАНК"
    cleaned_df["user_account_no"] = cleaned_df["user_account_no"].astype("int64")

    # label type_2 column
    # cleaned_df['type_2'] = cleaned_df.apply(label_type, axis=1)
    # cleaned_df['type_2'] = cleaned_df.apply(update_type, axis=1)

    return cleaned_df


def tdb_convert_extra(pdf_path):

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
                                temp_row[col] = (
                                    str(temp_row[col]) + " " + str(row[col])
                                )  # Concatenate values when combining rows
                            else:
                                temp_row[col] = row[col]
        result.append(temp_row)
        return pd.DataFrame(result)

    def concatenate_columns(row):
        if pd.notna(row["column2"]):
            return row["column1"] + " " + str(row["column2"])
        else:
            return row["column1"]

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
                area=(156.00, 0.00, 765.00, 820.00),
                multiple_tables=True,
                silent=True,
            )
        else:
            if page_number == number_of_pages:
                df = tabula.read_pdf(
                    pdf_path,
                    pages=page_number,
                    stream=True,
                    encoding="utf-8",
                    pandas_options={"header": None},
                    area=(40.00, 0.00, 1200.00, 820.00),
                    multiple_tables=True,
                    silent=True,
                )
                if len(df) > 0:
                    df[0] = df[0].iloc[:-2]
            elif page_number <= number_of_pages:
                df = tabula.read_pdf(
                    pdf_path,
                    pages=page_number,
                    stream=True,
                    encoding="utf-8",
                    pandas_options={"header": None},
                    area=(40.00, 0.00, 1200.00, 820.00),
                    multiple_tables=True,
                    silent=True,
                )
        if df is not None:
            dfs.extend(df)
    final_df = pd.concat(dfs, ignore_index=True)
    final_df.rename(
        columns={i: f"column{i+1}" for i in range(len(final_df.columns))}, inplace=True
    )
    cleaned_df = combine_rows(final_df)
    cleaned_df["column1"] = cleaned_df.apply(concatenate_columns, axis=1)
    cleaned_df = cleaned_df.rename(
        columns={
            "column1": "datetime_column",
            "column10": "description",
            "column7": "transfer_account",
            "column8": "transfer_account_name",
            "column3": "branch_no",
            "column4": "income",
            "column5": "expense",
            "column9": "balance",
        }
    )
    cleaned_df["transfer_account"] = pd.to_numeric(
        cleaned_df["transfer_account"], errors="coerce"
    )
    cleaned_df["transfer_account"] = (
        cleaned_df["transfer_account"].fillna(0).astype(int)
    )

    cleaned_df["income"] = cleaned_df["income"].str.replace(",", "")
    cleaned_df["expense"] = cleaned_df["expense"].str.replace(",", "")

    cleaned_df["income"] = pd.to_numeric(cleaned_df["income"], errors="coerce")
    cleaned_df["expense"] = pd.to_numeric(cleaned_df["expense"], errors="coerce")
    cleaned_df["income"].fillna(0, inplace=True)
    cleaned_df["expense"].fillna(0, inplace=True)
    cleaned_df["type_1"] = np.where(
        cleaned_df["income"] == 0,
        "Expense",
        np.where(cleaned_df["expense"] == 0, "Income", "Other"),
    )

    cleaned_df["txn_amount"] = cleaned_df["income"] + cleaned_df["expense"]
    cleaned_df["balance"] = cleaned_df["balance"].str.replace(",", "").astype(float)
    columns_to_drop = ["income", "expense", "column2", "column11", "column6"]
    cleaned_df.drop(columns=columns_to_drop, inplace=True)
    cleaned_df["datetime_column"] = pd.to_datetime(cleaned_df["datetime_column"])
    cleaned_df["transfer_account_name"] = cleaned_df["transfer_account_name"].astype(
        str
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

    # Update 'transfer_account_name' column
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
    user_name = df_constant_values.iloc[2, 0]
    account_number = df_constant_values.iloc[3, 0]
    match5 = re.search(r"Харилцагч:\s*(\S+)\s*(\S+)\s*\(\d+\)", user_name)
    if match5:
        first_name = match5.group(1)
        last_name = match5.group(2)
    match6 = re.search(r"Дансны дугаар:\s*(\d+)", account_number)
    if match6:
        account_number = match6.group(1)

    cleaned_df["user_account_no"] = account_number
    cleaned_df["last_name"] = last_name
    cleaned_df["first_name"] = first_name
    cleaned_df["bank_name"] = "ХУДАЛДАА ХӨГЖЛИЙН БАНК"
    cleaned_df["user_account_no"] = cleaned_df["user_account_no"].astype("int64")

    # label type_2 column
    # cleaned_df['type_2'] = cleaned_df.apply(label_type, axis=1)
    # cleaned_df['type_2'] = cleaned_df.apply(update_type, axis=1)

    return cleaned_df


def tdb_process_pdf(pdf):
    try:
        result = tdb_convert_extra(pdf)
    except Exception as e:
        print(f"Error encountered while processing with tdb_convert_extra: {e}")
        print("Trying with tdb_convert_extra_1...")
        try:
            result = tdb_convert_extra_1(pdf)
        except Exception as e:
            print(f"Error encountered while processing with tdb_convert_extra_1: {e}")
            print("Trying with tdb_web_convert...")
            try:
                result = tdb_web_convert(pdf)
            except Exception as e:
                print(f"Error encountered while processing with tdb_web_convert: {e}")
                print("Trying with tdb_qr_convert...")
                try:
                    result = tdb_qr_convert(pdf)
                except Exception as e:
                    print(
                        f"Error encountered while processing with tdb_qr_convert: {e}"
                    )
                    result = None
    return result


def categorize_bankpdf(pdf_file_paths):
    categories = []

    for pdf_file_path in pdf_file_paths:

        # анхны утгууд
        category = {
            "file_path": pdf_file_path,
            "bank": None,
            "df": None,
            "info": {
                "account_number": None,
                "account_name": None,
                "start_date": None,
                "end_date": None,
                "pages": 0,
                "currency": None,
            },
        }

        # pdf файл уншиж dataframe болгон хувиргах
        df = tabula.read_pdf(
            pdf_file_path,
            pages=1,
            stream=True,
            encoding="utf-8",
            pandas_options={"header": None},
            area=(00.00, 0.00, 200.00, 820.00),
            silent=True,
        )
        df = pd.concat(df, ignore_index=True)

        category["df"] = df

        # мөр, баганын тоо
        num_rows, num_cols = df.shape

        # хаан банк интернет банк #1
        if num_rows == 8 and num_cols == 4:
            if (
                str(df.iloc[2, 0]).startswith("Хэрэглэгч:")
                and str(df.iloc[3, 0]).startswith("Дансны дугаар:")
                and str(df.iloc[1, 2]).startswith("Депозит дансны хуулга")
            ):
                account_number = str(df.iloc[3, 1]).split(" ")[0]
                first_name = str(df.iloc[2, 1]).split(" ")[-1]
                last_name = str(df.iloc[2, 1]).split(" ")[-2]
                start_date = re.findall(r"\d{4}\/\d{2}\/\d{2}", str(df.iloc[2, 3]))[
                    0
                ].replace("/", "-")
                end_date = re.findall(r"\d{4}\/\d{2}\/\d{2}", str(df.iloc[2, 3]))[
                    1
                ].replace("/", "-")
                currency = re.findall(r"\((.*?)\)", str(df.iloc[3, 1]))[0]

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                }

                category["bank"] = "kb_ib"

        # хаан банк интернет банк #2
        if num_rows == 6 and num_cols == 3:
            if (
                str(df.iloc[2, 0]).startswith("Хэрэглэгч:")
                and str(df.iloc[3, 0]).startswith("Дансны дугаар:")
                and str(df.iloc[1, 1]).startswith("Депозит дансны хуулга")
            ):
                account_number = str(df.iloc[3, 1]).split(" ")[0]
                first_name = str(df.iloc[2, 1]).split(" ")[-1]
                last_name = str(df.iloc[2, 1]).split(" ")[-2]
                start_date = re.findall(r"\d{4}\/\d{2}\/\d{2}", str(df.iloc[2, 2]))[
                    0
                ].replace("/", "-")
                end_date = re.findall(r"\d{4}\/\d{2}\/\d{2}", str(df.iloc[2, 2]))[
                    1
                ].replace("/", "-")
                currency = re.findall(r"\((.*?)\)", str(df.iloc[3, 1]))[0]

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                }

                category["bank"] = "kb_ib"

        # хаан банк киоск
        if num_rows > 9 and num_cols == 4:
            if (
                str(df.iloc[7, 2]).startswith("Депозит дансны дэлгэрэнгүй хуулга")
                and str(df.iloc[0, 0]).startswith("Харилцагчийн нэр:")
                and str(df.iloc[4, 0]).startswith("Дансны дугаар:")
            ):
                account_number = str(df.iloc[4, 0]).split(" ")[2]
                first_name = str(df.iloc[0, 0]).split(" ")[-1]
                last_name = str(df.iloc[0, 0]).split(" ")[-2]
                start_date = re.findall(r"\d{4}\-\d{2}\-\d{2}", str(df.iloc[10, 0]))[0]
                end_date = re.findall(r"\d{4}\-\d{2}\-\d{2}", str(df.iloc[10, 2]))[0]
                currency = str(df.iloc[2, 0]).split(" ")[-1]

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                }

                category["bank"] = "kb_kiosk"

        # голомт банк цахим гарын үсгээр баталгаажсан
        if num_rows == 7 and num_cols == 4:
            if str(df.iloc[1, 1]).startswith("ГОЛОМТ БАНК"):
                account_number = str(df.iloc[4, 1]).split(" ")[0]
                first_name = str(df.iloc[5, 1]).split(" ")[0]
                last_name = str(df.iloc[5, 1]).split(" ")[1]
                start_date = re.findall(r"\d{4}\-\d{2}\-\d{2}", str(df.iloc[5, 3]))[0]
                end_date = re.findall(r"\d{4}\-\d{2}\-\d{2}", str(df.iloc[5, 3]))[1]
                currency = re.findall(r"\[(.*?)\]", str(df.iloc[4, 1]))[0]

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                }
                category["bank"] = "golomt_digital"

        # худалдаа хөгжлийн банк QR баталгаажсан
        if num_rows > 7 and num_cols == 3:
            if (
                str(df.iloc[1, 0]).startswith("Депозит дансны хуулга")
                and str(df.iloc[5, 0]).startswith("Харилцагч:")
                and str(df.iloc[6, 0]).startswith("Дансны дугаар:")
            ):
                account_number = str(df.iloc[6, 0]).split(" ")[2]
                first_name = str(df.iloc[5, 0]).split(" ")[1]
                last_name = str(df.iloc[5, 0]).split(" ")[2]
                start_date = re.findall(r"\d{4}\.\d{2}\.\d{2}", str(df.iloc[7, 0]))[
                    0
                ].replace(".", "-")
                end_date = re.findall(r"\d{4}\.\d{2}\.\d{2}", str(df.iloc[7, 0]))[
                    1
                ].replace(".", "-")
                currency = "MNT"

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                }

                category["bank"] = "tdb_qr"

        # худалдаа хөгжлийн банк
        if num_rows >= 10 and num_cols == 4:
            if (
                str(df.iloc[1, 0]).startswith("Депозит дансны хуулга")
                and str(df.iloc[2, 0]).startswith("Харилцагч:")
                and str(df.iloc[3, 0]).startswith("Дансны дугаар:")
            ):
                account_number = str(df.iloc[3, 0]).split(" ")[2]
                first_name = str(df.iloc[2, 0]).split(" ")[1]
                last_name = str(df.iloc[2, 0]).split(" ")[2]
                start_date = re.findall(r"\d{4}\.\d{2}\.\d{2}", str(df.iloc[4, 0]))[
                    0
                ].replace(".", "-")
                end_date = re.findall(r"\d{4}\.\d{2}\.\d{2}", str(df.iloc[4, 0]))[
                    1
                ].replace(".", "-")
                currency = str(df.iloc[3, 0]).split(" ")[3]

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                }

                category["bank"] = "tdb_no_qr"

        # төрийн банк
        if num_rows >= 5 and num_cols == 6:
            if (
                str(df.iloc[1, 2]).startswith("Депозит дансны хуулга")
                and str(df.iloc[2, 0]).startswith("Харилцагч:")
                and str(df.iloc[3, 0]).startswith("Дансны нэр:")
                and str(df.iloc[4, 0]).startswith("Дансны дугаар:")
            ):
                account_number = str(df.iloc[4, 0]).split(" ")[2]
                first_name = str(df.iloc[2, 0]).split(" ")[1]
                last_name = str(df.iloc[2, 0]).split(" ")[2]
                start_date = re.findall(r"\d{4}\.\d{2}\.\d{2}", str(df.iloc[5, 0]))[
                    0
                ].replace(".", "-")
                end_date = re.findall(r"\d{4}\.\d{2}\.\d{2}", str(df.iloc[5, 0]))[
                    1
                ].replace(".", "-")
                currency = None
                if account_number.startswith("MN"):
                    currency = "MNT"

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                }

                category["bank"] = "sb"

        # төрийн банк мини
        if num_rows >= 5 and num_cols == 7:
            if (
                str(df.iloc[1, 4]).startswith("Депозит дансны хуулга")
                and str(df.iloc[2, 0]).startswith("Харилцагч:")
                and str(df.iloc[3, 0]).startswith("Дансны нэр:")
                and str(df.iloc[4, 0]).startswith("Дансны дугаар:")
            ):
                account_number = str(df.iloc[4, 0]).split(" ")[2]
                first_name = str(df.iloc[2, 0]).split(" ")[1]
                last_name = str(df.iloc[2, 0]).split(" ")[2]
                start_date = re.findall(r"\d{4}\.\d{2}\.\d{2}", str(df.iloc[5, 0]))[
                    0
                ].replace(".", "-")
                end_date = re.findall(r"\d{4}\.\d{2}\.\d{2}", str(df.iloc[5, 0]))[
                    1
                ].replace(".", "-")
                currency = None
                if account_number.startswith("MN"):
                    currency = "MNT"

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                }

                category["bank"] = "sb_mini"

        # голомт банк
        if num_rows >= 5 and num_cols == 7:
            if str(df.iloc[0, 1]).startswith("ГОЛОМТ БАНК"):
                account_number = str(df.iloc[3, 1]).split("[")[0]
                first_name = str(df.iloc[4, 1]).split(" ")[1]
                last_name = str(df.iloc[4, 1]).split(" ")[0]
                start_date = re.findall(r"\d{4}\.\d{2}\.\d{2}", str(df.iloc[4, 4]))[
                    0
                ].replace(".", "-")
                end_date = re.findall(r"\d{4}\.\d{2}\.\d{2}", str(df.iloc[4, 6]))[
                    0
                ].replace(".", "-")

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                }
                category["bank"] = "golomt_pos"

        # м-банк
        if num_rows >= 5 and num_cols == 5:
            if (
                str(df.iloc[1, 2]).startswith("Дансны хуулга")
                and str(df.iloc[2, 0]).startswith("Дансны дугаар:")
                and str(df.iloc[3, 0]).startswith("Дансны эзэмшигчийн нэр:")
            ):
                account_number = str(df.iloc[2, 1]).split(" ")[0]
                first_name = str(df.iloc[3, 1]).split(" ")[1]
                last_name = str(df.iloc[3, 1]).split(" ")[0]
                start_date = re.findall(r"\d{4}\.\d{2}\.\d{2}", str(df.iloc[2, 4]))[
                    0
                ].replace(".", "-")
                end_date = re.findall(r"\d{4}\.\d{2}\.\d{2}", str(df.iloc[2, 4]))[
                    1
                ].replace(".", "-")
                currency = str(df.iloc[2, 1]).split(" ")[-1]

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                }

                category["bank"] = "mbank"

        # хас банк
        if num_rows >= 6 and num_cols == 6:
            if (
                str(df.iloc[0, 2]).startswith("ДАНСНЫ ХУУЛГА")
                and str(df.iloc[1, 1]).startswith("Үндсэн эзэмшигч")
                and str(df.iloc[2, 1]).startswith("Хамтран эзэмшигч")
                and str(df.iloc[3, 1]).startswith("Дансны дугаар")
            ):
                account_number = str(df.iloc[3, 2]).strip()
                first_name = str(df.iloc[1, 2]).split(" ")[0]
                last_name = str(df.iloc[1, 2]).split(" ")[1]
                start_date = re.findall(r"\d{4}\-\d{2}\-\d{2}", str(df.iloc[4, 4]))[0]
                end_date = re.findall(r"\d{4}\-\d{2}\-\d{2}", str(df.iloc[5, 4]))[0]
                currency = str(df.iloc[5, 2])

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                }

                category["bank"] = "xac"

        # Ариг банк
        if num_rows >= 9 and num_cols == 2:
            if "arigbank" in str(df.iloc[1, 0]):
                account_number = str(df.iloc[4, 1]).split(" ")[1]
                first_name = str(df.iloc[3, 1]).split(" ")[4]
                last_name = str(df.iloc[3, 1]).split(" ")[3]
                start_date = re.findall(r"\d{4}\.\d{2}\.\d{2}", str(df.iloc[7, 1]))[
                    0
                ].replace(".", "-")
                end_date = re.findall(r"\d{4}\.\d{2}\.\d{2}", str(df.iloc[8, 1]))[
                    0
                ].replace(".", "-")
                currency = str(df.iloc[4, 1]).split(" ")[-1]

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                }

                category["bank"] = "arig"

        number_of_pages = count_pdf_pages(pdf_file_path)
        category["info"]["pages"] = number_of_pages
        categories.append(category)

    return categories


def categorize_and_convert(pdf_file_paths):
    results = []

    for pdf_file_path in pdf_file_paths:
        label = categorize_bankpdf([pdf_file_path])[0].get("bank")
        print(f"label is {label}")
        if label == "kb_ib":
            result = kb_ib_convert(pdf_file_path)
        elif label == "kb_kiosk":
            result = kb_kiosk_convert(pdf_file_path)
        elif label in ["tdb", "tdb_no_qr", "tdb_qr"]:
            result = tdb_process_pdf(pdf_file_path)
        elif label in ["golomt", "golomt_pos", "golomt_digital"]:
            result = golomt_convert(pdf_file_path)
        elif label == "xac":
            result = xac_ib_convert(pdf_file_path)
        else:
            result = None

        results.append(result)

    return results


def type_2_bolon_danshoorond(df):

    def dans_hoorond_guilgee_ylgah(merged_df):
        uuriin_accountuud = merged_df["user_account_no"].unique()
        # Determine initial transaction_type based on transfer_account
        merged_df["transaction_type"] = np.where(
            merged_df["transfer_account"].isin(uuriin_accountuud),
            "Өөрийн данс хооронд гүйлгээ",
            "Өөрийн данс хооронд бус гүйлгээ",
        )

        # Creating the full name by combining first name and last name
        merged_df["full_name"] = merged_df["first_name"] + " " + merged_df["last_name"]

        # Applying the additional condition to update the 'transaction_type' column
        merged_df["transaction_type"] = np.where(
            merged_df["full_name"] == merged_df["transfer_account_name"],
            "Өөрийн данс хооронд гүйлгээ",
            merged_df["transaction_type"],
        )

        # Dropping the 'full_name' column as it's no longer needed
        merged_df.drop(columns=["full_name"], inplace=True)

        return merged_df

    df["balance"] = df["balance"].round(1)
    removed_duplicates = df.drop_duplicates()
    adding_type_2_column = dans_hoorond_guilgee_ylgah(removed_duplicates)
    adding_type_2_column["datetime_column"] = adding_type_2_column[
        "datetime_column"
    ].replace("NaT", np.nan)
    adding_type_2_column = adding_type_2_column.dropna(subset=["datetime_column"])
    adding_type_2_column["datetime_column"] = adding_type_2_column[
        "datetime_column"
    ].astype(str)
    adding_type_2_column["user_account_no"] = adding_type_2_column[
        "user_account_no"
    ].astype(int)
    adding_type_2_column["transfer_account"] = (
        adding_type_2_column["transfer_account"].round().astype(int)
    )
    df = adding_type_2_column

    income_query = """
        SELECT * FROM df
        WHERE type_1 = 'Income'
    """
    income = sqldf(income_query)

    print(income.dtypes)

    income_delgerengui_query = """SELECT *,
      CASE
        WHEN description LIKE '%НОГДОЛ АШИГ%' THEN 'Хувьцаа, ногдол ашиг'
        WHEN description LIKE '%цалин%' THEN 'Цалин Орлого'
        WHEN description LIKE '%зээл%' THEN 'Зээлийн Орлого'
        WHEN description LIKE '%zeel%' THEN 'Зээлийн Орлого'
        WHEN description LIKE '%Zeel%' THEN 'Зээлийн Орлого'
        WHEN description LIKE '%ZEEL%' THEN 'Зээлийн Орлого'
        WHEN description LIKE '%Зээл%' THEN 'Зээлийн Орлого'
        WHEN description LIKE '%ЗЭЭЛ%' THEN 'Зээлийн Орлого'
        WHEN description LIKE '%turees%' THEN 'Түрээсийн Орлого'
        WHEN description LIKE '%bairnii mungu%' THEN 'Түрээсийн Орлого'
        WHEN description LIKE '%rent%' THEN 'Түрээсийн Орлого'
        WHEN transaction_type LIKE '%Өөрийн данс хооронд гүйлгээ%' THEN 'Өөрийн данс хооронд орлого'
        WHEN description LIKE '%Merchant haalt:%' OR description LIKE '%Картын хаалт :%' OR description LIKE '%SETTLEMENT%' THEN 'POS Орлого'
        WHEN description LIKE '%НӨАТ-ЫН БУЦААН%' THEN 'НӨАТ буцаан олголт'
        WHEN description LIKE 'TRF=%' AND description LIKE '%ATM%' AND type_1 = 'Income' AND transfer_account != 0 THEN 'ATM Шилжүүлгийн орлого'
        WHEN description LIKE 'TRF=%' AND description LIKE '%ATM%' AND type_1 = 'Income' AND transfer_account = 0 THEN 'ATM Бэлэн орлого'
        ELSE 'Бусад орлого'
      END AS type_2
    FROM income
    """
    income_delgerengui = sqldf(income_delgerengui_query)

    zeeliin_accounts = """SELECT DISTINCT transfer_account FROM income_delgerengui WHERE type_2 = 'Зээлийн Орлого'"""
    zeeliin_account = sqldf(zeeliin_accounts)
    print(zeeliin_account.dtypes)

    expense_query = """
        SELECT * FROM df
        WHERE type_1 = 'Expense'
    """
    expense = sqldf(expense_query)
    print(expense.dtypes)

    expense_delgerengui_query = """SELECT *,
        CASE
            WHEN description LIKE '%ХУРААМЖ%' OR description LIKE '%ШИМТГЭЛ%' OR description LIKE '%шимтгэл%' OR description LIKE '%хураамж%' OR description LIKE '%ХАДГАЛАМЖ/ДАНС/ХОЛ/ХУРААМЖ%' THEN 'Шимтгэл хураамжийн зарлага'
            WHEN branch_no = 5119 THEN 'Хадгаламж зарлага'
            WHEN transfer_account IN (SELECT * FROM zeeliin_account) THEN 'Зээл төлөлт зарлага'
            WHEN description LIKE '%ЗЭЭЛ АВТО ТӨЛӨЛТ%' THEN 'Зээл төлөлт зарлага'
            WHEN branch_no = '5046' THEN 'Зээл төлөлт зарлага'
            WHEN description LIKE 'TRF=%MT%' THEN 'Шатахууны зарлага'
            WHEN description LIKE 'TRF=%SHUNKHLAI%' THEN 'Шатахууны зарлага'
            WHEN description LIKE '%shts%' THEN 'Шатахууны зарлага'
            WHEN description LIKE '%taobao%' THEN 'Taobao зарлага'
            WHEN description LIKE '%ХУРИМТЛАЛ%' THEN 'Хадгаламж зарлага'
            WHEN description LIKE '%fb.me%' THEN 'FB Ad зарлага'
            WHEN description LIKE '%turees%' OR description LIKE '%түрээс%' THEN 'Түрээсийн зарлага'
            WHEN description LIKE '%orlogo%' THEN 'Орлогоо бусад банкны өөрийн дансруу зарлагадав'
            WHEN description LIKE '%zeel%' OR description LIKE '%зээл%' THEN 'Зээл төлөлт зарлага'
            WHEN description LIKE '%tsalin%' OR description LIKE '%цалин%' THEN 'Цалингийн зарлага'
            WHEN description LIKE '%unitel%' OR description LIKE '%mobicom%' OR description LIKE '%gmobile%' OR description LIKE '%skytel%' OR description LIKE '%ondo%' THEN 'Үүрэн холбооны зарлага'
            WHEN description LIKE 'TRF=%' AND description LIKE '%ATM%' AND transfer_account != 0 THEN 'ATM Шилжүүлгийн зарлага'
            WHEN branch_no IN (5175, 5075, 5720, 5047) OR (branch_no = 5045 AND transfer_account = 0) THEN 'ATM Бэлэн зарлага'
            WHEN branch_no = 5045 AND transfer_account != 0 THEN 'ATM Шилжүүлгийн зарлага'
            WHEN branch_no = '5008' AND type_1 = 'Expense' THEN 'Картын бусад зарлага'
            WHEN branch_no = '5000' AND type_1 = 'Expense' THEN 'Дижитал шилжүүлгийн бусад зарлага'
            WHEN branch_no = '5032' AND type_1 = 'Expense' THEN 'Дижитал шилжүүлгийн бусад зарлага'
            WHEN branch_no = '5026' AND type_1 = 'Expense' THEN 'Хадгаламж зарлага'
            WHEN description LIKE '%TRF=%' THEN 'Картын бусад зарлага'
            ELSE 'Шилжүүлгийн зарлага'
        END AS type_2
    FROM expense"""
    expense_delgerengui = sqldf(expense_delgerengui_query)

    rule_finalised_dataframe = pd.concat(
        [expense_delgerengui, income_delgerengui], ignore_index=True
    )
    busad_orlogo = rule_finalised_dataframe[
        rule_finalised_dataframe["type_2"] == "Бусад орлого"
    ]
    percentile_97 = busad_orlogo["txn_amount"].quantile(0.99)
    rule_finalised_dataframe.loc[
        (rule_finalised_dataframe["type_2"] == "Бусад орлого")
        & (rule_finalised_dataframe["txn_amount"] <= percentile_97),
        "type_2",
    ] = "Бизнес орлого"

    return rule_finalised_dataframe


def run_convertors(pdf_file_paths):
    # Convert PDFs based on labels
    results = categorize_and_convert(pdf_file_paths)

    # Merge results into one big dataframe
    negtgesen_olon_huulga = pd.concat(results, ignore_index=True)

    # type_2 label fucntionoo buh banknii huulga unshigdaj duussani daraa songogdson deer unshuuldag bwl zgr sanagdsan ashiglahaa boliloo
    # merged_df['type_2'] = merged_df.apply(label_type, axis=1)
    # merged_df['type_2'] = merged_df.apply(update_type, axis=1)
    result = type_2_bolon_danshoorond(negtgesen_olon_huulga)
    result["balance"] = result["balance"].round(2)
    result["balance"] = result["balance"].fillna(0)
    result["txn_amount"] = result["txn_amount"].fillna(0)
    result["user_account_no"] = result["user_account_no"].fillna(0)
    result["transfer_account"] = result["transfer_account"].fillna(0)
    result["branch_no"] = result["branch_no"].fillna(0)
    result = result.fillna("")

    return result
