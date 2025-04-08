from math import e
import os
import re
import pandas as pd
import numpy as np
import logging

from api.utils.statement.converters import (
    categorize_and_convert,
    type_2_bolon_danshoorond,
)
from api.utils.statement.interfaces import (
    StatementMetaData,
    StatementValidationResponse,
)


logger = logging.getLogger(__name__)


class ExcelParser:
    def __init__(self, file_path, engine="openpyxl"):
        self.file_path = file_path
        self.engine = engine

    def parse(self):
        raise NotImplementedError("Subclasses must implement the parse method.")

    def clean_dataframe(self, df, header_row_index, date_column):
        df.columns = df.iloc[header_row_index]
        df = df[(header_row_index + 1) :].reset_index(drop=True)
        df = df.loc[:, df.columns.notna()]
        df = df.dropna(how="all")
        df = df[df[date_column].notna()]
        return df


class GolomtExcelParser(ExcelParser):
    def parse(self):
        df = pd.read_excel(self.file_path, header=None, engine=self.engine)
        expected_headers = {"Гүйлгээний огноо", "Гүйлгээний утга", "Орлого", "Зарлага"}
        header_row_index = self.find_header_row(df, expected_headers)
        if header_row_index is None:
            raise ValueError("Жинхэнэ хүснэгтийн гарчиг олдсонгүй.")
        return self.clean_dataframe(df, header_row_index, "Гүйлгээний огноо")

    def find_header_row(self, df, expected_headers):
        for i, row in df.iterrows():
            row_values = [str(cell).strip() for cell in row if pd.notna(cell)]
            if expected_headers.issubset(set(row_values)):
                return i
        return None


class KhanExcelParser(ExcelParser):
    def __init__(self, file_path, engine, keywords):
        super().__init__(file_path, engine)
        self.keywords = keywords

    def parse(self):
        df = pd.read_excel(self.file_path, header=None, engine=self.engine)
        header_row_index = self.find_header_row(df)
        if header_row_index is None:
            raise ValueError("Хүснэгтийн гарчиг олдсонгүй.")
        return self.clean_dataframe(df, header_row_index, list(self.keywords)[0])

    def find_header_row(self, df):
        for i, row in df.iterrows():
            row_values = [str(cell).strip() for cell in row if pd.notna(cell)]
            if any(keyword in row_values for keyword in self.keywords):
                return i
        return None


class XacExcelParser(ExcelParser):
    def parse(self):
        df = pd.read_excel(self.file_path, header=None, engine=self.engine)
        expected_keywords = [
            "Огноо",
            "Гүйлгээний утга",
            "Харьцсан данс",
            "Гүйлгээний дугаар",
            "Орлого",
            "Зарлага",
            "Үлдэгдэл",
        ]
        header_row_index = self.find_header_row(df, expected_keywords)
        if header_row_index is None:
            raise ValueError("Header row not found.")
        df = self.clean_dataframe(df, header_row_index, "Огноо")
        return self.remove_unwanted_rows(df)

    def find_header_row(self, df, expected_keywords):
        threshold = 3
        for i in df.index:
            row_vals = df.loc(i).fillna("").astype(str).tolist()
            count = sum(
                1
                for kw in expected_keywords
                if any(kw.lower() in cell.lower() for cell in row_vals)
            )
            if count >= threshold:
                return i
        return None

    def remove_unwanted_rows(self, df):
        unwanted_patterns = ["Хэвлэсэн", "Хуудас:"]
        df = df[
            ~df.apply(
                lambda row: any(
                    re.search(pattern, str(cell), re.IGNORECASE)
                    for pattern in unwanted_patterns
                    for cell in row
                ),
                axis=1,
            )
        ]
        return df


