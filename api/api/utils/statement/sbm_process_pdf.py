import numpy as np
import pandas as pd
import pdfplumber
import tabula
from PyPDF2 import PdfReader, PdfWriter, Transformation
from PyPDF2._page import PageObject


def sb_convert(input_pdf_path, output_pdf_path="output_combined.pdf"):
    crop_above_page1 = 0
    crop_below_page1 = 28
    crop_above_rest = 28
    crop_below_rest = 42
    left_margin = 19
    right_margin = 10

    def crop_page_content(page, crop_x1, crop_y1, crop_x2, crop_y2):
        page.mediabox.lower_left = (float(crop_x1), float(crop_y1))
        page.mediabox.upper_right = (float(crop_x2), float(crop_y2))
        page.cropbox.lower_left = (float(crop_x1), float(crop_y1))
        page.cropbox.upper_right = (float(crop_x2), float(crop_y2))
        page.artbox = page.mediabox
        page.trimbox = page.mediabox
        return page

    def combine_pdf_pages_to_one_long_page(
        input_pdf_path,
        output_pdf_path,
        crop_above_page1,
        crop_below_page1,
        crop_above_rest,
        crop_below_rest,
    ):
        reader = PdfReader(input_pdf_path)
        writer = PdfWriter()
        num_pages = len(reader.pages)
        first_page = reader.pages[0]
        page_width = float(first_page.mediabox.upper_right[0])
        page_height = float(first_page.mediabox.upper_right[1])
        total_height = 0
        for i in range(num_pages):
            page = reader.pages[i]
            if i == 0:
                crop_y1 = crop_below_page1
                crop_y2 = page_height - crop_above_page1
            else:
                crop_y1 = crop_below_rest
                crop_y2 = page_height - crop_above_rest
            cropped_height = crop_y2 - crop_y1
            total_height += cropped_height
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
            cropped_page = crop_page_content(page, crop_x1, crop_y1, crop_x2, crop_y2)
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
        with open(output_pdf_path, "wb") as f:
            writer.write(f)

    combine_pdf_pages_to_one_long_page(
        input_pdf_path,
        output_pdf_path,
        crop_above_page1=crop_above_page1,
        crop_below_page1=crop_below_page1,
        crop_above_rest=crop_above_rest,
        crop_below_rest=crop_below_rest,
    )
    pdf = pdfplumber.open(output_pdf_path)
    page_instances = []
    for page in pdf.pages:
        TOP = 0
        BOTTOM = page.height
        RIGHT = page.width - right_margin
        page = page.within_bbox((left_margin, TOP, RIGHT, BOTTOM))
        page_instances.append(page)

    for page in page_instances:
        table_settings = {"vertical_strategy": "lines", "horizontal_strategy": "lines"}
        table = page.extract_table(table_settings)
    df = pd.DataFrame(table[1:], columns=table[0])
    df = df.replace("\n", " ", regex=True)

    df.rename(
        columns={
            "Тайлант\nогноо": "datetime_column_date",
            "Цаг": "datetime_column_time",
            "Журнал": "journal_no",
            "Байршил": "branch_no",
            "Утга": "description",
            "Орлого": "income",
            "Зарлага": "expense",
            "Үлдэгдэл": "balance",
            "Дансны\nнэр": "transfer_account_name",
            "Банкны\nнэр": "transfer_account_bank",
            "Харьцсан\nданс": "transfer_account",
            "Дансны нэр": "transfer_account_name",
            "Банкны нэр": "transfer_account_bank",
            "Ханш": "currency",
        },
        inplace=True,
    )
    df = df.drop(df.index[-1])

    def combine_rows(df):
        result = []
        temp_row = None
        for index, row in df.iterrows():
            if (
                pd.notna(row["datetime_column_date"])
                and str(row["datetime_column_date"]).strip() != ""
            ):
                if temp_row is not None:
                    result.append(temp_row)
                temp_row = row.copy()
            else:
                if not row.apply(lambda x: pd.isna(x) or str(x).strip() == "").all():
                    for col in df.columns:
                        if pd.notna(row[col]) and str(row[col]).strip() != "":
                            if pd.notna(temp_row[col]):
                                temp_row[col] += " " + row[col]
                            else:
                                temp_row[col] = row[col]
        if temp_row is not None:
            result.append(temp_row)
        return pd.DataFrame(result)

    df = combine_rows(df)
    # df['datetime_column'] = pd.to_datetime(df['datetime_column_date'] + ' ' + df['datetime_column_time'],format='%Y.%m.%d %H:%M')
    df["datetime_column"] = pd.to_datetime(
        df["datetime_column_date"] + " " + df["datetime_column_time"],
        errors="coerce",
        infer_datetime_format=True,
    )
    df["datetime_column"] = df["datetime_column"].dt.strftime("%Y/%m/%d %H:%M")
    df["datetime_column"] = pd.to_datetime(
        df["datetime_column"], format="%Y/%m/%d %H:%M"
    )
    df.drop(["datetime_column_date", "datetime_column_time"], axis=1, inplace=True)
    df["balance"] = (
        df["balance"].apply(lambda x: str(x).replace(",", "")).astype("float32")
    )
    df["income"] = (
        df["income"]
        .apply(lambda x: str(x).split(" ")[0].replace(",", ""))
        .astype("float32")
    )
    df["income"] = (
        df["income"].apply(lambda x: str(x).replace(",", "")).astype("float32")
    )

    def convert_or_calculate_expense(row, previous_balance):
        try:
            expense = float(str(row["expense"]).replace(",", ""))
            return expense
        except ValueError:
            if previous_balance is not None:
                return previous_balance - row["balance"]
            else:
                return None

    df["expense"] = df.apply(
        lambda row: convert_or_calculate_expense(row, df["balance"].shift(1)[row.name]),
        axis=1,
    )
    df["expense"] = df["expense"].astype("float32")
    df["type_1"] = np.where(
        df["income"] == 0, "Expense", np.where(df["expense"] == 0, "Income", "Income")
    )
    df["txn_amount"] = df["income"] + df["expense"]

    def compute_transfer_account_1(row):
        if (
            row["transfer_account_bank"] == "ХААН БАНК"
            or row["transfer_account_bank"] == "ГОЛОМТ БАНК"
        ):
            return row["transfer_account"][-10:]
        elif row["transfer_account_bank"] == "ХУДАЛДАА ХӨГЖЛИЙН БАНК":
            return row["transfer_account"][-9:]
        elif row["transfer_account_bank"] == "ТӨРИЙН САН":
            return row["transfer_account"][-12:]
        elif str(row["transfer_account"]).startswith("MN"):
            return row["transfer_account"][-12:]
        else:
            return "0"

    df["transfer_account"] = df["transfer_account"].str.replace(" ", "")
    df["transfer_account_1"] = df.apply(compute_transfer_account_1, axis=1)

    columns_to_drop = [
        "income",
        "expense",
        "currency",
        "journal_no",
        "transfer_account",
    ]
    df.drop(columns=columns_to_drop, inplace=True)
    df.rename(columns={"transfer_account_1": "transfer_account"}, inplace=True)
    desired_columns = [
        "datetime_column",
        "branch_no",
        "transfer_account",
        "transfer_account_name",
        "description",
        "balance",
        "txn_amount",
        "type_1",
    ]
    df = df[desired_columns]
    df["txn_amount"] = df["txn_amount"].astype("float64")
    df["transfer_account"] = df["transfer_account"].astype(int)
    df["transfer_account_name"] = df["transfer_account_name"].str.upper()
    constant_values_df = tabula.read_pdf(
        input_pdf_path,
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
    # first_name, last_name = user_name.split(" ")
    account_number = df_constant_values.iloc[4, 0]

    # account_number = account_number.replace('Дансны дугаар: ', '')
    # account_number = account_number[-12:]

    account_number = account_number.replace("Дансны дугаар: ", "")
    if " MNT" in account_number:
        account_number = account_number.replace(" MNT", "")
        account_number = account_number[-12:]
    else:
        account_number = account_number[-12:]
    df["user_account_no"] = account_number
    df["last_name"] = last_name
    df["first_name"] = first_name
    df["bank_name"] = "ТӨРИЙН БАНК"
    df["user_account_no"] = df["user_account_no"].astype("int64")
    return df
def sb_mini_convert(input_pdf_path, output_pdf_path="output_combined.pdf"):
    crop_above_page1 = 0
    crop_below_page1 = 28
    crop_above_rest = 28
    crop_below_rest = 42
    left_margin = 19
    right_margin = 10

    def crop_page_content(page, crop_x1, crop_y1, crop_x2, crop_y2):
        page.mediabox.lower_left = (float(crop_x1), float(crop_y1))
        page.mediabox.upper_right = (float(crop_x2), float(crop_y2))
        page.cropbox.lower_left = (float(crop_x1), float(crop_y1))
        page.cropbox.upper_right = (float(crop_x2), float(crop_y2))
        page.artbox = page.mediabox
        page.trimbox = page.mediabox
        return page

    def combine_pdf_pages_to_one_long_page(
        input_pdf_path,
        output_pdf_path,
        crop_above_page1,
        crop_below_page1,
        crop_above_rest,
        crop_below_rest,
    ):
        reader = PdfReader(input_pdf_path)
        writer = PdfWriter()
        num_pages = len(reader.pages)
        first_page = reader.pages[0]
        page_width = float(first_page.mediabox.upper_right[0])
        page_height = float(first_page.mediabox.upper_right[1])
        total_height = 0
        for i in range(num_pages):
            page = reader.pages[i]
            if i == 0:
                crop_y1 = crop_below_page1
                crop_y2 = page_height - crop_above_page1
            else:
                crop_y1 = crop_below_rest
                crop_y2 = page_height - crop_above_rest
            cropped_height = crop_y2 - crop_y1
            total_height += cropped_height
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
            cropped_page = crop_page_content(page, crop_x1, crop_y1, crop_x2, crop_y2)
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
        with open(output_pdf_path, "wb") as f:
            writer.write(f)

    combine_pdf_pages_to_one_long_page(
        input_pdf_path,
        output_pdf_path,
        crop_above_page1=crop_above_page1,
        crop_below_page1=crop_below_page1,
        crop_above_rest=crop_above_rest,
        crop_below_rest=crop_below_rest,
    )
    pdf = pdfplumber.open(output_pdf_path)
    page_instances = []
    for page in pdf.pages:
        TOP = 0
        BOTTOM = page.height
        RIGHT = page.width - right_margin
        page = page.within_bbox((left_margin, TOP, RIGHT, BOTTOM))
        page_instances.append(page)
    visible_text_rows = []
    for page in page_instances:
        table_settings = {"vertical_strategy": "lines", "horizontal_strategy": "lines"}
        table = page.extract_table(table_settings)
        if table:
            for row in table:
                visible_row = [cell for cell in row if cell and cell.strip() != ""]
                if visible_row:
                    visible_text_rows.append(visible_row)
    if visible_text_rows:
        df = pd.DataFrame(visible_text_rows[1:], columns=visible_text_rows[0])
    else:
        df = pd.DataFrame()
    df = df.replace("\n", " ", regex=True)

    df.rename(
        columns={
            "Тайлант\nогноо": "datetime_column_date",
            "Цаг": "datetime_column_time",
            "Журнал": "journal_no",
            "Байршил": "branch_no",
            "Утга": "description",
            "Орлого": "income",
            "Зарлага": "expense",
            "Үлдэгдэл": "balance",
            "Харьцсан данс": "transfer_account",
            "Дансны нэр": "transfer_account_name",
            "Банкны нэр": "transfer_account_bank",
            "Ханш": "currency",
        },
        inplace=True,
    )
    df = df.drop(df.index[-1])
    df["datetime_column"] = pd.to_datetime(
        df["datetime_column_date"] + " " + df["datetime_column_time"],
        format="%Y.%m.%d %H:%M",
    )
    df["datetime_column"] = df["datetime_column"].dt.strftime("%Y/%m/%d %H:%M")
    df["datetime_column"] = pd.to_datetime(
        df["datetime_column"], format="%Y/%m/%d %H:%M"
    )
    df.drop(["datetime_column_date", "datetime_column_time"], axis=1, inplace=True)

    df["balance"] = (
        df["balance"].apply(lambda x: str(x).replace(",", "")).astype("float32")
    )
    df["income"] = (
        df["income"].apply(lambda x: str(x).replace(",", "")).astype("float32")
    )

    # Define a function to clean and convert expense values
    def convert_or_calculate_expense(row, previous_balance):
        try:
            # Attempt to clean and convert the expense value to float
            expense = float(str(row["expense"]).replace(",", ""))
            return expense
        except ValueError:
            # If conversion fails, calculate expense as the difference between balances
            if (
                previous_balance is not None
            ):  # Ensure there is a previous balance to calculate from
                return previous_balance - row["balance"]
            else:
                return None  # or handle differently if the first row or no previous balance

    # Apply the function to each row using the `apply()` method with a lambda function
    df["expense"] = df.apply(
        lambda row: convert_or_calculate_expense(row, df["balance"].shift(1)[row.name]),
        axis=1,
    )

    # Ensure the 'expense' column is of type float32
    df["expense"] = df["expense"].astype("float32")
    df["type_1"] = np.where(
        df["income"] == 0, "Expense", np.where(df["expense"] == 0, "Income", "Income")
    )
    df["txn_amount"] = df["income"] + df["expense"]

    def compute_transfer_account_1(row):
        if (
            row["transfer_account_bank"] == "ХААН БАНК"
            or row["transfer_account_bank"] == "ГОЛОМТ БАНК"
        ):
            return row["transfer_account"][-10:]
        elif row["transfer_account_bank"] == "ХУДАЛДАА ХӨГЖЛИЙН БАНК":
            return row["transfer_account"][-9:]
        elif row["transfer_account_bank"] == "ТӨРИЙН САН":
            return row["transfer_account"][-12:]
        elif str(row["transfer_account"]).startswith("MN"):
            return row["transfer_account"][-12:]
        else:
            return "0"

    df["transfer_account"] = df["transfer_account"].str.replace(" ", "")
    df["transfer_account_1"] = df.apply(compute_transfer_account_1, axis=1)

    columns_to_drop = [
        "income",
        "expense",
        "currency",
        "journal_no",
        "transfer_account",
    ]
    df.drop(columns=columns_to_drop, inplace=True)
    df.rename(columns={"transfer_account_1": "transfer_account"}, inplace=True)
    desired_columns = [
        "datetime_column",
        "branch_no",
        "transfer_account",
        "transfer_account_name",
        "description",
        "balance",
        "txn_amount",
        "type_1",
    ]

    df = df[desired_columns]
    df["txn_amount"] = df["txn_amount"].astype("float64")
    df["transfer_account"] = df["transfer_account"].astype(int)
    df["transfer_account_name"] = df["transfer_account_name"].str.upper()

    constant_values_df = tabula.read_pdf(
        input_pdf_path,
        pages=1,
        stream=True,
        encoding="utf-8",
        pandas_options={"header": None},
        area=(0.00, 00.00, 150.00, 820.00),
        multiple_tables=True,
        silent=True,
    )
    df_constant_values = pd.concat(constant_values_df, ignore_index=True)

    print(df_constant_values)
    user_name = df_constant_values.iloc[2, 0]
    user_name = user_name.replace("Харилцагч: ", "")
    first_name, last_name = user_name.split(" ")
    account_number = df_constant_values.iloc[4, 1]
    account_number = account_number[-12:]

    df["user_account_no"] = account_number
    df["last_name"] = last_name
    df["first_name"] = first_name
    df["bank_name"] = "ТӨРИЙН БАНК"
    df["user_account_no"] = df["user_account_no"].astype("int64")

    return df
def sbm_process_pdf(pdf):
    try:
        result = sb_convert(pdf)
    except Exception as e:
        print(f"Error encountered while processing with sb_convert: {e}")
        print("Trying with sb_mini_convert...")
        try:
            result = sb_mini_convert(pdf)
        except Exception as e:
            print(f"Error encountered while processing with sb_mini_convert: {e}")
            result = None
    return result
