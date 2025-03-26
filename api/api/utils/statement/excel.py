import os
def golomt_excel(file_path):
    df = pd.read_excel(file_path, header=None)

    expected_headers = {"Гүйлгээний огноо", "Гүйлгээний утга", "Орлого", "Зарлага"}
    header_row_index = None

    for i, row in df.iterrows():
        row_values = [str(cell).strip() for cell in row if pd.notna(cell)]
        if expected_headers.issubset(set(row_values)):
            header_row_index = i
            break

    if header_row_index is None:
        raise ValueError("Жинхэнэ хүснэгтийн гарчиг олдсонгүй.")

    df.columns = df.iloc[header_row_index]
    df = df[(header_row_index + 1):].reset_index(drop=True)

    df = df.loc[:, df.columns.notna()]  # remove columns with NaN as header
    df = df.dropna(how='all')
    df = df[df["Гүйлгээний огноо"].notna()]

    return df

def golomt_excel2(file_path):
    excel_data = pd.ExcelFile(file_path)
    sheet_name = excel_data.sheet_names[0]
    df = excel_data.parse(sheet_name, header=None)

    expected_columns = {"Гүйлгээний огноо", "Гүйлгээний утга", "Орлого", "Зарлага"}
    header_row_index = None

    for i, row in df.iterrows():
        row_values = [str(cell).strip() for cell in row if pd.notna(cell)]
        if expected_columns.issubset(set(row_values)):
            header_row_index = i
            break

    if header_row_index is None:
        raise ValueError("Жинхэнэ хүснэгтийн гарчиг олдсонгүй.")

    df.columns = df.iloc[header_row_index]
    df = df[(header_row_index + 1):].reset_index(drop=True)
    df = df.dropna(axis=1, how='all')
    df = df.dropna(how='all')

    df = df[df["Гүйлгээний огноо"].notna()]

    return df

def golomt_formatted(file_path):
    df = pd.read_excel(file_path, header=None)
    expected_headers = {"Гүйлгээний огноо", "Гүйлгээний утга", "Орлого", "Зарлага"}
    header_row_index = None

    for i, row in df.iterrows():
        row_values = [str(cell).strip() for cell in row if pd.notna(cell)]
        if expected_headers.issubset(set(row_values)):
            header_row_index = i
            break

    if header_row_index is None:
        raise ValueError("Жинхэнэ хүснэгтийн гарчиг олдсонгүй.")

    df.columns = df.iloc[header_row_index]
    df = df[(header_row_index + 1):].reset_index(drop=True)
    df = df.loc[:, df.columns.notna()]
    df = df.dropna(how='all')
    df = df[df["Гүйлгээний огноо"].notna()]

    return df

def golomt_no_format(file_path):
    df = pd.read_excel(file_path, header=None)
    expected_headers = {"Гүйлгээний огноо", "Гүйлгээний утга", "Орлого", "Зарлага"}
    header_row_index = None

    for i, row in df.iterrows():
        row_values = [str(cell).strip() for cell in row if pd.notna(cell)]
        if expected_headers.issubset(set(row_values)):
            header_row_index = i
            break

    if header_row_index is None:
        raise ValueError("Жинхэнэ хүснэгтийн гарчиг олдсонгүй.")

    df.columns = df.iloc[header_row_index]
    df = df[(header_row_index + 1):].reset_index(drop=True)
    df = df.loc[:, df.columns.notna()]
    df = df.dropna(how='all')
    df = df[df["Гүйлгээний огноо"].notna()]

    return df

def khan_excel1(file_path):
    df = pd.read_excel(file_path, header=None, engine='xlrd')
    sample_keywords = ["Гүйлгээний огноо", "Гүйлгээний утга", "Эхний үлдэгдэл", "Дебит гүйлгээ", "Кредит гүйлгээ"]
    header_row_index = None

    for i, row in df.iterrows():
        row_values = [str(cell).strip() for cell in row if pd.notna(cell)]
        if any(keyword in row_values for keyword in sample_keywords):
            header_row_index = i
            break

    if header_row_index is None:
        raise ValueError("Хүснэгтийн гарчиг олдсонгүй.")

    df.columns = df.iloc[header_row_index]
    df = df[(header_row_index + 1):].reset_index(drop=True)
    df = df.loc[:, df.columns.notna()]
    df = df.dropna(how='all')
    df = df[df["Гүйлгээний огноо"].notna()]

    return df