def dynamic_excel_parser(file_path, type):
    """
    Dynamically selects the appropriate parser based on the bank type.
    """
    bank_type, keywords = determine_bank_type(file_path, type)
    engine = "openpyxl"
    if type == "application/vnd.ms-excel":
        engine = "xlrd"
    print("b: %s, k: %s", bank_type, keywords)
    parser_mapping = {
        "golomt": GolomtExcelParser(file_path, engine),
        "kb": KhanExcelParser(file_path, engine, keywords),
        "xac": XacExcelParser(file_path, engine),
    }

    parser = parser_mapping.get(bank_type)
    if not parser:
        raise ValueError(f"Unsupported or unknown bank type: {bank_type}")

    try:
        df = parser.parse()
        if not df.empty:
            logger.info(
                f"Parsed using {parser.__class__.__name__} for bank type {bank_type}"
            )
            return df
    except Exception as e:
        logger.exception(f"{parser.__class__.__name__} failed with error: {e}")
        logger.warning(f"{parser.__class__.__name__} failed with error: {e}")

    raise ValueError("Failed to process the Excel file with the determined bank type.")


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
        "bank_name": "object",
        "income": "float64",
        "expense": "float64",
        "income_orig": "object",
        "expense_orig": "object",
        "datetime_error": "object",
        "numeric_error": "object",
    }

    for col, dtype in desired_dtypes.items():
        if col not in df.columns:
            if "datetime" in dtype:
                df[col] = pd.NaT
            elif "int" in dtype or "Int" in dtype:
                df[col] = pd.Series(pd.NA, index=df.index, dtype="Int64")
            else:
                df[col] = ""
        try:
            df[col] = df[col].astype(dtype)
        except Exception as e:
            print(f"Could not cast column '{col}' to type {dtype}: {e}")
    df = df[list(desired_dtypes.keys())]
    return df


def process_df(df):
    df.rename(
        columns={
            "Огноо": "datetime_column",
            "Гүйлгээний утга": "description",
            "Харьцсан данс": "transfer_account",
            "Гүйлгээний дугаар": "branch_no",
            "Орлого": "income",
            "Зарлага": "expense",
            "Үлдэгдэл": "balance",
            "Гүйлгээний огноо": "datetime_column",
            "Салбар": "branch_no",
            "Эхний үлдэгдэл": "beginning_balance",
            "Дебит гүйлгээ": "expense",
            "Кредит гүйлгээ": "income",
            "Эцсийн үлдэгдэл": "balance",
            "Харьцсан дансны нэр": "transfer_account_name",
            "Ханш": "currency",
            "Transaction Date": "datetime_column",
            "Description": "description",
            "Begining balance": "balance",
            "Debit": "income",
            "Credit": "expense",
            "Branch": "branch_no",
            "From/To Account": "transfer_account",
        },
        inplace=True,
    )
    columns_to_drop = ["beginning_balance", "ending_balance", "currency"]
    df = df.drop(columns=columns_to_drop, errors="ignore")
    df = df.astype(str)
    df["datetime_error"] = ""
    df["numeric_error"] = ""
    df["bank_name"] = ""
    if "datetime_column" in df.columns:
        df["datetime_column"] = pd.to_datetime(df["datetime_column"], errors="coerce")
        df["datetime_column"] = df["datetime_column"].dt.strftime("%Y/%m/%d %H:%M")
    if "income" in df.columns:
        df["income_orig"] = df["income"]
        df["income"] = df["income"].replace("", "0").replace("-", "0")
        df["income"] = df["income"].str.replace(",", "").astype(float)
        df["income"] = df["income"].fillna(0)
    if "expense" in df.columns:
        df["expense_orig"] = df["expense"]
        df["expense"] = df["expense"].replace("", "0").replace("-", "0")
        df["expense"] = df["expense"].astype(str).str.replace(",", "").astype(float)
        df["expense"] = df["expense"].fillna(0)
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


def excel_turning(file_path, type):
    df = dynamic_excel_parser(file_path, type)
    return process_df(df)


def process_multiple_excel(file_paths):
    results = []
    for file in file_paths:
        processed = excel_turning(file)
        if processed is not None:
            results.append(processed)
    if results:
        return pd.concat(results, ignore_index=True)
    return None


def validate_excel(file_path, type) -> StatementValidationResponse:
    try:
        bank_type, keywords = determine_bank_type(file_path, type)
        if bank_type == "Unknown":
            return StatementValidationResponse(
                valid=False,
                message="Процесс хийх боломжгүй файл байна!",
                data=StatementMetaData(
                    bank="Unknown bank",
                    file_type="excel",
                    filename=file_path.split("/")[-1],
                    start_date="",
                    end_date="",
                    username=None,
                    pages=0,
                    account_number=None,
                ),
            )
        categories = extract_excel_metadata(file_path, type)
        return StatementValidationResponse(
            valid=True,
            message="Statement is valid",
            data=StatementMetaData(
                bank=bank_type,
                file_type="excel",
                filename=file_path.split("/")[-1],
                start_date=categories["start_date"],
                end_date=categories["end_date"],
                username=categories["account_name"],
                pages=0,
                account_number=categories["account_number"],
            ),
        )
    except Exception as e:
        print(f"Error processing file {file_path}: {str(e)}")
        return None


