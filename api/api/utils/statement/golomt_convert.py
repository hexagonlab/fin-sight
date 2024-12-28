import re

import numpy as np
import pandas as pd
import tabula

from api.utils.statement.helper import count_pdf_pages, extract_transfer_account_name


def golomt_convert_1(pdf_path):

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
                silent=True,)
        else:
            df = tabula.read_pdf(
                pdf_path,
                pages=page_number,
                stream=True,
                encoding="utf-8",
                pandas_options={"header": None},
                area=(33.00, 0.00, 1200.00, 850.00),
                multiple_tables=True,
                silent=True,)
        if df is not None:
            for table in df:
                if not table.empty:
                    table = table.iloc[:-1]
                    dfs.append(table)
    final_df = pd.concat(dfs, ignore_index=True)
    final_df.rename(
        columns={i: f"column{i+1}" for i in range(len(final_df.columns))}, inplace=True)
    if final_df.iloc[-11:][['column2', 'column3']].isna().all().all():
        final_df = final_df.iloc[:-11]

    def is_date(value):
        try:
            pd.to_datetime(value)
            return True
        except:
            return False

    rows_to_shift = []
    for idx in range(len(final_df)):

        if not is_date(final_df.loc[idx, 'column1']) and not pd.isna(final_df.loc[idx, 'column1']):
            rows_to_shift.append(idx)

            if idx + 1 < len(final_df) and (not is_date(final_df.loc[idx + 1, 'column1']) or pd.isna(final_df.loc[idx + 1, 'column1'])):
                rows_to_shift.append(idx + 1)

    for idx in sorted(set(rows_to_shift)):
        if not pd.isna(final_df.loc[idx, 'column1']) or not pd.isna(final_df.loc[idx, 'column2']):
            final_df.loc[idx, 'column3'] = final_df.loc[idx, 'column2']
            final_df.loc[idx, 'column2'] = final_df.loc[idx, 'column1']
            final_df.loc[idx, 'column1'] = np.nan
    final_df = final_df[final_df['column2'] != "ӨДРИЙН ҮЛДЭГДЭЛ"]
    filtered_df = final_df[
        (final_df["column1"].astype(str).str.contains("ЭЦСИЙН ҮЛДЭГДЭЛ", na=False)) |
        (final_df["column3"] == "ЭЦСИЙН ҮЛДЭГДЭЛ") |
        (final_df["column2"] == "ЭЦСИЙН ҮЛДЭГДЭЛ")
    ]

    last_6_rows = final_df.iloc[-6:]
    split_result = last_6_rows['column2'].str.rsplit(' ', n=2, expand=True)

    for idx in last_6_rows.index:
        non_null_values = split_result.loc[idx].notna().sum()
        if non_null_values >= 2:
            if non_null_values == 3:
                final_df.loc[idx, 'column2'] = split_result.loc[idx, 0]
                final_df.loc[idx, 'column3'] = split_result.loc[idx, 1] + ' ' + split_result.loc[idx, 2]
            elif non_null_values == 2:
                final_df.loc[idx, 'column2'] = split_result.loc[idx, 0]
                final_df.loc[idx, 'column3'] = split_result.loc[idx, 1]
    if not filtered_df.empty:
        index_to_keep = filtered_df.index[0]
        final_df = final_df.iloc[: index_to_keep + 1]
    def is_date(string):
        try:
            pd.to_datetime(string, format="%Y-%m-%d", errors="raise")
            return True
        except Exception:
            return False
    final_df["column2"] = np.where(
        (~final_df["column1"].isna())
        & (~final_df["column1"].apply(is_date))
        & final_df["column2"].isna(),
        final_df["column1"].astype(str),
        np.where(
            (~final_df["column1"].isna()) & (~final_df["column1"].apply(is_date)),
            final_df["column1"].astype(str) + " " + final_df["column2"].astype(str),
            final_df["column2"],),)
    final_df["column1"] = np.where(
        (~final_df["column1"].isna()) & (~final_df["column1"].apply(is_date)),
        np.nan,
        final_df["column1"],)
    def split_column2(value):
        if pd.isna(value):
            return value, np.nan
        elif "ЗАРЛАГА" in value:
            return value.replace("ЗАРЛАГА", "").strip(), "ЗАРЛАГА"
        elif "ОРЛОГО" in value:
            return value.replace("ОРЛОГО", "").strip(), "ОРЛОГО"
        else:
            return value, np.nan
    final_df[["column2", "column5"]] = final_df["column2"].apply(
        lambda x: pd.Series(split_column2(x)))
    final_df = final_df.rename(
        columns={
            "column1": "column1",
            "column2": "column2",
            "column3": "column4",
            "column5": "column3",})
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
        "	ӨДРИЙН ҮЛДЭГДЭЛ"
        " НИЙТ",
        ]
    pattern = r"\b(?:{})\b".format("|".join(map(re.escape, values_to_drop)))
    final_df = final_df[~final_df["column6"].str.contains(pattern)]
    final_df = final_df[~final_df["column2"].str.contains("НИЙТ", na=False)]
    final_df.loc[final_df["column2"].str.contains("ЭЦСИЙН ҮЛДЭГДЭЛ", na=False), "column6"] = "ЭЦСИЙН ҮЛДЭГДЭЛ"
    final_df["column2"] = final_df["column2"].str.replace(" ЭЦСИЙН ҮЛДЭГДЭЛ", "", regex=False)
    filtered_row1 = final_df[final_df["column6"] == "ЭХНИЙ ҮЛДЭГДЭЛ"]
    filtered_row2 = final_df[final_df["column6"] == "ЭЦСИЙН ҮЛДЭГДЭЛ"]
    beginning_balance = (filtered_row1["column2"].iloc[0] if not filtered_row1.empty else None)
    ending_balance = (filtered_row2["column2"].iloc[0] if not filtered_row2.empty else None)
    final_df = final_df[final_df['column6'] != "ЭЦСИЙН ҮЛДЭГДЭЛ"]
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
        columns={"column1": "datetime_column",
                 "column2": "txn_amount",
                 "column3": "type_1",
                 "column6": "description",})
    replace_dict = {"ОРЛОГО": "Income", "ЗАРЛАГА": "Expense"}
    cleaned_df["type_1"] = cleaned_df["type_1"].replace(replace_dict)
    cleaned_df["datetime_column"] = pd.to_datetime(cleaned_df["datetime_column"], format="%Y-%m-%d")
    cleaned_df["datetime_column"] = cleaned_df["datetime_column"].dt.strftime("%Y-%m-%d %H:%M:%S")
    cleaned_df["txn_amount"] = (cleaned_df["txn_amount"].str.replace(",", "").astype(float))
    cleaned_df = cleaned_df.assign(balance=np.nan,
                                   transfer_account=np.nan,
                                   transfer_account_name=np.nan,
                                   branch_no=np.nan,)
    beginning_balance = float(beginning_balance.replace(",", ""))
    ending_balance = float(ending_balance.replace(",", ""))
    first_row_index = cleaned_df.index[0]
    type_1_first_row = cleaned_df.at[first_row_index, "type_1"]
    if type_1_first_row == "Expense":
        cleaned_df.at[first_row_index, "balance"] = (beginning_balance - cleaned_df.at[first_row_index, "txn_amount"])
    elif type_1_first_row == "Income":
        cleaned_df.at[first_row_index, "balance"] = (beginning_balance + cleaned_df.at[first_row_index, "txn_amount"])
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
    cleaned_df["transfer_account_name"] = cleaned_df["transfer_account_name"].astype(str)
    desired_columns = [
        "datetime_column",
        "branch_no",
        "transfer_account",
        "transfer_account_name",
        "description",
        "balance",
        "txn_amount",
        "type_1",]
    cleaned_df = cleaned_df[desired_columns]
    cleaned_df["new_transfer_account_name"] = cleaned_df["description"].apply(extract_transfer_account_name)
    cleaned_df["transfer_account_name"] = cleaned_df.apply(
        lambda row: (
            row["new_transfer_account_name"]
            if row["new_transfer_account_name"]
            else row["transfer_account_name"]
        ),
        axis=1,
        )
    cleaned_df.drop(columns=["new_transfer_account_name"], inplace=True)
    cleaned_df["transfer_account_name"] = cleaned_df["transfer_account_name"].str.upper()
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

    if df_constant_values.iloc[4, 1]:
        account_number = re.sub(r"\D", "", df_constant_values.iloc[4, 1])
        if not account_number:  # If no digits found, fallback to [4, 0]
            account_number = re.sub(r"\D", "", df_constant_values.iloc[4, 0])
    else:
        account_number = re.sub(r"\D", "", df_constant_values.iloc[4, 0])

    if not account_number:  # Final fallback if still empty
        account_number = "Unknown"

    if account_number == re.sub(r"\D", "", df_constant_values.iloc[4, 0]):
        user_name = df_constant_values.iloc[5, 0].replace("Харилцагчийн нэр: ", "").strip()
    else:
        user_name = (
            df_constant_values.iloc[5, 1]
            if df_constant_values.iloc[5, 1]
            else df_constant_values.iloc[4, 1]
        )

    name_parts = user_name.split(" ")
    if len(name_parts) > 2:
        first_name = user_name
        last_name = "Байгууллага"
    else:
        last_name, first_name = name_parts
    cleaned_df["user_account_no"] = account_number
    cleaned_df["last_name"] = last_name
    cleaned_df["first_name"] = first_name
    cleaned_df["bank_name"] = "ГОЛОМТ БАНК"
    cleaned_df["user_account_no"] = cleaned_df["user_account_no"].astype("int64")

    return cleaned_df
