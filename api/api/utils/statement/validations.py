
from fastapi import UploadFile
from pydantic import BaseModel

from api.utils.statement.converters import categorize_bankpdf


class StatementMetaData(BaseModel):
    bank: str
    filename: str
    start_date: str
    end_date: str
    username: str | None
    pages: int = 0
    account_number: str | None = None


class StatementValidationResponse(BaseModel):
    valid: bool
    message: str
    data: StatementMetaData


def validate_pdf(uploadFile: UploadFile) -> StatementValidationResponse:
    filename = uploadFile.filename
    pdf = uploadFile.file

    categories = categorize_bankpdf([pdf])

    if len(categories) == 0:

        return StatementValidationResponse(
            valid=False,
            message="Процесс хийх боломжгүй файл байна!",
            data=StatementMetaData(
                bank="Unknown bank",
                filename=filename,
                start_date="",
                end_date="",
                username=None,
                pages=0,
                account_number=None
            ),
        )

    currency = categories[0].get("info").get("currency")

    # if currency == "MNT":
    if currency is None or currency != "MNT":
        return StatementValidationResponse(
            valid=False,
            message="Гадаад валютын дансны хуулга байна. Зөвхөн төгрөгийн дансны хуулга оруулна уу!",
            data=StatementMetaData(
                bank=categories[0].get("bank"),
                filename=filename,
                start_date="",
                end_date="",
                username=None,
                pages=0,
                account_number=None
            ),
        )

    username = f"{categories[0].get("info").get("last_name", "")} {categories[0].get("info").get("first_name", "")}"
    start_date = categories[0].get("info").get("start_date")
    end_date = categories[0].get("info").get("end_date")

    return StatementValidationResponse(
        valid=True,
        message="Statement is valid",
        data=StatementMetaData(
            bank=categories[0].get("bank"),
            filename=filename,
            start_date=start_date,
            end_date=end_date,
            username=username,
            pages=categories[0].get("info").get("pages"),
            account_number=categories[0].get("info").get("account_number")
        ),
    )


def validate_pdf_from_disk(file_path: str) -> StatementValidationResponse:
    # load files from disk
    pdf_files = [open(f, "rb") for f in [file_path]]

    categories = categorize_bankpdf(pdf_files)
    
    file_name = file_path.split("/")[-1].split("--")[0] + file_path.split("/")[-1].split("--")[1]
    if len(categories) == 0:

        return StatementValidationResponse(
            valid=False,
            message="Процесс хийх боломжгүй файл байна!",
            data=StatementMetaData(
                bank="Unknown bank",
                filename=file_name,
                start_date="",
                end_date="",
                username=None,
                pages=0,
                account_number=None
            ),
        )

    currency = categories[0].get("info").get("currency")

    # if currency == "MNT":
    if currency is None or currency != "MNT":
        return StatementValidationResponse(
            valid=False,
            message="Гадаад валютын дансны хуулга байна. Зөвхөн төгрөгийн дансны хуулга оруулна уу!",
            data=StatementMetaData(
                bank=categories[0].get("bank"),
                filename=file_name,
                start_date="",
                end_date="",
                username=None,
                pages=0,
                account_number=None
            ),
        )

    username = f"{categories[0].get("info").get("last_name", "")} {categories[0].get("info").get("first_name", "")}"
    start_date = categories[0].get("info").get("start_date")
    end_date = categories[0].get("info").get("end_date")

    return StatementValidationResponse(
        valid=True,
        message="Statement is valid",
        data=StatementMetaData(
            bank=categories[0].get("bank"),
            filename=file_name,
            start_date=start_date,
            end_date=end_date,
            username=username,
            pages=categories[0].get("info").get("pages"),
            account_number=categories[0].get("info").get("account_number")
        ),
    )