def determine_bank_type(file_path, type):
    """
    Determines the bank type based on the content of the Excel file.
    """
    bank_keywords = {
        "golomt": [{"Гүйлгээний огноо", "Гүйлгээний утга", "Орлого", "Зарлага"}],
        "kb": [
            ["Transaction Date", "Branch", "Debit", "Credit", "Description"],
            [
                "Гүйлгээний огноо",
                "Гүйлгээний утга",
                "Эхний үлдэгдэл",
                "Дебит гүйлгээ",
                "Кредит гүйлгээ",
            ],
        ],
        "xac": [{"Огноо", "Гүйлгээний утга", "Харьцсан данс", "Гүйлгээний дугаар"}],
    }

    try:
        if type == "text/csv":
            df = pd.read_csv(file_path, header=None, engine="openpyxl")
        else:
            engine = "openpyxl"
            if type == "application/vnd.ms-excel":
                engine = "xlrd"
            df = pd.read_excel(file_path, header=None, engine=engine)
        threshold = 3
        for i, row in df.iterrows():
            row_vals = {str(cell).strip() for cell in row if pd.notna(cell)}
            logger.info("keywords: %s", bank_keywords)
            for bank, formats in bank_keywords.items():
                logger.info("%s %s", bank, formats)
                for keywords in formats:
                    count = sum(
                        1
                        for kw in keywords
                        if any(kw.lower() in cell.lower() for cell in row_vals)
                    )
                    if count >= threshold:
                        return bank, keywords
        # for i, row in df.iterrows():
        #     row_values = {str(cell).strip() for cell in row if pd.notna(cell)}
        #     for bank, formats in bank_keywords.items():
        #         for keywords in formats:
        #             # print(row_values)
        #             if keywords.issubset(row_values):
        #                 return bank, keywords
    except Exception as e:
        logger.warning(f"Failed to determine bank type for {file_path}: {e}")
        logger.exception(f"Failed to determine bank type for {file_path}: {e}", e)
    return "Unknown", []


def extract_excel_metadata(file_path, type):
    """
    Extract metadata from an Excel file, including account number, account name,
    start date, end date, and currency.
    """
    try:
        if type == "text/csv":
            df = pd.read_csv(file_path, header=None, engine="openpyxl")
        else:
            engine = "openpyxl"
            if type == "application/vnd.ms-excel":
                engine = "xlrd"
            df = pd.read_excel(file_path, header=None, engine=engine)
        metadata = {
            "account_number": None,
            "account_name": "Unknown",
            "start_date": "Unknown",
            "end_date": "Unknown",
            "currency": "Unknown",
        }

        # Extract account number
        account_number_row = df[
            df.apply(
                lambda row: row.astype(str)
                .str.contains("Дансны дугаар|Account", case=False)
                .any(),
                axis=1,
            )
        ]
        if not account_number_row.empty:
            metadata["account_number"] = account_number_row.iloc[0].dropna().values[-1]

        # Extract account name
        account_name_row = df[
            df.apply(
                lambda row: row.astype(str)
                .str.contains("Харилцагч|Customer|Хэрэглэгч", case=False)
                .any(),
                axis=1,
            )
        ]
        if not account_name_row.empty:
            # Find the cell containing "Харилцагч", "Customer", or "Хэрэглэгч" and get the next cell
            account_name_cell = account_name_row.iloc[0].dropna().values
            for i, cell in enumerate(account_name_cell):
                if any(
                    keyword in str(cell)
                    for keyword in ["Харилцагч", "Customer", "Хэрэглэгч"]
                ):
                    if i + 1 < len(account_name_cell):
                        metadata["account_name"] = account_name_cell[i + 1]
                        break

        # Extract date range
        date_row = df[
            df.apply(
                lambda row: row.astype(str)
                .str.contains("Интервал|Term", case=False)
                .any(),
                axis=1,
            )
        ]
        if not date_row.empty:
            date_text = date_row.iloc[0].dropna().values[-1]
            dates = re.findall(r"\d{4}[./-]\d{2}[./-]\d{2}", date_text)
            if len(dates) == 2:
                metadata["start_date"], metadata["end_date"] = dates

        # Extract currency
        currency_row = df[
            df.apply(
                lambda row: row.astype(str)
                .str.contains("MNT|Currency", case=False)
                .any(),
                axis=1,
            )
        ]
        if not currency_row.empty:
            metadata["currency"] = (
                "MNT" if "MNT" in currency_row.iloc[0].to_string() else "Other"
            )

        return metadata
    except Exception as e:
        logger.warning(f"Failed to extract metadata from {file_path}: {e}")
        return None


# Example usage:
# metadata = extract_excel_metadata("path/to/excel/file.xlsx")
# print(metadata)
