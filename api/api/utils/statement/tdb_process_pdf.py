import re

import numpy as np
import pandas as pd
import tabula

from api.utils.statement.helper import count_pdf_pages, extract_transfer_account_name


def tdb_qr_convert(pdf_path):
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
                area=(190.00, 0.00, 1200.00, 820.00),
                multiple_tables=True,
                silent=True,
            )
        else:
            # For all other pages, specify the area and extract the whole page by default
            df = tabula.read_pdf(
                pdf_path,
                pages=page_number,
                stream=True,
                encoding="utf-8",
                pandas_options={"header": None},
                area=(20.00, 0.00, 1200.00, 820.00),
                multiple_tables=True,
                silent=True,
            )

        # Check if df is not None before processing
        if df is not None:
            for table in df:
                # Convert to DataFrame and rename columns
                table = pd.DataFrame(table)
                column_count = len(table.columns)
                table.rename(
                    columns={i: f"column{i+1}" for i in range(column_count)},
                    inplace=True,
                )

                if column_count == 7:
                    table.rename(
                        columns={
                            "column1": "datetime_column",
                            "column2": "branch_no",
                            "column3": "expense",
                            "column4": "currency",
                            "column5": "transfer_account",
                            "column6": "balance",
                            "column7": "description",
                        },
                        inplace=True,
                    )
                elif column_count == 8:
                    table.rename(
                        columns={
                            "column1": "datetime_column",
                            "column2": "branch_no",
                            "column3": "income",
                            "column4": "expense",
                            "column5": "currency",
                            "column6": "transfer_account",
                            "column7": "balance",
                            "column8": "description",
                        },
                        inplace=True,
                    )

                # Add a page number column
                table["page_number"] = page_number

                # Append the processed table to the list of dataframes
                dfs.append(table)

    # Concatenate all DataFrames into one
    final_df = pd.concat(dfs, ignore_index=True)
    # Find the index where "Нийт" is located
    delete_after_niit = final_df[final_df["datetime_column"] == "Нийт"].index[0]
    # Delete rows from that index onwards
    final_df = final_df.iloc[:delete_after_niit]

    def combine_rows(df):
        result = []
        temp_row = None

        for index, row in df.iterrows():
            if pd.notna(row["balance"]):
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
    cleaned_df["transfer_account"] = pd.to_numeric(
        cleaned_df["transfer_account"], errors="coerce"
    )
    cleaned_df["transfer_account"] = (
        cleaned_df["transfer_account"].fillna(0).astype(int)
    )

    def convert_to_numeric(value):
        if pd.isna(value):
            return np.nan
        if isinstance(value, str):
            # Remove commas and convert to float
            return pd.to_numeric(value.replace(",", ""), errors="coerce")
        return value

    # Apply conversion to each column
    cleaned_df["expense"] = cleaned_df["expense"].apply(convert_to_numeric)
    cleaned_df["income"] = cleaned_df["income"].apply(convert_to_numeric)

    # Fill NaN values with 0
    cleaned_df["expense"] = cleaned_df["expense"].fillna(0)
    cleaned_df["income"] = cleaned_df["income"].fillna(0)

    # Perform the arithmetic operation
    cleaned_df["txn_amount"] = cleaned_df["income"] - cleaned_df["expense"]

    # To handle the case where both expense and income were NaN and txn_amount should be NaN
    cleaned_df["txn_amount"] = cleaned_df.apply(
        lambda row: (
            np.nan
            if (pd.isna(row["expense"]) and pd.isna(row["income"]))
            else row["txn_amount"]
        ),
        axis=1,
    )
    cleaned_df = cleaned_df.drop(
        columns=["expense", "income", "page_number", "currency"]
    )
    # Convert datetime_column to datetime with format inference
    cleaned_df["datetime_column"] = pd.to_datetime(
        cleaned_df["datetime_column"], errors="coerce"
    )
    # Fill in missing times with the time from the previous row
    cleaned_df["datetime_column"] = cleaned_df["datetime_column"].fillna(method="ffill")

    cleaned_df["type_1"] = np.where(cleaned_df["txn_amount"] <= 0, "Expense", "Income")
    cleaned_df["txn_amount"] = cleaned_df["txn_amount"].apply(
        lambda x: x if x > 0 else x * -1
    )
    cleaned_df["transfer_account_name"] = np.nan
    # Step 1: Remove commas or other non-numeric characters
    cleaned_df["balance"] = (
        cleaned_df["balance"]
        .str.replace(",", "")
        .str.replace(" ", "")
        .str.replace("[^\d.]", "", regex=True)
    )

    # Step 2: Convert the column to float64
    cleaned_df["balance"] = pd.to_numeric(cleaned_df["balance"], errors="coerce")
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

    user_name = df_constant_values.iloc[5, 0]
    # Use regular expression to extract the name part
    name_part = re.search(r"Харилцагч: (.+?) \(\d+\)", user_name).group(1)

    # Split the name part into first name and last name
    names = name_part.split()

    # Assuming the first part is the first name and the second part is the last name
    first_name = names[0]
    last_name = names[1]

    account_number = df_constant_values.iloc[6, 0]
    account_number_str = "Дансны дугаар: 499202633 Эхний үлдэгдэл: 44.04"

    # Use regular expression to extract the account number
    account_number = re.search(r"Дансны дугаар: (\d+)", account_number_str).group(1)
    cleaned_df["user_account_no"] = account_number
    cleaned_df["last_name"] = last_name
    cleaned_df["first_name"] = first_name
    cleaned_df["bank_name"] = "ХУДАЛДАА ХӨГЖЛИЙН БАНК"
    cleaned_df["user_account_no"] = cleaned_df["user_account_no"].astype("int64")

    def extract_and_remove_bank_info(description):
        # Regular expression to find the text after БАНК until )
        match = re.search(r"\(.*?\bБАНК\b\s+(.*?)\)", description)
        if match:
            # Extract text after БАНК until the closing parenthesis
            bank_info = match.group(1).strip()
            # Remove the matched part from description
            updated_description = re.sub(
                r"\(.*?\bБАНК\b\s+.*?\)", "", description
            ).strip()
            return bank_info, updated_description
        return None, description

    # Apply the function to the DataFrame
    cleaned_df[["transfer_account_name", "description"]] = cleaned_df[
        "description"
    ].apply(lambda x: pd.Series(extract_and_remove_bank_info(x)))
    return cleaned_df


def tdb_web_convert(pdf_path):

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
        result = tdb_web_convert(pdf)
    except Exception as e:
        print(f"Error encountered while processing with tdb_web_convert: {e}")
        print("Trying with tdb_qr_convert...")
        try:
            result = tdb_qr_convert(pdf)
        except Exception as e:
            print(f"Error encountered while processing with tdb_qr_convert: {e}")
            result = None
    return result
