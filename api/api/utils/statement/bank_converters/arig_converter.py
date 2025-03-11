from ..base_converter import BaseStatementConverter
import pandas as pd
import numpy as np
import tabula
import pdfplumber
import logging
import re
from typing import Dict, Any

logger = logging.getLogger(__name__)

class ArigBankConverter(BaseStatementConverter):
    """Converter for Arig Bank statements"""
    
    def convert(self, file_path: str) -> pd.DataFrame:
        # Extract and process data
        df = self._extract_and_process_data(file_path)
        
        # Add metadata
        df = self._add_metadata(df, file_path)
        
        # Standardize output
        return self.standardize_dataframe(df)

    def _extract_and_process_data(self, file_path: str) -> pd.DataFrame:
        """Extract and process data from PDF"""
        # Extract tables
        table_settings = {"vertical_strategy": "lines", "horizontal_strategy": "lines"}
        all_rows = []
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                tables = page.extract_tables(table_settings)
                for table in tables:
                    all_rows.extend(table)

        # Convert to DataFrame
        df = pd.DataFrame(all_rows)
        df.columns = df.iloc[0]
        df = df[1:].reset_index(drop=True)

        # Rename columns
        df = df.rename(
            columns={
                "Гүйлгээний огноо": "datetime_column",
                "Гүйлгээний дугаар": "journal_no",
                "Гүйлгээний утга": "description",
                "Хаанаас хаашаа": "where_to_where",
                "Орлого": "income",
                "Зарлага": "expense",
                "Үлдэгдэл": "balance",
                "Огноо": "datetime_column",
                "№": "iluu",
                "Байршил": "branch_no",
                "Харьцсан\nдансны нэр": "transfer_account_name",
                "Банкны\nнэр": "transfer_account_bank",
                "Харьцсан\nдансны дугаар": "transfer_account",
                "Дансны нэр": "transfer_account_name",
                "Банкны нэр": "transfer_account_bank",
                "Ханш": "currency",
            }
        )

        # Clean data
        df = df.replace("\n", " ", regex=True)
        df = df.replace("", np.nan)
        df = self._combine_rows(df, "datetime_column")
        df = df.dropna(subset=["datetime_column"])

        # Process transfer account
        df["transfer_account"] = df["transfer_account"].replace(["", " "], pd.NA)
        df["transfer_account"] = df["transfer_account"].fillna(0)
        df["transfer_account_name"] = df["transfer_account_name"].astype(str)

        # Extract transfer account info from description
        df[["transfer_account_name", "description"]] = df["description"].apply(
            lambda x: pd.Series(self._extract_and_remove_bank_info(x))
        )

        # Calculate transaction type
        df["type_1"] = np.where(df["income"].notna(), "Income", "Expense")

        df = df[self.required_columns]
        
        return df

    def _extract_and_remove_bank_info(self, description: str) -> tuple:
        """Extract and remove bank info from description"""
        if not isinstance(description, str):
            return None, description
            
        match = re.search(r"\(.*?\bбанк\b\s+(.*?)\)", description)
        if match:
            bank_info = match.group(1).strip()
            updated_description = re.sub(r"\(.*?\bбанк\b\s+.*?\)", "", description).strip()
            return bank_info, updated_description
            
        return None, description

    def _add_metadata(self, df: pd.DataFrame, file_path: str) -> pd.DataFrame:
        """Add bank-specific metadata"""
        metadata = self._extract_metadata_from_pdf(file_path)
        df["bank_name"] = "АРИГ БАНК"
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
        
        # Extract user name
        user_name = df_constant_values.iloc[3, 2]
        name_parts = user_name.split(" ")
        if len(name_parts) > 2:
            first_name = user_name
            last_name = "Байгууллага"
        else:
            first_name, last_name = name_parts

        # Extract account number
        account_number = "".join(re.findall(r"\d+", df_constant_values.iloc[5, 2]))
        
        return {
            "account_number": account_number,
            "first_name": first_name,
            "last_name": last_name
        } 