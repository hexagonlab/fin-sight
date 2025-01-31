import re

import numpy as np
import pandas as pd
import tabula
import pdfplumber
import logging

from api.utils.statement.helper import count_pdf_pages

logger = logging.getLogger(__name__)


# same helper
def safe_convert_datetime(df, col_name, date_format="%Y/%m/%d %H:%M"):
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


def safe_convert_datetime_new(val):
    val_str = str(val).strip()
    return pd.to_datetime(val_str, yearfirst=True, exact=False)


# same helper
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


def safe_convert_float_new(val):
    if pd.isna(val):
        return 0.0
    else:
        val_str = str(val).strip().replace(",", "")
        try:
            return pd.to_numeric(val_str, downcast="float")
        except Exception:
            logger.warning(f"cannot converted this value to float: {val_str}")
            return 0.0


def safe_convert_int_new(val):
    if pd.isna(val) or val == "nan":
        return None
    else:
        val_str = str(val).strip().replace(",", "")
        try:
            return pd.to_numeric(val_str, downcast="integer")
        except Exception:
            logger.warning(f"cannot converted this value to int: {val_str}")
            return 0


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
        columns={i: f"column{i + 1}" for i in range(len(final_df.columns))},
        inplace=True,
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
    logger.info("df1: ", df1.head())
    df1[["column1_1", "column1_2"]] = df1["column1"].str.split(" ", n=1, expand=True)
    df1["column1_2"] = pd.to_datetime(
        df1["column1_2"], errors="coerce", infer_datetime_format=True
    )
    df1["column1_2"] = df1["column1_2"].dt.date
    df1["column6"] = df1["column6"].fillna("")
    df1["column5"] = df1["column5"].fillna("")
    df1["column7"] = df1["column7"].fillna("")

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
        cleaned_df["column1_2"] + " " + cleaned_df["column5"],
        format="%Y-%m-%d %H:%M",
        errors="coerce",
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
    logger.info("cleaned renamed expense %s", cleaned_df["expense"][0])
    logger.info("cleaned renamed income %s", cleaned_df["income"][0])
    logger.info("cleaned renamed balance %s", cleaned_df["balance"][0])
    cleaned_df["datetime_column"] = cleaned_df["datetime_column"].apply(
        lambda x: safe_convert_datetime_new(x)
    )

    cleaned_df["branch_no"] = cleaned_df["branch_no"].fillna(0)
    logger.info("starting to convert branch_no")
    cleaned_df["branch_no"] = cleaned_df["branch_no"].apply(
        lambda x: safe_convert_int_new(x)
    )

    cleaned_df["transfer_account"] = cleaned_df["transfer_account"].fillna("0")
    cleaned_df["income"] = cleaned_df["income"].replace("", "0")
    cleaned_df["expense"] = cleaned_df["expense"].replace("", "0")
    logger.info("starting to convert income")
    cleaned_df["income"] = cleaned_df["income"].apply(
        lambda x: safe_convert_float_new(x)
    )
    logger.info("starting to convert balance")
    cleaned_df["balance"] = cleaned_df["balance"].apply(safe_convert_float_new)
    logger.info(
        "after safe convert cleaned renamed balance %s", cleaned_df["balance"][0]
    )
    logger.info("starting to convert expense")
    cleaned_df["expense"] = cleaned_df["expense"].apply(safe_convert_float_new)
    logger.info(
        "after safe convert cleaned renamed expense %s", cleaned_df["expense"][0]
    )
    logger.info("after safe convert cleaned renamed income %s", cleaned_df["income"][0])
    cleaned_df["income"] = cleaned_df["income"].fillna(0.0)
    cleaned_df["expense"] = cleaned_df["expense"].fillna(0.0)
    logger.info("starting to convert transfer account")
    cleaned_df["transfer_account"] = cleaned_df["transfer_account"].apply(
        safe_convert_int_new
    )

    cleaned_df["txn_amount"] = cleaned_df["income"] + cleaned_df["expense"]
    cleaned_df["type_1"] = np.where(cleaned_df["txn_amount"] <= 0, "Expense", "Income")
    cleaned_df["txn_amount"] = cleaned_df["txn_amount"].apply(
        lambda x: x if x > 0 else x * -1
    )
    columns_to_drop = ["column11", "income", "expense"]
    for col in columns_to_drop:
        if col in cleaned_df.columns:
            cleaned_df.drop(columns=[col], inplace=True)
    cleaned_df["transfer_account_name"] = np.nan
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
    cleaned_df["datetime_column"] = cleaned_df["datetime_column"].apply(
        lambda x: safe_convert_datetime_new(x)
    )

    def is_valid_account_number(s):
        return len(s) == 10 and s.isdigit() and s.startswith("5")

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
    cleaned_df["transfer_account"] = cleaned_df["transfer_account"].astype(str)
    cleaned_df["transfer_account_new"] = cleaned_df["description"].apply(
        process_description
    )
    cleaned_df["transfer_account"] = cleaned_df.apply(
        lambda x: x["transfer_account_new"]
        if x["transfer_account_new"]
        else x["transfer_account"],
        axis=1,
    )
    cleaned_df["description"] = cleaned_df.apply(
        lambda x: re.sub(
            r"(?<=\s)\d{10}(?=\s)|(?<=\s)\d{12}(?=\s)", "", x["description"]
        ).strip()
        if x["transfer_account_new"]
        else x["description"],
        axis=1,
    )
    cleaned_df.drop(columns=["transfer_account_new"], inplace=True)
    logger.info("starting to convert transfer account")
    cleaned_df["transfer_account"] = cleaned_df["transfer_account"].apply(
        lambda x: safe_convert_int_new(x)
    )
    cleaned_df["new_transfer_account_name"] = cleaned_df["description"].apply(
        extract_transfer_account_name
    )
    cleaned_df["transfer_account_name"] = cleaned_df.apply(
        lambda row: row["new_transfer_account_name"]
        if row["new_transfer_account_name"]
        else row["transfer_account_name"],
        axis=1,
    )
    cleaned_df["description"] = cleaned_df["description"].apply(
        lambda desc: desc.replace("ХААНААС: ", "") if "ХААНААС: " in desc else desc
    )
    cleaned_df.drop(columns=["new_transfer_account_name"], inplace=True)
    cleaned_df["transfer_account_name"] = cleaned_df[
        "transfer_account_name"
    ].str.upper()
    columns2 = [12, 82, 170, 490]
    column_names2 = ["Col1", "Col2", "Col3"]
    all_data2 = []
    area = (0.00, 0.00, 530.00, 100.00)
    with pdfplumber.open(pdf_path) as pdf:
        page = pdf.pages[0]
        chars = page.within_bbox(area).chars
        rows = {}
        for char in chars:
            y = round(char["top"], 1)
            if y not in rows:
                rows[y] = []
            rows[y].append(char)
        for y, row_chars in sorted(rows.items()):
            row_data = []
            for i in range(len(columns2) - 1):
                x_start = columns2[i]
                x_end = columns2[i + 1]
                cell_text = ""
                for char in row_chars:
                    if x_start <= char["x0"] < x_end:
                        cell_text += char["text"]
                row_data.append(cell_text.strip())
            all_data2.append(row_data)
    constant_values_df = pd.DataFrame(all_data2, columns=column_names2)
    account_number = constant_values_df.iloc[3, 1]
    account_number = account_number.replace(" (MNT)", "")
    account_number = account_number[-12:]
    user_name = constant_values_df.iloc[2, 1]
    name_parts = user_name.split(" ")
    if len(name_parts) > 2:
        last_name, first_name = user_name, "Байгууллага"
    else:
        last_name, first_name = name_parts
    cleaned_df["user_account_no"] = account_number
    cleaned_df["last_name"] = last_name
    cleaned_df["first_name"] = first_name
    cleaned_df["bank_name"] = "ХААН БАНК"

    return cleaned_df


