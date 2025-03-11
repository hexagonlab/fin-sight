from ..base_converter import BaseStatementConverter
import pandas as pd
import numpy as np
import tabula
import pdfplumber
import logging
import re
from typing import Dict, Any

logger = logging.getLogger(__name__)


class XacIBConverter(BaseStatementConverter):
    """Converter for XAC Bank internet banking statements"""

    def convert(self, file_path: str) -> pd.DataFrame:
        # Extract and process data
        df = self._extract_and_process_data(file_path)

        # Add metadata
        df = self._add_metadata(df, file_path)

        # Standardize output
        return self.standardize_dataframe(df)

    def _count_pages(self, file_path: str) -> int:
        """Count number of pages in PDF"""
        with pdfplumber.open(file_path) as pdf:
            return len(pdf.pages)

    def _extract_and_process_data(self, file_path: str) -> pd.DataFrame:
        """Extract and process data from PDF"""
        # Extract tables
        dfs = []
        number_of_pages = self._count_pages(file_path)
        logger.info("number_of_pages %s", number_of_pages)

        table_settings = {"vertical_strategy": "lines", "horizontal_strategy": "lines"}

        with pdfplumber.open(file_path) as pdf:
            for page_number in range(number_of_pages):
                page = pdf.pages[page_number]

                if page_number == 0:  # First page
                    # Crop to exclude header
                    page_height = page.height
                    cropped_page = page.crop((0, 195.0, page.width, page_height))
                elif page_number == number_of_pages - 1:  # Last page
                    # Crop to exclude footer
                    cropped_page = page.crop((0, 80.0, page.width, page.height - 100))
                else:
                    # Middle pages
                    cropped_page = page.crop((0, 80.0, page.width, page.height))

                # Extract tables from cropped page
                tables = cropped_page.extract_tables(table_settings)

                if tables:
                    for table in tables:
                        if table:  # Check if table is not empty
                            # Convert to DataFrame
                            df = pd.DataFrame(table)
                            if not df.empty:
                                dfs.append(df)

        # Process extracted data
        if not dfs:
            raise ValueError("No tables found in PDF")

        df = pd.concat(dfs, ignore_index=True)
        logger.info("Extracted data head: %s", df.head())

        # Process the data
        df = self._process_data(df)

        return df

    def _process_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Process extracted data"""
        # Rename columns
        df.rename(
            columns={i: f"column{i + 1}" for i in range(len(df.columns))},
            inplace=True,
        )
        logger.info("processing data df %s", df.head())

        # Clean data
        df = df.replace("\n", " ", regex=True)
        df = df.replace("", np.nan)

        col_len = len(df.columns)
        logger.info("col_len %s", col_len)
        # Process datetime
        df["datetime_column"] = df["column1"]
        df = df.dropna(subset=["datetime_column"])

        start = 0
        if col_len > 7:
            start = 1
        # Process branch number

        if col_len == 8:
            df["branch_no"] = df[f"column2"].fillna(0)
        else:
            # Set default branch number to 0 when not available
            count_row = df.shape[0]
            default_val = pd.Series(["s" for k in range(1, count_row + 1)])
            df = df.assign(branch_no=default_val)

        # Process transfer account
        df["transfer_account"] = df[f"column{3 + start}"].fillna(0)

        # Process transfer account name
        df["transfer_account_name"] = df[f"column{3 + start}"].fillna("")

        # Process description
        df["description"] = df[f"column{2 + start}"].fillna("")
        df["description"] = df["description"].astype(str)

        # Process income/expense
        df["income"] = df[f"column{5 + start}"].replace("-", "0")

        df["expense"] = df[f"column{6 + start}"].replace("-", "0")

        # Process balance
        df["balance"] = df[f"column{7 + start}"]

        df = df[self.required_columns]
        return df

    def _add_metadata(self, df: pd.DataFrame, file_path: str) -> pd.DataFrame:
        """Add bank-specific metadata"""
        metadata = self._extract_metadata_from_pdf(file_path)
        df["bank_name"] = "ХАС БАНК"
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
            area=(0.00, 0.00, 150.00, 820.00),
            multiple_tables=True,
            silent=True,
        )
        df_constant_values = pd.concat(constant_values_df, ignore_index=True)

        # Extract user name and account number for IB format

        user_name = df_constant_values.iloc[1, 1]
        if isinstance(user_name, float):
            user_name = df_constant_values.iloc[3, 0]
        account_number = df_constant_values.iloc[2, 1]
        if isinstance(account_number, float):
            account_number = df_constant_values.iloc[1, 0]
            account_number = account_number.replace("Дансны дугаар: ", "")

        name_parts = user_name.split(" ")
        if len(name_parts) > 2:
            first_name = user_name
            last_name = "Байгууллага"
        else:
            first_name, last_name = name_parts

        account_number = re.sub(r"\D", "", account_number)

        return {
            "account_number": account_number,
            "first_name": first_name,
            "last_name": last_name,
        }
