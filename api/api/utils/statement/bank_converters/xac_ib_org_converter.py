from api.utils.statement.bank_converters.xac_ib_converter import XacIBConverter
import pandas as pd
import numpy as np
import tabula
import logging
import re
from typing import Dict, Any

logger = logging.getLogger(__name__)

class XacIBOrgConverter(XacIBConverter):
    """Converter for XAC Bank internet banking statements"""
    
    def convert(self, file_path: str) -> pd.DataFrame:
        # Extract and process data
        df = self._extract_and_process_data(file_path)
        
        # Add metadata
        df = self._add_metadata(df, file_path)
        
        # Standardize output
        return self.standardize_dataframe(df)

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
        
        if (col_len == 8):
            df["branch_no"] = df[f"column2"].fillna(0)
        else:
            # Set default branch number to 0 when not available
            count_row = df.shape[0]
            default_val = pd.Series(["s" for k in range(1, count_row + 1)])
            df = df.assign(branch_no=default_val)
            
        # Process transfer account
        pattern = r"-([\d]+)\s([^\d]+)"
        df[["transfer_account", "transfer_account_name"]] = df[
            "column4"
        ].str.extract(pattern)
        df[["transfer_account", "transfer_account_name"]] = df[
            ["transfer_account", "transfer_account_name"]
        ].fillna("")

        # Process description
        df["description"] = df[f"column{4 + start}"].fillna("")
        df["description"] = df["description"].astype(str)

        # Process income/expense
        df["income"] = df[f"column{5 + start}"].replace("-", "0")
        
        df["expense"] = df[f"column{6 + start}"].replace("-", "0")

        # Process balance
        df["balance"] = df[f"column{7 + start}"]

        df = df[self.required_columns]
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
        user_name = df_constant_values.iloc[3, 0]
        user_name = user_name.replace("Данс эзэмшигчийн нэр: ", "")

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
            "last_name": last_name
        } 