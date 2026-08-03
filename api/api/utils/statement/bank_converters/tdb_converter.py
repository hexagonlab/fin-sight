from ..base_converter import BaseStatementConverter
import pandas as pd
import numpy as np
import tabula
import pdfplumber
import logging
import re
from typing import Dict, Any

logger = logging.getLogger(__name__)


class TDBConverter(BaseStatementConverter):
    """Converter for Trade & Development Bank statements"""

    def __init__(self):
        super().__init__()
        self.format = None  # Will be set during conversion

    def convert(self, file_path: str) -> pd.DataFrame:
        df = self._convert_qr_format(file_path)

        # Add metadata
        df = self._add_metadata(df, file_path)

        # Standardize output
        return self.standardize_dataframe(df)

    def _determine_format(self, file_path: str) -> str:
        """Determine which TDB format we're dealing with"""
        try:
            # Try web format first
            df = self._extract_web_tables(file_path)
            if df is not None:
                return "web"
        except:
            pass
        return "qr"

    def _convert_qr_format(self, file_path: str) -> pd.DataFrame:
        """Convert QR format statements"""
        number_of_pages = self._count_pages(file_path)
        dfs = []

        for page_number in range(1, number_of_pages + 1):
            if page_number == 1:
                df = tabula.read_pdf(
                    file_path,
                    pages=page_number,
                    stream=True,
                    encoding="utf-8",
                    pandas_options={"header": None},
                    area=(150.00, 0.00, 1200.00, 820.00),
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
                    area=(20.00, 0.00, 1200.00, 820.00),
                    multiple_tables=True,
                    silent=True,
                )

            if df is not None:
                for table in df:
                    table = pd.DataFrame(table)
                    column_count = len(table.columns)
                    table.rename(
                        columns={i: f"column{i + 1}" for i in range(column_count)},
                        inplace=True,
                    )
                    if column_count == 7:
                        table.rename(
                            columns={
                                "column1": "datetime_column",
                                "column2": "branch_no",
                                "column3": "expense",
                                "column4": "currency",
                                "column5": "transfer_account",
                                "column6": "balance",
                                "column7": "description",
                            },
                            inplace=True,
                        )
                        table["transfer_account_name"] = ""
                    elif column_count == 8:
                        table.rename(
                            columns={
                                "column1": "datetime_column",
                                "column2": "branch_no",
                                "column3": "income",
                                "column4": "expense",
                                "column5": "currency",
                                "column6": "transfer_account",
                                "column7": "balance",
                                "column8": "description",
                            },
                            inplace=True,
                        )
                        table["transfer_account_name"] = ""
                    else:
                        table.rename(
                            columns={
                                "column1": "datetime_column",
                                "column10": "description",
                                "column7": "transfer_account",
                                "column8": "transfer_account_name",
                                "column3": "branch_no",
                                "column4": "income",
                                "column5": "expense",
                                "column9": "balance",
                            },
                            inplace=True,
                        )
                    table["page_number"] = page_number
                    dfs.append(table)
        # logger.info("dfs: %s", dfs)

        df = pd.concat(dfs, ignore_index=True)

        df = df[~df["datetime_column"].str.contains("Огноо", na=False)]
        logger.info("data: %s", df.head())
        df = self._process_qr_data(df)
        return df

    def _process_qr_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Process QR format data"""
        # Remove rows after "Нийт"
        niit_indexes = df[df["datetime_column"].str.contains("Нийт", na=False)].index
        if len(niit_indexes) > 0:
            df = df.iloc[: niit_indexes[0]].copy()
        else:
            df = df.copy()

        # Some TDB exports may miss one or more expected columns due to
        # PDF table extraction shifts. Fill missing columns to avoid hard fail.
        for col in self.required_columns:
            if col not in df.columns:
                if col in ["income", "expense", "balance"]:
                    df[col] = 0
                else:
                    df[col] = ""

        df = df[self.required_columns].copy()

        return df

    def _add_metadata(self, df: pd.DataFrame, file_path: str) -> pd.DataFrame:
        """Add bank-specific metadata"""
        metadata = self._extract_metadata_from_pdf(file_path)
        df["bank_name"] = "ХУДАЛДАА ХӨГЖЛИЙН БАНК"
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
            area=(0.00, 00.00, 150.00, 820.00),
            multiple_tables=True,
            silent=True,
        )
        df_constant_values = pd.concat(constant_values_df, ignore_index=True)
        df_constant_values = df_constant_values.dropna(how="all").reset_index(drop=True)
        logger.info("df constants: %s", df_constant_values.head())

        # Extract user name
        user_name = df_constant_values.iloc[2, 0]
        account_number = df_constant_values.iloc[3, 0]

        match5 = re.search(r"Харилцагч:\s*(.+?)\s*(\(\d+\))", user_name)
        if match5:
            first_name = match5.group(1)
            name_parts = first_name.split()
            if len(name_parts) > 2:
                last_name = "Байгууллага"
            else:
                first_name, last_name = name_parts

        match6 = re.search(r"Дансны дугаар:\s*(\d+)", account_number)
        if match6:
            account_number = match6.group(1)

        return {
            "account_number": account_number,
            "first_name": first_name,
            "last_name": last_name,
        }

    def _count_pages(self, file_path: str) -> int:
        """Count number of pages in PDF"""
        with pdfplumber.open(file_path) as pdf:
            return len(pdf.pages)