def khan_excel(file_path):
    df = pd.read_excel(file_path, header=None, engine='xlrd')
    sample_keywords = ["Гүйлгээний огноо", "Гүйлгээний утга", "Эхний үлдэгдэл", "Дебит гүйлгээ", "Кредит гүйлгээ"]
    header_row_index = None

    for i, row in df.iterrows():
        row_values = [str(cell).strip() for cell in row if pd.notna(cell)]
        if any(keyword in row_values for keyword in sample_keywords):
            header_row_index = i
            break

    if header_row_index is None:
        raise ValueError("Хүснэгтийн гарчиг олдсонгүй.")

    df.columns = df.iloc[header_row_index]
    df = df[(header_row_index + 1):].reset_index(drop=True)
    df = df.loc[:, df.columns.notna()]
    df = df.dropna(how='all')
    df = df[df["Гүйлгээний огноо"].notna()]

    return df


def xac_excel(file_path):
    df = pd.read_excel(file_path, header=None)
    expected_keywords = ["Огноо", "Гүйлгээний утга", "Харьцсан данс", "Гүйлгээний дугаар", "Орлого", "Зарлага", "Үлдэгдэл"]
    threshold = 3
    header_row_index = None
    for i in df.index:
        row_vals = df.loc[i].fillna("").astype(str).tolist()
        count = sum(1 for kw in expected_keywords if any(kw.lower() in cell.lower() for cell in row_vals))
        if count >= threshold:
            header_row_index = i
            break
    if header_row_index is None:
        raise ValueError("Header row not found.")
    df.columns = df.iloc[header_row_index].fillna("").astype(str).str.strip()
    df = df.iloc[header_row_index+1:].reset_index(drop=True)
    df = df.dropna(axis=1, how="all")
    unwanted_patterns = ["Хэвлэсэн", "Хуудас:"]
    df = df[~df.apply(lambda row: any(re.search(pattern, str(cell), re.IGNORECASE) for pattern in unwanted_patterns for cell in row), axis=1)]
    if "Огноо" in df.columns:
        df = df[df["Огноо"].astype(str).str.strip() != ""]
    return df


def dynamic_excel_parser(file_path):
    parser_functions = [
        golomt_excel,
        golomt_excel2,
        golomt_formatted,
        golomt_no_format,
        khan_excel1,
        khan_excel,
        xac_excel]
    
    for func in parser_functions:
        try:
            df = func(file_path)
            if not df.empty:
                func_name = func.__name__ if hasattr(func, '__name__') else str(func)
                print(f"Parsed using {func_name}")
                return df
        except Exception as e:
            func_name = func.__name__ if hasattr(func, '__name__') else str(func)
            print(f"{func_name} failed with error: {e}")
    raise ValueError("proccessloh bolomjgui excel bn")

def angilal_umnukh_df(df):
    desired_dtypes = {
        "datetime_column": "datetime64[ns]",
        "branch_no": "Int64",                 
        "transfer_account": "Int64",
        "transfer_account_name": "object",
        "description": "object",
        "balance": "float32",
        "txn_amount": "float64",
        "type_1": "object",
        "user_account_no": "Int64",
        "last_name": "object",
        "first_name": "object",
        "bank_name": "object"
    }
    
    for col, dtype in desired_dtypes.items():
        if col not in df.columns:
            if "datetime" in dtype:
                df[col] = pd.NaT
            elif "int" in dtype or "Int" in dtype:
                df[col] = pd.Series(pd.NA, index=df.index, dtype="Int64")
            else:
                df[col] = np.nan
        try:
            df[col] = df[col].astype(dtype)
        except Exception as e:
            print(f"Could not cast column '{col}' to type {dtype}: {e}")
    df = df[list(desired_dtypes.keys())]
    return df
import pandas as pd
import numpy as np

