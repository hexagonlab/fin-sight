import re
import fitz  # PyMuPDF
import tabula
import pandas as pd
import PyPDF2

from api.utils.statement.helper import count_pdf_pages

# Bank classification
angilal = {
    'golomt': ['Хэвлэсэн огноо', 'FIVUSR', 'Данс', 'Харилцагчийн нэр', 'IBAN', 'Хамрах хугацаа'],
    'khan': ['Интервал', 'Хэрэглэгч', 'Дансны дугаар', 'Printed Date'],
    'kb_kiosk': ['Харилцагчийн нэр', 'Хамтран эзэмшигч', 'Дансны төрөл', 'Дансны дугаар', 'IBAN no', 'Валютын төрөл', 'Салбар', 'www.khanbank.com'],
    'tdb': ['Харилцагч', 'Дансны дугаар', 'Эхний үлдэгдэл', 'Эцсийн үлдэгдэл', 'Битүүмж', 'Боломжит үлдэгдэл', 'Хэвлэсэн огноо', 'Хамрах хугацаа'],
    'sbm': ['Харилцагч', 'Дансны нэр', 'Дансны дугаар', 'Хамрах хугацаа', 'Хэвлэсэн огноо'],
    'xac1': ['Үндсэн эзэмшигч', 'Хамтран эзэмшигч', 'Дансны дугаар', 'Бүтээгдэхүүн', 'Валют', 'Нийт орлого', 'Нийт зарлага', 'Эхлэх өдөр', 'Дуусах огноо'],
    'xac2': ['Дансны дугаар', 'Валютын төрөл', 'Данс эзэмшигчийн нэр', 'Эхлэсэн огноо', 'Дууссан огноо'],
    'arig2': ['Данс эзэмшигч', 'Данс', 'Дансны төрөл', 'Эхлэх огноо', 'Дуусах огноо'],
    'bogd2': ['Компани', 'Харилцагч', 'Дансны нэр', 'Дансны дугаар', 'Хамрах хугацаа', 'Хэвлэсэн огноо', 'Эхний үлдэгдэл'],
    'mbank': ['Хэвлэсэн огноо', 'Дансны дугаар', 'Дансны эзэмшигчийн нэр', 'Хамрах хугацаа'],
    'capitron': ['Дансны нэр', 'Дансны дугаар', 'Мөнгөний нэгж', 'Эхлэх огноо', 'Дуусах огноо', 'Эхний үлдэгдэл']
}

