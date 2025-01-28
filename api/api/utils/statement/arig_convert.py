import pandas as pd
import numpy as np
import pdfplumber
import re
import tabula

def arig_convert(pdf_path):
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
        'Огноо': 'datetime_column_date',
        '№': 'iluu',
        'Байршил': 'branch_no',
        'Харьцсан\nдансны нэр': 'transfer_account_name',
        'Банкны\nнэр': 'transfer_account_bank',
        'Харьцсан\nдансны дугаар': 'transfer_account',
        'Дансны нэр': 'transfer_account_name',
        'Банкны нэр': 'transfer_account_bank',
        'Ханш': 'currency'}, inplace=True)
    

    df['datetime_column_date'].replace('', np.nan, inplace=True)


    def combine_rows(df):
        result = []
        temp_row = None
        for _, row in df.iterrows():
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
        if temp_row is not None:
            result.append(temp_row)
        return pd.DataFrame(result)
    
    df = combine_rows(df)

    try:
        df['datetime_column'] = pd.to_datetime(df['datetime_column_date'], errors='coerce', infer_datetime_format=True)
        df = df.dropna(subset=['datetime_column']) 
    except Exception as e:
        print(f"Error converting datetime_column_date: {e}")
        return None
    
    try:
        df['datetime_column'] = df['datetime_column'].dt.strftime('%Y/%m/%d %H:%M')
        df['datetime_column'] = pd.to_datetime(df['datetime_column'], format='%Y/%m/%d %H:%M')
    except Exception as e:
        print(f"Error formatting datetime_column: {e}")
        df = df.dropna(subset=['datetime_column'])
    
    df.drop(['datetime_column_date'], axis=1, inplace=True)
    df.replace('\n', ' ', regex=True, inplace=True)

    for col in ['balance', 'income', 'expense']:
        try:
            df[col] = df[col].replace('-', '0').replace('', '0')
            df[col] = df[col].apply(lambda x: str(x).replace(",", "")).astype('float32', errors='ignore')
        except Exception as e:
            print(f"Error processing column {col}: {e}")
            df[col] = np.nan
    
    df['type_1'] = np.where(df['income'] == 0, 'Expense', 'Income')
    df['txn_amount'] = df['income'] + df['expense']


    for col in ['branch_no', 'transfer_account', 'transfer_account_name']:
        if col not in df.columns:
            df[col] = 0


    desired_columns = ['datetime_column', 'branch_no', 'transfer_account', 'transfer_account_name', 
                       'description', 'balance', 'txn_amount', 'type_1']
    df = df[desired_columns]


    df['transfer_account'] = df['transfer_account'].replace(['', ' '], pd.NA).fillna(0).astype('int', errors='ignore')
    df['transfer_account_name'] = df['transfer_account_name'].astype(str).str.upper()

    constant_values_df = tabula.read_pdf(
        pdf_path,
        pages=1,
        stream=True,
        encoding="utf-8",
        pandas_options={"header": None},
        area=(0.00, 00.00, 150.00, 820.00),
        multiple_tables=True,
        silent=True
    )
    df_constant_values = pd.concat(constant_values_df, ignore_index=True)
    
    try:
        user_name = df_constant_values.iloc[3, 2]
        name_parts = user_name.split(" ")
        last_name, first_name = name_parts if len(name_parts) <= 2 else (user_name, "Байгууллага")
        account_number = "".join(re.findall(r"\d+", df_constant_values.iloc[5, 2]))
    except Exception as e:
        print(f"Error extracting user/account info: {e}")
        last_name, first_name, account_number = None, None, None
    
    df["user_account_no"] = account_number
    df["last_name"] = last_name
    df["first_name"] = first_name
    df["bank_name"] = "АРИГ БАНК"
    
    def extract_and_remove_bank_info(description):
        match = re.search(r"\(.*?\bбанк\b\s+(.*?)\)", description)
        if match:
            bank_info = match.group(1).strip()
            updated_description = re.sub(r"\(.*?\bбанк\b\s+.*?\)", "", description).strip()
            return bank_info, updated_description
        return None, description
    
    try:
        df[["transfer_account_name", "description"]] = df["description"].apply(
            lambda x: pd.Series(extract_and_remove_bank_info(x))
        )
    except Exception as e:
        print(f"Error processing descriptions: {e}")
    
    return df
