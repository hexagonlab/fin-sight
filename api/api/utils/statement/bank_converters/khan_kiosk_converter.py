from ..base_converter import BaseStatementConverter
import pandas as pd
import numpy as np
import tabula
import pdfplumber
import logging
import re
from typing import Dict, Any

logger = logging.getLogger(__name__)


class KhanKioskConverter(BaseStatementConverter):
    """Converter for Khan Bank kiosk statements (both old and new formats)"""

    def __init__(self):
        super().__init__()
        self.format = None  # Will be set during conversion
        self.keywords = {
            # ... existing keywords ...
            "khan_kiosk": [
                "Харилцагчийн нэр",
                "Хамтран эзэмшигч",
                "Дансны төрөл",
                "Дансны дугаар",
                "IBAN no",
                "Валютын төрөл",
                "Салбар",
                "www.khanbank.com",
            ],
            "khan_kiosk2": [
                "Харилцагчийн нэр:",
                "Интервал:",
                "Дансны дугаар:",
                "IBAN no:",
            ],
            # ... other banks ...
        }

    def convert(self, file_path: str) -> pd.DataFrame:
        # Determine format
        self.format = self._determine_format(file_path)
        logger.info("format: %s", self.format)
        # Read PDF tables

        if self.format == "new":
            df = self._extract_tables_new(file_path)
        else:
            df = self._extract_tables(file_path)

        # Process the data
        df = self._preprocess_data(df)

        # Add metadata
        df = self._add_metadata(df, file_path)

        # Standardize output
        return self.standardize_dataframe(df)

    def _determine_format(self, file_path: str) -> str:
        """Determine which kiosk format we're dealing with"""
        text = self._extract_first_page_text(file_path)

        # Check for new format indicators
        new_format_keywords = [
            "Харилцагчийн нэр:",
            "Интервал:",
            "Дансны дугаар:",
            "IBAN no:",
        ]
        matching_words = [keyword for keyword in new_format_keywords if keyword in text]

        logger.info("matching words %s %s", matching_words)
        if all(keyword in text for keyword in new_format_keywords):
            return "new"
        return "old"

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
                    area=(0.00, 0.00, 1200.00, 820.00),
                    multiple_tables=True,
                    silent=True,
                )
                if len(df) > 0:
                    df[0] = df[0].iloc[:-1]
            if df is not None:
                dfs.extend(df)

        final_df = pd.concat(dfs, ignore_index=True)
        final_df.rename(
            columns={i: f"column{i + 1}" for i in range(len(final_df.columns))},
            inplace=True,
        )
        return final_df

    def _extract_tables_new(self, pdf_path):
        # bagananuudiin bairshliig vertical line zurj olow

        columns = [12, 42, 80, 105, 147, 200, 250, 317, 360, 527, 580]

        # Define the column names for the DataFrame
        column_names = [
            "Col1",
            "Col2",
            "Col3",
            "Col4",
            "Col5",
            "Col6",
            "Col7",
            "Col8",
            "Col9",
            "Col10",
        ]

        # Initialize an empty list to store table rows
        all_data = []

        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                chars = page.chars
                rows = {}
                for char in chars:
                    y = round(char["top"], 1)
                    if y not in rows:
                        rows[y] = []
                    rows[y].append(char)

                # Process each row
                for y, row_chars in sorted(rows.items()):
                    row_data = []
                    for i in range(len(columns) - 1):
                        x_start = columns[i]
                        x_end = columns[i + 1]

                        # Extract text for the column
                        cell_text = ""
                        for char in row_chars:
                            if x_start <= char["x0"] < x_end:
                                cell_text += char["text"]
                        row_data.append(cell_text.strip())

                    # Add the row to the table
                    all_data.append(row_data)

            # Create a DataFrame from the extracted data
            df = pd.DataFrame(all_data, columns=column_names)
        return df

    def _preprocess_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Preprocess the data using appropriate method based on format"""
        if self.format == "new":
            return self._preprocess_data_new_format(df)
        return self._preprocess_data_old_format(df)

    def _preprocess_data_new_format(self, df: pd.DataFrame) -> pd.DataFrame:
        """Preprocess data for new format statements"""
        df.rename(
            columns={
                "Col1": "no",
                "Col2": "datetime_column_date_day",
                "Col3": "datetime_column_date_time",
                "Col4": "branch_no",
                "Col5": "beginning_balance",
                "Col6": "expense",
                "Col7": "income",
                "Col8": "balance",
                "Col9": "description",
                "Col10": "transfer_account",
            },
            inplace=True,
        )
        df = df.iloc[8:].reset_index(drop=True)
        # Replace empty strings or whitespace-only values with NaN
        df["no"] = df["no"].replace(r"^\s*$", np.nan, regex=True)

        # Define a function to check if a value is numeric or NaN
        def is_numeric_or_nan(value):
            # Check if the value is NaN
            if pd.isna(value):
                return True
            # Check if the value is numeric (integer or float)
            if isinstance(value, (int, float)):
                return True
            # Check if the value is a string representation of a number
            if isinstance(value, str) and value.isdigit():
                return True
            return False

        # Apply the function to filter the DataFrame
        df = df[df["no"].apply(is_numeric_or_nan)]
        df["description"] = df["description"].replace(r"^\s*$", np.nan, regex=True)

        def combine_surrounding_rows(df):
            rows_to_drop = []  # Collect indices of rows to drop

            for index, row in df.iterrows():
                # Check if the current row has a non-NaN value in 'no'
                if pd.notna(row["no"]):
                    prev_index = index - 1
                    next_index = index + 1

                    # Check if previous and next rows exist and their 'no' values are NaN
                    if prev_index in df.index and next_index in df.index:
                        if pd.isna(df.at[prev_index, "no"]) and pd.isna(
                            df.at[next_index, "no"]
                        ):
                            # Combine values into the current row
                            prev_description = (
                                str(df.at[prev_index, "description"])
                                if pd.notna(df.at[prev_index, "description"])
                                else ""
                            )
                            next_description = (
                                str(df.at[next_index, "description"])
                                if pd.notna(df.at[next_index, "description"])
                                else ""
                            )
                            current_description = (
                                str(row["description"])
                                if pd.notna(row["description"])
                                else ""
                            )

                            # Update the current row's description
                            df.at[index, "description"] = (
                                f"{prev_description} {current_description} {next_description}".strip()
                            )

                            # Combine transfer account numbers if applicable
                            prev_transfer = (
                                str(df.at[prev_index, "transfer_account"])
                                if pd.notna(df.at[prev_index, "transfer_account"])
                                else ""
                            )
                            next_transfer = (
                                str(df.at[next_index, "transfer_account"])
                                if pd.notna(df.at[next_index, "transfer_account"])
                                else ""
                            )
                            current_transfer = (
                                str(row["transfer_account"])
                                if pd.notna(row["transfer_account"])
                                else ""
                            )
                            df.at[index, "transfer_account"] = (
                                f"{prev_transfer} {current_transfer} {next_transfer}".strip()
                            )

                            # Mark previous and next rows for removal
                            rows_to_drop.extend([prev_index, next_index])

            # Drop the marked rows
            df = df.drop(rows_to_drop).reset_index(drop=True)
            return df

        df = combine_surrounding_rows(df)

        def concatenate_into_above(df):
            rows_to_drop = []  # Collect indices of rows to drop

            for index, row in df.iterrows():
                # Check if the current row's 'no' column is NaN
                if pd.isna(row["no"]):
                    prev_index = index - 1

                    # Ensure the previous row exists
                    if prev_index in df.index:
                        # Concatenate descriptions
                        prev_description = (
                            str(df.at[prev_index, "description"])
                            if pd.notna(df.at[prev_index, "description"])
                            else ""
                        )
                        current_description = (
                            str(row["description"])
                            if pd.notna(row["description"])
                            else ""
                        )
                        df.at[prev_index, "description"] = (
                            f"{prev_description} {current_description}".strip()
                        )

                        # Concatenate transfer account numbers
                        prev_transfer = (
                            str(df.at[prev_index, "transfer_account"])
                            if pd.notna(df.at[prev_index, "transfer_account"])
                            else ""
                        )
                        current_transfer = (
                            str(row["transfer_account"])
                            if pd.notna(row["transfer_account"])
                            else ""
                        )
                        df.at[prev_index, "transfer_account"] = (
                            f"{prev_transfer} {current_transfer}".strip()
                        )

                        # Mark the current row for removal
                        rows_to_drop.append(index)

            # Drop rows marked for removal
            df = df.drop(rows_to_drop).reset_index(drop=True)
            return df

        df = concatenate_into_above(df)
        df["datetime_column"] = pd.to_datetime(
            df["datetime_column_date_day"] + " " + df["datetime_column_date_time"],
            format="%Y/%m/%d %H:%M",
        )
        df.drop(
            columns=["datetime_column_date_day", "datetime_column_date_time", "no"],
            inplace=True,
        )
        df["branch_no"] = df["branch_no"].astype(int)
        df["transfer_account"].fillna(0, inplace=True)
        df["transfer_account"] = df["transfer_account"].replace("", "0")
        df["transfer_account"] = (
            pd.to_numeric(df["transfer_account"], errors="coerce").fillna(0).astype(int)
        )
        df["transfer_account_name"] = np.nan
        df["transfer_account_name"] = df["transfer_account_name"].astype(str)

        df = df[self.required_columns]

        df["datetime_column"] = pd.to_datetime(df["datetime_column"], errors="coerce")
        df["datetime_column"] = df["datetime_column"].apply(
            lambda x: x if pd.notnull(x) else pd.NaT
        )
        df["datetime_column"] = df["datetime_column"].fillna(method="ffill")

        def is_valid_account_number(s):
            if len(s) == 10 and s.isdigit() and s.startswith("5"):
                return True
            else:
                return False

        def update_transfer_account_and_description(description, transfer_account):
            words = description.split()
            if len(words) > 0:
                last_word = words[-1]
                if is_valid_account_number(last_word):
                    return last_word, " ".join(words[:-1])
            return transfer_account, description

        def process_description(description):
            match = re.search(r"(?<=\s)\d{10}(?=\s)|(?<=\s)\d{12}(?=\s)", description)
            if match:
                return match.group()
            return None

        def extract_transfer_account_name(description):
            if "ХААНААС:" in description:
                words = description.split()
                if "ХААНААС:" in words:
                    index = words.index("ХААНААС:") + 1
                    while index < len(words) and not words[index].isalpha():
                        index += 1
                    if index < len(words):
                        return " ".join(words[index : index + 2])
            return None

        df["transfer_account"], df["description"] = zip(
            *df.apply(
                lambda row: update_transfer_account_and_description(
                    row["description"], row["transfer_account"]
                ),
                axis=1,
            )
        )
        df["transfer_account"] = df["transfer_account"].astype(int)
        df["transfer_account_new"] = df["description"].apply(process_description)
        df["transfer_account"] = df.apply(
            lambda x: (
                x["transfer_account_new"]
                if x["transfer_account_new"]
                else x["transfer_account"]
            ),
            axis=1,
        )
        df["description"] = df.apply(
            lambda x: (
                re.sub(
                    r"(?<=\s)\d{10}(?=\s)|(?<=\s)\d{12}(?=\s)", "", x["description"]
                ).strip()
                if x["transfer_account_new"]
                else x["description"]
            ),
            axis=1,
        )
        df.drop(columns=["transfer_account_new"], inplace=True)
        df["transfer_account"] = df["transfer_account"].astype(int)
        df["new_transfer_account_name"] = df["description"].apply(
            extract_transfer_account_name
        )
        df["transfer_account_name"] = df.apply(
            lambda row: (
                row["new_transfer_account_name"]
                if row["new_transfer_account_name"]
                else row["transfer_account_name"]
            ),
            axis=1,
        )
        df["description"] = df["description"].apply(
            lambda desc: desc.replace("ХААНААС: ", "") if "ХААНААС: " in desc else desc
        )
        df.drop(columns=["new_transfer_account_name"], inplace=True)
        df["transfer_account_name"] = df["transfer_account_name"].str.upper()
        # Define the vertical lines for column boundaries

        return df

    def _preprocess_data_old_format(self, df: pd.DataFrame) -> pd.DataFrame:
        """Preprocess data for old format statements"""
        # Delete rows after "Нийт дүн"
        delete_niit_dun_row = df[df["column1"] == "Нийт дүн"].index
        if not delete_niit_dun_row.empty:
            delete_niit_dun_row = delete_niit_dun_row[0]
            df = df.iloc[:delete_niit_dun_row].reset_index(drop=True)

        # Merge date columns
        df = self._merge_date_columns(df)

        # Merge description rows
        df = self._merge_description_rows(df)

        # Process columns
        df = self._process_columns(df)

        return df

    def _merge_date_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Merge date columns if split"""

        def is_date(string):
            date_pattern = re.compile(r"^(0[1-9]|1[0-2])/([0-2][0-9]|3[0-1])/\d{4}$")
            return bool(date_pattern.match(str(string)))

        def merge_columns(row):
            if is_date(row["column2"]):
                row["column1"] = f"{row['column1']} {row['column2']}"
                row["column2"] = np.nan
            return row

        df = df.apply(merge_columns, axis=1)
        df[["column1_1", "column1_2"]] = df["column1"].str.split(" ", n=1, expand=True)
        df["column1_2"] = pd.to_datetime(df["column1_2"], errors="coerce").dt.date

        return df

    def _merge_description_rows(self, df: pd.DataFrame) -> pd.DataFrame:
        """Merge split description rows"""
        for col in ["column5", "column6", "column7"]:
            df[col] = df[col].fillna("")
            df = self._merge_column_rows(df, col)
        return df

    def _merge_column_rows(self, df: pd.DataFrame, column: str) -> pd.DataFrame:
        """Merge rows for a specific column"""
        merged_rows = [False] * len(df)
        for i in range(1, len(df) - 1):
            prev_val = df.loc[i - 1, "column1_2"]
            next_val = df.loc[i + 1, "column1_2"]
            if pd.isna(prev_val) and pd.isna(next_val) and not merged_rows[i - 1]:
                df.loc[i, column] = (
                    str(df.loc[i - 1, column])
                    + str(df.loc[i, column])
                    + str(df.loc[i + 1, column])
                )
                merged_rows[i - 1] = True
                merged_rows[i] = True
                merged_rows[i + 1] = True
        return df

    def _process_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Process and rename columns"""
        # Keep only rows with dates
        df_cleaned1 = df.dropna(subset=["column1_1"])
        df_cleaned2 = df_cleaned1.drop(columns=["column1"])

        def shift_values(row):
            if pd.isna(row["column2"]):
                row["column2"] = row["column3"]
                row["column3"] = row["column4"]
                row["column4"] = row["column5"]
                row["column5"] = row["column6"]
                row["column6"] = row["column7"]
                row["column7"] = np.nan
            return row

        df_cleaned3 = df_cleaned2.apply(shift_values, axis=1)
        df_cleaned4 = df_cleaned3

        def is_time_format(value):
            if isinstance(value, str) and value.strip() == "":
                return False
            try:
                pd.to_datetime(value, format="%H:%M")
                return True
            except ValueError:
                return False

        for index, row in df_cleaned4.iterrows():
            if not is_time_format(row["column5"]):
                df_cleaned4.at[index, "column11"] = row["column10"]
                df_cleaned4.at[index, "column10"] = row["column9"]
                df_cleaned4.at[index, "column9"] = row["column8"]
                df_cleaned4.at[index, "column8"] = row["column7"]
                df_cleaned4.at[index, "column7"] = row["column6"]
                df_cleaned4.at[index, "column6"] = row["column5"]
                df_cleaned4.at[index, "column5"] = row["column4"]
                df_cleaned4.at[index, "column4"] = ""

        df_cleaned5 = df_cleaned4.drop(columns=["column7"])

        def process_columns(row):
            if pd.isna(row["column3"]):
                return row
            else:
                values = str(row["column3"]).split()
                if len(values) == 2:
                    row["column3"] = values[0]
                    row["column4"] = values[1]
                elif len(values) > 2:
                    row["column3"] = values[0]
                    row["column4"] = " ".join(values[1:])
            return row

        df_cleaned6 = df_cleaned5.apply(process_columns, axis=1)
        cleaned_df = df_cleaned6
        cleaned_df["column1_2"] = cleaned_df["column1_2"].astype(str)
        cleaned_df["datetime_column"] = pd.to_datetime(
            cleaned_df["column1_2"] + " " + cleaned_df["column5"],
            format="%Y-%m-%d %H:%M",
            errors="coerce",
        )
        cleaned_df.drop(
            columns=["column1_2", "column5", "column1_1", "column3"], inplace=True
        )
        cleaned_df = cleaned_df.rename(
            columns={
                "datetime_column": "datetime_column",
                "column2": "branch_no",
                "column9": "expense",
                "column8": "income",
                "column10": "balance",
                "column6": "description",
                "column4": "transfer_account",
            }
        )
        logger.debug("cleaned renamed expense %s", cleaned_df["expense"])
        logger.debug("cleaned renamed income %s", cleaned_df["income"])
        logger.debug("cleaned renamed balance %s", cleaned_df["balance"])

        # Convert numeric columns
        cleaned_df["income"] = cleaned_df["income"].replace("", "0")

        cleaned_df["expense"] = cleaned_df["expense"].replace("", "0")

        # Process transfer account info
        # cleaned_df["transfer_account"] = 0
        cleaned_df["transfer_account_name"] = ""
        # cleaned_df["balance"] = 0.0  # Balance not available in kiosk statements

        # Drop unnecessary columns
        # columns_to_drop = [col for col in df.columns if col.startswith("column")]
        # df = df.drop(columns=columns_to_drop + ["income", "expense"])
        cleaned_df = cleaned_df[self.required_columns]
        return cleaned_df

    def _add_metadata(self, df: pd.DataFrame, file_path: str) -> pd.DataFrame:
        """Add bank-specific metadata"""
        metadata = self._extract_metadata_from_pdf(file_path)
        df["bank_name"] = "ХААН БАНК"
        df["user_account_no"] = metadata["account_number"]
        df["first_name"] = metadata["first_name"]
        df["last_name"] = metadata["last_name"]
        return df

    def _extract_metadata_from_pdf(self, file_path: str) -> Dict[str, Any]:
        """Extract metadata from PDF using appropriate method based on format"""
        if self.format == "new":
            return self._extract_metadata_new_format(file_path)
        return self._extract_metadata_old_format(file_path)

    def _extract_metadata_new_format(self, file_path: str) -> Dict[str, Any]:
        # Extract metadata from first page using pdfplumber
        columns2 = [12, 82, 170, 490]
        column_names2 = ["Col1", "Col2", "Col3"]
        all_data2 = []
        area = (0.00, 0.00, 530.00, 100.00)
        with pdfplumber.open(file_path) as pdf:
            page = pdf.pages[0]
            chars = page.within_bbox(area).chars
            rows = {}
            for char in chars:
                y = round(char["top"], 1)
                if y not in rows:
                    rows[y] = []
                rows[y].append(char)
            for y, row_chars in sorted(rows.items()):
                row_data = []
                for i in range(len(columns2) - 1):
                    x_start = columns2[i]
                    x_end = columns2[i + 1]
                    cell_text = ""
                    for char in row_chars:
                        if x_start <= char["x0"] < x_end:
                            cell_text += char["text"]
                    row_data.append(cell_text.strip())
                all_data2.append(row_data)
        constant_values_df = pd.DataFrame(all_data2, columns=column_names2)
        # Extract user name (different location in new format)
        user_name = None
        for _, row in constant_values_df.iterrows():
            if "Харилцагчийн нэр:" in str(row.values):
                user_name = str(row.values).split("Харилцагчийн нэр:")[1].strip()
                break

        name_parts = user_name.split(" ") if user_name else ["Unknown", "Unknown"]
        if len(name_parts) > 2:
            first_name = user_name
            last_name = "Байгууллага"
        elif len(name_parts) == 1:
            return name_parts[0], "байхгүй"
        else:
            first_name, last_name = name_parts

        # Extract account number (different location in new format)
        account_number = None
        for _, row in constant_values_df.iterrows():
            if "Дансны дугаар:" in str(row.values):
                account_number = str(row.values).split("Дансны дугаар:")[1].strip()
                break

        if account_number:
            account_number = account_number.replace(" (MNT)", "")
            account_number = account_number[-12:]
        else:
            account_number = "0"

        return {
            "account_number": account_number,
            "first_name": first_name,
            "last_name": last_name,
        }

    def _extract_metadata_old_format(self, file_path: str) -> Dict[str, Any]:
        """Extract metadata for old format statements"""
        # Existing metadata extraction code...
        columns2 = [12, 82, 170, 490]
        column_names2 = ["Col1", "Col2", "Col3"]
        all_data2 = []
        area = (0.00, 0.00, 530.00, 100.00)
        with pdfplumber.open(file_path) as pdf:
            page = pdf.pages[0]
            chars = page.within_bbox(area).chars
            rows = {}
            for char in chars:
                y = round(char["top"], 1)
                if y not in rows:
                    rows[y] = []
                rows[y].append(char)
            for y, row_chars in sorted(rows.items()):
                row_data = []
                for i in range(len(columns2) - 1):
                    x_start = columns2[i]
                    x_end = columns2[i + 1]
                    cell_text = ""
                    for char in row_chars:
                        if x_start <= char["x0"] < x_end:
                            cell_text += char["text"]
                    row_data.append(cell_text.strip())
                all_data2.append(row_data)
        constant_values_df = pd.DataFrame(all_data2, columns=column_names2)

        # Extract user name
        user_name = constant_values_df.iloc[2, 1]
        name_parts = user_name.split(" ")
        if len(name_parts) > 2:
            first_name = user_name
            last_name = "Байгууллага"
        elif len(name_parts) == 1:
            first_name = name_parts[0]
            last_name = "байхгүй"
        else:
            first_name, last_name = name_parts

        # Extract account number
        account_number = constant_values_df.iloc[4, 1]
        account_number = account_number.replace("MN", "").strip()
        account_number = re.sub(r"\D", "", account_number)

        return {
            "account_number": account_number,
            "first_name": first_name,
            "last_name": last_name,
        }

    def _count_pages(self, file_path: str) -> int:
        """Count number of pages in PDF"""
        with pdfplumber.open(file_path) as pdf:
            return len(pdf.pages)
