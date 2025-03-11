import pandas as pd
import tabula
import pdfplumber
import re

from api.utils.statement.identifier import PDFStatementIdentifier


class BankPdfParser:
    def __init__(self):
        self.bank_parsers = {
            "khan_kiosk": self._parse_kb_kiosk,
            "khan": self._parse_kb_ib,
            "xac_ib": self._parse_xac1,
            "xac_ib_org": self._parse_xac2,
            "golomt": self._parse_golomt,
            "tdb": self._parse_tdb,
            "state": self._parse_sb,
            "arig": self._parse_arig2,
            "capitron": self._parse_capitron,
            "capitron2": self._parse_capitron,
            "mbank": self._parse_mbank,
            # "kb_kiosk2": self._parse_kb_kiosk2,
        }

    def categorize_bankpdf(self, pdf_file_paths):
        """
        Categorize bank PDFs and extract their metadata

        Args:
            pdf_file_paths: List of PDF file paths to process

        Returns:
            List of dictionaries containing metadata for each bank PDF
        """
        categories = []
        identifier = PDFStatementIdentifier()

        for pdf_file_path in pdf_file_paths:
            category = self._create_empty_category(pdf_file_path)

            # Count PDF pages
            number_of_pages = self._count_pdf_pages(pdf_file_path)
            category["info"]["pages"] = number_of_pages

            # Detect bank name

            bank_name = identifier.identify(pdf_file_path)
            category["bank"] = bank_name

            # Parse bank-specific information
            if bank_name in self.bank_parsers:
                try:
                    info = self.bank_parsers[bank_name](pdf_file_path)
                    if info:
                        category["info"] = info
                except Exception as e:
                    print(f"Error parsing {bank_name} PDF {pdf_file_path}: {str(e)}")

            categories.append(category)

        return categories

    def _create_empty_category(self, pdf_file_path):
        """Create an empty category dictionary with default values"""
        return {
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
                "first_name": None,
                "last_name": None,
            },
        }

    def _count_pdf_pages(self, pdf_file_path) -> int:
        """Count the number of pages in a PDF file"""
        # Implementation needed - using placeholder
        with pdfplumber.open(pdf_file_path) as pdf:
            return len(pdf.pages)

    def _extract_constant_values(
        self, pdf_file_path, area=(0.00, 00.00, 250.00, 820.00)
    ):
        """Extract constant values DataFrame from the PDF using tabula"""
        constant_values_df = tabula.read_pdf(
            pdf_file_path,
            pages=1,
            stream=True,
            encoding="utf-8",
            pandas_options={"header": None},
            area=area,
            multiple_tables=True,
            silent=True,
        )
        return pd.concat(constant_values_df, ignore_index=True)

    def _parse_name(self, user_name):
        """Parse first and last name from user name string"""
        name_parts = user_name.split(" ")
        if len(name_parts) > 2:
            return user_name, "Байгууллага"
        elif len(name_parts) == 1:
            return name_parts[0], "байхгүй"
        else:
            return name_parts

    def _parse_mbank(self, pdf_file_path):
        """Parse mbank PDF statement"""
        try:
            # Version 1
            df_constant_values = self._extract_constant_values(pdf_file_path)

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

            return {
                "account_number": account_number,
                "first_name": first_name,
                "last_name": last_name,
                "start_date": start_date,
                "end_date": end_date,
                "currency": currency,
                "pages": 0,  # Will be set later
            }
        except Exception:
            # Version 2 (fallback)
            try:
                df_constant_values = self._extract_constant_values(pdf_file_path)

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

                return {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                    "pages": 0,  # Will be set later
                }
            except Exception:
                return None

    def _parse_capitron(self, pdf_file_path):
        """Parse capitron bank PDF statement"""
        try:
            df_constant_values = self._extract_constant_values(pdf_file_path)

            user_name = df_constant_values.iloc[2, 1]
            name_parts = user_name.split(" ")
            first_name, last_name = (
                (user_name, "Байгууллага") if len(name_parts) > 2 else name_parts
            )

            account_number = df_constant_values.iloc[1, 1]
            currency = "MNT" if "MN" in account_number else "MNT БУС"
            account_number = account_number.replace("MN", "")

            dates = df_constant_values.iloc[1, 3]
            if pd.isna(dates):
                start_date = end_date = "Огноо олдсонгүй"
            else:
                start_date, end_date = [
                    d.strip() for d in dates.replace("Интервал: ", "").split(" - ")
                ]

            # If dates are still not found, try to find them in the entire dataframe
            if start_date == "Огноо олдсонгүй" or end_date == "Огноо олдсонгүй":
                for _, row in df_constant_values.iterrows():
                    if "Интервал:" in str(row.values):
                        interval_text = str(row.values)
                        interval_match = re.search(
                            r"Интервал:\s*(\d{4}[./-]\d{2}[./-]\d{2})\s*-\s*(\d{4}[./-]\d{2}[./-]\d{2})",
                            interval_text,
                        )
                        if interval_match:
                            start_date, end_date = interval_match.groups()
                            break

            return {
                "account_number": account_number,
                "first_name": first_name,
                "last_name": last_name,
                "start_date": start_date,
                "end_date": end_date,
                "currency": currency,
                "pages": 0,  # Will be set later
            }
        except Exception:
            return None

    def _parse_kb_ib(self, pdf_file_path):
        """Parse Khan Bank Internet Banking PDF statement"""
        try:
            df_constant_values = self._extract_constant_values(
                pdf_file_path, area=(0.00, 00.00, 150.00, 820.00)
            )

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

            # If dates are still not found, try to find them in the entire dataframe
            if start_date == "Огноо олдсонгүй" or end_date == "Огноо олдсонгүй":
                for _, row in df_constant_values.iterrows():
                    if "Интервал:" in str(row.values):
                        interval_text = str(row.values)
                        interval_match = re.search(
                            r"Интервал:\s*(\d{4}[./-]\d{2}[./-]\d{2})\s*-\s*(\d{4}[./-]\d{2}[./-]\d{2})",
                            interval_text,
                        )
                        if interval_match:
                            start_date, end_date = interval_match.groups()
                            break

            return {
                "account_number": account_number,
                "first_name": first_name,
                "last_name": last_name,
                "start_date": start_date,
                "end_date": end_date,
                "currency": currency,
                "pages": 0,  # Will be set later
            }
        except Exception:
            return None

    def _parse_kb_kiosk(self, pdf_file_path):
        """Parse Khan Bank Kiosk PDF statement"""
        try:
            df_constant_values = self._extract_constant_values(
                pdf_file_path, area=(0.00, 00.00, 150.00, 820.00)
            )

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

            return {
                "account_number": account_number,
                "first_name": first_name,
                "last_name": last_name,
                "start_date": start_date,
                "end_date": end_date,
                "currency": currency,
                "pages": 0,  # Will be set later
            }
        except Exception:
            return None

    def _parse_kb_kiosk2(self, pdf_file_path):
        """Parse Khan Bank Kiosk2 PDF statement using pdfplumber"""
        try:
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

            # If dates are still not found, try to find them in the entire dataframe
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

            return {
                "account_number": account_number,
                "first_name": first_name,
                "last_name": last_name,
                "start_date": start_date,
                "end_date": end_date,
                "currency": currency,
                "pages": 0,  # Will be set later
            }
        except Exception:
            return None

    def _parse_xac1(self, pdf_file_path):
        """Parse XAC bank Type 1 PDF statement"""
        try:
            df_constant_values = self._extract_constant_values(
                pdf_file_path, area=(0.00, 00.00, 150.00, 820.00)
            )

            user_name = df_constant_values.iloc[1, 1]
            first_name, last_name = user_name.split(" ")

            account_number = df_constant_values.iloc[3, 1]
            start_date = df_constant_values.iloc[4, 3]
            end_date = df_constant_values.iloc[5, 3]

            currency = (
                "MNT" if "MNT" in df_constant_values.iloc[5, 1] else "Валют олдсонгүй"
            )

            return {
                "account_number": account_number,
                "first_name": first_name,
                "last_name": last_name,
                "start_date": start_date,
                "end_date": end_date,
                "currency": currency,
                "pages": 0,  # Will be set later
            }
        except Exception:
            return None

    def _parse_xac2(self, pdf_file_path):
        """Parse XAC bank Type 2 PDF statement"""
        try:
            df_constant_values = self._extract_constant_values(
                pdf_file_path, area=(0.00, 00.00, 150.00, 820.00)
            )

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

            return {
                "account_number": account_number,
                "first_name": first_name,
                "last_name": last_name,
                "start_date": start_date,
                "end_date": end_date,
                "currency": currency,
                "pages": 0,  # Will be set later
            }
        except Exception:
            return None

    def _parse_sb(self, pdf_file_path):
        """Parse State Bank PDF statement"""
        try:
            # Version 1
            df_constant_values = self._extract_constant_values(
                pdf_file_path, area=(0.00, 00.00, 150.00, 820.00)
            )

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
            start_date, end_date = [d.strip() for d in dates.rstrip(".").split(" - ")]

            return {
                "account_number": account_number,
                "first_name": first_name,
                "last_name": last_name,
                "start_date": start_date,
                "end_date": end_date,
                "currency": currency,
                "pages": 0,  # Will be set later
            }
        except Exception:
            # Version 2 (fallback)
            try:
                df_constant_values = self._extract_constant_values(
                    pdf_file_path, area=(0.00, 00.00, 150.00, 820.00)
                )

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

                return {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                    "pages": 0,  # Will be set later
                }
            except Exception:
                return None

    def _parse_arig2(self, pdf_file_path):
        """Parse Arig Bank PDF statement"""
        try:
            # Version 1
            df_constant_values = self._extract_constant_values(
                pdf_file_path, area=(0.00, 00.00, 180.00, 820.00)
            )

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

            return {
                "account_number": account_number,
                "first_name": first_name,
                "last_name": last_name,
                "start_date": start_date,
                "end_date": end_date,
                "currency": currency,
                "pages": 0,  # Will be set later
            }
        except Exception:
            # Version 2 (fallback)
            try:
                df_constant_values = self._extract_constant_values(
                    pdf_file_path, area=(0.00, 00.00, 180.00, 820.00)
                )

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

                return {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                    "pages": 0,  # Will be set later
                }
            except Exception:
                return None

    def _parse_golomt(self, pdf_file_path):
        """Parse Golomt Bank PDF statement"""
        try:
            # Attempt 1
            df_constant_values = self._extract_constant_values(
                pdf_file_path, area=(0.00, 00.00, 170.00, 820.00)
            )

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
                "MNT" if "MNT" in df_constant_values.iloc[3, 1] else "Валют олдсонгүй"
            )

            return {
                "account_number": account_number,
                "first_name": first_name,
                "last_name": last_name,
                "start_date": start_date,
                "end_date": end_date,
                "currency": currency,
                "pages": 0,  # Will be set later
            }
        except Exception:
            try:
                # Attempt 2
                df_constant_values = self._extract_constant_values(
                    pdf_file_path, area=(0.00, 00.00, 170.00, 820.00)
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

                return {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                    "pages": 0,  # Will be set later
                }
            except Exception:
                try:
                    # Attempt 3 (Fallback)
                    df_constant_values = self._extract_constant_values(
                        pdf_file_path, area=(0.00, 00.00, 170.00, 820.00)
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
                        "MNT" if "MNT" in df_constant_values.iloc[4, 0] else "MNT БУС"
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
                    account_number = re.sub(r"\D", "", df_constant_values.iloc[4, 0])
                except Exception:
                    first_name = last_name = account_number = start_date = end_date = (
                        currency
                    ) = "Олдсонгүй"
                return {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                    "pages": 0,  # Will be set later
                }

    def _parse_tdb(self, pdf_file_path):
        try:
            # Attempt 1
            df_constant_values = self._extract_constant_values(
                pdf_file_path,
                area=(0.00, 00.00, 150.00, 820.00),
            )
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
            currency = "MNT" if "MNT" in df_constant_values.iloc[3, 0] else "MNT БУС"

        except Exception:
            df_constant_values = self._extract_constant_values(
                pdf_file_path,
                area=(0.00, 00.00, 150.00, 820.00),
            )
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
                    d.strip() for d in dates.replace("Хамрах хугацаа: ", "").split("-")
                ]
                end_date = end_date_balance.split(" Эцсийн үлдэгдэл")[0]
            currency = (
                "MNT" if "MNT" in df_constant_values.iloc[5, 0] else "Валют олдсонгүй"
            )

        return {
            "account_number": account_number,
            "first_name": first_name,
            "last_name": last_name,
            "start_date": start_date,
            "end_date": end_date,
            "currency": currency,
            "pages": 0,
        }
