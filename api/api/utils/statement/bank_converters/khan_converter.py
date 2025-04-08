from ..base_converter import BaseStatementConverter
import pandas as pd
import numpy as np
import tabula
import pdfplumber
import logging
import re
from typing import Dict, Any

logger = logging.getLogger(__name__)

class KhanBankConverter(BaseStatementConverter):
    """Converter for Khan Bank statements"""
    
    def convert(self, file_path: str) -> pd.DataFrame:
        # Read PDF tables
        df = self._extract_tables(file_path)
        
        # Process the data
        df = self._preprocess_data(df)
        
        # Add metadata
        df = self._add_metadata(df, file_path)
        
        # Standardize output
        return self.standardize_dataframe(df)

    def _extract_tables(self, file_path: str) -> pd.DataFrame:
        """Extract tables from PDF"""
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
                    area=(160.00, 0.00, 1200.00, 820.00),
                    multiple_tables=True,
                    silent=True,
                )
                if len(df) > 0:
                    df[0] = df[0].iloc[:-1]
            else:
                df = tabula.read_pdf(
                    file_path,
                    pages=page_number,
                    stream=True,
                    encoding="utf-8",
                    pandas_options={"header": None},
                    area=(35.00, 0.00, 1200.00, 820.00),
                    multiple_tables=True,
                    silent=True,
                )
                if len(df) > 0:
                    df[0] = df[0].iloc[1:-1]
            if df is not None:
                dfs.extend(df)
                
        final_df = pd.concat(dfs, ignore_index=True)
        final_df.rename(
            columns={i: f"column{i + 1}" for i in range(len(final_df.columns))},
            inplace=True,
        )
        return final_df

    def _preprocess_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Preprocess the extracted data"""
        # Rename columns
        df = df.rename(
            columns={
                "column1": "datetime_column",
                "column2": "branch_no",
                "column4": "expense",
                "column5": "income",
                "column6": "balance",
                "column7": "description",
                "column8": "transfer_account",
            }
        )

        # Clean and convert datetime
        df["datetime_column"] = df["datetime_column"].str.replace(
            r"\b(2[4-9]|[3-9][0-9]):([6-9][0-9])\b", "00:00", regex=True
        )

        df["branch_no"] = df["branch_no"].fillna(0)

        # Process transfer account info
        df["transfer_account"] = df["transfer_account"].fillna(0)
        
        # Extract transfer account name from description
        df["transfer_account_name"] = df["description"].apply(self.extract_transfer_name)
        
        # Process description and transfer account
        df["transfer_account_new"] = df["description"].apply(self.process_description)
        df["transfer_account"] = df.apply(
            lambda x: x["transfer_account_new"] if x["transfer_account_new"] else x["transfer_account"],
            axis=1
        )
        
        # Clean up description
        df["description"] = df.apply(
            lambda x: re.sub(
                r"(?<=\s)\d{10}(?=\s)|(?<=\s)\d{12}(?=\s)", "", x["description"]
            ).strip() if x["transfer_account_new"] else x["description"],
            axis=1
        )
         
        return df[self.required_columns]

    def _add_metadata(self, df: pd.DataFrame, file_path: str) -> pd.DataFrame:
        """Add bank-specific metadata"""
        metadata = self._extract_metadata_from_pdf(file_path)
        df["bank_name"] = "ХААН БАНК"
        df["user_account_no"] = metadata["account_number"]
        df["first_name"] = metadata["first_name"]
        df["last_name"] = metadata["last_name"]
        return df
    def _find_account_number(self, cleaned_df):
        for row in cleaned_df.values.flatten():
            if isinstance(row, str):
                match = re.search(r"\b\d{10}\b", row)
                if match:
                    return match.group()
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
        user_name = df_constant_values.iloc[2, 1]
        name_parts = user_name.split(" ") if isinstance(user_name, str) else ['unknown', 'unknown']
        if len(name_parts) > 2:
            first_name = user_name
            last_name = "Байгууллага"
        elif len(name_parts) == 1:
            first_name = name_parts[0]
            last_name = "Байгууллага"
        else:
            first_name, last_name = name_parts

        account_number = self._find_account_number(df_constant_values) 
        
        return {
            "account_number": account_number,
            "first_name": first_name,
            "last_name": last_name
        }

    def _count_pages(self, file_path: str) -> int:
        """Count number of pages in PDF"""
        with pdfplumber.open(file_path) as pdf:
            return len(pdf.pages) 
        
