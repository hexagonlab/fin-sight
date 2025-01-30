import PyPDF2
import logging
import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)


def count_pdf_pages(pdf):
    pdf_reader = PyPDF2.PdfReader(pdf)
    num_pages = len(pdf_reader.pages)

    logger.error(f"Number of pages in the PDF: {num_pages}")
    return num_pages


def extract_transfer_account_name(description):
    if isinstance(description, float):
        return None  # Return None if the description is not a string
    if "ХААНААС: " in description:
        words = description.split()
        index = words.index("ХААНААС:") + 1
        while index < len(words) and not words[index].isalpha():
            index += 1
            if index < len(words):
                return " ".join(words[index : index + 2])
    return None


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
        except Exception as e:
            logger.warning("ex", e)
            rows_to_drop.append(idx)
            converted_values.append(None)
    df[col_name] = converted_values
    if rows_to_drop:
        df.drop(rows_to_drop, inplace=True)
    df.reset_index(drop=True, inplace=True)
    return df


# new helper
def safe_convert_int(df, col_name):
    rows_to_drop = []
    converted_values = []
    for idx, val in df[col_name].items():
        try:
            if pd.isna(val):
                converted_values.append(0)
            else:
                converted_values.append(int(val))
        except Exception as e:
            logger.warning("ex", e)
            rows_to_drop.append(idx)
            converted_values.append(None)
    df[col_name] = converted_values
    if rows_to_drop:
        df.drop(rows_to_drop, inplace=True)
    df.reset_index(drop=True, inplace=True)
    return df


def is_date(value):
    try:
        pd.to_datetime(value)
        return True
    except:
        return False


def is_date2(string):
    try:
        pd.to_datetime(string, format="%Y-%m-%d", errors="raise")
        return True
    except:
        return False


def safe_convert_int2(x):
    try:
        return int(x)
    except Exception as e:
        logger.warning("parse error: ", e)
        return None


def safe_convert_datetime(df, col_name, date_format="%Y-%m-%d"):
    rows_to_drop = []
    converted_values = []
    for idx, val in df[col_name].items():
        try:
            converted_val = pd.to_datetime(val, format=date_format)
            converted_values.append(converted_val.strftime("%Y-%m-%d %H:%M:%S"))
        except Exception as e:
            logger.warning("ex", e)
            rows_to_drop.append(idx)
            converted_values.append(None)
    df[col_name] = converted_values
    if rows_to_drop:
        df.drop(rows_to_drop, inplace=True)
    df.reset_index(drop=True, inplace=True)
    return df


def combine_rows(df, col_name):
    result = []
    temp_row = None
    for index, row in df.iterrows():
        if pd.notna(row[col_name]):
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


def split_column2(value):
    if pd.isna(value):
        return value, np.nan
    elif "ЗАРЛАГА" in value:
        return value.replace("ЗАРЛАГА", "").strip(), "ЗАРЛАГА"
    elif "ОРЛОГО" in value:
        return value.replace("ОРЛОГО", "").strip(), "ОРЛОГО"
    else:
        return value, np.nan


def extract_transfer_account_name(description):
    return None
