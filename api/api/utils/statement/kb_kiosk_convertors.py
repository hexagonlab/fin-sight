import re

import numpy as np
import pandas as pd
import tabula
import pdfplumber
import logging

from api.utils.statement.helper import (
    count_pdf_pages,
    safe_convert_datetime,
    safe_convert_float,
    safe_convert_int,
)

logger = logging.getLogger(__name__)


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
    df1[["column1_1", "column1_2"]] = df1["column1"].str.split(" ", n=1, expand=True)
    df1["column1_2"] = df1["column1_2"].apply(safe_convert_datetime)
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
    logger.debug("cleaned renamed expense %s", cleaned_df["expense"])
    logger.debug("cleaned renamed income %s", cleaned_df["income"])
    logger.debug("cleaned renamed balance %s", cleaned_df["balance"])
    cleaned_df["datetime_column"] = cleaned_df["datetime_column"].apply(
        lambda x: safe_convert_datetime(x)
    )

    cleaned_df["branch_no"] = cleaned_df["branch_no"].fillna(0)
    logger.info("starting to convert branch_no")
    cleaned_df["branch_no"] = cleaned_df["branch_no"].apply(
        lambda x: safe_convert_int(x)
    )

    cleaned_df["transfer_account"] = cleaned_df["transfer_account"].fillna("0")
    cleaned_df["income"] = cleaned_df["income"].replace("", "0")
    cleaned_df["expense"] = cleaned_df["expense"].replace("", "0")
    logger.info("starting to convert income")
    cleaned_df["income"] = cleaned_df["income"].apply(lambda x: safe_convert_float(x))
    logger.info("starting to convert balance")
    cleaned_df["balance"] = cleaned_df["balance"].apply(safe_convert_float)
    if cleaned_df.size > 0:
        logger.debug(
            "after safe convert cleaned renamed balance %s", cleaned_df["balance"]
        )
    logger.info("starting to convert expense")
    cleaned_df["expense"] = cleaned_df["expense"].apply(safe_convert_float)
    if cleaned_df.size > 0:
        logger.debug(
            "after safe convert cleaned renamed expense %s", cleaned_df["expense"]
        )
        logger.debug(
            "after safe convert cleaned renamed income %s", cleaned_df["income"]
        )
    cleaned_df["income"] = cleaned_df["income"].fillna(0.0)
    cleaned_df["expense"] = cleaned_df["expense"].fillna(0.0)
    logger.info("starting to convert transfer account")
    cleaned_df["transfer_account"] = cleaned_df["transfer_account"].apply(
        safe_convert_int
    )

    cleaned_df["txn_amount"] = cleaned_df["income"] + cleaned_df["expense"]
    cleaned_df["type_1"] = np.where(cleaned_df["txn_amount"] <= 0, "Expense", "Income")
    cleaned_df["txn_amount"] = cleaned_df["txn_amount"].apply(
        lambda x: x if x > 0 else x * -1
    )
    cleaned_df["type_1"] = np.where(
        cleaned_df["txn_amount"] == 0, "Error", cleaned_df["type_1"]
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
        lambda x: safe_convert_datetime(x)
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
        lambda x: safe_convert_int(x)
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
    columns = [13, 40, 80, 105, 142, 200, 222, 370, 420, 470, 525]
    column_names = ["Col1", "Col2", "Col3", "Col4", "Col5",
                    "Col6", "Col7", "Col8", "Col9", "Col10"]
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

            for y, row_chars in sorted(rows.items()):
                row_data = []
                for i in range(len(columns) - 1):
                    x_start = columns[i]
                    x_end = columns[i + 1]

                    cell_text = ""
                    for char in row_chars:
                        if x_start <= char["x0"] < x_end:
                            cell_text += char["text"]
                    row_data.append(cell_text.strip())

                all_data.append(row_data)

    df = pd.DataFrame(all_data, columns=column_names)
    df.rename(columns={
        'Col1': 'no',
        'Col2': 'datetime_column_date_day',
        'Col3': 'branch_no',
        'Col4': 'jounal_no',
        'Col5': 'transfer_account',
        'Col6': 'datetime_column_date_time',
        'Col7': 'description',
        'Col8': 'income',
        'Col9': 'expense',
        'Col10': 'balance'}, inplace=True)
    df = df.loc[df['no'].str.contains('Эхний').idxmax() + 1:]
    df = df.loc[:df[df['no'].str.contains('Нийт')].index[0] - 1]
    df = df[~df['no'].str.contains('Банк', na=False)]
    df['no'] = df['no'].replace(r'^\s*$', np.nan, regex=True)

    def combine_rows(df):
        result = []
        i = 0
        while i < len(df):
            row = df.iloc[i]
            if pd.notna(row['no']):
                result.append(row)
                i += 1
            else:
                if i + 2 < len(df) and pd.isna(df.iloc[i + 2]['no']):
                    combined_description = []
                    for j in range(3):
                        current_desc = df.iloc[i + j]['description']
                        if pd.notna(current_desc):
                            combined_description.append(current_desc)
                    combined_description = ' '.join(combined_description).strip()
                    modified_row = df.iloc[i + 1].copy()
                    modified_row['description'] = combined_description
                    result.append(modified_row)
                    i += 3
                else:
                    result.append(row)
                    i += 1
        return pd.DataFrame(result)
    df = combine_rows(df)

    def append_description_to_above_row(df):
        result = []
        previous_row = None

        for index, row in df.iterrows():
            if pd.notna(row['no']):
                previous_row = row
                result.append(row)
            else:
                if previous_row is not None and pd.notna(row['description']):
                    if pd.notna(previous_row['description']):
                        previous_row['description'] += " " + row['description']
                    else:
                        previous_row['description'] = row['description']
        return pd.DataFrame(result)

    df = append_description_to_above_row(df)
    def standardize_date(date_str):
        try:
            dt = parser.parse(date_str)
            return dt.strftime('%Y/%m/%d %H:%M')
        except ValueError:
            return None
    def convert_dates_in_df(df, column_name):
        df[column_name] = df[column_name].apply(standardize_date)
        return df

    df["datetime_column"] = (df["datetime_column_date_day"] + " " + df["datetime_column_date_time"])
    df = convert_dates_in_df(df, 'datetime_column')
    df['no'] = pd.to_numeric(df['no'], errors='coerce')
    total_transaction = df['no'].max()
    df.drop(columns=["datetime_column_date_day", "datetime_column_date_time", "no"], inplace=True)
    df["branch_no"] = df["branch_no"].astype(int)
    df["transfer_account"].fillna(0, inplace=True)
    def expense_income_numeric(column):
        numeric_column = pd.to_numeric(column.str.strip().replace(',', '', regex=True), errors='coerce')
        return numeric_column.fillna(0)
    df['income'] = expense_income_numeric(df['income'])
    df['expense'] = expense_income_numeric(df['expense'])
    df['balance'] = expense_income_numeric(df['balance'])
    df["transfer_account"] = df["transfer_account"].str.strip().replace("", "0", regex=True)
    df["transfer_account"] = df["transfer_account"].replace(",", "", regex=True)
    df["transfer_account"] = pd.to_numeric(df["transfer_account"], errors="coerce").fillna(0).astype(int)
    df["txn_amount"] = df["income"] + df["expense"]
    df["type_1"] = np.where(df["txn_amount"] <= 0, "Expense", "Income")
    df["txn_amount"] = df["txn_amount"].apply(
        lambda x: x if x > 0 else x * -1)
    df["transfer_account_name"] = np.nan
    df["transfer_account_name"] = df["transfer_account_name"].astype(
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

    columns2 = [12, 80, 185]
    column_names2 = ["Col1", "Col2"]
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
    constant_values_df = constant_values_df.replace('', pd.NA).dropna(how='all')
    account_number = constant_values_df.iloc[3, 1]
    #currency = "MNT" if "MNT" in account_number else "MNT БУС"
    account_number = account_number.replace(" (MNT)", "")
    account_number = account_number[-12:]
    user_name = constant_values_df.iloc[0, 1]
    name_parts = user_name.split(" ")
    if len(name_parts) > 2:
        last_name, first_name = user_name, "Байгууллага"
    else:
        last_name, first_name = name_parts
    df["user_account_no"] = account_number
    df["last_name"] = last_name
    df["first_name"] = first_name
    df["bank_name"] = "ХААН БАНК"
    df["user_account_no"] = df["user_account_no"].astype("int64")
    return df
