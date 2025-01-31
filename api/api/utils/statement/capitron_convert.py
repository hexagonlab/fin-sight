import re

import numpy as np
import pandas as pd
import pdfplumber
import tabula


def capitron_convert(pdf_path):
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
    df.rename(
        columns={
            "Огноо": "datetime_column_date",
            "Гүйлгээний дугаар": "journal_no",
            "Гүйлгээний утга": "description",
            "Хаанаас хаашаа": "where_to_where",
            "Орлого": "income",
            "Зарлага": "expense",
            "Үлдэгдэл": "balance",
            "№": "iluu",
            "Теллер": "branch_no_1",
            "Гүйлгээний\nбайршил": "branch_no_2",
            "Харьцсан\nдансны нэр": "transfer_account_name",
            "Банкны\nнэр": "transfer_account_bank",
            "Харьцсан данс / Нэр": "transfer_account",
            "Дансны нэр": "transfer_account_name",
            "Банкны нэр": "transfer_account_bank",
            "Ханш": "currency",
        },
        inplace=True,
    )
    df["datetime_column_date"].replace("", np.nan, inplace=True)

    def combine_rows(df):
        result = []
        temp_row = None
        for index, row in df.iterrows():
            if pd.notna(row["datetime_column_date"]):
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

    df = combine_rows(df)
    df = df.replace("\n", " ", regex=True)
    df = df[df["datetime_column_date"] != "Огноо"]
    df["datetime_column"] = pd.to_datetime(
        df["datetime_column_date"], errors="coerce", infer_datetime_format=True
    )
    df["datetime_column"] = df["datetime_column"].dt.strftime("%Y/%m/%d %H:%M")
    df["datetime_column"] = pd.to_datetime(
        df["datetime_column"], format="%Y/%m/%d %H:%M"
    )
    df.drop(["datetime_column_date"], axis=1, inplace=True)
    df["income"] = (
        df["income"]
        .replace("-", "0")
        .apply(lambda x: str(x).split(" ")[0].replace(",", "").strip())
        .replace("", "0")
        .astype("float32")
    )

    df["expense"] = (
        df["expense"]
        .replace("-", "0")
        .apply(lambda x: str(x).split(" ")[0].replace(",", "").strip())
        .replace("", "0")
        .astype("float32")
    )

    df["balance"] = (
        df["balance"]
        .apply(lambda x: str(x).replace(",", "").strip())
        .replace("", "0")
        .astype("float32")
    )
    df["type_1"] = np.where(
        df["income"] == 0, "Expense", np.where(df["expense"] == 0, "Income", "Income")
    )
    df["txn_amount"] = df["income"] + df["expense"]
    df["type_1"] = np.where(df["txn_amount"] == 0, "Error", df["type_1"])
    df["branch_no"] = 0
    df["description"] = df["description"].str.upper()
    df["transfer_account_name"] = df["description"].apply(
        lambda x: x.split("ТӨРИЙН САН")[1].strip()
        if "ТӨРИЙН САН" in x
        else (x.split("БАНК")[1].strip() if "БАНК" in x else np.nan)
    )
    df["transfer_account"] = (
        df["transfer_account"].astype(str).str.replace(r"\D", "", regex=True)
    )
    df["transfer_account"] = df["transfer_account"].replace("", np.nan)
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
    df["transfer_account"] = df["transfer_account"].replace(["", " "], pd.NA)
    df["transfer_account"] = df["transfer_account"].fillna(0)
    df["transfer_account"] = (
        df["transfer_account"].astype(str).apply(lambda x: re.sub(r"\D", "", x).strip())
    )
    df["transfer_account"] = df["transfer_account"].astype(int)

    df["transfer_account_name"] = df["transfer_account_name"].astype(str)

    df["transfer_account_name"] = df["transfer_account_name"].replace("nan", "")

    df["transfer_account_name"] = df["transfer_account_name"].str.upper()
    constant_values_df = tabula.read_pdf(
        pdf_path,
        pages=1,
        stream=True,
        encoding="utf-8",
        pandas_options={"header": None},
        area=(0.00, 00.00, 240.00, 820.00),
        multiple_tables=True,
        silent=True,
    )

    df_constant_values = pd.concat(constant_values_df, ignore_index=True)
    user_name = df_constant_values.iloc[2, 1]
    user_name = user_name.replace("()", "")
    name_parts = user_name.split(" ")
    if len(name_parts) > 2:
        first_name = user_name
        last_name = "Байгууллага"
    else:
        first_name, last_name = name_parts
    account_number = df_constant_values.iloc[1, 1]
    account_number = re.sub(r"\D", "", account_number)
    df["user_account_no"] = account_number
    df["last_name"] = last_name
    df["first_name"] = first_name
    df["bank_name"] = "КАПИТРОН БАНК"
    df["user_account_no"] = df["user_account_no"].astype("int64")
    return df
