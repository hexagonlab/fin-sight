from api.utils.statement.bank_metadata_parser import BankPdfParser
from api.utils.statement.excel import validate_excel
from api.utils.statement.interfaces import (
    StatementMetaData,
    StatementValidationResponse,
)
import magic
import mimetypes

import logging

logger = logging.getLogger(__name__)


def validate_pdf(file_path: str) -> StatementValidationResponse:
    parser = BankPdfParser()
    categories = parser.categorize_bankpdf([file_path])

    if len(categories) == 0:
        return StatementValidationResponse(
            valid=False,
            message="Процесс хийх боломжгүй файл байна!",
            data=StatementMetaData(
                bank="Unknown bank",
                file_type="pdf",
                filename=file_path.split("/")[-1],
                start_date="",
                end_date="",
                username=None,
                pages=0,
                account_number=None,
            ),
        )

    username = f"{categories[0].get('info').get('last_name', '')} {categories[0].get('info').get('first_name', '')}"
    start_date = categories[0].get("info").get("start_date")
    end_date = categories[0].get("info").get("end_date")
    start_date = "" if start_date is None else start_date
    end_date = "" if end_date is None else end_date

    return StatementValidationResponse(
        valid=categories[0].get("bank") != "unknown",
        message="Statement is valid",
        data=StatementMetaData(
            bank=categories[0].get("bank"),
            file_type="pdf",
            filename=file_path.split("/")[-1],
            start_date=start_date,
            end_date=end_date,
            username=username,
            pages=categories[0].get("info").get("pages"),
            account_number=categories[0].get("info").get("account_number"),
        ),
    )


def get_file_type(filepath):
    try:
        mime = magic.Magic(mime=True)
        return mime.from_file(filepath)  # More accurate
    except Exception:
        return mimetypes.guess_type(filepath)[0]


def validate_from_disk(file_path: str) -> StatementValidationResponse:
    file_type = get_file_type(file_path)
    logger.info(f"File type: {file_type}")
    file_extension = file_path.split(".")[-1].lower() if "." in file_path else ""
    is_pdf = file_type in ["application/pdf", "application/octet-stream"] and file_extension == "pdf"
    is_excel = file_type in [
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/vnd.ms-excel",
        "text/csv",
    ]

    if is_pdf:
        res = validate_pdf_from_disk(file_path)
    elif is_excel:
        res = validate_excel(file_path, file_type)
    else:
        res = StatementValidationResponse(
            valid=False,
            message="Процесс хийх боломжгүй файл байна!",
            data=StatementMetaData(
                bank="Unknown bank",
                file_type="unknown",
                filename=file_path.split("/")[-1],
                start_date="",
                end_date="",
                username=None,
                pages=0,
                account_number=None,
            ),
        )
    return res


def validate_pdf_from_disk(file_path: str) -> StatementValidationResponse:
    # load files from disk
    pdf_files = [open(f, "rb") for f in [file_path]]

    parser = BankPdfParser()
    categories = parser.categorize_bankpdf(pdf_files)

    file_name = (
        file_path.split("/")[-1].split("--")[0]
        + file_path.split("/")[-1].split("--")[1]
    )
    if len(categories) == 0:
        return StatementValidationResponse(
            valid=False,
            message="Процесс хийх боломжгүй файл байна!",
            data=StatementMetaData(
                bank="Unknown bank",
                file_type="pdf",
                filename=file_name,
                start_date="",
                end_date="",
                username=None,
                pages=0,
                account_number=None,
            ),
        )

    username = f"{categories[0].get('info').get('last_name', '')} {categories[0].get('info').get('first_name', '')}"
    start_date = categories[0].get("info").get("start_date")
    end_date = categories[0].get("info").get("end_date")
    start_date = "" if start_date is None else start_date
    end_date = "" if end_date is None else end_date

    return StatementValidationResponse(
        valid=categories[0].get("bank") != "unknown",
        message="Statement is valid",
        data=StatementMetaData(
            bank=categories[0].get("bank"),
            file_type="pdf",
            filename=file_name,
            start_date=start_date,
            end_date=end_date,
            username=username,
            pages=categories[0].get("info").get("pages"),
            account_number=categories[0].get("info").get("account_number"),
        ),
    )
