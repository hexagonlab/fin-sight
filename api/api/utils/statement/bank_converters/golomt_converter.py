from ..base_converter import BaseStatementConverter
import pandas as pd
import numpy as np
import tabula
import pdfplumber
import logging
import re
from typing import Dict, Any

logger = logging.getLogger(__name__)


class GolomtBankConverter(BaseStatementConverter):
    """Converter for Golomt Bank statements"""

    def __init__(self):
        super().__init__()
        self.format = None  # Will be set during conversion

    def convert(self, file_path: str) -> pd.DataFrame:
        metadata = self._extract_metadata_from_pdf(file_path)

        currency = metadata["currency"]
        height = 180.0 if (currency != "MNT") else 220.0
        logger.info("currency %s height: %s", currency, height)
        print(height)
        print(currency)

        # Try first format
        df = self._convert_format_1(file_path, height)

        # Add metadata
        df = self._add_metadata(df, metadata)

        # Standardize output
        return self.standardize_dataframe(df)

    def _convert_format_1(self, file_path: str, height: float) -> pd.DataFrame:
        dfs = []
        number_of_pages = self._count_pages(file_path)

        for page_number in range(1, number_of_pages + 1):
            if page_number == 1:
                df = tabula.read_pdf(
                    file_path,
                    pages=page_number,
                    stream=True,
                    encoding="utf-8",
                    pandas_options={"header": None},
                    area=(height, 0.00, 1200.00, 850.00),
                    multiple_tables=True,
                    silent=True,
                )
            else:
                df = tabula.read_pdf(
                    file_path,
                    pages=page_number,
                    stream=True,
                    encoding="utf-8",
                    pandas_options={"header": None},
                    area=(33.00, 0.00, 1200.00, 850.00),
                    multiple_tables=True,
                    silent=True,
                )
            if df is not None:
                for table in df:
                    if not table.empty:
                        table = table.iloc[:-1]
                        dfs.append(table)

        # Process extracted data
        df = pd.concat(dfs, ignore_index=True)
        df.rename(
            columns={i: f"column{i + 1}" for i in range(len(df.columns))},
            inplace=True,
        )

        df["column1"] = df["column1"].fillna(method="ffill")

        # mnt golomt statement
        if len(df.columns) == 3:
            df = df[df["column2"].notna() & df["column3"].notna()]
            # dropping not useful rows
            values_to_drop = [
                "ӨДРИЙН ОРЛОГО",
                "ӨДРИЙН ЗАРЛАГА",
                "ӨДРИЙН ҮЛДЭГДЭЛ",
                "НИЙТ ОРЛОГО",
                "НИЙТ ЗАРЛАГА",
                "ӨДРИЙН ҮЛДЭГДЭЛ НИЙТ",
            ]
            pattern = r"\b(?:{})\b".format("|".join(map(re.escape, values_to_drop)))
            df = df[~df["column3"].str.contains(pattern, na=False)]
            df = df[~df["column2"].str.contains("НИЙТ", na=False)]

            # separating income, expense str from txn amount
            df[["column2", "type_1"]] = df["column2"].apply(
                lambda x: pd.Series(self._split_column2(x))
            )

            # creating income, expense column
            df["income"] = np.where(
                df["type_1"].str.contains("ОРЛОГО"), df["column2"], 0
            )
            df["expense"] = np.where(
                df["type_1"].str.contains("ЗАРЛАГА"), df["column2"], 0
            )

            df = df.rename(
                columns={
                    "column1": "datetime_column",
                    "column3": "description",
                }
            )
        elif len(df.columns) == 4:
            logger.info("current df: %s", df.head())
            logger.info("current df cols: %s", df.columns)
            logger.info("current df col types: %s", df.dtypes)
            df = df[df["column3"].notna() & df["column4"].notna()]

            df["income"] = np.where(
                df["column3"].str.contains("ОРЛОГО"), df["column2"], 0
            )
            df["expense"] = np.where(
                df["column3"].str.contains("ЗАРЛАГА"), df["column2"], 0
            )

            df = df.rename(
                columns={
                    "column1": "datetime_column",
                    "column4": "description",
                    "column3": "type_1",
                }
            )
        else:  # currency is different
            # TODO: transform different way
            logger.info("current df: %s", df.head())
            logger.info("current df cols: %s", df.columns)
            logger.info("current df col types: %s", df.dtypes)
            df = df[df["column3"].notna() & df["column5"].notna()]

            df["income"] = np.where(
                df["column4"].str.contains("ОРЛОГО"), df["column3"], 0
            )
            df["expense"] = np.where(
                df["column4"].str.contains("ЗАРЛАГА"), df["column3"], 0
            )

            df = df.rename(
                columns={
                    "column1": "datetime_column",
                    "column5": "description",
                    "column4": "type_1",
                }
            )

        replace_dict = {"ОРЛОГО": "Income", "ЗАРЛАГА": "Expense"}
        df["type_1"] = df["type_1"].replace(replace_dict)

        df["balance"] = 0.0  # Will be calculated later
        df["transfer_account"] = 0
        df["transfer_account_name"] = ""
        df["branch_no"] = 0
        return df

    def _combine_rows(self, df: pd.DataFrame, date_column: str) -> pd.DataFrame:
        """Combine split rows in DataFrame"""
        result = []
        temp_row = None

        for index, row in df.iterrows():
            if pd.notna(row[date_column]):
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

    def _is_date_check(self, string):
        try:
            pd.to_datetime(string, format="%Y-%m-%d", errors="raise")
            return True
        except:
            return False

    def _is_date2(self, string):
        try:
            pd.to_datetime(string, format="%Y-%m-%d", errors="raise")
            return True
        except:
            return False

    def _split_column2(self, value):
        if pd.isna(value):
            return value, np.nan
        elif "ЗАРЛАГА" in value:
            return value.replace("ЗАРЛАГА", "").strip(), "ЗАРЛАГА"
        elif "ОРЛОГО" in value:
            return value.replace("ОРЛОГО", "").strip(), "ОРЛОГО"
        else:
            return value, np.nan

    def _clean_and_standardize(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean and standardize the DataFrame"""
        # Process datetime
        df["datetime_column"] = pd.to_datetime(df["column1"], errors="coerce")

        # Process numeric columns
        df["balance"] = df["column6"]
        df["income"] = df["column4"]
        df["expense"] = df["column5"]

        # Process transfer account
        df["transfer_account"] = 0  # Default value
        df["transfer_account_name"] = df["column2"].astype(str).str.upper()
        df["description"] = df["column3"].astype(str)
        df["branch_no"] = 0  # Default value

        result_df = df[self.required_columns]
        return result_df

    def _is_date(self, string: str) -> bool:
        """Check if string is a date"""
        try:
            pd.to_datetime(string)
            return True
        except:
            return False

    def _is_date2(self, string: str) -> bool:
        """Check if string matches specific date format"""
        try:
            pd.to_datetime(string, format="%Y-%m-%d", errors="raise")
            return True
        except:
            return False

    def _add_metadata(self, df: pd.DataFrame, metadata: Dict[str, Any]) -> pd.DataFrame:
        """Add bank-specific metadata"""
        df["bank_name"] = "ГОЛОМТ БАНК"
        df["user_account_no"] = metadata["account_number"]
        df["first_name"] = metadata["first_name"]
        df["last_name"] = metadata["last_name"]
        return df

    def _extract_metadata_from_pdf(self, file_path: str) -> Dict[str, Any]:
        """Extract metadata from PDF"""
        constant_values_df = tabula.read_pdf(
            file_path,
            pages=1,
            stream=True,
            encoding="utf-8",
            pandas_options={"header": None},
            area=(0.00, 0.00, 180.00, 820.00),
            multiple_tables=True,
            silent=True,
        )
        df_constant_values = pd.concat(constant_values_df, ignore_index=True)
        logging.info("value %s", df_constant_values.head())

        # Extract account number
        if df_constant_values.iloc[4, 1]:
            account_number = re.sub(r"\D", "", df_constant_values.iloc[4, 1])
            if not account_number:
                account_number = re.sub(r"\D", "", df_constant_values.iloc[4, 0])
        else:
            account_number = re.sub(r"\D", "", df_constant_values.iloc[4, 0])

        if not account_number:
            account_number = "Unknown"

        # Extract user name
        if account_number == re.sub(r"\D", "", df_constant_values.iloc[4, 0]):
            user_name = (
                df_constant_values.iloc[5, 0].replace("Харилцагчийн нэр: ", "").strip()
            )
        else:
            user_name = (
                df_constant_values.iloc[5, 1]
                if df_constant_values.iloc[5, 1]
                else df_constant_values.iloc[4, 1]
            )

        # Process name
        name_parts = user_name.split(" ")
        if len(name_parts) > 2:
            first_name = user_name
            last_name = "Байгууллага"
        else:
            last_name, first_name = name_parts

        # currency = re.findall(r'\[.*?\]', df)
        col_id = 0 if (len(df_constant_values.columns) == 3) else 1
        df_constant_values["extracted"] = df_constant_values.iloc[
            :, col_id
        ].str.findall(r"\[.*?\]")
        extracted = df_constant_values[df_constant_values["extracted"].str[0].notna()]
        currency = (
            extracted["extracted"].str[0].iloc[0].replace("[", "").replace("]", "")
        )

        return {
            "account_number": account_number,
            "first_name": first_name,
            "last_name": last_name,
            "currency": currency,
        }

    def _count_pages(self, file_path: str) -> int:
        """Count number of pages in PDF"""
        with pdfplumber.open(file_path) as pdf:
            return len(pdf.pages)
