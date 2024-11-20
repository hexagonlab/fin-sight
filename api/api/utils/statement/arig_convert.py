import re

import numpy as np
import pandas as pd
import tabula

from api.utils.statement.helper import count_pdf_pages


def arig_convert(pdf_path):
    number_of_pages = count_pdf_pages(pdf_path)
    dfs = []
    df_7columned_df = None
    df_5columned_df = None

    for page_number in range(1, number_of_pages + 1):
        if page_number == 1:
            df = tabula.read_pdf(
                pdf_path,
                pages=page_number,
                stream=True,
                encoding="utf-8",
                pandas_options={"header": None},
                area=(250.00, 0.00, 1200.00, 820.00),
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
                area=(40.00, 0.00, 1200.00, 820.00),
                multiple_tables=True,
                silent=True,
            )
            if len(df) > 0:
                df[0] = df[0].iloc[:-1]
            if page_number == number_of_pages and len(df) > 0:
                df[0] = df[0].iloc[:-2]
        if df is not None:
            dfs.extend(df)

    dfs_by_columns = {}

    for df in dfs:
        num_columns = df.shape[1]
        if num_columns not in dfs_by_columns:
            dfs_by_columns[num_columns] = []
        dfs_by_columns[num_columns].append(df)

    if 7 in dfs_by_columns:
        df_7columned_df = pd.concat(dfs_by_columns[7], ignore_index=True)
        df_7columned_df.rename(
            columns={i: f"column{i+1}" for i in range(len(df_7columned_df.columns))},
            inplace=True,
        )

    if 5 in dfs_by_columns:
        df_5columned_df = pd.concat(dfs_by_columns[5], ignore_index=True)
        df_5columned_df.rename(
            columns={i: f"column{i+1}" for i in range(len(df_5columned_df.columns))},
            inplace=True,
        )

    if df_5columned_df is not None:

        def convert_to_numeric(value):
            if pd.isna(value):
                return np.nan
            return pd.to_numeric(value.replace(",", ""), errors="coerce")

        df_5columned_df["column3"] = df_5columned_df["column3"].apply(
            convert_to_numeric
        )
        df_5columned_df["column4"] = df_5columned_df["column4"].apply(
            convert_to_numeric
        )
        df_5columned_df["column3"] = df_5columned_df["column3"].fillna(0)
        df_5columned_df["column4"] = df_5columned_df["column4"].fillna(0)
        df_5columned_df["txn_amount"] = (
            df_5columned_df["column3"] - df_5columned_df["column4"]
        )
        df_5columned_df["txn_amount"] = df_5columned_df.apply(
            lambda row: (
                np.nan
                if (pd.isna(row["column3"]) and pd.isna(row["column4"]))
                else row["txn_amount"]
            ),
            axis=1,
        )
        df_5columned_df = df_5columned_df.drop(columns=["column3", "column4"])

    if df_7columned_df is not None:
        df_7columned_df["column5"] = df_7columned_df["column5"].apply(
            convert_to_numeric
        )
        df_7columned_df["column6"] = df_7columned_df["column6"].apply(
            convert_to_numeric
        )
        df_7columned_df["column5"] = df_7columned_df["column5"].fillna(0)
        df_7columned_df["column6"] = df_7columned_df["column6"].fillna(0)
        df_7columned_df["txn_amount"] = (
            df_7columned_df["column5"] - df_7columned_df["column6"]
        )
        df_7columned_df["txn_amount"] = df_7columned_df.apply(
            lambda row: (
                np.nan
                if (pd.isna(row["column5"]) and pd.isna(row["column6"]))
                else row["txn_amount"]
            ),
            axis=1,
        )
        df_7columned_df = df_7columned_df.drop(
            columns=["column5", "column6", "column1", "column4"]
        )
        df_7columned_df = df_7columned_df.rename(
            columns={
                "column2": "datetime_column",
                "column3": "description",
                "column7": "balance",
                "txn_amount": "txn_amount",
            }
        )

    if df_5columned_df is not None and df_7columned_df is not None:
        df_5columned_df = df_5columned_df.rename(
            columns={
                "column1": "datetime_column",
                "column2": "description",
                "column5": "balance",
                "txn_amount": "txn_amount",
            }
        )
        df_combined = pd.concat([df_5columned_df, df_7columned_df], ignore_index=True)
        df_combined["txn_amount"] = df_combined["txn_amount"].replace(0.00, np.nan)
    elif df_5columned_df is not None:
        df_combined = df_5columned_df
    elif df_7columned_df is not None:
        df_combined = df_7columned_df
    else:
        df_combined = pd.DataFrame()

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
                                temp_row[col] = str(temp_row[col]) + " " + str(row[col])
                            else:
                                temp_row[col] = str(row[col])
        if temp_row is not None:
            result.append(temp_row)
        return pd.DataFrame(result)

    cleaned_df = combine_rows(df_combined)
    cleaned_df["datetime_column"] = pd.to_datetime(
        cleaned_df["datetime_column"], format="%Y-%m-%d %H:%M:%S"
    )
    cleaned_df["type_1"] = np.where(cleaned_df["txn_amount"] <= 0, "Expense", "Income")
    cleaned_df["txn_amount"] = cleaned_df["txn_amount"].apply(
        lambda x: x if x > 0 else x * -1
    )
    cleaned_df["transfer_account"] = np.nan
    cleaned_df["transfer_account_name"] = np.nan
    cleaned_df["branch_no"] = np.nan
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
    user_name = df_constant_values.iloc[3, 2]
    name_parts = user_name.split(" ")
    
    if len(name_parts) > 2:
        first_name = user_name
        last_name = "Байгууллага"
    else:
        last_name, first_name = name_parts
    
    
    account_number = df_constant_values.iloc[5, 2]
    account_number = "".join(re.findall(r"\d+", account_number))
    cleaned_df["user_account_no"] = account_number
    cleaned_df["last_name"] = last_name
    cleaned_df["first_name"] = first_name
    cleaned_df["bank_name"] = "АРИГ БАНК"
    cleaned_df["user_account_no"] = cleaned_df["user_account_no"].astype("int64")

    def extract_and_remove_bank_info(description):
        match = re.search(r"\(.*?\bБАНК\b\s+(.*?)\)", description)
        if match:
            bank_info = match.group(1).strip()
            updated_description = re.sub(
                r"\(.*?\bБАНК\b\s+.*?\)", "", description
            ).strip()
            return bank_info, updated_description
        return None, description

    cleaned_df[["transfer_account_name", "description"]] = cleaned_df[
        "description"
    ].apply(lambda x: pd.Series(extract_and_remove_bank_info(x)))

    cleaned_df["branch_no"] = cleaned_df["branch_no"].fillna(0)
    cleaned_df["transfer_account"] = cleaned_df["transfer_account"].fillna(0)
    cleaned_df["branch_no"] = cleaned_df["branch_no"].astype(int)
    cleaned_df["transfer_account"] = cleaned_df["transfer_account"].astype(int)
    return cleaned_df