def process_df(df):
    df.rename(columns={
        'Огноо': 'datetime_column', 
        'Гүйлгээний утга': 'description', 
        'Харьцсан данс': 'transfer_account', 
        'Гүйлгээний дугаар': 'branch_no', 
        'Орлого': 'income', 
        'Зарлага': 'expense', 
        'Үлдэгдэл': 'balance', 
        'Гүйлгээний огноо': 'datetime_column', 
        'Салбар': 'branch_no',
        'Эхний үлдэгдэл': 'beginning_balance', 
        'Дебит гүйлгээ': 'expense',
        'Кредит гүйлгээ': 'income', 
        'Эцсийн үлдэгдэл': 'balance', 
        'Харьцсан дансны нэр': 'transfer_account_name', 
        'Ханш': 'currency'
    }, inplace=True)
    columns_to_drop = ["beginning_balance", "ending_balance", "currency"]
    df = df.drop(columns=columns_to_drop, errors="ignore")
    df = df.astype(str)
    if "datetime_column" in df.columns:
        df["datetime_column"] = pd.to_datetime(df["datetime_column"], errors="coerce")
        df["datetime_column"] = df["datetime_column"].dt.strftime("%Y/%m/%d %H:%M")
    if "income" in df.columns:
        df["income"] = df["income"].replace("", "0").replace("-", "0")
        df["income"] = df["income"].str.replace(",", "").astype(float)
        df["income"].fillna(0, inplace=True)
    if "expense" in df.columns:
        df["expense"] = df["expense"].replace("", "0").replace("-", "0")
        df["expense"] = df["expense"].str.replace(",", "").astype(float)
        df["expense"].fillna(0, inplace=True)
    if "balance" in df.columns:
        df["balance"] = df["balance"].str.replace(",", "").astype(float)
    if "income" in df.columns and "expense" in df.columns:
        df["txn_amount"] = df["income"] + df["expense"]
        df["type_1"] = np.where(df["txn_amount"] <= 0, "Expense", "Income")
        df["txn_amount"] = df["txn_amount"].apply(lambda x: x if x > 0 else x * -1)
    if "transfer_account" in df.columns:
        df["transfer_account"] = pd.to_numeric(df["transfer_account"], errors="coerce")
        df["transfer_account"] = df["transfer_account"].fillna(0).astype(int)
    try:
        df = angilal_umnukh_df(df)
    except NameError:
        print("angilal_umnukh_df is not defined; skipping this step.")
    return df

def get_file_type(file_path):
    ext = os.path.splitext(file_path)[1].lower()
    if ext in ['.xls', '.xlsx', '.xlsm', '.xlsb']:
        return "excel"
    elif ext == '.pdf':
        return "pdf"
    return "unknown"

def excel_turning(file_path):
    if get_file_type(file_path) == "excel":
        df = dynamic_excel_parser(file_path)
        return process_df(df)
    else:
        print("Not an excel file:", file_path)
        return None

def process_multiple_excel(file_paths):
    results = []
    for file in file_paths:
        processed = excel_turning(file)
        if processed is not None:
            results.append(processed)
    if results:
        return pd.concat(results, ignore_index=True)
    return None


def run_convertors(pdf_file_paths):
    pdf_files = []
    excel_files = []
    for file in pdf_file_paths:
        file_type = get_file_type(file)
        if file_type == "pdf":
            pdf_files.append(file)
        elif file_type == "excel":
            excel_files.append(file)
        else:
            logger.info(f"Skipping unknown file type: {file}")
    results = []
    if pdf_files:
        pdf_results = categorize_and_convert(pdf_files)
        logger.info(f"PDF results count: {len(pdf_results)}")
        results.extend(pdf_results)
    if excel_files:
        excel_df = process_multiple_excel(excel_files)
        if excel_df is not None:
            results.append(excel_df)
    if results:
        negtgesen_olon_huulga = pd.concat(results, ignore_index=True)
    else:
        logger.info("No valid files processed.")
        return None
    logger.info(f"Merged size: {negtgesen_olon_huulga.size}")
    logger.info("Merged columns: %s", negtgesen_olon_huulga.columns)
    result = type_2_bolon_danshoorond(negtgesen_olon_huulga)
    result["balance"] = result["balance"].round(2)
    result["balance"] = result["balance"].fillna(0)
    result["txn_amount"] = result["txn_amount"].fillna(0)
    result["user_account_no"] = result["user_account_no"].fillna(0)
    result["transfer_account"] = result["transfer_account"].fillna(0)
    result["branch_no"] = result["branch_no"].fillna(0)
    result = result.fillna("")
    return result
