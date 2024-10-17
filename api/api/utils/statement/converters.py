import re

import numpy as np
import pandas as pd
import tabula
from pandasql import sqldf

from api.utils.statement.arig_convert import arig_convert
from api.utils.statement.golomt_convert import golomt_convert
from api.utils.statement.helper import count_pdf_pages
from api.utils.statement.kb_ib_convert import kb_ib_convert
from api.utils.statement.kb_kiosk_convertors import kb_kiosk_convert
from api.utils.statement.sb_convert import sb_convert
from api.utils.statement.sb_mini_convert import sb_mini_convert
from api.utils.statement.tdb_process_pdf import tdb_process_pdf
from api.utils.statement.xac_process_pdf import xac_process_pdf


def label_type(row):
    if isinstance(row["description"], str) and "ШИМТГЭЛ" in row["description"].upper():
        return "fee"
    elif isinstance(row["description"], str) and row["description"] in [
        "Хуулга хэвлэсний хураамж",
        "Ухаалаг банкны гүйлгээний хураамж",
        "Данс хөтөлсний хураамж",
        "Ухаалаг мэдээ үйлчилгээний хураамж",
        "Интернэт банкаар хийсэн гүйлгээний хураамж",
        "Ухаалаг банкны үйлчилгээний хураамж",
        "Интернэт банкны гүйлгээний хураамж",
        "АТМ-Н БЭЛЭН МӨНГӨНИЙ ХУРААМЖ",
        "Киоск-р хийсэн гүйлгээний хураамж",
        "КАРТЫН ШИЛЖҮҮЛГИЙН ХУРААМЖ",
        "Мобайл банкны гүйлгээний хураамж",
        "Шилжүүлгийн гүйлгээний хураамж",
        "Апп-р хийсэн гүйлгээний хураамж",
    ]:
        return "fee"
    elif isinstance(row["description"], str) and (
        "КАРТЫН ЖИЛИЙН ХУРААМЖ" in row["description"]
        or "ХАДГАЛАМЖ/ДАНС/ХОЛ/ХУРААМЖ" in row["description"]
    ):
        return "fee"
    elif row["type_1"] == "Income":
        return "Other Income"
    elif row["type_1"] == "Expense":
        return "Other Expense"
    else:
        return row["type_1"]


