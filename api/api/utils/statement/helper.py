import PyPDF2
import logging


def count_pdf_pages(pdf):
    pdf_reader = PyPDF2.PdfReader(pdf)
    num_pages = len(pdf_reader.pages)

    logging.error(f"Number of pages in the PDF: {num_pages}")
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
