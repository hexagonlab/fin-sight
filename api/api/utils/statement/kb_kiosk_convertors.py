import re

import numpy as np
import pandas as pd
import tabula
import pdfplumber

from api.utils.statement.helper import count_pdf_pages


#same helper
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
#same helper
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
#new helper
def safe_convert_int(df, col_name):
    rows_to_drop = []
    converted_values = []
    for idx, val in df[col_name].items():
        try:
            if pd.isna(val):
                converted_values.append(0)
            else:
                converted_values.append(int(val))
        except:
            rows_to_drop.append(idx)
            converted_values.append(None)
    df[col_name] = converted_values
    if rows_to_drop:
        df.drop(rows_to_drop, inplace=True)
    df.reset_index(drop=True, inplace=True)
    return df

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
    final_df.rename(columns={i: f"column{i+1}" for i in range(len(final_df.columns))}, inplace=True)
    delete_niit_dun_row = final_df[final_df["column1"] == "Нийт дүн"].index
    if not delete_niit_dun_row.empty:
        delete_niit_dun_row = delete_niit_dun_row[0]
        delete_rows_after_niit_dun = final_df.iloc[:delete_niit_dun_row].reset_index(drop=True)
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
    df1["column1_2"] = pd.to_datetime(df1["column1_2"], errors="coerce", infer_datetime_format=True)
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
                    str(input_table.loc[i - 1, "column5"]) +
                    str(input_table.loc[i, "column5"]) +
                    str(input_table.loc[i + 1, "column5"])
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
                    str(input_table.loc[i - 1, "column6"]) +
                    str(input_table.loc[i, "column6"]) +
                    str(input_table.loc[i + 1, "column6"])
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
                    str(input_table.loc[i - 1, "column7"]) +
                    str(input_table.loc[i, "column7"]) +
                    str(input_table.loc[i + 1, "column7"])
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
    cleaned_df["datetime_column"] = pd.to_datetime(cleaned_df["column1_2"] + " " + cleaned_df["column5"], format="%Y-%m-%d %H:%M", errors="coerce")
    cleaned_df.drop(columns=["column1_2", "column5", "column1_1", "column3"], inplace=True)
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
    cleaned_df = safe_convert_datetime(cleaned_df, "datetime_column", "%Y-%m-%d %H:%M:%S")
    if cleaned_df.empty:
        return cleaned_df
    cleaned_df["branch_no"] = cleaned_df["branch_no"].fillna(0)
    cleaned_df = safe_convert_int(cleaned_df, "branch_no")
    if cleaned_df.empty:
        return cleaned_df
    cleaned_df["transfer_account"] = cleaned_df["transfer_account"].fillna("0")
    cleaned_df["income"] = cleaned_df["income"].replace("", "0")
    cleaned_df["expense"] = cleaned_df["expense"].replace("", "0")
    cleaned_df = safe_convert_float(cleaned_df, "income")
    if cleaned_df.empty:
        return cleaned_df
    cleaned_df = safe_convert_float(cleaned_df, "expense")
    if cleaned_df.empty:
        return cleaned_df
    cleaned_df = safe_convert_float(cleaned_df, "balance")
    if cleaned_df.empty:
        return cleaned_df
    cleaned_df["income"].fillna(0, inplace=True)
    cleaned_df["expense"].fillna(0, inplace=True)
    cleaned_df = safe_convert_int(cleaned_df, "transfer_account")
    if cleaned_df.empty:
        return cleaned_df
    cleaned_df["txn_amount"] = cleaned_df["income"] + cleaned_df["expense"]
    cleaned_df["type_1"] = np.where(cleaned_df["txn_amount"] <= 0, "Expense", "Income")
    cleaned_df["txn_amount"] = cleaned_df["txn_amount"].apply(lambda x: x if x > 0 else x * -1)
    columns_to_drop = ["column11", "income", "expense"]
    for col in columns_to_drop:
        if col in cleaned_df.columns:
            cleaned_df.drop(columns=[col], inplace=True)
    cleaned_df["transfer_account_name"] = np.nan
    cleaned_df["transfer_account_name"] = cleaned_df["transfer_account_name"].astype(str)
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
    cleaned_df = safe_convert_datetime(cleaned_df, "datetime_column", "%Y-%m-%d %H:%M:%S")
    if cleaned_df.empty:
        return cleaned_df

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
        *cleaned_df.apply(lambda row: update_transfer_account_and_description(row["description"], row["transfer_account"]), axis=1)
    )
    cleaned_df["transfer_account"] = cleaned_df["transfer_account"].astype(str)
    cleaned_df["transfer_account_new"] = cleaned_df["description"].apply(process_description)
    cleaned_df["transfer_account"] = cleaned_df.apply(
        lambda x: x["transfer_account_new"] if x["transfer_account_new"] else x["transfer_account"],
        axis=1,
    )
    cleaned_df["description"] = cleaned_df.apply(
        lambda x: re.sub(r"(?<=\s)\d{10}(?=\s)|(?<=\s)\d{12}(?=\s)", "", x["description"]).strip()
        if x["transfer_account_new"]
        else x["description"],
        axis=1,
    )
    cleaned_df.drop(columns=["transfer_account_new"], inplace=True)
    cleaned_df = safe_convert_int(cleaned_df, "transfer_account")
    if cleaned_df.empty:
        return cleaned_df
    cleaned_df["new_transfer_account_name"] = cleaned_df["description"].apply(extract_transfer_account_name)
    cleaned_df["transfer_account_name"] = cleaned_df.apply(
        lambda row: row["new_transfer_account_name"] if row["new_transfer_account_name"] else row["transfer_account_name"],
        axis=1,
    )
    cleaned_df["description"] = cleaned_df["description"].apply(
        lambda desc: desc.replace("ХААНААС: ", "") if "ХААНААС: " in desc else desc
    )
    cleaned_df.drop(columns=["new_transfer_account_name"], inplace=True)
    cleaned_df["transfer_account_name"] = cleaned_df["transfer_account_name"].str.upper()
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
    try:
        cleaned_df["user_account_no"] = cleaned_df["user_account_no"].astype("int64")
    except:
        pass
    return cleaned_df
