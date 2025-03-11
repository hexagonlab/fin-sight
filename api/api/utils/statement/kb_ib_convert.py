import re

import numpy as np
import pandas as pd
import tabula

from api.utils.statement.helper import (
    combine_rows,
    count_pdf_pages,
    safe_convert_datetime,
    safe_convert_float,
)

import logging

logger = logging.getLogger(__name__)


def is_valid_account_number(s):
    if len(s) == 10 and s.isdigit() and s.startswith("5"):
        return True
    else:
        return False


def update_transfer_account_and_description(description, transfer_account):
    if not description:
        return transfer_account, ""
    converted = str(description)
    words = converted.split()
    if len(words) > 0:
        last_word = words[-1]
        if is_valid_account_number(last_word):
            return last_word, " ".join(words[:-1])
    return transfer_account, converted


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


def find_account_number(cleaned_df):
    for row in cleaned_df.values.flatten():
        if isinstance(row, str):
            match = re.search(r"\b\d{10}\b", row)
            if match:
                return match.group()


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
        columns={i: f"column{i + 1}" for i in range(len(final_df.columns))},
        inplace=True,
    )
    final_df = combine_rows(final_df, "column1")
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
    final_df["datetime_column"] = final_df["datetime_column"].apply(
        safe_convert_datetime
    )
    final_df["income"] = final_df["income"].fillna(0).astype(str)
    final_df["income"] = final_df["income"].apply(safe_convert_float)
    final_df["expense"] = final_df["expense"].fillna(0).astype(str)
    final_df["expense"] = final_df["expense"].apply(safe_convert_float)
    final_df["branch_no"] = final_df["branch_no"].fillna(0)
    try:
        final_df["branch_no"] = final_df["branch_no"].astype(int)
    except Exception as e:
        logger.warning("warning failed to convert branch_no to int ", e)
        final_df["branch_no"] = np.where(
            pd.to_numeric(final_df["branch_no"], errors="coerce").isna(),
            0,
            final_df["branch_no"],
        ).astype(int)
    final_df["transfer_account"] = final_df["transfer_account"].fillna(0)
    try:
        final_df["transfer_account"] = final_df["transfer_account"].astype(int)
    except Exception as e:
        logger.warning("warning failed to convert transfer account to int ", e)
        final_df["transfer_account"] = np.where(
            pd.to_numeric(final_df["transfer_account"], errors="coerce").isna(),
            0,
            final_df["transfer_account"],
        ).astype(int)
    final_df["txn_amount"] = final_df["income"] + final_df["expense"]
    final_df["type_1"] = np.where(final_df["txn_amount"] <= 0, "Expense", "Income")
    final_df["txn_amount"] = final_df["txn_amount"].apply(
        lambda x: x if x > 0 else x * -1
    )
    final_df["type_1"] = np.where(
        final_df["txn_amount"] == 0, "Error", final_df["type_1"]
    )
    columns_to_drop = ["column3", "income", "expense"]
    for col in columns_to_drop:
        if col in final_df.columns:
            final_df.drop(columns=[col], inplace=True)
    final_df["transfer_account_name"] = np.nan
    final_df["transfer_account_name"] = final_df["transfer_account_name"].astype(str)
    final_df["balance"] = final_df["balance"].fillna("0").astype(str)
    final_df["balance"] = final_df["balance"].apply(safe_convert_float)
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
    final_df["datetime_column"] = final_df["datetime_column"].apply(
        safe_convert_datetime
    )

    final_df["transfer_account"], final_df["description"] = zip(
        *final_df.apply(
            lambda row: update_transfer_account_and_description(
                row["description"], row["transfer_account"]
            ),
            axis=1,
        )
    )
    final_df["transfer_account"] = final_df["transfer_account"].astype(str)
    final_df["transfer_account_new"] = final_df["description"].apply(
        process_description
    )
    final_df["transfer_account"] = final_df.apply(
        lambda x: x["transfer_account_new"]
        if x["transfer_account_new"]
        else x["transfer_account"],
        axis=1,
    )
    final_df["description"] = final_df.apply(
        lambda x: re.sub(
            r"(?<=\s)\d{10}(?=\s)|(?<=\s)\d{12}(?=\s)", "", x["description"]
        ).strip()
        if x["transfer_account_new"]
        else x["description"],
        axis=1,
    )
    final_df.drop(columns=["transfer_account_new"], inplace=True)
    final_df["transfer_account"] = final_df["transfer_account"].fillna("0")
    try:
        final_df["transfer_account"] = final_df["transfer_account"].astype(int)
    except Exception as e:
        logger.warning("warning failed to convert transfer account to int ", e)
        final_df["transfer_account"] = np.where(
            pd.to_numeric(final_df["transfer_account"], errors="coerce").isna(),
            0,
            final_df["transfer_account"],
        ).astype(int)
    final_df["new_transfer_account_name"] = final_df["description"].apply(
        extract_transfer_account_name
    )
    final_df["transfer_account_name"] = final_df.apply(
        lambda row: row["new_transfer_account_name"]
        if row["new_transfer_account_name"]
        else row["transfer_account_name"],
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

    account_number = find_account_number(df_constant_values)
    final_df["user_account_no"] = account_number
    final_df["last_name"] = last_name
    final_df["first_name"] = first_name
    final_df["bank_name"] = "ХААН БАНК"

    return final_df


def kb_ib_convert_new(pdf_path):
    # bagananuudiin bairshliig vertical line zurj olow
    columns = [12, 42, 80, 105, 147, 200, 250, 317, 360, 527, 580]

    # Define the column names for the DataFrame
    column_names = ["Col1", "Col2", "Col3", "Col4", "Col5",
                    "Col6", "Col7", "Col8", "Col9", "Col10"]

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
    df.rename(columns={
        'Col1': 'no',
        'Col2': 'datetime_column_date_day',
        'Col3': 'datetime_column_date_time',
        'Col4': 'branch_no',
        'Col5': 'beginning_balance',
        'Col6': 'expense',
        'Col7': 'income',
        'Col8': 'balance',
        'Col9': 'description',
        'Col10': 'transfer_account'}, inplace=True)
    df = df.iloc[8:].reset_index(drop=True)
    # Replace empty strings or whitespace-only values with NaN
    df['no'] = df['no'].replace(r'^\s*$', np.nan, regex=True)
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
    df = df[df['no'].apply(is_numeric_or_nan)]
    df['description'] = df['description'].replace(r'^\s*$', np.nan, regex=True)
    def combine_surrounding_rows(df):
        rows_to_drop = []  # Collect indices of rows to drop

        for index, row in df.iterrows():
            # Check if the current row has a non-NaN value in 'no'
            if pd.notna(row['no']):
                prev_index = index - 1
                next_index = index + 1

                # Check if previous and next rows exist and their 'no' values are NaN
                if prev_index in df.index and next_index in df.index:
                    if pd.isna(df.at[prev_index, 'no']) and pd.isna(df.at[next_index, 'no']):
                        # Combine values into the current row
                        prev_description = str(df.at[prev_index, 'description']) if pd.notna(df.at[prev_index, 'description']) else ""
                        next_description = str(df.at[next_index, 'description']) if pd.notna(df.at[next_index, 'description']) else ""
                        current_description = str(row['description']) if pd.notna(row['description']) else ""

                        # Update the current row's description
                        df.at[index, 'description'] = f"{prev_description} {current_description} {next_description}".strip()

                        # Combine transfer account numbers if applicable
                        prev_transfer = str(df.at[prev_index, 'transfer_account']) if pd.notna(df.at[prev_index, 'transfer_account']) else ""
                        next_transfer = str(df.at[next_index, 'transfer_account']) if pd.notna(df.at[next_index, 'transfer_account']) else ""
                        current_transfer = str(row['transfer_account']) if pd.notna(row['transfer_account']) else ""
                        df.at[index, 'transfer_account'] = f"{prev_transfer} {current_transfer} {next_transfer}".strip()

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
            if pd.isna(row['no']):
                prev_index = index - 1

                # Ensure the previous row exists
                if prev_index in df.index:
                    # Concatenate descriptions
                    prev_description = str(df.at[prev_index, 'description']) if pd.notna(df.at[prev_index, 'description']) else ""
                    current_description = str(row['description']) if pd.notna(row['description']) else ""
                    df.at[prev_index, 'description'] = f"{prev_description} {current_description}".strip()

                    # Concatenate transfer account numbers
                    prev_transfer = str(df.at[prev_index, 'transfer_account']) if pd.notna(df.at[prev_index, 'transfer_account']) else ""
                    current_transfer = str(row['transfer_account']) if pd.notna(row['transfer_account']) else ""
                    df.at[prev_index, 'transfer_account'] = f"{prev_transfer} {current_transfer}".strip()

                    # Mark the current row for removal
                    rows_to_drop.append(index)

        # Drop rows marked for removal
        df = df.drop(rows_to_drop).reset_index(drop=True)
        return df
    df = concatenate_into_above(df)
    df["datetime_column"] = pd.to_datetime(
        df["datetime_column_date_day"] + " " + df["datetime_column_date_time"],
        format="%Y/%m/%d %H:%M")
    df.drop(columns=["datetime_column_date_day", "datetime_column_date_time", "no"], inplace=True)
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
        pd.to_numeric(df["transfer_account"], errors="coerce")
        .fillna(0)
        .astype(int)
    )
    df["txn_amount"] = df["income"] + df["expense"]
    df["type_1"] = np.where(df["txn_amount"] <= 0, "Expense", "Income")
    df["txn_amount"] = df["txn_amount"].apply(
        lambda x: x if x > 0 else x * -1)
    df["transfer_account_name"] = np.nan
    df["transfer_account_name"] = df["transfer_account_name"].astype(
        str
    )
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

    df["datetime_column"] = pd.to_datetime(
        df["datetime_column"], errors="coerce"
    )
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
    df["transfer_account_new"] = df["description"].apply(
        process_description
    )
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
    df["transfer_account_name"] = df[
        "transfer_account_name"
    ].str.upper()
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
    #currency = "MNT" if "MNT" in account_number else "MNT БУС"
    account_number = account_number.replace(" (MNT)", "")
    account_number = account_number[-12:]
    user_name = constant_values_df.iloc[2, 1]
    name_parts = user_name.split(" ")
    if len(name_parts) > 2:
        last_name, first_name = user_name, "Байгууллага"
    else:
        last_name, first_name = name_parts
    #dates = constant_values_df.iloc[2, 2]
    #if pd.isna(dates):
    #    start_date = end_date = "Огноо олдсонгүй"
    #else:
    #    start_date, end_date = [d.strip() for d in dates.replace("Интервал:", "").split(" - ")]
    #
    #if start_date == "Огноо олдсонгүй" or end_date == "Огноо олдсонгүй":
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


def kbib_process_pdf(pdf):
    try:
        result = kb_ib_convert(pdf)
    except Exception as e:
        logger.error(f"Error encountered while processing with sb_convert: {e}")
        logger.error("Trying with kb_ib_convert...")
        try:
            result = kb_ib_convert_new(pdf)
        except Exception as e:
            logger.error(
                f"Error encountered while processing with kb_ib_convert_new: {e}"
            )
            result = None
    return result
