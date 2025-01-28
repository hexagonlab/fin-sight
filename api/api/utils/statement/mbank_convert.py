import pandas as pd
import numpy as np
import re
import pdfplumber
import tabula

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

def safe_convert_int(df, col_name):
    rows_to_drop = []
    converted_values = []
    for idx, val in df[col_name].items():
        try:
            if pd.isna(val):
                converted_values.append(0)
            else:
                val_str = re.sub(r"\D", "", str(val))
                converted_values.append(int(val_str))
        except:
            rows_to_drop.append(idx)
            converted_values.append(None)
    df[col_name] = converted_values
    if rows_to_drop:
        df.drop(rows_to_drop, inplace=True)
    df.reset_index(drop=True, inplace=True)
    return df

def mbank_convert(pdf_path):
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

    df.rename(columns={
        'Гүйлгээний огноо': 'datetime_column_date',
        'Гүйлгээний дугаар': 'journal_no',
        'Гүйлгээний утга': 'description',
        'Хаанаас хаашаа': 'where_to_where',
        'Орлого': 'income',
        'Зарлага': 'expense',
        'Үлдэгдэл': 'balance',
        '№': 'iluu',
        'Байршил': 'branch_no',
        'Харьцсан\nдансны нэр': 'transfer_account_name',
        'Банкны\nнэр':'transfer_account_bank',
        'Харьцсан\nдансны дугаар': 'transfer_account',
        'Дансны нэр': 'transfer_account_name',
        'Банкны нэр': 'transfer_account_bank',
        'Ханш': 'currency'
    }, inplace=True)

    df['datetime_column_date'].replace('', np.nan, inplace=True)

    def combine_rows(df):
        result = []
        temp_row = None
        for index, row in df.iterrows():
            if pd.notna(row['datetime_column_date']):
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

    df = combine_rows(df)

    df["datetime_column"] = df["datetime_column_date"]
    df.drop(["datetime_column_date"], axis=1, inplace=True)

    df = df.replace("\n", " ", regex=True)

    df = safe_convert_datetime(df, "datetime_column", "%Y-%m-%d %H:%M:%S")  
    # Attempting a broader format here, but if your PDF always uses '%Y/%m/%d %H:%M', update accordingly

    if df.empty:
        return df

    df["balance"] = df["balance"].apply(lambda x: str(x).replace(",", ""))
    df = safe_convert_float(df, "balance")
    if df.empty:
        return df

    df["income"] = df["income"].replace("-", "0")
    df = safe_convert_float(df, "income")
    if df.empty:
        return df

    df["expense"] = df["expense"].replace("-", "0")
    df = safe_convert_float(df, "expense")
    if df.empty:
        return df

    df["type_1"] = np.where(df["income"] == 0, "Expense",
                   np.where(df["expense"] == 0, "Income", "Income"))
    df["txn_amount"] = df["income"] + df["expense"]

    df["branch_no"] = np.where(df["journal_no"].notna(),
                               df["journal_no"].astype(str).str.split().str[1],
                               "")
    desired_columns = ["datetime_column","branch_no","transfer_account","transfer_account_name","description","balance","txn_amount","type_1"]
    df = df.reindex(columns=desired_columns)

    df = safe_convert_float(df, "txn_amount")
    if df.empty:
        return df

    df["transfer_account"] = df["transfer_account"].replace(["", " "], pd.NA).fillna("0")
    df = safe_convert_int(df, "transfer_account")
    if df.empty:
        return df

    df["transfer_account_name"] = df["transfer_account_name"].astype(str).str.upper()

    constant_values_df = tabula.read_pdf(
        pdf_path,
        pages=1,
        stream=True,
        encoding="utf-8",
        pandas_options={"header": None},
        area=(0.00, 0.00, 250.00, 820.00),
        multiple_tables=True,
        silent=True,
    )
    df_constant_values = pd.concat(constant_values_df, ignore_index=True)

    user_name = df_constant_values.iloc[3, 0]
    user_name = user_name.replace("Дансны эзэмшигчийн нэр: ", "")
    name_parts = user_name.split(" ")
    if len(name_parts) > 2:
        first_name = user_name
        last_name = "Байгууллага"
    else:
        first_name, last_name = name_parts

    account_number = df_constant_values.iloc[2, 0]
    account_number = account_number.replace("Дансны дугаар:", "")
    if " MNT" in account_number:
        account_number = account_number.replace(" MNT", "")
        account_number = account_number[-12:]
    else:
        account_number = account_number[-12:]

    df["user_account_no"] = account_number
    df["last_name"] = last_name
    df["first_name"] = first_name
    df["bank_name"] = "М БАНК"

    try:
        df["user_account_no"] = df["user_account_no"].astype("int64")
    except:
        pass

    return df
