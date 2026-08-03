import re

import numpy as np
import pandas as pd
import tabula
from pandasql import sqldf
import fitz
import pdfplumber
import logging
from dateutil import parser

from api.utils.statement.arig_convert import arig_convert
from api.utils.statement.golomt_convert import golomt_convert
from api.utils.statement.helper import count_pdf_pages, safe_convert_int
from api.utils.statement.kb_ib_convert import kb_ib_convert
from api.utils.statement.kb_ib_convert import kb_ib_convert_new
from api.utils.statement.kb_kiosk_convertors import (
    kb_kiosk_convert,
    kb_kiosk_convert_new,
)
from api.utils.statement.sbm_process_pdf import sbm_process_pdf
from api.utils.statement.tdb_process_pdf import tdb_process_pdf
from api.utils.statement.xac_process_pdf import xac_process_pdf
from api.utils.statement.capitron_convert import capitron_convert
from api.utils.statement.kb_ib_convert import kbib_process_pdf

logger = logging.getLogger(__name__)

# Bank classification
angilal = {
    "golomt": [
        "Хэвлэсэн огноо",
        "FIVUSR",
        "Данс",
        "Харилцагчийн нэр",
        "IBAN",
        "Хамрах хугацаа",
    ],
    "kb_ib": ["Интервал", "Хэрэглэгч", "Дансны дугаар", "Printed Date"],
    "kb_kiosk": [
        "Харилцагчийн нэр",
        "Хамтран эзэмшигч",
        "Дансны төрөл",
        "Дансны дугаар",
        "IBAN no",
        "Валютын төрөл",
        "Салбар",
        "www.khanbank.com",
    ],
    "kb_kiosk2": ["Харилцагчийн нэр:", "Интервал:", "Дансны дугаар:", "IBAN no:"],
    "tdb": [
        "Харилцагч",
        "Дансны дугаар",
        "Эхний үлдэгдэл",
        "Эцсийн үлдэгдэл",
        "Битүүмж",
        "Боломжит үлдэгдэл",
        "Хэвлэсэн огноо",
        "Хамрах хугацаа",
    ],
    "sb": [
        "Харилцагч",
        "Дансны нэр",
        "Дансны дугаар",
        "Хамрах хугацаа",
        "Хэвлэсэн огноо",
    ],
    "xac1": [
        "Үндсэн эзэмшигч",
        "Хамтран эзэмшигч",
        "Дансны дугаар",
        "Бүтээгдэхүүн",
        "Валют",
        "Нийт орлого",
        "Нийт зарлага",
        "Эхлэх өдөр",
        "Дуусах огноо",
    ],
    "xac2": [
        "Дансны дугаар",
        "Валютын төрөл",
        "Данс эзэмшигчийн нэр",
        "Эхлэсэн огноо",
        "Дууссан огноо",
    ],
    "arig2": ["Данс эзэмшигч", "Данс", "Дансны төрөл", "Эхлэх огноо", "Дуусах огноо"],
    "bogd2": [
        "Компани",
        "Харилцагч",
        "Дансны нэр",
        "Дансны дугаар",
        "Хамрах хугацаа",
        "Хэвлэсэн огноо",
        "Эхний үлдэгдэл",
    ],
    "mbank": [
        "Хэвлэсэн огноо",
        "Дансны дугаар",
        "Дансны эзэмшигчийн нэр",
        "Хамрах хугацаа",
    ],
    "capitron": [
        "Дансны нэр",
        "Дансны дугаар",
        "Хуулганы огноо",
        "Огноо",
        "Эхний үлдэгдэл",
        "Эцсийн үлдэгдэл",
    ],
}


def ehnii_huudas(pdf_path):
    doc = fitz.open(pdf_path)
    first_page = doc[0]
    page_height = first_page.rect.height
    top_third_height = page_height / 3
    top_third_rect = fitz.Rect(0, 0, first_page.rect.width, top_third_height)
    top_third_text = first_page.get_text("text", clip=top_third_rect)
    return top_third_text


def banknii_ner_1(text):
    for category, words in angilal.items():
        if all(word in text for word in words):
            return category
    return "unknown"


def banknii_ner_2(pdf_path):
    text = ehnii_huudas(pdf_path)
    category = banknii_ner_1(text)
    return category


