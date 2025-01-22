import re
import numpy as np
import pandas as pd
import pdfplumber
import tabula
import logging

from api.utils.statement.helper import count_pdf_pages, extract_transfer_account_name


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
                                )
                            else:
                                temp_row[col] = row[col]
        result.append(temp_row)
        return pd.DataFrame(result)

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
                area=(195.00, 0.00, 1200.00, 820.00),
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
                    area=(80.00, 0.00, 1200.00, 820.00),
                    multiple_tables=True,
                    silent=True,
                )
                if len(df) > 0:
                    df[0] = df[0].iloc[:-3]
            elif page_number <= number_of_pages:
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
        if df is not None:
            dfs.extend(df)
    final_df = pd.concat(dfs, ignore_index=True)
    final_df.rename(
        columns={i: f"column{i+1}" for i in range(len(final_df.columns))}, inplace=True
    )
    if number_of_pages == 1:
        final_df = final_df.iloc[:-3]
    cleaned_df = combine_rows(final_df)
    cleaned_df = cleaned_df.loc[~cleaned_df["column2"].str.contains("Эцсийн үлдэгдэл", na=False)]
    mask_column5 = cleaned_df["column6"].isna() & cleaned_df["column5"].notna()
    cleaned_df.loc[mask_column5, "column6"] = cleaned_df.loc[mask_column5, "column5"]
    cleaned_df.loc[mask_column5, "column5"] = np.nan
    cleaned_df["column5"] = cleaned_df["column5"].fillna(0)
    cleaned_df["column6"] = cleaned_df["column6"].fillna(0)
    cleaned_df["column7"] = cleaned_df["column7"].fillna(0)
    columns_to_fillna = ["column5", "column6", "column7"]
    cleaned_df[columns_to_fillna] = cleaned_df[columns_to_fillna].replace("-", "0")
    cleaned_df["column6"] = cleaned_df["column6"].str.replace("- ", "").str.strip()
    cleaned_df["column8"] = np.nan


    def shift_columns(row):
        if pd.notna(row["column5"]) and isinstance(row["column5"], str) and row["column5"][:2].isalpha() and row["column5"][2:].isdigit() and len(row["column5"]) == 9:
            row["column3"] = row["column4"]
            row["column4"] = row["column5"]
            row["column5"] = row["column6"]
            row["column6"] = row["column7"]
            row["column7"] = row["column8"]
            row["column8"] = np.nan  
        return row

    cleaned_df = cleaned_df.apply(shift_columns, axis=1)
    def split_and_shift(row):
        columns = ["column5", "column6", "column7", "column8"]  
        for i in range(len(columns) - 1):  
            current_col = columns[i]
            next_col = columns[i + 1]
            if isinstance(row[current_col], str) and " " in row[current_col]:
                parts = row[current_col].split(" ", 1)  
                row[current_col] = parts[0]  
              
                if pd.notna(row[next_col]):  
                    row[next_col] = f"{parts[1]} {row[next_col]}"
                else:
                    row[next_col] = parts[1]
        return row

    cleaned_df = cleaned_df.apply(split_and_shift, axis=1)
    cleaned_df[columns_to_fillna] = cleaned_df[columns_to_fillna].replace("-", "0")
    cleaned_df["column5"] = cleaned_df["column5"].str.replace(",", "").astype(float)
    cleaned_df["column7"] = cleaned_df["column7"].str.replace(",", "").astype(float)
    cleaned_df["column6"] = (
        cleaned_df["column6"].str.replace("-", "").str.replace(",", "").astype(float)
    )
    cleaned_df["column5"] = cleaned_df["column5"].fillna(0)
    cleaned_df["transfer_account"] = cleaned_df["column3"].astype(str).apply(
        lambda x: (
            re.search(r"БАНК-(\d+)", x).group(1) if "БАНК-" in x and re.search(r"БАНК-(\d+)", x) 
            else (re.search(r"ТӨРИЙН САН-(\d+)", x).group(1) if "ТӨРИЙН САН-" in x and re.search(r"ТӨРИЙН САН-(\d+)", x) 
            else "")
        )
    )

    cleaned_df["transfer_account_name"] = cleaned_df.apply(
        lambda row: (
            " ".join(str(row["column3"]).split()[:2])
            if "БАНК-" in str(row["column3"]) or "ТӨРИЙН САН-" in str(row["column3"])
            else ""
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
    cleaned_df["datetime_column"] = cleaned_df["datetime_column"].dt.strftime(
        "%Y-%m-%d %H:%M:%S"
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
    cleaned_df["transfer_account_name"] = cleaned_df["transfer_account_name"].apply(
        lambda x: str(x).upper() if pd.notna(x) else x
    )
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
    cleaned_df["user_account_no"] = cleaned_df["user_account_no"].astype("int64")

    return cleaned_df


def xac_ib_org_convert(pdf_path):
    table_settings = {"vertical_strategy": "lines", "horizontal_strategy": "lines"}
    all_rows = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables(table_settings)
            for table in tables:
                all_rows.extend(table)
    df = pd.DataFrame(all_rows)
    df.columns = df.iloc[0]
    df = df[1:].reset_index(drop=True)
    df = df.iloc[1:-1].reset_index(drop=True)
    df.rename(
        columns={
            "Огноо": "datetime_column_date",
            "Гүйлгээний дугаар": "journal_no",
            "Гүйлгээний утга": "description",
            "Хаанаас хаашаа": "where_to_where",
            "Орлого": "income",
            "Зарлага": "expense",
            "Үлдэгдэл": "balance",
            "Цаг": "datetime_column_time",
            "Байршил": "branch_no",
            "Дансны\nнэр": "transfer_account_name",
            "Банкны\nнэр": "transfer_account_bank",
            "Харьцсан\nданс": "transfer_account",
            "Дансны нэр": "transfer_account_name",
            "Банкны нэр": "transfer_account_bank",
            "Ханш": "currency",
        },
        inplace=True,
    )
    df = df.drop(df.index[-1])
    df["datetime_column"] = pd.to_datetime(
        df["datetime_column_date"], errors="coerce", infer_datetime_format=True
    )
    df["datetime_column"] = df["datetime_column"].dt.strftime("%Y/%m/%d %H:%M")
    df["datetime_column"] = pd.to_datetime(
        df["datetime_column"], format="%Y/%m/%d %H:%M"
    )
    df.drop(["datetime_column_date"], axis=1, inplace=True)
    df["balance"] = (
        df["balance"].apply(lambda x: str(x).replace(",", "")).astype("float32")
    )
    df.rename(
        columns={
            "Огноо": "datetime_column_date",
            "Гүйлгээний дугаар": "journal_no",
            "Гүйлгээний утга": "description",
            "Хаанаас хаашаа": "where_to_where",
            "Орлого": "income",
            "Зарлага": "expense",
            "Үлдэгдэл": "balance",
            "Цаг": "datetime_column_time",
            "Байршил": "branch_no",
            "Дансны\nнэр": "transfer_account_name",
            "Банкны\nнэр": "transfer_account_bank",
            "Харьцсан\nданс": "transfer_account",
            "Дансны нэр": "transfer_account_name",
            "Банкны нэр": "transfer_account_bank",
            "Ханш": "currency",
        },
        inplace=True,
    )
    df = df.drop(df.index[-1])
    df["income"] = (
        df["income"]
        .replace("-", "0")
        .apply(lambda x: str(x).split(" ")[0].replace(",", ""))
        .astype("float32")
    )
    df["expense"] = (
        df["expense"]
        .replace("-", "0")
        .apply(lambda x: str(x).split(" ")[0].replace(",", ""))
        .astype("float32")
    )
    df["type_1"] = np.where(
        df["income"] == 0, "Expense", np.where(df["expense"] == 0, "Income", "Income")
    )
    df["txn_amount"] = df["income"] + df["expense"]
    pattern = r"-([\d]+)\s([^\d]+)"
    df[["transfer_account", "transfer_account_name"]] = df[
        "where_to_where"
    ].str.extract(pattern)
    df[["transfer_account", "transfer_account_name"]] = df[
        ["transfer_account", "transfer_account_name"]
    ].fillna("")
    df = df.replace("\n", " ", regex=True)
    df["branch_no"] = df["where_to_where"].str.split(" - ", n=1).str[0]
    df["transfer_account_bank"] = ""
    columns_to_drop = ["income", "expense", "journal_no", "where_to_where"]
    df.drop(columns=columns_to_drop, inplace=True)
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
    df["txn_amount"] = df["txn_amount"].astype("float64")
    df["transfer_account"] = df["transfer_account"].replace("", "0").astype(int)
    df["transfer_account_name"] = df["transfer_account_name"].str.upper()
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
    user_name = df_constant_values.iloc[3, 0]
    user_name = user_name.replace("Данс эзэмшигчийн нэр: ", "")
    name_parts = user_name.split(" ")
    if len(pdf_path) > 2:
        first_name = user_name
        last_name = "Байгууллага"
    else:
        first_name, last_name = name_parts
    account_number = df_constant_values.iloc[1, 0]
    account_number = account_number.replace("Дансны дугаар: ", "")
    if " MNT" in account_number:
        account_number = account_number.replace(" MNT", "")
        account_number = account_number[-12:]
    else:
        account_number = account_number[-12:]
    df["user_account_no"] = account_number
    df["last_name"] = last_name
    df["first_name"] = first_name
    df["bank_name"] = "ХАС БАНК"
    df["user_account_no"] = df["user_account_no"].astype("int64")
    return df

def xac_process_pdf(pdf):
    try:
        result = xac_ib_convert(pdf)
    except Exception as e:
        logging.error(f"Error encountered while processing with xac_ib_convert: {e}")
        logging.info("Trying with xac_ib_org_convert...")
        try:
            result = xac_ib_org_convert(pdf)
        except Exception as e:
            logging.error(f"Error encountered while processing with xac_ib_org_convert: {e}")
            result = None
    return result