def categorize_bankpdf(pdf_file_paths):
    categories = []

    for pdf_file_path in pdf_file_paths:

        # анхны утгууд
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

        # pdf файл уншиж dataframe болгон хувиргах
        df = tabula.read_pdf(
            pdf_file_path,
            pages=1,
            stream=True,
            encoding="utf-8",
            pandas_options={"header": None},
            area=(00.00, 0.00, 200.00, 820.00),
            silent=True,
        )
        df = pd.concat(df, ignore_index=True)

        category["df"] = df

        # мөр, баганын тоо
        num_rows, num_cols = df.shape

        # хаан банк интернет банк #1
        if num_rows == 8 and num_cols == 4:
            if (
                str(df.iloc[2, 0]).startswith("Хэрэглэгч:")
                and str(df.iloc[3, 0]).startswith("Дансны дугаар:")
                and str(df.iloc[1, 2]).startswith("Депозит дансны хуулга")
            ):
                account_number = str(df.iloc[3, 1]).split(" ")[0]
                first_name = str(df.iloc[2, 1]).split(" ")[-1]
                last_name = str(df.iloc[2, 1]).split(" ")[-2]
                start_date = re.findall(r"\d{4}\/\d{2}\/\d{2}", str(df.iloc[2, 3]))[
                    0
                ].replace("/", "-")
                end_date = re.findall(r"\d{4}\/\d{2}\/\d{2}", str(df.iloc[2, 3]))[
                    1
                ].replace("/", "-")
                currency = re.findall(r"\((.*?)\)", str(df.iloc[3, 1]))[0]

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                }

                category["bank"] = "kb_ib"

        # хаан банк интернет банк #2
        if num_rows == 6 and num_cols == 3:
            if (
                str(df.iloc[2, 0]).startswith("Хэрэглэгч:")
                and str(df.iloc[3, 0]).startswith("Дансны дугаар:")
                and str(df.iloc[1, 1]).startswith("Депозит дансны хуулга")
            ):
                account_number = str(df.iloc[3, 1]).split(" ")[0]
                first_name = str(df.iloc[2, 1]).split(" ")[-1]
                last_name = str(df.iloc[2, 1]).split(" ")[-2]
                start_date = re.findall(r"\d{4}\/\d{2}\/\d{2}", str(df.iloc[2, 2]))[
                    0
                ].replace("/", "-")
                end_date = re.findall(r"\d{4}\/\d{2}\/\d{2}", str(df.iloc[2, 2]))[
                    1
                ].replace("/", "-")
                currency = re.findall(r"\((.*?)\)", str(df.iloc[3, 1]))[0]

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                }

                category["bank"] = "kb_ib"

        # хаан банк интернет банк #3
        if num_rows == 8 and num_cols == 3:
            if (
                str(df.iloc[2, 0]).startswith("Хэрэглэгч:")
                and str(df.iloc[3, 0]).startswith("Дансны дугаар:")
                and str(df.iloc[1, 1]).startswith("Депозит дансны хуулга")
            ):
                account_number = str(df.iloc[3, 1]).split(" ")[0]
                first_name = str(df.iloc[2, 1]).split(" ")[-1]
                last_name = str(df.iloc[2, 1]).split(" ")[-2]
                start_date = re.findall(r"\d{4}\/\d{2}\/\d{2}", str(df.iloc[2, 2]))[
                    0
                ].replace("/", "-")
                end_date = re.findall(r"\d{4}\/\d{2}\/\d{2}", str(df.iloc[2, 2]))[
                    1
                ].replace("/", "-")
                currency = re.findall(r"\((.*?)\)", str(df.iloc[3, 1]))[0]

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                }

                category["bank"] = "kb_ib"

        # хаан банк интернет банк #3
        if num_rows == 7 and num_cols == 3:
            if (
                str(df.iloc[2, 0]).startswith("Хэрэглэгч:")
                and str(df.iloc[3, 0]).startswith("Дансны дугаар:")
                and str(df.iloc[1, 1]).startswith("Депозит дансны хуулга")
            ):
                account_number = str(df.iloc[3, 1]).split(" ")[0]
                first_name = str(df.iloc[2, 1]).split(" ")[-1]
                last_name = str(df.iloc[2, 1]).split(" ")[-2]
                start_date = re.findall(r"\d{4}\/\d{2}\/\d{2}", str(df.iloc[2, 2]))[
                    0
                ].replace("/", "-")
                end_date = re.findall(r"\d{4}\/\d{2}\/\d{2}", str(df.iloc[2, 2]))[
                    1
                ].replace("/", "-")
                currency = re.findall(r"\((.*?)\)", str(df.iloc[3, 1]))[0]

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                }

                category["bank"] = "kb_ib"

        # хаан банк киоск
        if num_rows > 9 and num_cols == 4:
            if (
                str(df.iloc[7, 2]).startswith("Депозит дансны дэлгэрэнгүй хуулга")
                and str(df.iloc[0, 0]).startswith("Харилцагчийн нэр:")
                and str(df.iloc[4, 0]).startswith("Дансны дугаар:")
            ):
                account_number = str(df.iloc[4, 0]).split(" ")[2]
                first_name = str(df.iloc[0, 0]).split(" ")[-1]
                last_name = str(df.iloc[0, 0]).split(" ")[-2]
                start_date = re.findall(r"\d{4}\-\d{2}\-\d{2}", str(df.iloc[10, 0]))[0]
                end_date = re.findall(r"\d{4}\-\d{2}\-\d{2}", str(df.iloc[10, 2]))[0]
                currency = str(df.iloc[2, 0]).split(" ")[-1]

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                }

                category["bank"] = "kb_kiosk"

        # голомт банк цахим гарын үсгээр баталгаажсан
        if num_rows == 7 and num_cols == 4:
            if str(df.iloc[1, 1]).startswith("ГОЛОМТ БАНК"):
                account_number = str(df.iloc[4, 1]).split(" ")[0]
                first_name = str(df.iloc[5, 1]).split(" ")[0]
                last_name = str(df.iloc[5, 1]).split(" ")[1]
                start_date = re.findall(r"\d{4}\-\d{2}\-\d{2}", str(df.iloc[5, 3]))[0]
                end_date = re.findall(r"\d{4}\-\d{2}\-\d{2}", str(df.iloc[5, 3]))[1]
                currency = re.findall(r"\[(.*?)\]", str(df.iloc[4, 1]))[0]

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                }
                category["bank"] = "golomt_digital"

        # худалдаа хөгжлийн банк QR баталгаажсан
        if num_rows > 7 and num_cols == 3:
            if (
                str(df.iloc[1, 0]).startswith("Депозит дансны хуулга")
                and str(df.iloc[5, 0]).startswith("Харилцагч:")
                and str(df.iloc[6, 0]).startswith("Дансны дугаар:")
            ):
                account_number = str(df.iloc[6, 0]).split(" ")[2]
                first_name = str(df.iloc[5, 0]).split(" ")[1]
                last_name = str(df.iloc[5, 0]).split(" ")[2]
                start_date = re.findall(r"\d{4}\.\d{2}\.\d{2}", str(df.iloc[7, 0]))[
                    0
                ].replace(".", "-")
                end_date = re.findall(r"\d{4}\.\d{2}\.\d{2}", str(df.iloc[7, 0]))[
                    1
                ].replace(".", "-")
                currency = "MNT"

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                }

                category["bank"] = "tdb_qr"

        # худалдаа хөгжлийн банк
        if num_rows >= 10 and num_cols == 4:
            if (
                str(df.iloc[1, 0]).startswith("Депозит дансны хуулга")
                and str(df.iloc[2, 0]).startswith("Харилцагч:")
                and str(df.iloc[3, 0]).startswith("Дансны дугаар:")
            ):
                account_number = str(df.iloc[3, 0]).split(" ")[2]
                first_name = str(df.iloc[2, 0]).split(" ")[1]
                last_name = str(df.iloc[2, 0]).split(" ")[2]
                start_date = re.findall(r"\d{4}\.\d{2}\.\d{2}", str(df.iloc[4, 0]))[
                    0
                ].replace(".", "-")
                end_date = re.findall(r"\d{4}\.\d{2}\.\d{2}", str(df.iloc[4, 0]))[
                    1
                ].replace(".", "-")
                currency = str(df.iloc[3, 0]).split(" ")[3]

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                }

                category["bank"] = "tdb_no_qr"

        # төрийн банк
        if num_rows >= 5 and num_cols == 6:
            if (
                str(df.iloc[1, 2]).startswith("Депозит дансны хуулга")
                and str(df.iloc[2, 0]).startswith("Харилцагч:")
                and str(df.iloc[3, 0]).startswith("Дансны нэр:")
                and str(df.iloc[4, 0]).startswith("Дансны дугаар:")
            ):
                account_number = str(df.iloc[4, 0]).split(" ")[2]
                first_name = str(df.iloc[2, 0]).split(" ")[1]
                last_name = str(df.iloc[2, 0]).split(" ")[2]
                start_date = re.findall(r"\d{4}\.\d{2}\.\d{2}", str(df.iloc[5, 0]))[
                    0
                ].replace(".", "-")
                end_date = re.findall(r"\d{4}\.\d{2}\.\d{2}", str(df.iloc[5, 0]))[
                    1
                ].replace(".", "-")
                currency = None
                if account_number.startswith("MN"):
                    currency = "MNT"

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                }

                category["bank"] = "sb"

        # төрийн банк мини
        if num_rows >= 5 and num_cols == 7:
            if (
                str(df.iloc[1, 4]).startswith("Депозит дансны хуулга")
                and str(df.iloc[2, 0]).startswith("Харилцагч:")
                and str(df.iloc[3, 0]).startswith("Дансны нэр:")
                and str(df.iloc[4, 0]).startswith("Дансны дугаар:")
            ):
                account_number = str(df.iloc[4, 0]).split(" ")[2]
                first_name = str(df.iloc[2, 0]).split(" ")[1]
                last_name = str(df.iloc[2, 0]).split(" ")[2]
                start_date = re.findall(r"\d{4}\.\d{2}\.\d{2}", str(df.iloc[5, 0]))[
                    0
                ].replace(".", "-")
                end_date = re.findall(r"\d{4}\.\d{2}\.\d{2}", str(df.iloc[5, 0]))[
                    1
                ].replace(".", "-")
                currency = None
                if account_number.startswith("MN"):
                    currency = "MNT"

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                }

                category["bank"] = "sb_mini"

        # голомт банк
        if num_rows >= 5 and num_cols == 7:
            if str(df.iloc[0, 1]).startswith("ГОЛОМТ БАНК"):
                account_number = str(df.iloc[3, 1]).split("[")[0]
                first_name = str(df.iloc[4, 1]).split(" ")[1]
                last_name = str(df.iloc[4, 1]).split(" ")[0]
                start_date = re.findall(r"\d{4}\.\d{2}\.\d{2}", str(df.iloc[4, 4]))[
                    0
                ].replace(".", "-")
                end_date = re.findall(r"\d{4}\.\d{2}\.\d{2}", str(df.iloc[4, 6]))[
                    0
                ].replace(".", "-")

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                }
                category["bank"] = "golomt_pos"

        # м-банк
        if num_rows >= 5 and num_cols == 5:
            if (
                str(df.iloc[1, 2]).startswith("Дансны хуулга")
                and str(df.iloc[2, 0]).startswith("Дансны дугаар:")
                and str(df.iloc[3, 0]).startswith("Дансны эзэмшигчийн нэр:")
            ):
                account_number = str(df.iloc[2, 1]).split(" ")[0]
                first_name = str(df.iloc[3, 1]).split(" ")[1]
                last_name = str(df.iloc[3, 1]).split(" ")[0]
                start_date = re.findall(r"\d{4}\.\d{2}\.\d{2}", str(df.iloc[2, 4]))[
                    0
                ].replace(".", "-")
                end_date = re.findall(r"\d{4}\.\d{2}\.\d{2}", str(df.iloc[2, 4]))[
                    1
                ].replace(".", "-")
                currency = str(df.iloc[2, 1]).split(" ")[-1]

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                }

                category["bank"] = "mbank"

        # хас банк
        if num_rows >= 6 and num_cols == 6:
            if (
                str(df.iloc[0, 2]).startswith("ДАНСНЫ ХУУЛГА")
                and str(df.iloc[1, 1]).startswith("Үндсэн эзэмшигч")
                and str(df.iloc[2, 1]).startswith("Хамтран эзэмшигч")
                and str(df.iloc[3, 1]).startswith("Дансны дугаар")
            ):
                account_number = str(df.iloc[3, 2]).strip()
                first_name = str(df.iloc[1, 2]).split(" ")[0]
                last_name = str(df.iloc[1, 2]).split(" ")[1]
                start_date = re.findall(r"\d{4}\-\d{2}\-\d{2}", str(df.iloc[4, 4]))[0]
                end_date = re.findall(r"\d{4}\-\d{2}\-\d{2}", str(df.iloc[5, 4]))[0]
                currency = str(df.iloc[5, 2])

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                }

                category["bank"] = "xac"

        # Ариг банк
        if num_rows >= 9 and num_cols == 2:
            if "arigbank" in str(df.iloc[1, 0]):
                account_number = str(df.iloc[4, 1]).split(" ")[1]
                first_name = str(df.iloc[3, 1]).split(" ")[4]
                last_name = str(df.iloc[3, 1]).split(" ")[3]
                start_date = re.findall(r"\d{4}\.\d{2}\.\d{2}", str(df.iloc[7, 1]))[
                    0
                ].replace(".", "-")
                end_date = re.findall(r"\d{4}\.\d{2}\.\d{2}", str(df.iloc[8, 1]))[
                    0
                ].replace(".", "-")
                currency = str(df.iloc[4, 1]).split(" ")[-1]

                category["info"] = {
                    "account_number": account_number,
                    "first_name": first_name,
                    "last_name": last_name,
                    "start_date": start_date,
                    "end_date": end_date,
                    "currency": currency,
                }

                category["bank"] = "arig"

        number_of_pages = count_pdf_pages(pdf_file_path)
        category["info"]["pages"] = number_of_pages
        categories.append(category)

    return categories