def count_pdf_pages(pdf):
    pdf_reader = PyPDF2.PdfReader(pdf)
    num_pages = len(pdf_reader.pages)
    return num_pages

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
    return 'unknown'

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
            constant_values_df = tabula.read_pdf(pdf_file_path, pages=1, stream=True, encoding='utf-8',
                                                 pandas_options={'header': None}, area=(0.00, 00.00, 250.00, 820.00),
                                                 multiple_tables=True, silent=True)
            df_constant_values = pd.concat(constant_values_df, ignore_index=True)
            user_name = df_constant_values.iloc[3, 0].replace('Дансны эзэмшигчийн нэр: ', '')
            name_parts = user_name.split(" ")
            if len(name_parts) > 2:
                first_name, last_name = user_name, "Байгууллага"
            else:
                first_name, last_name = name_parts

            account_number = df_constant_values.iloc[2, 0].replace('Дансны дугаар:', '').replace(" MNT", "")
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

        elif bank_name == "khan":
            constant_values_df = tabula.read_pdf(pdf_file_path, pages=1, stream=True, encoding="utf-8",
                                                 pandas_options={"header": None}, area=(0.00, 00.00, 150.00, 820.00),
                                                 multiple_tables=True, silent=True)
            df_constant_values = pd.concat(constant_values_df, ignore_index=True)
            user_name = df_constant_values.iloc[2, 1]
            name_parts = user_name.split(" ")
            first_name, last_name = (user_name, "Байгууллага") if len(name_parts) > 2 else name_parts
            account_number = df_constant_values.iloc[4, 1] if last_name == "Байгууллага" else df_constant_values.iloc[3, 1]
            currency = "MNT" if "MNT" in account_number else "MNT БУС"
            account_number = account_number.replace(" (MNT)", "")
            dates = df_constant_values.iloc[2, 2]
            if pd.isna(dates):
                start_date = end_date = "Огноо олдсонгүй"
            else:
                start_date, end_date = [d.strip() for d in dates.replace("Интервал: ", "").split(" - ")]

            category["info"] = {
                "account_number": account_number,
                "first_name": first_name,
                "last_name": last_name,
                "start_date": start_date,
                "end_date": end_date,
                "currency": currency,
            }
            category["bank"] = "khan"

        elif bank_name == "kb_kiosk":
            constant_values_df = tabula.read_pdf(pdf_file_path, pages=1, stream=True, encoding="utf-8",
                                                 pandas_options={"header": None}, area=(0.00, 00.00, 150.00, 820.00),
                                                 multiple_tables=True, silent=True)
            df_constant_values = pd.concat(constant_values_df, ignore_index=True)
            user_name = df_constant_values.iloc[0, 0].replace("Харилцагчийн нэр: ", "")
            last_name, first_name = user_name.split(" ")
            account_number = df_constant_values.iloc[4, 0].replace("Дансны дугаар: ", "")
            start_date = df_constant_values.iloc[10, 0].split(": ")[1]
            end_date = df_constant_values.iloc[10, 2].split(": ")[1]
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

        elif bank_name == "xac2":
            constant_values_df = tabula.read_pdf(pdf_file_path, pages=1, stream=True, encoding="utf-8",
                                                 pandas_options={"header": None}, area=(0.00, 00.00, 150.00, 820.00),
                                                 multiple_tables=True, silent=True)
            df_constant_values = pd.concat(constant_values_df, ignore_index=True)
            user_name = df_constant_values.iloc[3, 0].replace("Данс эзэмшигчийн нэр: ", "")
            name_parts = user_name.split(" ")
            first_name, last_name = (user_name, "Байгууллага") if len(name_parts) > 2 else name_parts
            account_number = re.sub(r"\D", "", df_constant_values.iloc[1, 0].replace(" MNT", ""))[-12:]
            start_date = df_constant_values.iloc[4, 0].replace("Эхлэсэн огноо: ", "").strip()
            end_date = df_constant_values.iloc[5, 0].replace("Дууссан огноо: ", "").strip()
            currency = "MNT" if "MNT" in df_constant_values.iloc[2, 0] else "Валют олдсонгүй"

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
            constant_values_df = tabula.read_pdf(pdf_file_path, pages=1, stream=True, encoding="utf-8",
                                                 pandas_options={"header": None}, area=(0.00, 00.00, 150.00, 820.00),
                                                 multiple_tables=True, silent=True)
            df_constant_values = pd.concat(constant_values_df, ignore_index=True)
            user_name = df_constant_values.iloc[1, 1]
            first_name, last_name = user_name.split(" ")
            account_number = df_constant_values.iloc[3, 1]
            start_date = df_constant_values.iloc[4, 3]
            end_date = df_constant_values.iloc[5, 3]
            currency = "MNT" if "MNT" in df_constant_values.iloc[5, 1] else "Валют олдсонгүй"

            category["info"] = {
                "account_number": account_number,
                "first_name": first_name,
                "last_name": last_name,
                "start_date": start_date,
                "end_date": end_date,
                "currency": currency,
            }
            category["bank"] = "xac"

        elif bank_name == "sbm":
            constant_values_df = tabula.read_pdf(pdf_file_path, pages=1, stream=True, encoding="utf-8",
                                                 pandas_options={"header": None}, area=(0.00, 00.00, 150.00, 820.00),
                                                 multiple_tables=True, silent=True)
            df_constant_values = pd.concat(constant_values_df, ignore_index=True)
            user_name = df_constant_values.iloc[2, 0].replace("Харилцагч: ", "")
            name_parts = user_name.split(" ")
            first_name, last_name = (user_name, "Байгууллага") if len(name_parts) > 2 else name_parts
            account_number = re.sub(r"\D", "", df_constant_values.iloc[4, 0].replace("Дансны дугаар: ", ""))[-12:]
            dates = df_constant_values.iloc[5, 0].replace("Хамрах хугацаа: ", "").strip().split("-")
            start_date = "-".join(dates[:3])
            end_date = "-".join(dates[3:])
            currency = "MNT" if "MNT" in df_constant_values.iloc[3, 1] else "Валют олдсонгүй"

            category["info"] = {
                "account_number": account_number,
                "first_name": first_name,
                "last_name": last_name,
                "start_date": start_date,
                "end_date": end_date,
                "currency": currency,
            }
            category["bank"] = "sbm"

        elif bank_name == "arig2":
            constant_values_df = tabula.read_pdf(pdf_file_path, pages=1, stream=True, encoding="utf-8",
                                                 pandas_options={"header": None}, area=(0.00, 00.00, 180.00, 820.00),
                                                 multiple_tables=True, silent=True)
            df_constant_values = pd.concat(constant_values_df, ignore_index=True)
            user_name = df_constant_values.iloc[3, 2]
            name_parts = user_name.split(" ")
            first_name, last_name = (user_name, "Байгууллага") if len(name_parts) > 2 else name_parts
            account_number = "".join(re.findall(r"\d+", df_constant_values.iloc[5, 2]))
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

        elif bank_name == "golomt":
            try:
                constant_values_df = tabula.read_pdf(pdf_file_path, pages=1, stream=True, encoding="utf-8",
                                                     pandas_options={"header": None}, area=(0.00, 00.00, 170.00, 820.00),
                                                     multiple_tables=True, silent=True)
                df_constant_values = pd.concat(constant_values_df, ignore_index=True)
                user_name = df_constant_values.iloc[4, 1]
                account_number = re.sub(r"\D", "", df_constant_values.iloc[4, 1])
                last_name, first_name = user_name.split(" ")
                start_date = df_constant_values.iloc[4, 4]
                end_date = df_constant_values.iloc[4, 6]
                currency = "MNT" if "MNT" in df_constant_values.iloc[3, 1] else "Валют олдсонгүй"

            except Exception:
                constant_values_df = tabula.read_pdf(pdf_file_path, pages=1, stream=True, encoding="utf-8",
                                                     pandas_options={"header": None}, area=(0.00, 00.00, 170.00, 820.00),
                                                     multiple_tables=True, silent=True)
                df_constant_values = pd.concat(constant_values_df, ignore_index=True)
                dates = df_constant_values.iloc[5, 3].replace("Хамрах хугацаа: ", "").strip().split("-")
                start_date = "-".join(dates[:3])
                end_date = "-".join(dates[3:])
                currency = "MNT" if "MNT" in df_constant_values.iloc[4, 1] else "MNT БУС"
                user_name = df_constant_values.iloc[5, 1]
                account_number = re.sub(r"\D", "", df_constant_values.iloc[4, 1])
                last_name, first_name = user_name.split(" ")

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
                constant_values_df = tabula.read_pdf(pdf_file_path, pages=1, stream=True, encoding="utf-8",
                                                     pandas_options={"header": None}, area=(0.00, 00.00, 150.00, 820.00),
                                                     multiple_tables=True, silent=True)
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
                    start_date, end_date_balance = [d.strip() for d in dates.replace("Хамрах хугацаа: ", "").split(" - ")]
                    end_date = end_date_balance.split(" Эцсийн үлдэгдэл")[0]
                currency = "MNT" if "MNT" in df_constant_values.iloc[3, 0] else "MNT БУС"

            except Exception:
                constant_values_df = tabula.read_pdf(pdf_file_path, pages=1, stream=True, encoding="utf-8",
                                                     pandas_options={"header": None}, area=(0.00, 00.00, 150.00, 820.00),
                                                     multiple_tables=True, silent=True)
                df_constant_values = pd.concat(constant_values_df, ignore_index=True)
                user_name = df_constant_values.iloc[5, 0]
                name_part = re.search(r"Харилцагч: (.+?) \(\d+\)", user_name).group(1)
                names = name_part.split()
                first_name, last_name = names[0], names[1]
                account_number = re.search(r"Дансны дугаар: (\d+)", df_constant_values.iloc[6, 0]).group(1)
                dates = df_constant_values.iloc[7, 0]
                if pd.isna(dates):
                    start_date = end_date = "Огноо олдсонгүй"
                else:
                    start_date, end_date_balance = [d.strip() for d in dates.replace("Хамрах хугацаа: ", "").split("-")]
                    end_date = end_date_balance.split(" Эцсийн үлдэгдэл")[0]
                currency = "MNT" if "MNT" in df_constant_values.iloc[5, 0] else "Валют олдсонгүй"

            category["info"] = {
                "account_number": account_number,
                "first_name": first_name,
                "last_name": last_name,
                "start_date": start_date,
                "end_date": end_date,
                "currency": currency,
            }
            category["bank"] = "tdb_no_qr" if bank_name == "tdb" and "qr" not in pdf_file_path else "tdb_qr"

        number_of_pages = count_pdf_pages(pdf_file_path)
        category["info"]["pages"] = number_of_pages
        categories.append(category)

    return categories
  
def categorize_and_convert(pdf_file_paths):
    results = []

    for pdf_file_path in pdf_file_paths:
        label = categorize_bankpdf([pdf_file_path])[0].get("bank")
        print(f"label is {label}")
        if label == "khan":
            result = kb_ib_convert(pdf_file_path)
        elif label == "kb_kiosk":
            result = kb_kiosk_convert(pdf_file_path)
        elif label in ["tdb", "tdb_no_qr", "tdb_qr"]:
            result = tdb_process_pdf(pdf_file_path)
        elif label in ["golomt", "golomt_pos", "golomt_digital"]:
            result = golomt_convert(pdf_file_path)
        elif label == "xac":
            result = xac_process_pdf(pdf_file_path)
        elif label == "arig":
            result = arig_convert(pdf_file_path)
        elif label == "sbm":
            result = sbm_process_pdf(pdf_file_path)
        elif label == "sbm":
            result = sbm_process_pdf(pdf_file_path)
        else:
            result = None

        results.append(result)

    return results