def kb_kiosk_convert_new(pdf_path):
    # bagananuudiin bairshliig vertical line zurj olow
    columns = [12, 42, 80, 105, 147, 200, 250, 317, 360, 527, 580]

    # Define the column names for the DataFrame
    column_names = [
        "Col1",
        "Col2",
        "Col3",
        "Col4",
        "Col5",
        "Col6",
        "Col7",
        "Col8",
        "Col9",
        "Col10",
    ]

    # Initialize an empty list to store table rows
    all_data = []

    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            chars = page.chars
            rows = {}
            for char in chars:
                y = round(char["top"], 1)
                if y not in rows:
                    rows[y] = []
                rows[y].append(char)

            # Process each row
            for y, row_chars in sorted(rows.items()):
                row_data = []
                for i in range(len(columns) - 1):
                    x_start = columns[i]
                    x_end = columns[i + 1]

                    # Extract text for the column
                    cell_text = ""
                    for char in row_chars:
                        if x_start <= char["x0"] < x_end:
                            cell_text += char["text"]
                    row_data.append(cell_text.strip())

                # Add the row to the table
                all_data.append(row_data)

    # Create a DataFrame from the extracted data
    df = pd.DataFrame(all_data, columns=column_names)
    df.rename(
        columns={
            "Col1": "no",
            "Col2": "datetime_column_date_day",
            "Col3": "datetime_column_date_time",
            "Col4": "branch_no",
            "Col5": "beginning_balance",
            "Col6": "expense",
            "Col7": "income",
            "Col8": "balance",
            "Col9": "description",
            "Col10": "transfer_account",
        },
        inplace=True,
    )
    df = df.iloc[8:].reset_index(drop=True)
    # Replace empty strings or whitespace-only values with NaN
    df["no"] = df["no"].replace(r"^\s*$", np.nan, regex=True)

    # Define a function to check if a value is numeric or NaN
    def is_numeric_or_nan(value):
        # Check if the value is NaN
        if pd.isna(value):
            return True
        # Check if the value is numeric (integer or float)
        if isinstance(value, (int, float)):
            return True
        # Check if the value is a string representation of a number
        if isinstance(value, str) and value.isdigit():
            return True
        return False

    # Apply the function to filter the DataFrame
    df = df[df["no"].apply(is_numeric_or_nan)]
    df["description"] = df["description"].replace(r"^\s*$", np.nan, regex=True)

    def combine_surrounding_rows(df):
        rows_to_drop = []  # Collect indices of rows to drop

        for index, row in df.iterrows():
            # Check if the current row has a non-NaN value in 'no'
            if pd.notna(row["no"]):
                prev_index = index - 1
                next_index = index + 1

                # Check if previous and next rows exist and their 'no' values are NaN
                if prev_index in df.index and next_index in df.index:
                    if pd.isna(df.at[prev_index, "no"]) and pd.isna(
                        df.at[next_index, "no"]
                    ):
                        # Combine values into the current row
                        prev_description = (
                            str(df.at[prev_index, "description"])
                            if pd.notna(df.at[prev_index, "description"])
                            else ""
                        )
                        next_description = (
                            str(df.at[next_index, "description"])
                            if pd.notna(df.at[next_index, "description"])
                            else ""
                        )
                        current_description = (
                            str(row["description"])
                            if pd.notna(row["description"])
                            else ""
                        )

                        # Update the current row's description
                        df.at[index, "description"] = (
                            f"{prev_description} {current_description} {next_description}".strip()
                        )

                        # Combine transfer account numbers if applicable
                        prev_transfer = (
                            str(df.at[prev_index, "transfer_account"])
                            if pd.notna(df.at[prev_index, "transfer_account"])
                            else ""
                        )
                        next_transfer = (
                            str(df.at[next_index, "transfer_account"])
                            if pd.notna(df.at[next_index, "transfer_account"])
                            else ""
                        )
                        current_transfer = (
                            str(row["transfer_account"])
                            if pd.notna(row["transfer_account"])
                            else ""
                        )
                        df.at[index, "transfer_account"] = (
                            f"{prev_transfer} {current_transfer} {next_transfer}".strip()
                        )

                        # Mark previous and next rows for removal
                        rows_to_drop.extend([prev_index, next_index])

        # Drop the marked rows
        df = df.drop(rows_to_drop).reset_index(drop=True)
        return df

    df = combine_surrounding_rows(df)

    def concatenate_into_above(df):
        rows_to_drop = []  # Collect indices of rows to drop

        for index, row in df.iterrows():
            # Check if the current row's 'no' column is NaN
            if pd.isna(row["no"]):
                prev_index = index - 1

                # Ensure the previous row exists
                if prev_index in df.index:
                    # Concatenate descriptions
                    prev_description = (
                        str(df.at[prev_index, "description"])
                        if pd.notna(df.at[prev_index, "description"])
                        else ""
                    )
                    current_description = (
                        str(row["description"]) if pd.notna(row["description"]) else ""
                    )
                    df.at[prev_index, "description"] = (
                        f"{prev_description} {current_description}".strip()
                    )

                    # Concatenate transfer account numbers
                    prev_transfer = (
                        str(df.at[prev_index, "transfer_account"])
                        if pd.notna(df.at[prev_index, "transfer_account"])
                        else ""
                    )
                    current_transfer = (
                        str(row["transfer_account"])
                        if pd.notna(row["transfer_account"])
                        else ""
                    )
                    df.at[prev_index, "transfer_account"] = (
                        f"{prev_transfer} {current_transfer}".strip()
                    )

                    # Mark the current row for removal
                    rows_to_drop.append(index)

        # Drop rows marked for removal
        df = df.drop(rows_to_drop).reset_index(drop=True)
        return df

    df = concatenate_into_above(df)
    df["datetime_column"] = pd.to_datetime(
        df["datetime_column_date_day"] + " " + df["datetime_column_date_time"],
        format="%Y/%m/%d %H:%M",
    )
    df.drop(
        columns=["datetime_column_date_day", "datetime_column_date_time", "no"],
        inplace=True,
    )
    df["branch_no"] = df["branch_no"].astype(int)
    df["transfer_account"].fillna(0, inplace=True)
    df["income"] = df["income"].replace("", "0")
    df["expense"] = df["expense"].replace("", "0")
    df["income"] = df["income"].str.replace(",", "").astype(float)
    df["expense"] = df["expense"].str.replace(",", "").astype(float)
    df["income"].fillna(0, inplace=True)
    df["expense"].fillna(0, inplace=True)
    df["transfer_account"] = df["transfer_account"].replace("", "0")
    df["transfer_account"] = (
        pd.to_numeric(df["transfer_account"], errors="coerce").fillna(0).astype(int)
    )
    df["txn_amount"] = df["income"] + df["expense"]
    df["type_1"] = np.where(df["txn_amount"] <= 0, "Expense", "Income")
    df["txn_amount"] = df["txn_amount"].apply(lambda x: x if x > 0 else x * -1)
    df["transfer_account_name"] = np.nan
    df["transfer_account_name"] = df["transfer_account_name"].astype(str)
    df["balance"] = (
        df["balance"].apply(lambda x: str(x).replace(",", "")).astype("float32")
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
    df = df[desired_columns]

    df["datetime_column"] = pd.to_datetime(df["datetime_column"], errors="coerce")
    df["datetime_column"] = df["datetime_column"].apply(
        lambda x: x if pd.notnull(x) else pd.NaT
    )
    df["datetime_column"] = df["datetime_column"].fillna(method="ffill")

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

    df["transfer_account"], df["description"] = zip(
        *df.apply(
            lambda row: update_transfer_account_and_description(
                row["description"], row["transfer_account"]
            ),
            axis=1,
        )
    )
    df["transfer_account"] = df["transfer_account"].astype(int)
    df["transfer_account_new"] = df["description"].apply(process_description)
    df["transfer_account"] = df.apply(
        lambda x: (
            x["transfer_account_new"]
            if x["transfer_account_new"]
            else x["transfer_account"]
        ),
        axis=1,
    )
    df["description"] = df.apply(
        lambda x: (
            re.sub(
                r"(?<=\s)\d{10}(?=\s)|(?<=\s)\d{12}(?=\s)", "", x["description"]
            ).strip()
            if x["transfer_account_new"]
            else x["description"]
        ),
        axis=1,
    )
    df.drop(columns=["transfer_account_new"], inplace=True)
    df["transfer_account"] = df["transfer_account"].astype(int)
    df["new_transfer_account_name"] = df["description"].apply(
        extract_transfer_account_name
    )
    df["transfer_account_name"] = df.apply(
        lambda row: (
            row["new_transfer_account_name"]
            if row["new_transfer_account_name"]
            else row["transfer_account_name"]
        ),
        axis=1,
    )
    df["description"] = df["description"].apply(
        lambda desc: desc.replace("ХААНААС: ", "") if "ХААНААС: " in desc else desc
    )
    df.drop(columns=["new_transfer_account_name"], inplace=True)
    df["transfer_account_name"] = df["transfer_account_name"].str.upper()
    # Define the vertical lines for column boundaries
    columns2 = [12, 82, 170, 490]

    # Define the column names for the DataFrame
    column_names2 = ["Col1", "Col2", "Col3"]

    # Initialize an empty list to store table rows
    all_data2 = []

    # Define the bounding box area for extraction (left, top, right, bottom)
    area = (0.00, 0.00, 530.00, 100.00)

    # Process only the first page
    with pdfplumber.open(pdf_path) as pdf:
        page = pdf.pages[0]  # Extract the first page only
        chars = page.within_bbox(area).chars  # Restrict characters to the defined area
        rows = {}

        # Group characters by their y-coordinate (rows)
        for char in chars:
            y = round(char["top"], 1)
            if y not in rows:
                rows[y] = []
            rows[y].append(char)

        # Process each row
        for y, row_chars in sorted(rows.items()):
            row_data = []
            for i in range(len(columns2) - 1):
                x_start = columns2[i]
                x_end = columns2[i + 1]

                # Extract text for the column
                cell_text = ""
                for char in row_chars:
                    if x_start <= char["x0"] < x_end:
                        cell_text += char["text"]
                row_data.append(cell_text.strip())

            # Add the row to the table
            all_data2.append(row_data)

    # Create a DataFrame from the extracted data
    constant_values_df = pd.DataFrame(all_data2, columns=column_names2)
    account_number = constant_values_df.iloc[3, 1]
    # currency = "MNT" if "MNT" in account_number else "MNT БУС"
    account_number = account_number.replace(" (MNT)", "")
    account_number = account_number[-12:]
    user_name = constant_values_df.iloc[2, 1]
    name_parts = user_name.split(" ")
    if len(name_parts) > 2:
        last_name, first_name = user_name, "Байгууллага"
    else:
        last_name, first_name = name_parts
    # dates = constant_values_df.iloc[2, 2]
    # if pd.isna(dates):
    #    start_date = end_date = "Огноо олдсонгүй"
    # else:
    #    start_date, end_date = [d.strip() for d in dates.replace("Интервал:", "").split(" - ")]
    #
    # if start_date == "Огноо олдсонгүй" or end_date == "Огноо олдсонгүй":
    #    for _, row in df_constant_values.iterrows():
    #        if "Интервал:" in str(row.values):
    #            interval_text = str(row.values)
    #            # Adjusted regex pattern to allow /, ., or - as date separators
    #            interval_match = re.search(
    #                r"Интервал:\s*(\d{4}[./-]\d{2}[./-]\d{2})\s*-\s*(\d{4}[./-]\d{2}[./-]\d{2})",
    #                interval_text
    #            )
    #            if interval_match:
    #                start_date, end_date = interval_match.groups()
    #                break
    df["user_account_no"] = account_number
    df["last_name"] = last_name
    df["first_name"] = first_name
    df["bank_name"] = "ХААН БАНК"
    df["user_account_no"] = df["user_account_no"].astype("int64")
    dfs = df
    return dfs