def categorize_and_convert(pdf_file_paths):
    results = []

    for pdf_file_path in pdf_file_paths:
        label = categorize_bankpdf([pdf_file_path])[0].get("bank")
        print(f"label is {label}")
        if label == "kb_ib":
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
        elif label == "sb":
            result = sb_convert(pdf_file_path)
        elif label == "sb_mini":
            result = sb_mini_convert(pdf_file_path)
        else:
            result = None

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

    df["balance"] = df["balance"].round(1)
    removed_duplicates = df.drop_duplicates()
    adding_type_2_column = dans_hoorond_guilgee_ylgah(removed_duplicates)
    adding_type_2_column["datetime_column"] = adding_type_2_column[
        "datetime_column"
    ].replace("NaT", np.nan)
    adding_type_2_column = adding_type_2_column.dropna(subset=["datetime_column"])
    adding_type_2_column["datetime_column"] = adding_type_2_column[
        "datetime_column"
    ].astype(str)
    adding_type_2_column["user_account_no"] = adding_type_2_column[
        "user_account_no"
    ].astype(int)
    adding_type_2_column["transfer_account"] = (
        adding_type_2_column["transfer_account"].round().astype(int)
    )
    df = adding_type_2_column

    income_query = """
        SELECT * FROM df
        WHERE type_1 = 'Income'
    """
    income = sqldf(income_query)

    print(income.dtypes)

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
    print(zeeliin_account.dtypes)

    expense_query = """
        SELECT * FROM df
        WHERE type_1 = 'Expense'
    """
    expense = sqldf(expense_query)
    print(expense.dtypes)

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

    rule_finalised_dataframe = pd.concat(
        [expense_delgerengui, income_delgerengui], ignore_index=True
    )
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

    # Merge results into one big dataframe
    negtgesen_olon_huulga = pd.concat(results, ignore_index=True)

    # type_2 label fucntionoo buh banknii huulga unshigdaj duussani daraa songogdson deer unshuuldag bwl zgr sanagdsan ashiglahaa boliloo
    # merged_df['type_2'] = merged_df.apply(label_type, axis=1)
    # merged_df['type_2'] = merged_df.apply(update_type, axis=1)
    result = type_2_bolon_danshoorond(negtgesen_olon_huulga)
    result["balance"] = result["balance"].round(2)
    result["balance"] = result["balance"].fillna(0)
    result["txn_amount"] = result["txn_amount"].fillna(0)
    result["user_account_no"] = result["user_account_no"].fillna(0)
    result["transfer_account"] = result["transfer_account"].fillna(0)
    result["branch_no"] = result["branch_no"].fillna(0)
    result = result.fillna("")

    return result