def categorize_bankpdf(pdf_file_paths):
    categories = []

    for pdf_file_path in pdf_file_paths:
        category = {
            "file_path": pdf_file_path,
            "bank": None,
            "df": None,
            "info": {
                "account_number": None,
                "account_name": None,
                "start_date": None,
                "end_date": None,
                "pages": 0,
                "currency": None,
            },
        }

        number_of_pages = count_pdf_pages(pdf_file_path)
        category["info"]["pages"] = number_of_pages
        bank_name = banknii_ner_2(pdf_file_path)
        category["bank"] = bank_name

        if bank_name == "mbank":
            try:
                # Version 1
                constant_values_df = tabula.read_pdf(
                    pdf_file_path,
                    pages=1,
                    stream=True,
                    encoding="utf-8",
                    pandas_options={"header": None},
                    area=(0.00, 00.00, 250.00, 820.00),
                    multiple_tables=True,
                    silent=True,
                )
                df_constant_values = pd.concat(constant_values_df, ignore_index=True)
                user_name = df_constant_values.iloc[3, 1]
                name_parts = user_name.split(" ")
                if len(name_parts) > 2:
                    last_name, first_name = user_name, "Байгууллага"
                else:
                    last_name, first_name = name_parts

                account_number = df_constant_values.iloc[2, 1]
                currency = "MNT" if "MNT" in account_number else "MNT БУС"
                account_number = account_number.replace(" MNT", "")
                account_number = account_number[-12:]
                dates = df_constant_values.iloc[2, 4]
                if pd.isna(dates):
                    start_date = end_date = "Огноо олдсонгүй"
                else:
                    start_date, end_date = [d.strip() for d in dates.split("–")]

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                }
                category["bank"] = "mbank"

            except Exception:
                # Version 2 (fallback)
                constant_values_df = tabula.read_pdf(
                    pdf_file_path,
                    pages=1,
                    stream=True,
                    encoding="utf-8",
                    pandas_options={"header": None},
                    area=(0.00, 00.00, 250.00, 820.00),
                    multiple_tables=True,
                    silent=True,
                )
                df_constant_values = pd.concat(constant_values_df, ignore_index=True)
                user_name = df_constant_values.iloc[3, 0].replace(
                    "Дансны эзэмшигчийн нэр: ", ""
                )
                name_parts = user_name.split(" ")
                if len(name_parts) > 2:
                    first_name, last_name = user_name, "Байгууллага"
                else:
                    first_name, last_name = name_parts

                account_number = (
                    df_constant_values.iloc[2, 0]
                    .replace("Дансны дугаар:", "")
                    .replace(" MNT", "")
                )
                currency = "MNT" if "MNT" in account_number else "MNT БУС"
                account_number = account_number[-12:]
                dates = df_constant_values.iloc[2, 4]
                if pd.isna(dates):
                    start_date = end_date = "Огноо олдсонгүй"
                else:
                    start_date, end_date = [d.strip() for d in dates.split("–")]

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                }
                category["bank"] = "mbank"

        elif bank_name == "capitron":
            constant_values_df = tabula.read_pdf(
                pdf_file_path,
                pages=1,
                stream=True,
                encoding="utf-8",
                pandas_options={"header": None},
                area=(0.00, 00.00, 250.00, 820.00),
                multiple_tables=True,
                silent=True,
            )
            df_constant_values = pd.concat(constant_values_df, ignore_index=True)
            user_name = df_constant_values.iloc[2, 1]
            name_parts = user_name.split(" ")
            first_name, last_name = (
                (user_name, "Байгууллага") if len(name_parts) > 2 else name_parts
            )
            account_number = (
                df_constant_values.iloc[1, 1]
                if last_name == "Байгууллага"
                else df_constant_values.iloc[1, 1]
            )
            currency = "MNT" if "MN" in account_number else "MNT БУС"
            account_number = account_number.replace("MN", "")

            dates = df_constant_values.iloc[1, 3]
            if pd.isna(dates):
                start_date = end_date = "Огноо олдсонгүй"
            else:
                start_date, end_date = [
                    d.strip() for d in dates.replace("Интервал: ", "").split(" - ")
                ]

            if start_date == "Огноо олдсонгүй" or end_date == "Огноо олдсонгүй":
                for _, row in df_constant_values.iterrows():
                    if "Интервал:" in str(row.values):
                        interval_text = str(row.values)
                        # Adjusted regex pattern to allow /, ., or - as date separators
                        interval_match = re.search(
                            r"Интервал:\s*(\d{4}[./-]\d{2}[./-]\d{2})\s*-\s*(\d{4}[./-]\d{2}[./-]\d{2})",
                            interval_text,
                        )
                        if interval_match:
                            start_date, end_date = interval_match.groups()
                            break
            category["info"] = {
                "account_number": account_number,
                "first_name": first_name,
                "last_name": last_name,
                "start_date": start_date,
                "end_date": end_date,
                "currency": currency,
            }
            category["bank"] = "capitron"

        elif bank_name == "kb_ib":
            constant_values_df = tabula.read_pdf(
                pdf_file_path,
                pages=1,
                stream=True,
                encoding="utf-8",
                pandas_options={"header": None},
                area=(0.00, 00.00, 150.00, 820.00),
                multiple_tables=True,
                silent=True,
            )
            df_constant_values = pd.concat(constant_values_df, ignore_index=True)

            user_name = df_constant_values.iloc[2, 1]
            name_parts = user_name.split(" ")
            if len(name_parts) > 2:
                first_name = user_name
                last_name = "Байгууллага"
            elif len(name_parts) == 1:
                first_name = name_parts[0]
                last_name = "байхгүй"
            else:
                first_name, last_name = name_parts
            account_number = (
                df_constant_values.iloc[4, 1]
                if last_name == "Байгууллага"
                else df_constant_values.iloc[3, 1]
            )
            currency = "MNT" if "MNT" in account_number else "MNT БУС"
            account_number = account_number.replace(" (MNT)", "")

            dates = df_constant_values.iloc[2, 2]
            if pd.isna(dates):
                start_date = end_date = "Огноо олдсонгүй"
            else:
                start_date, end_date = [
                    d.strip() for d in dates.replace("Интервал: ", "").split(" - ")
                ]

            if start_date == "Огноо олдсонгүй" or end_date == "Огноо олдсонгүй":
                for _, row in df_constant_values.iterrows():
                    if "Интервал:" in str(row.values):
                        interval_text = str(row.values)
                        # Adjusted regex pattern to allow /, ., or - as date separators
                        interval_match = re.search(
                            r"Интервал:\s*(\d{4}[./-]\d{2}[./-]\d{2})\s*-\s*(\d{4}[./-]\d{2}[./-]\d{2})",
                            interval_text,
                        )
                        if interval_match:
                            start_date, end_date = interval_match.groups()
                            break

            category["info"] = {
                "account_number": account_number,
                "first_name": first_name,
                "last_name": last_name,
                "start_date": start_date,
                "end_date": end_date,
                "currency": currency,
            }
            category["bank"] = "kb_ib"

        elif bank_name == "kb_kiosk":
            constant_values_df = tabula.read_pdf(
                pdf_file_path,
                pages=1,
                stream=True,
                encoding="utf-8",
                pandas_options={"header": None},
                area=(0.00, 00.00, 150.00, 820.00),
                multiple_tables=True,
                silent=True,
            )
            df_constant_values = pd.concat(constant_values_df, ignore_index=True)
            user_name = df_constant_values.iloc[0, 0].replace("Харилцагчийн нэр: ", "")
            last_name, first_name = user_name.split(" ")
            account_number = df_constant_values.iloc[4, 0].replace(
                "Дансны дугаар: ", ""
            )
            start_date = df_constant_values.iloc[10, 0].split(": ")[1]
            end_date = df_constant_values.iloc[10, 2]
            if pd.isna(end_date):
                end_date = df_constant_values.iloc[10, 1]
            end_date = end_date.split(": ")[1]
            currency = df_constant_values.iloc[7, 0].split(": ")[1]

            category["info"] = {
                "account_number": account_number,
                "first_name": first_name,
                "last_name": last_name,
                "start_date": start_date,
                "end_date": end_date,
                "currency": currency,
            }
            category["bank"] = "kb_kiosk"

        elif bank_name == "kb_kiosk2":
            columns2 = [12, 82, 170, 490]
            column_names2 = ["Col1", "Col2", "Col3"]
            all_data2 = []
            area = (0.00, 0.00, 530.00, 100.00)

            with pdfplumber.open(pdf_file_path) as pdf:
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
            account_number = constant_values_df.iloc[3, 1]
            currency = "MNT" if "MNT" in account_number else "MNT БУС"
            account_number = account_number.replace(" (MNT)", "")
            account_number = account_number[-12:]
            user_name = constant_values_df.iloc[2, 1]
            name_parts = user_name.split(" ")
            if len(name_parts) > 2:
                last_name, first_name = user_name, "Байгууллага"
            else:
                last_name, first_name = name_parts
            dates = constant_values_df.iloc[2, 2]
            if pd.isna(dates):
                start_date = end_date = "Огноо олдсонгүй"
            else:
                start_date, end_date = [
                    d.strip() for d in dates.replace("Интервал:", "").split(" - ")
                ]

            if start_date == "Огноо олдсонгүй" or end_date == "Огноо олдсонгүй":
                for _, row in constant_values_df.iterrows():
                    if "Интервал:" in str(row.values):
                        interval_text = str(row.values)
                        interval_match = re.search(
                            r"Интервал:\s*(\d{4}[./-]\d{2}[./-]\d{2})\s*-\s*(\d{4}[./-]\d{2}[./-]\d{2})",
                            interval_text,
                        )
                        if interval_match:
                            start_date, end_date = interval_match.groups()
                            break

            category["info"] = {
                "account_number": account_number,
                "first_name": first_name,
                "last_name": last_name,
                "start_date": start_date,
                "end_date": end_date,
                "currency": currency,
            }
            category["bank"] = "kb_kiosk2"

        elif bank_name == "xac2":
            constant_values_df = tabula.read_pdf(
                pdf_file_path,
                pages=1,
                stream=True,
                encoding="utf-8",
                pandas_options={"header": None},
                area=(0.00, 00.00, 150.00, 820.00),
                multiple_tables=True,
                silent=True,
            )
            df_constant_values = pd.concat(constant_values_df, ignore_index=True)
            user_name = df_constant_values.iloc[3, 0].replace(
                "Данс эзэмшигчийн нэр: ", ""
            )
            name_parts = user_name.split(" ")
            first_name, last_name = (
                (user_name, "Байгууллага") if len(name_parts) > 2 else name_parts
            )
            account_number = re.sub(
                r"\D", "", df_constant_values.iloc[1, 0].replace(" MNT", "")
            )[-12:]
            start_date = (
                df_constant_values.iloc[4, 0].replace("Эхлэсэн огноо: ", "").strip()
            )
            end_date = (
                df_constant_values.iloc[5, 0].replace("Дууссан огноо: ", "").strip()
            )
            currency = (
                "MNT" if "MNT" in df_constant_values.iloc[2, 0] else "Валют олдсонгүй"
            )

            category["info"] = {
                "account_number": account_number,
                "first_name": first_name,
                "last_name": last_name,
                "start_date": start_date,
                "end_date": end_date,
                "currency": currency,
            }
            category["bank"] = "xac"

        elif bank_name == "xac1":
            constant_values_df = tabula.read_pdf(
                pdf_file_path,
                pages=1,
                stream=True,
                encoding="utf-8",
                pandas_options={"header": None},
                area=(0.00, 00.00, 150.00, 820.00),
                multiple_tables=True,
                silent=True,
            )
            df_constant_values = pd.concat(constant_values_df, ignore_index=True)
            user_name = df_constant_values.iloc[1, 1]
            first_name, last_name = user_name.split(" ")
            account_number = df_constant_values.iloc[3, 1]
            start_date = df_constant_values.iloc[4, 3]
            end_date = df_constant_values.iloc[5, 3]
            currency = (
                "MNT" if "MNT" in df_constant_values.iloc[5, 1] else "Валют олдсонгүй"
            )

            category["info"] = {
                "account_number": account_number,
                "first_name": first_name,
                "last_name": last_name,
                "start_date": start_date,
                "end_date": end_date,
                "currency": currency,
            }
            category["bank"] = "xac"

        elif bank_name == "sb":
            try:
                # Version 1
                constant_values_df = tabula.read_pdf(
                    pdf_file_path,
                    pages=1,
                    stream=True,
                    encoding="utf-8",
                    pandas_options={"header": None},
                    area=(0.00, 00.00, 150.00, 820.00),
                    multiple_tables=True,
                    silent=True,
                )
                df_constant_values = pd.concat(constant_values_df, ignore_index=True)
                user_name = df_constant_values.iloc[2, 0]
                user_name = user_name.replace("Харилцагч: ", "")
                name_parts = user_name.split(" ")
                if len(name_parts) > 2:
                    first_name = user_name
                    last_name = "Байгууллага"
                else:
                    first_name, last_name = name_parts

                account_number = df_constant_values.iloc[4, 1]
                account_number = account_number.replace("MN", "").strip()
                account_number = re.sub(r"\D", "", account_number)

                currency = df_constant_values.iloc[4, 1]
                if "MN" in account_number:
                    currency = "MN"
                else:
                    currency = "Валют олдсонгүй"

                dates = df_constant_values.iloc[5, 1]
                start_date, end_date = [
                    d.strip() for d in dates.rstrip(".").split(" - ")
                ]

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                }
                category["bank"] = "sb"

            except Exception:
                # Version 2 (fallback)
                constant_values_df = tabula.read_pdf(
                    pdf_file_path,
                    pages=1,
                    stream=True,
                    encoding="utf-8",
                    pandas_options={"header": None},
                    area=(0.00, 00.00, 150.00, 820.00),
                    multiple_tables=True,
                    silent=True,
                )
                df_constant_values = pd.concat(constant_values_df, ignore_index=True)

                user_name = df_constant_values.iloc[2, 0].replace("Харилцагч: ", "")
                name_parts = user_name.split(" ")
                first_name, last_name = (
                    (user_name, "Байгууллага") if len(name_parts) > 2 else name_parts
                )

                account_number = re.sub(
                    r"\D",
                    "",
                    df_constant_values.iloc[4, 0].replace("Дансны дугаар: ", ""),
                )[-12:]
                dates = (
                    df_constant_values.iloc[5, 0]
                    .replace("Хамрах хугацаа: ", "")
                    .strip()
                )

                if " - " in dates:
                    start_date, end_date = [d.strip() for d in dates.split(" - ")]
                else:
                    start_date, end_date = dates, ""

                currency_cell = df_constant_values.iloc[3, 1]
                if isinstance(currency_cell, str) and "MNT" in currency_cell:
                    currency = "MNT"
                else:
                    if df_constant_values.apply(
                        lambda row: row.astype(str).str.contains("MNT").any(), axis=1
                    ).any():
                        currency = "MNT"
                    else:
                        currency = "Валют олдсонгүй"

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                }
                category["bank"] = "sb"

        elif bank_name == "arig2":
            try:
                # Version 1
                constant_values_df = tabula.read_pdf(
                    pdf_file_path,
                    pages=1,
                    stream=True,
                    encoding="utf-8",
                    pandas_options={"header": None},
                    area=(0.00, 00.00, 180.00, 820.00),
                    multiple_tables=True,
                    silent=True,
                )
                df_constant_values = pd.concat(constant_values_df, ignore_index=True)

                user_name = df_constant_values.iloc[3, 2]
                name_parts = user_name.split(" ")

                if len(name_parts) > 2:
                    first_name = user_name
                    last_name = "Байгууллага"
                else:
                    last_name, first_name = name_parts

                account_number = df_constant_values.iloc[5, 2]
                account_number = "".join(re.findall(r"\d+", account_number))
                currency = df_constant_values.iloc[7, 2]
                start_date = df_constant_values.iloc[8, 2]
                end_date = df_constant_values.iloc[9, 2]

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                }
                category["bank"] = "arig"

            except Exception:
                # Version 2 (fallback)
                constant_values_df = tabula.read_pdf(
                    pdf_file_path,
                    pages=1,
                    stream=True,
                    encoding="utf-8",
                    pandas_options={"header": None},
                    area=(0.00, 00.00, 180.00, 820.00),
                    multiple_tables=True,
                    silent=True,
                )
                df_constant_values = pd.concat(constant_values_df, ignore_index=True)

                user_name = df_constant_values.iloc[3, 2]
                name_parts = user_name.split(" ")

                if len(name_parts) > 2:
                    first_name = user_name
                    last_name = "Байгууллага"
                else:
                    last_name, first_name = name_parts

                account_number = df_constant_values.iloc[5, 2]
                account_number = "".join(re.findall(r"\d+", account_number))
                currency = df_constant_values.iloc[4, 2]
                if "MNT" in currency:
                    currency = "MNT"
                    currency = currency.replace(" MNT", "")
                else:
                    currency = "MNT БУС"

                start_date = df_constant_values.iloc[7, 2]
                end_date = df_constant_values.iloc[8, 2]

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                }
                category["bank"] = "arig"

        elif bank_name == "golomt":
            try:
                # Attempt 1
                constant_values_df = tabula.read_pdf(
                    pdf_file_path,
                    pages=1,
                    stream=True,
                    encoding="utf-8",
                    pandas_options={"header": None},
                    area=(0.00, 00.00, 170.00, 820.00),
                    multiple_tables=True,
                    silent=True,
                )
                df_constant_values = pd.concat(constant_values_df, ignore_index=True)
                user_name = df_constant_values.iloc[4, 1]
                account_number = re.sub(r"\D", "", df_constant_values.iloc[4, 1])
                name_parts = user_name.split(" ")

                if len(name_parts) > 2:
                    first_name = user_name
                    last_name = "Байгууллага"
                else:
                    last_name, first_name = name_parts
                start_date = df_constant_values.iloc[4, 4]
                end_date = df_constant_values.iloc[4, 6]
                currency = (
                    "MNT"
                    if "MNT" in df_constant_values.iloc[3, 1]
                    else "Валют олдсонгүй"
                )

            except Exception:
                try:
                    # Attempt 2
                    constant_values_df = tabula.read_pdf(
                        pdf_file_path,
                        pages=1,
                        stream=True,
                        encoding="utf-8",
                        pandas_options={"header": None},
                        area=(0.00, 00.00, 170.00, 820.00),
                        multiple_tables=True,
                        silent=True,
                    )
                    df_constant_values = pd.concat(
                        constant_values_df, ignore_index=True
                    )
                    dates = (
                        df_constant_values.iloc[5, 3]
                        .replace("Хамрах хугацаа: ", "")
                        .strip()
                        .split("-")
                    )
                    start_date = "-".join(dates[:3])
                    end_date = "-".join(dates[3:])
                    currency = (
                        "MNT" if "MNT" in df_constant_values.iloc[4, 1] else "MNT БУС"
                    )
                    user_name = df_constant_values.iloc[5, 1]
                    name_parts = user_name.split(" ")

                    if len(name_parts) > 2:
                        first_name = user_name
                        last_name = "Байгууллага"
                    else:
                        last_name, first_name = name_parts
                    account_number = re.sub(r"\D", "", df_constant_values.iloc[4, 1])

                except Exception:
                    try:
                        # Attempt 3 (Fallback)
                        constant_values_df = tabula.read_pdf(
                            pdf_file_path,
                            pages=1,
                            stream=True,
                            encoding="utf-8",
                            pandas_options={"header": None},
                            area=(0.00, 00.00, 170.00, 820.00),
                            multiple_tables=True,
                            silent=True,
                        )
                        df_constant_values = pd.concat(
                            constant_values_df, ignore_index=True
                        )
                        dates = (
                            df_constant_values.iloc[5, 2]
                            .replace("Хамрах хугацаа: ", "")
                            .strip()
                            .split("-")
                        )
                        start_date = "-".join(dates[:3])
                        end_date = "-".join(dates[3:])
                        currency = (
                            "MNT"
                            if "MNT" in df_constant_values.iloc[4, 0]
                            else "MNT БУС"
                        )
                        user_name = (
                            df_constant_values.iloc[5, 0]
                            .replace("Харилцагчийн нэр: ", "")
                            .strip()
                        )
                        name_parts = user_name.split(" ")

                        if len(name_parts) > 2:
                            first_name = user_name
                            last_name = "Байгууллага"
                        else:
                            last_name, first_name = name_parts
                        account_number = re.sub(
                            r"\D", "", df_constant_values.iloc[4, 0]
                        )

                    except Exception:
                        first_name = last_name = account_number = start_date = (
                            end_date
                        ) = currency = "Олдсонгүй"

            category["info"] = {
                "account_number": account_number,
                "first_name": first_name,
                "last_name": last_name,
                "start_date": start_date,
                "end_date": end_date,
                "currency": currency,
            }
            category["bank"] = "golomt"

        elif bank_name == "tdb":
            try:
                constant_values_df = tabula.read_pdf(
                    pdf_file_path,
                    pages=1,
                    stream=True,
                    encoding="utf-8",
                    pandas_options={"header": None},
                    area=(0.00, 00.00, 150.00, 820.00),
                    multiple_tables=True,
                    silent=True,
                )
                df_constant_values = pd.concat(constant_values_df, ignore_index=True)
                user_name = df_constant_values.iloc[2, 0]
                account_number = df_constant_values.iloc[3, 0]
                match5 = re.search(r"Харилцагч:\s*(.+?)\s*(\(\d+\))", user_name)
                if match5:
                    first_name = match5.group(1)
                    name_parts = first_name.split()
                    last_name = "Байгууллага" if len(name_parts) > 2 else name_parts[1]
                match6 = re.search(r"Дансны дугаар:\s*(\d+)", account_number)
                if match6:
                    account_number = match6.group(1)
                dates = df_constant_values.iloc[4, 0]
                if pd.isna(dates):
                    start_date = end_date = "Огноо олдсонгүй"
                else:
                    start_date, end_date_balance = [
                        d.strip()
                        for d in dates.replace("Хамрах хугацаа: ", "").split(" - ")
                    ]
                    end_date = end_date_balance.split(" Эцсийн үлдэгдэл")[0]
                currency = (
                    "MNT" if "MNT" in df_constant_values.iloc[3, 0] else "MNT БУС"
                )

            except Exception:
                constant_values_df = tabula.read_pdf(
                    pdf_file_path,
                    pages=1,
                    stream=True,
                    encoding="utf-8",
                    pandas_options={"header": None},
                    area=(0.00, 00.00, 150.00, 820.00),
                    multiple_tables=True,
                    silent=True,
                )
                df_constant_values = pd.concat(constant_values_df, ignore_index=True)
                user_name = df_constant_values.iloc[5, 0]
                name_part = re.search(r"Харилцагч: (.+?) \(\d+\)", user_name).group(1)
                names = name_part.split()
                first_name, last_name = names[0], names[1]
                account_number = re.search(
                    r"Дансны дугаар: (\d+)", df_constant_values.iloc[6, 0]
                ).group(1)
                dates = df_constant_values.iloc[7, 0]
                if pd.isna(dates):
                    start_date = end_date = "Огноо олдсонгүй"
                else:
                    start_date, end_date_balance = [
                        d.strip()
                        for d in dates.replace("Хамрах хугацаа: ", "").split("-")
                    ]
                    end_date = end_date_balance.split(" Эцсийн үлдэгдэл")[0]
                currency = (
                    "MNT"
                    if "MNT" in df_constant_values.iloc[5, 0]
                    else "Валют олдсонгүй"
                )

            category["info"] = {
                "account_number": account_number,
                "first_name": first_name,
                "last_name": last_name,
                "start_date": start_date,
                "end_date": end_date,
                "currency": currency,
            }
            category["bank"] = (
                "tdb_no_qr"
                if bank_name == "tdb" and "qr" not in pdf_file_path
                else "tdb_qr"
            )
        number_of_pages = count_pdf_pages(pdf_file_path)
        category["info"]["pages"] = number_of_pages
        categories.append(category)
    return categories


