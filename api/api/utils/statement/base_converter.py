from typing import Dict, Any, Optional
import pandas as pd
import numpy as np
import logging
import re
from .interfaces import StatementConverter
import fitz

logger = logging.getLogger(__name__)


class BaseStatementConverter(StatementConverter):
    """Base class for all bank statement converters"""

    def __init__(self):
        self.required_columns = [
            "datetime_column",
            "branch_no",
            "transfer_account",
            "transfer_account_name",
            "description",
            "income",
            "expense",
            "balance",
        ]

    def _extract_metadata_from_pdf(self, file_path: str) -> Dict[str, Any]:
        """Extract metadata from PDF"""
        return {}

    def convert(self, file_path: str) -> pd.DataFrame:
        """Convert bank statement PDF to standardized DataFrame"""
        raise NotImplementedError

    def standardize_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """Standardize DataFrame and handle data conversion errors"""
        # Add error columns
        df["datetime_error"] = ""
        df["numeric_error"] = ""

        # Process datetime with error tracking
        df["datetime_column_orig"] = df[
            "datetime_column"
        ]  # Keep original for error reference
        df["datetime_column"] = df["datetime_column"].apply(self._safe_convert_datetime)
        df.loc[df["datetime_column"].isna(), "datetime_error"] = df[
            "datetime_column_orig"
        ]
        df = df.drop("datetime_column_orig", axis=1)

        # Process numeric columns with error tracking
        numeric_columns = ["income", "expense", "balance"]
        for col in numeric_columns:
            if col in df.columns:
                df[f"{col}_orig"] = df[col]  # Keep original for error reference
                df[col] = df[col].apply(lambda x: self._safe_convert_numeric(x, col))
                # Track errors
                mask = df[col] == 0
                df.loc[mask, "numeric_error"] = df.loc[mask].apply(
                    lambda row: "; ".join(
                        filter(
                            None,
                            [
                                row["numeric_error"],  # Keep existing errors
                                f"{col}:{row[f'{col}_orig']}"
                                if pd.isna(row[f"{col}_orig"]) or pd.isna(row[f"{col}"])
                                else "",
                            ],
                        )
                    ),
                    axis=1,
                )
                # df = df.drop(f'{col}_orig', axis=1)

        # Calculate txn_amount after safe conversion of income and expense
        df["txn_amount"] = df["income"].fillna(0) + df["expense"].fillna(0)
        df["type_1"] = np.where(df["income"] == 0, "Expense", "Income")
        df["type_1"] = np.where(df["txn_amount"] == 0, "Error", df["type_1"])
        df["balance"] = df["balance"].fillna(0)
        df["txn_amount"] = df["txn_amount"].fillna(0)
        df.drop(columns=["income", "expense"], inplace=True)

        # Clean up error messages
        df["numeric_error"] = df["numeric_error"].str.strip("; ")

        # Log summary of errors
        date_errors = (df["datetime_error"].fillna("").astype(str).str.strip() != "").sum()
        amount_errors = (
            df["numeric_error"].fillna("").astype(str).str.strip() != ""
        ).sum()
        if date_errors or amount_errors:
            logger.warning(
                f"Conversion errors found - Dates: {date_errors}, Amounts: {amount_errors}"
            )

        return df

    def _safe_convert_datetime(self, val: Any) -> pd.Timestamp:
        """Safely convert value to datetime"""
        try:
            return pd.to_datetime(val)
        except Exception as e:
            logger.warning(f"Error converting datetime value '{val}': {str(e)}")
            return pd.NaT

    def _safe_convert_numeric(self, val: Any, column_name: str) -> float:
        """Safely convert value to float"""
        try:
            logger.debug(f"Converting {column_name} value '{val}'")
            if pd.isna(val) or val is None or pd.isnull(val) or val != val:
                return 0.0
            raw_val = str(val).replace("\n", " ").strip()
            if raw_val == "":
                return 0.0
            # Some statement rows contain labels in numeric cells (e.g. fee headers).
            # Treat non-numeric text as zero without raising noisy warnings.
            if not re.search(r"\d", raw_val):
                return 0.0

            # Parse the first numeric token to handle OCR merges like "99,900.00 1.00".
            normalized = raw_val.replace(",", "")
            if re.match(r"^\d{4}\.\d{2}\b", normalized):
                return 0.0

            matches = re.findall(r"-?\d+(?:\.\d+)?", normalized)
            if not matches:
                return 0.0

            parsed = abs(float(matches[0]))

            # Guard against account-like long numbers leaking into amount columns.
            if parsed > 1e10:
                return 0.0

            return parsed
        except Exception as e:
            logger.debug(f"Skipping malformed {column_name} value '{val}': {str(e)}")
            return 0.0

    def extract_metadata(self, df: pd.DataFrame, bank_name: str) -> Dict[str, Any]:
        """Extract standard metadata from DataFrame"""
        return {
            "bank_name": bank_name,
            "account_number": df["user_account_no"].iloc[0]
            if "user_account_no" in df
            else None,
            "first_name": df["first_name"].iloc[0] if "first_name" in df else None,
            "last_name": df["last_name"].iloc[0] if "last_name" in df else None,
        }

    def process_description(self, description: str) -> Optional[str]:
        """Extract account number from description if present"""
        import re

        match = re.search(r"(?<=\s)\d{10}(?=\s)|(?<=\s)\d{12}(?=\s)", str(description))
        return match.group() if match else None

    def extract_transfer_name(self, description: str) -> Optional[str]:
        """Extract transfer account name from description"""
        if "ХААНААС: " in str(description):
            words = description.split()
            try:
                index = words.index("ХААНААС:") + 1
                while index < len(words) and not words[index].isalpha():
                    index += 1
                if index < len(words):
                    return " ".join(words[index : index + 2])
            except:
                pass
        return None

    def _extract_first_page_text(self, file_path: str) -> str:
        """Extract text from first page"""
        doc = fitz.open(file_path)
        first_page = doc[0]
        page_height = first_page.rect.height
        top_third_height = page_height / 3
        top_third_rect = fitz.Rect(0, 0, first_page.rect.width, top_third_height)
        return first_page.get_text("text", clip=top_third_rect)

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
