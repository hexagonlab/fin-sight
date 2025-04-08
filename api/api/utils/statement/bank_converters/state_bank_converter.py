from ..base_converter import BaseStatementConverter
import pandas as pd
import numpy as np
import tabula
import pdfplumber
import logging
import re
from typing import Dict, Any
from PyPDF2 import PdfReader, PdfWriter, Transformation
from PyPDF2._page import PageObject

logger = logging.getLogger(__name__)


class StateBankConverter(BaseStatementConverter):
    """Converter for State Bank statements"""

    def convert(self, file_path: str) -> pd.DataFrame:
        # Create combined PDF
        output_pdf_path = "output_combined.pdf"
        self._combine_pdf_pages(file_path, output_pdf_path)

        # Extract and process data
        df = self._extract_and_process_data(file_path, output_pdf_path)

        # Add metadata
        df = self._add_metadata(df, file_path)

        # Standardize output
        return self.standardize_dataframe(df)

    def _combine_pdf_pages(self, input_pdf: str, output_pdf: str) -> None:
        """Combine PDF pages into one long page"""
        crop_above_page1 = 0
        crop_below_page1 = 28
        crop_above_rest = 28
        crop_below_rest = 42

        reader = PdfReader(input_pdf)
        writer = PdfWriter()
        num_pages = len(reader.pages)
        first_page = reader.pages[0]
        page_width = float(first_page.mediabox.upper_right[0])
        page_height = float(first_page.mediabox.upper_right[1])

        # Calculate total height
        total_height = 0
        for i in range(num_pages):
            if i == 0:
                crop_y1 = crop_below_page1
                crop_y2 = page_height - crop_above_page1
            else:
                crop_y1 = crop_below_rest
                crop_y2 = page_height - crop_above_rest
            cropped_height = crop_y2 - crop_y1
            total_height += cropped_height

        # Create combined page
        combined_page = PageObject.create_blank_page(
            width=page_width, height=total_height
        )
        y_offset = total_height

        for i in range(num_pages):
            page = reader.pages[i]
            if i == 0:
                crop_x1, crop_y1 = 0, crop_below_page1
                crop_x2, crop_y2 = page_width, page_height - crop_above_page1
            else:
                crop_x1, crop_y1 = 0, crop_below_rest
                crop_x2, crop_y2 = page_width, page_height - crop_above_rest

            cropped_page = self._crop_page_content(
                page, crop_x1, crop_y1, crop_x2, crop_y2
            )
            cropped_height = float(cropped_page.mediabox.upper_right[1]) - float(
                cropped_page.mediabox.lower_left[1]
            )
            y_offset -= cropped_height
            translation = Transformation().translate(tx=0, ty=y_offset)
            temp_page = PageObject.create_blank_page(
                width=page_width, height=total_height
            )
            temp_page.merge_page(cropped_page)
            temp_page.add_transformation(translation)
            combined_page.merge_page(temp_page)

        writer.add_page(combined_page)
        with open(output_pdf, "wb") as f:
            writer.write(f)

    def _crop_page_content(
        self,
        page: PageObject,
        crop_x1: float,
        crop_y1: float,
        crop_x2: float,
        crop_y2: float,
    ) -> PageObject:
        """Crop page content to specified dimensions"""
        page.mediabox.lower_left = (float(crop_x1), float(crop_y1))
        page.mediabox.upper_right = (float(crop_x2), float(crop_y2))
        page.cropbox.lower_left = (float(crop_x1), float(crop_y1))
        page.cropbox.upper_right = (float(crop_x2), float(crop_y2))
        page.artbox = page.mediabox
        page.trimbox = page.mediabox
        return page

    def _extract_and_process_data(
        self, pdf_path: str, combined_pdf_path: str
    ) -> pd.DataFrame:
        """Extract and process data from the combined PDF"""
        left_margin = 19
        right_margin = 10

        # Extract tables from combined PDF
        pdf = pdfplumber.open(combined_pdf_path)
        page_instances = []
        for page in pdf.pages:
            TOP = 0
            BOTTOM = page.height
            RIGHT = page.width - right_margin
            page = page.within_bbox((left_margin, TOP, RIGHT, BOTTOM))
            page_instances.append(page)

        # Extract table data
        table_settings = {"vertical_strategy": "lines", "horizontal_strategy": "lines"}
        for page in page_instances:
            table = page.extract_table(table_settings)

        # Convert to DataFrame and process
        df = pd.DataFrame(table[1:], columns=table[0])
        df = df.replace("\n", " ", regex=True)
        df = df.rename(columns=lambda x: x.replace("\n", " "))
        # Rename columns
        df = df.rename(
            columns={
                "Гүйлгээний огноо": "datetime_column_date",
                "Гүйлгээний дугаар": "journal_no",
                "Утга": "description",
                "Хаанаас хаашаа": "where_to_where",
                "Орлого": "income",
                "Зарлага": "expense",
                "Үлдэгдэл": "balance",
                "Цаг": "date_time",
                "Тайлант огноо": "date_date",
                "Журнал": "journal_no",
                "№": "iluu",
                "Байршил": "branch_no",
                "Харьцсан дансны нэр": "transfer_account_name",
                "Банкны нэр": "transfer_account_bank",
                "Харьцсан данс": "transfer_account",
                "Дансны нэр": "transfer_account_name",
                "Ханш": "currency",
            }
        )
        # logger.info("data ", df.loc[[6]])
        df = df.drop(df.index[-1])

        # df = self._combine_rows(df, 'datetime_column_date')

        df["datetime_column"] = df["date_date"] + " " + df["date_time"]

        # Process transfer account
        df["transfer_account"] = df["transfer_account"].fillna(0)

        df["transfer_account_name"] = df["transfer_account_name"].str.upper()

        # Select and order columns
        df = df[self.required_columns]

        return df

    def _add_metadata(self, df: pd.DataFrame, file_path: str) -> pd.DataFrame:
        """Add bank-specific metadata"""
        metadata = self._extract_metadata_from_pdf(file_path)
        df["bank_name"] = "ТӨРИЙН БАНК"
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
        user_name = df_constant_values.iloc[2, 0]
        user_name = user_name.replace("Харилцагч: ", "")
        name_parts = user_name.split(" ")
        if len(name_parts) > 2:
            first_name = user_name
            last_name = "Байгууллага"
        else:
            first_name, last_name = name_parts

        # Extract account number
        account_number = df_constant_values.iloc[4, 1]

        if isinstance(account_number, str):
            account_number = account_number.replace("MN", "").strip()
            account_number = re.sub(r"\D", "", account_number)

        return {
            "account_number": account_number,
            "first_name": first_name,
            "last_name": last_name,
        }