def categorize_and_convert(pdf_file_paths):
    results = []
    for pdf_file_path in pdf_file_paths:
        label = categorize_bankpdf([pdf_file_path])[0].get("bank")
        logger.info(f"label is {label}")
        if label == "kb_ib":
            result = kbib_process_pdf(pdf_file_path)
        elif label == "kb_kiosk":
            result = kb_kiosk_convert(pdf_file_path)
        elif label == "kb_kiosk2":
            result = kb_kiosk_convert_new(pdf_file_path)
        elif label in ["tdb", "tdb_no_qr", "tdb_qr"]:
            result = tdb_process_pdf(pdf_file_path)
        elif label in ["golomt", "golomt_pos", "golomt_digital"]:
            result = golomt_convert(pdf_file_path)
        elif label == "xac":
            result = xac_process_pdf(pdf_file_path)
        elif label == "arig":
            result = arig_convert(pdf_file_path)
        elif label == "sb":
            result = sbm_process_pdf(pdf_file_path)
        elif label == "capitron":
            result = capitron_convert(pdf_file_path)
        else:
            result = None
        logger.info(f"transformed statements {result.size}")
        results.append(result)
    return results


def type_2_bolon_danshoorond(df):
    def dans_hoorond_guilgee_ylgah(merged_df):
        uuriin_accountuud = merged_df["user_account_no"].unique()
        # Determine initial transaction_type based on transfer_account
        merged_df["transaction_type"] = np.where(
            merged_df["transfer_account"].isin(uuriin_accountuud),
            "Өөрийн данс хооронд гүйлгээ",
            "Өөрийн данс хооронд бус гүйлгээ",
        )

        # Creating the full name by combining first name and last name
        merged_df["full_name"] = merged_df["first_name"] + " " + merged_df["last_name"]

        # Applying the additional condition to update the 'transaction_type' column
        merged_df["transaction_type"] = np.where(
            merged_df["full_name"] == merged_df["transfer_account_name"],
            "Өөрийн данс хооронд гүйлгээ",
            merged_df["transaction_type"],
        )

        # Dropping the 'full_name' column as it's no longer needed
        merged_df.drop(columns=["full_name"], inplace=True)

        return merged_df

    df = df.copy()
    df.loc[:, "balance"] = df["balance"].round(1)
    removed_duplicates = df.drop_duplicates().copy()
    adding_type_2_column = dans_hoorond_guilgee_ylgah(removed_duplicates).copy()
    adding_type_2_column.loc[:, "datetime_column"] = adding_type_2_column[
        "datetime_column"
    ].replace("NaT", np.nan)
    adding_type_2_column = adding_type_2_column.dropna(subset=["datetime_column"]).copy()
    adding_type_2_column.loc[:, "datetime_column"] = adding_type_2_column[
        "datetime_column"
    ].astype(str)
    adding_type_2_column.loc[:, "user_account_no"] = adding_type_2_column[
        "user_account_no"
    ].apply(lambda x: safe_convert_int(x))
    adding_type_2_column.loc[:, "transfer_account"] = (
        adding_type_2_column["transfer_account"]
        .round()
        .apply(lambda x: safe_convert_int(x))
    )
    df = adding_type_2_column

    income_query = """
        SELECT * FROM df
        WHERE type_1 = 'Income'
    """
    income = sqldf(income_query)

    logger.info(income.dtypes)

    income_delgerengui_query = """SELECT *,
      CASE
        WHEN description LIKE '%НОГДОЛ АШИГ%' THEN 'Хувьцаа, ногдол ашиг'
        WHEN description LIKE '%цалин%' THEN 'Цалин Орлого'
        WHEN description LIKE '%зээл%' THEN 'Зээлийн Орлого'
        WHEN description LIKE '%zeel%' THEN 'Зээлийн Орлого'
        WHEN description LIKE '%Zeel%' THEN 'Зээлийн Орлого'
        WHEN description LIKE '%ZEEL%' THEN 'Зээлийн Орлого'
        WHEN description LIKE '%Зээл%' THEN 'Зээлийн Орлого'
        WHEN description LIKE '%ЗЭЭЛ%' THEN 'Зээлийн Орлого'
        WHEN description LIKE '%turees%' THEN 'Түрээсийн Орлого'
        WHEN description LIKE '%bairnii mungu%' THEN 'Түрээсийн Орлого'
        WHEN description LIKE '%rent%' THEN 'Түрээсийн Орлого'
        WHEN transaction_type LIKE '%Өөрийн данс хооронд гүйлгээ%' THEN 'Өөрийн данс хооронд орлого'
        WHEN description LIKE '%Merchant haalt:%' OR description LIKE '%Картын хаалт :%' OR description LIKE '%SETTLEMENT%' THEN 'POS Орлого'
        WHEN description LIKE '%НӨАТ-ЫН БУЦААН%' THEN 'НӨАТ буцаан олголт'
        WHEN description LIKE 'TRF=%' AND description LIKE '%ATM%' AND type_1 = 'Income' AND transfer_account != 0 THEN 'ATM Шилжүүлгийн орлого'
        WHEN description LIKE 'TRF=%' AND description LIKE '%ATM%' AND type_1 = 'Income' AND transfer_account = 0 THEN 'ATM Бэлэн орлого'
        ELSE 'Бусад орлого'
      END AS type_2
    FROM income
    """
    income_delgerengui = sqldf(income_delgerengui_query)

    zeeliin_accounts = """SELECT DISTINCT transfer_account FROM income_delgerengui WHERE type_2 = 'Зээлийн Орлого'"""
    zeeliin_account = sqldf(zeeliin_accounts)
    logger.info(zeeliin_account.dtypes)

    expense_query = """
        SELECT * FROM df
        WHERE type_1 = 'Expense'
    """
    expense = sqldf(expense_query)
    logger.info(expense.dtypes)

    expense_delgerengui_query = """SELECT *,
        CASE
            WHEN description LIKE '%ХУРААМЖ%' OR description LIKE '%ШИМТГЭЛ%' OR description LIKE '%шимтгэл%' OR description LIKE '%хураамж%' OR description LIKE '%ХАДГАЛАМЖ/ДАНС/ХОЛ/ХУРААМЖ%' THEN 'Шимтгэл хураамжийн зарлага'
            WHEN branch_no = 5119 THEN 'Хадгаламж зарлага'
            WHEN transfer_account IN (SELECT * FROM zeeliin_account) THEN 'Зээл төлөлт зарлага'
            WHEN description LIKE '%ЗЭЭЛ АВТО ТӨЛӨЛТ%' THEN 'Зээл төлөлт зарлага'
            WHEN branch_no = '5046' THEN 'Зээл төлөлт зарлага'
            WHEN description LIKE 'TRF=%MT%' THEN 'Шатахууны зарлага'
            WHEN description LIKE 'TRF=%SHUNKHLAI%' THEN 'Шатахууны зарлага'
            WHEN description LIKE '%shts%' THEN 'Шатахууны зарлага'
            WHEN description LIKE '%taobao%' THEN 'Taobao зарлага'
            WHEN description LIKE '%ХУРИМТЛАЛ%' THEN 'Хадгаламж зарлага'
            WHEN description LIKE '%fb.me%' THEN 'FB Ad зарлага'
            WHEN description LIKE '%turees%' OR description LIKE '%түрээс%' THEN 'Түрээсийн зарлага'
            WHEN description LIKE '%orlogo%' THEN 'Орлогоо бусад банкны өөрийн дансруу зарлагадав'
            WHEN description LIKE '%zeel%' OR description LIKE '%зээл%' THEN 'Зээл төлөлт зарлага'
            WHEN description LIKE '%tsalin%' OR description LIKE '%цалин%' THEN 'Цалингийн зарлага'
            WHEN description LIKE '%unitel%' OR description LIKE '%mobicom%' OR description LIKE '%gmobile%' OR description LIKE '%skytel%' OR description LIKE '%ondo%' THEN 'Үүрэн холбооны зарлага'
            WHEN description LIKE 'TRF=%' AND description LIKE '%ATM%' AND transfer_account != 0 THEN 'ATM Шилжүүлгийн зарлага'
            WHEN branch_no IN (5175, 5075, 5720, 5047) OR (branch_no = 5045 AND transfer_account = 0) THEN 'ATM Бэлэн зарлага'
            WHEN branch_no = 5045 AND transfer_account != 0 THEN 'ATM Шилжүүлгийн зарлага'
            WHEN branch_no = '5008' AND type_1 = 'Expense' THEN 'Картын бусад зарлага'
            WHEN branch_no = '5000' AND type_1 = 'Expense' THEN 'Дижитал шилжүүлгийн бусад зарлага'
            WHEN branch_no = '5032' AND type_1 = 'Expense' THEN 'Дижитал шилжүүлгийн бусад зарлага'
            WHEN branch_no = '5026' AND type_1 = 'Expense' THEN 'Хадгаламж зарлага'
            WHEN description LIKE '%TRF=%' THEN 'Картын бусад зарлага'
            ELSE 'Шилжүүлгийн зарлага'
        END AS type_2
    FROM expense"""
    expense_delgerengui = sqldf(expense_delgerengui_query)

    error_list = sqldf("""
     SELECT * FROM df
        WHERE type_1 = 'Error' """)

    df_array = []
    # [expense_delgerengui, income_delgerengui, error_list]
    if expense_delgerengui.size > 0:
        df_array.append(expense_delgerengui)
    if income_delgerengui.size > 0:
        df_array.append(income_delgerengui)
    if error_list.size > 0:
        df_array.append(error_list)

    non_empty_frames = []
    for frame in df_array:
        if frame.empty or frame.isna().all().all():
            continue
        cleaned = frame.dropna(axis=1, how="all").copy()
        if cleaned.empty:
            continue
        non_empty_frames.append(cleaned)

    if not non_empty_frames:
        return df.iloc[0:0].copy()

    rule_finalised_dataframe = pd.concat(non_empty_frames, ignore_index=True)
    busad_orlogo = rule_finalised_dataframe[
        rule_finalised_dataframe["type_2"] == "Бусад орлого"
    ]
    percentile_97 = busad_orlogo["txn_amount"].quantile(0.99)
    rule_finalised_dataframe.loc[
        (rule_finalised_dataframe["type_2"] == "Бусад орлого")
        & (rule_finalised_dataframe["txn_amount"] <= percentile_97),
        "type_2",
    ] = "Бизнес орлого"

    return rule_finalised_dataframe


def run_convertors(pdf_file_paths):
    # Convert PDFs based on labels
    results = categorize_and_convert(pdf_file_paths)
    logger.info(f"results {len(results)}")

    # Merge results into one big dataframe
    negtgesen_olon_huulga = pd.concat(results, ignore_index=True)
    logger.info(f"merged {negtgesen_olon_huulga.size}")
    logger.info("merged cols %s", negtgesen_olon_huulga.columns)
    # logger.info("merged %s", negtgesen_olon_huulga.head())

    result = type_2_bolon_danshoorond(negtgesen_olon_huulga)
    result["balance"] = result["balance"].round(2)
    result["balance"] = result["balance"].fillna(0)
    result["txn_amount"] = result["txn_amount"].fillna(0)
    result["user_account_no"] = result["user_account_no"].fillna(0)
    result["transfer_account"] = result["transfer_account"].fillna(0)
    result["branch_no"] = result["branch_no"].fillna(0)
    result = result.fillna("")

    return result