def golomt_convert_2(pdf_path):    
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
                area=(180.00, 0.00, 1200.00, 850.00),
                multiple_tables=True,
                silent=True,)
        else:
            df = tabula.read_pdf(
                pdf_path,
                pages=page_number,
                stream=True,
                encoding="utf-8",
                pandas_options={"header": None},
                area=(33.00, 0.00, 1200.00, 850.00),
                multiple_tables=True,
                silent=True,)
        if df is not None:
            for table in df:
                if not table.empty:
                    if not table.iloc[-1].astype(str).str.contains("ЭЦСИЙН ҮЛДЭГДЭЛ", na=False).any():
                      table = table.iloc[:-1]
                    dfs.append(table)
    final_df = pd.concat(dfs, ignore_index=True)
    final_df.rename(
        columns={i: f"column{i+1}" for i in range(len(final_df.columns))}, inplace=True)

    if final_df.shape[1] == 5:  # Check if final_df has exactly 5 columns
        # Concatenate 2nd and 3rd columns with a space, handling NaN values
        final_df["column2"] = final_df.apply(
            lambda row: (
                row["column2"] if pd.isna(row["column3"]) else
                row["column3"] if pd.isna(row["column2"]) else
                f"{row['column2']} {row['column3']}"
            ),
            axis=1
        )

        # Concatenate 4th and 5th columns with a space, handling NaN values
        final_df["column3"] = final_df.apply(
            lambda row: (
                row["column4"] if pd.isna(row["column5"]) else
                row["column5"] if pd.isna(row["column4"]) else
                f"{row['column4']} {row['column5']}"
            ),
            axis=1
        )

        # Drop the 4th and 5th columns as they are now merged into column3
        final_df.drop(["column4", "column5"], axis=1, inplace=True)

    if final_df.iloc[-11:][['column2', 'column3']].isna().all().all():
        final_df = final_df.iloc[:-11]
    final_df['column1'] = final_df['column1'].astype(str).str.replace('.', '-', regex=False).replace('nan', np.nan)
    def is_date(value):
        """
        Checks if a value is a valid date in 'YYYY-MM-DD' or 'YYYY.MM.DD' format.
        """
        if pd.isna(value):  # Handle NaN values
            return False
        try:
            # Strip extra whitespace
            value = value.strip()
            # Attempt to parse as 'YYYY-MM-DD'
            pd.to_datetime(value, format='%Y-%m-%d', errors='raise')
            return True
        except:
            try:
                # Attempt to parse as 'YYYY.MM.DD'
                pd.to_datetime(value, format='%Y.%m.%d', errors='raise')
                return True
            except:
                return False


    # Initialize a list to store indices of rows to shift
    rows_to_shift = []

    # Loop through each row of the DataFrame to identify rows to shift
    for idx in range(len(final_df)):

        # Check if 'column1' is neither a valid date nor NaN
        if (
            not is_date(final_df.loc[idx, 'column1'])  # 'column1' is not a valid date
            and not pd.isna(final_df.loc[idx, 'column1'])  # 'column1' is not NaN
        ):
            rows_to_shift.append(idx)  # Mark the current row for shifting

            # Check the next row's 'column1' value
            if idx + 1 < len(final_df) and (
                not is_date(final_df.loc[idx + 1, 'column1']) or pd.isna(final_df.loc[idx + 1, 'column1'])
            ):
                rows_to_shift.append(idx + 1)  # Mark the next row for shifting if needed

    # Perform the row shifts based on the identified indices
    for idx in sorted(set(rows_to_shift)):
        # Ensure the current row has valid values in 'column1' or 'column2' to shift
        if (
            not pd.isna(final_df.loc[idx, 'column1'])  # 'column1' is not NaN
            or not pd.isna(final_df.loc[idx, 'column2'])  # 'column2' is not NaN
        ):
            final_df.loc[idx, 'column3'] = final_df.loc[idx, 'column2']  # Shift 'column2' to 'column3'
            final_df.loc[idx, 'column2'] = final_df.loc[idx, 'column1']  # Shift 'column1' to 'column2'
            final_df.loc[idx, 'column1'] = np.nan  # Set 'column1' to NaN after shifting


    final_df = final_df[final_df['column2'] != "ӨДРИЙН ҮЛДЭГДЭЛ"]
    filtered_df = final_df[
        (final_df["column1"].astype(str).str.contains("ЭЦСИЙН ҮЛДЭГДЭЛ", na=False)) |
        (final_df["column3"] == "ЭЦСИЙН ҮЛДЭГДЭЛ") |
        (final_df["column2"] == "ЭЦСИЙН ҮЛДЭГДЭЛ")
    ]
    last_6_rows = final_df.iloc[-6:]
    split_result = last_6_rows['column2'].str.rsplit(' ', n=2, expand=True)

    for idx in last_6_rows.index:
        non_null_values = split_result.loc[idx].notna().sum()
        if non_null_values >= 2:
            if non_null_values == 3:
                final_df.loc[idx, 'column2'] = split_result.loc[idx, 0]
                final_df.loc[idx, 'column3'] = split_result.loc[idx, 1] + ' ' + split_result.loc[idx, 2]
            elif non_null_values == 2:
                final_df.loc[idx, 'column2'] = split_result.loc[idx, 0]
                final_df.loc[idx, 'column3'] = split_result.loc[idx, 1]
    if not filtered_df.empty:
        index_to_keep = filtered_df.index[0]
        final_df = final_df.iloc[: index_to_keep + 1]    
    def is_date(string):
        try:
            pd.to_datetime(string, format="%Y-%m-%d", errors="raise")
            return True
        except Exception:
            return False
    final_df["column2"] = np.where(
        (~final_df["column1"].isna())
        & (~final_df["column1"].apply(is_date))
        & final_df["column2"].isna(),
        final_df["column1"].astype(str),
        np.where(
            (~final_df["column1"].isna()) & (~final_df["column1"].apply(is_date)),
            final_df["column1"].astype(str) + " " + final_df["column2"].astype(str),
            final_df["column2"],),)
    final_df["column1"] = np.where(
        (~final_df["column1"].isna()) & (~final_df["column1"].apply(is_date)),
        np.nan,
        final_df["column1"],)
    final_df["column2"] = np.where(
        (~final_df["column1"].isna())
        & (~final_df["column1"].apply(is_date))
        & final_df["column2"].isna(),
        final_df["column1"].astype(str),
        np.where(
            (~final_df["column1"].isna()) & (~final_df["column1"].apply(is_date)),
            final_df["column1"].astype(str) + " " + final_df["column2"].astype(str),
            final_df["column2"],),)
    final_df["column1"] = np.where(
        (~final_df["column1"].isna()) & (~final_df["column1"].apply(is_date)),
        np.nan,
        final_df["column1"],)
    def split_column2(value):
        if pd.isna(value):
            return value, np.nan
        elif "ЗАРЛАГА" in value:
            return value.replace("ЗАРЛАГА", "").strip(), "ЗАРЛАГА"
        elif "ОРЛОГО" in value:
            return value.replace("ОРЛОГО", "").strip(), "ОРЛОГО"
        else:
            return value, np.nan
    final_df[["column2", "column5"]] = final_df["column2"].apply(
        lambda x: pd.Series(split_column2(x)))
    final_df = final_df.rename(
        columns={
            "column1": "column1",
            "column2": "column2",
            "column3": "column4",
            "column5": "column3",})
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
        "	ӨДРИЙН ҮЛДЭГДЭЛ"
        " НИЙТ",
        ]
    pattern = r"\b(?:{})\b".format("|".join(map(re.escape, values_to_drop)))
    final_df = final_df[~final_df["column6"].str.contains(pattern)]
    final_df = final_df[~final_df["column2"].str.contains("НИЙТ", na=False)]
    final_df.loc[final_df["column2"].str.contains("ЭЦСИЙН ҮЛДЭГДЭЛ", na=False), "column6"] = "ЭЦСИЙН ҮЛДЭГДЭЛ"
    final_df["column2"] = final_df["column2"].str.replace(" ЭЦСИЙН ҮЛДЭГДЭЛ", "", regex=False)
    filtered_row1 = final_df[final_df["column6"] == "ЭХНИЙ ҮЛДЭГДЭЛ"]
    filtered_row2 = final_df[final_df["column6"] == "ЭЦСИЙН ҮЛДЭГДЭЛ"]
    beginning_balance = (filtered_row1["column2"].iloc[0] if not filtered_row1.empty else None)
    ending_balance = (filtered_row2["column2"].iloc[0] if not filtered_row2.empty else None)
    final_df = final_df[final_df['column6'] != "ЭЦСИЙН ҮЛДЭГДЭЛ"]

    final_df = final_df.drop(final_df.index[0])
    if not final_df.iloc[-1].astype(str).str.contains("ЭЦСИЙН ҮЛДЭГДЭЛ", na=False).any():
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
        columns={"column1": "datetime_column",
                 "column2": "txn_amount",
                 "column3": "type_1",
                 "column6": "description",})
    replace_dict = {"ОРЛОГО": "Income", "ЗАРЛАГА": "Expense"}
    cleaned_df["type_1"] = cleaned_df["type_1"].replace(replace_dict)
    cleaned_df["datetime_column"] = pd.to_datetime(cleaned_df["datetime_column"], format="%Y-%m-%d")
    cleaned_df["datetime_column"] = cleaned_df["datetime_column"].dt.strftime("%Y-%m-%d %H:%M:%S")
    cleaned_df["txn_amount"] = (cleaned_df["txn_amount"].str.replace(",", "").astype(float))
    cleaned_df = cleaned_df.assign(balance=np.nan,
                                   transfer_account=np.nan,
                                   transfer_account_name=np.nan,
                                   branch_no=np.nan,)
    beginning_balance = float(beginning_balance.replace(",", ""))
    ending_balance = float(ending_balance.replace(",", ""))
    first_row_index = cleaned_df.index[0]
    type_1_first_row = cleaned_df.at[first_row_index, "type_1"]
    if type_1_first_row == "Expense":
        cleaned_df.at[first_row_index, "balance"] = (beginning_balance - cleaned_df.at[first_row_index, "txn_amount"])
    elif type_1_first_row == "Income":
        cleaned_df.at[first_row_index, "balance"] = (beginning_balance + cleaned_df.at[first_row_index, "txn_amount"])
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
    cleaned_df["transfer_account_name"] = cleaned_df["transfer_account_name"].astype(str)
    desired_columns = [
        "datetime_column",
        "branch_no",
        "transfer_account",
        "transfer_account_name",
        "description",
        "balance",
        "txn_amount",
        "type_1",]
    cleaned_df = cleaned_df[desired_columns]
    cleaned_df["new_transfer_account_name"] = cleaned_df["description"].apply(extract_transfer_account_name)
    cleaned_df["transfer_account_name"] = cleaned_df.apply(
        lambda row: (
            row["new_transfer_account_name"]
            if row["new_transfer_account_name"]
            else row["transfer_account_name"]
        ),
        axis=1,
        )
    cleaned_df.drop(columns=["new_transfer_account_name"], inplace=True)
    cleaned_df["transfer_account_name"] = cleaned_df["transfer_account_name"].str.upper()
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

    if df_constant_values.iloc[4, 1]:
        account_number = re.sub(r"\D", "", df_constant_values.iloc[4, 1])
        if not account_number:  # If no digits found, fallback to [4, 0]
            account_number = re.sub(r"\D", "", df_constant_values.iloc[4, 0])
    else:
        account_number = re.sub(r"\D", "", df_constant_values.iloc[4, 0])

    if not account_number:  # Final fallback if still empty
        account_number = "Unknown"

    if account_number == re.sub(r"\D", "", df_constant_values.iloc[4, 0]):
        user_name = df_constant_values.iloc[5, 0].replace("Харилцагчийн нэр: ", "").strip()
    else:
        user_name = (
            df_constant_values.iloc[5, 1]
            if df_constant_values.iloc[5, 1]
            else df_constant_values.iloc[4, 1]
        )

    name_parts = user_name.split(" ")
    if len(name_parts) > 2:
        first_name = user_name
        last_name = "Байгууллага"
    else:
        last_name, first_name = name_parts
    cleaned_df["user_account_no"] = account_number
    cleaned_df["last_name"] = last_name
    cleaned_df["first_name"] = first_name
    cleaned_df["bank_name"] = "ГОЛОМТ БАНК"
    cleaned_df["user_account_no"] = cleaned_df["user_account_no"].astype("int64")
    return cleaned_df
def golomt_convert(pdf):
    try:
        result = golomt_convert_1(pdf)
    except Exception as e:
        print(f"Error encountered while processing with golomt_convert_1: {e}")
        print("Trying with golomt_convert_2...")
        try:
            result = golomt_convert_2(pdf)
        except Exception as e:
            print(f"Error encountered while processing with golomt_convert_2: {e}")
            result = None
    return result
