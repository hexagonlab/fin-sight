import re

import numpy as np
import pandas as pd
import tabula

from api.utils.statement.helper import count_pdf_pages, extract_transfer_account_name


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

    # Function to check if a string is a date in the format yyyy-mm-dd
    def is_date(string):
        try:
            pd.to_datetime(string, format="%Y-%m-%d", errors="raise")
            return True
        except Exception:
            return False

    # Apply the transformation
    final_df["column2"] = np.where(
        (~final_df["column1"].isna())
        & (~final_df["column1"].apply(is_date))
        & final_df["column2"].isna(),
        final_df["column1"].astype(str),
        np.where(
            (~final_df["column1"].isna()) & (~final_df["column1"].apply(is_date)),
            final_df["column1"].astype(str) + " " + final_df["column2"].astype(str),
            final_df["column2"],
        ),
    )

    # Set column1 to NaN where it was used
    final_df["column1"] = np.where(
        (~final_df["column1"].isna()) & (~final_df["column1"].apply(is_date)),
        np.nan,
        final_df["column1"],
    )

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
