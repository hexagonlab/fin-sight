from ..base_converter import BaseStatementConverter
import pandas as pd
import numpy as np
import tabula
import pdfplumber
import logging
import re
from typing import Dict, Any

logger = logging.getLogger(__name__)

class CapitronBankConverter(BaseStatementConverter):
    """Converter for Capitron Bank statements"""
    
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

        default_acc_name = "Харьцсан данс"
        if 'Харьцсан данс / Нэр' in df.columns:
           default_acc_name = "Харьцсан данс / Нэр"
        # Rename columns
        df = df.rename(
            columns={
                "Огноо": "datetime_column_date",
                "Гүйлгээний дугаар": "journal_no",
                "Гүйлгээний дугаар": "journal_no",
                "Гүйлгээний утга": "description",
                "Хаанаас хаашаа": "where_to_where",
                "Орлого": "income",
                "Зарлага": "expense",
                "Үлдэгдэл": "balance",
                "№": "iluu",
                "Теллер": "branch_no_1",
                "Гүйлгээний\nбайршил": "branch_no_2",
                "Харьцсан\nдансны нэр": "transfer_account_name",
                "Банкны\nнэр": "transfer_account_bank",
                default_acc_name: "transfer_account",
                "Дансны нэр": "transfer_account_name",
                "Банкны нэр": "transfer_account_bank",
                "Ханш": "currency",
            }
        )

        # Process datetime
        df["datetime_column_date"].replace("", np.nan, inplace=True)
        df = self._combine_rows(df)
        df = df[df["datetime_column_date"] != "Огноо"]
        df["datetime_column"] = pd.to_datetime(
            df["datetime_column_date"], 
            errors="coerce", 
            infer_datetime_format=True
        )
        df["datetime_column"] = df["datetime_column"].dt.strftime("%Y/%m/%d %H:%M")
        df["datetime_column"] = pd.to_datetime(df["datetime_column"], format="%Y/%m/%d %H:%M")
        df.drop(["datetime_column_date"], axis=1, inplace=True)

        # Process branch number
        df["branch_no"] = 0

        # Process description and transfer account info
        df["description"] = df["description"].str.upper()
        df["transfer_account_name"] = df["description"].apply(
            lambda x: x.split("ТӨРИЙН САН")[1].strip()
            if "ТӨРИЙН САН" in x
            else (x.split("БАНК")[1].strip() if "БАНК" in x else np.nan)
        )

        # Process transfer account
        df["transfer_account"] = df["transfer_account"].astype(str).str.replace(r"\D", "", regex=True)
        df["transfer_account"] = df["transfer_account"].replace("", np.nan)
        df["transfer_account"] = df["transfer_account"].fillna(0).astype(int)

        df = df[self.required_columns]
        
        return df

    def _combine_rows(self, df: pd.DataFrame) -> pd.DataFrame:
        """Combine split rows in DataFrame"""
        result = []
        temp_row = None
        
        for index, row in df.iterrows():
            if pd.notna(row["datetime_column_date"]):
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

    def _add_metadata(self, df: pd.DataFrame, file_path: str) -> pd.DataFrame:
        """Add bank-specific metadata"""
        metadata = self._extract_metadata_from_pdf(file_path)
        df["bank_name"] = "КАПИТРОН БАНК"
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
            area=(0.00, 00.00, 240.00, 820.00),
            multiple_tables=True,
            silent=True,
        )
        df_constant_values = pd.concat(constant_values_df, ignore_index=True)
        df_constant_values = df_constant_values.head(9)
        df_constant_values = df_constant_values.dropna(axis=1, how='all')

        logger.info("df constant %s", df_constant_values)
        # Extract user name
        acc_index = df_constant_values[df_constant_values.iloc[:, 0].str.contains('Дансны дугаар', na=False)].index
        acc_name_index = df_constant_values[df_constant_values.iloc[:, 0].str.contains('Дансны нэр', na=False)].index
        user_name = df_constant_values.iloc[acc_name_index[0], 1]
        logger.info("username %s", user_name)
        user_name = user_name.replace("()", "")
        name_parts = user_name.split(" ")
        if len(name_parts) > 2:
            first_name = user_name
            last_name = "Байгууллага"
        else:
            first_name, last_name = name_parts

        # Extract account number
        account_number = df_constant_values.iloc[acc_index[0], 1]
        account_number = re.sub(r"\D", "", account_number)
        
        return {
            "account_number": account_number,
            "first_name": first_name,
            "last_name": last_name
        } 