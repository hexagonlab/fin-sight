from typing import BinaryIO

from fastapi import UploadFile
from pydantic import BaseModel

class StatementMetaData(BaseModel):
    bank: str
    filename: str
    start_date: str
    end_date: str

class StatementValidationResponse(BaseModel):
    valid: bool
    message: str
    data: StatementMetaData

def validate_pdf(uploadFile: UploadFile) -> StatementValidationResponse:
    filename = uploadFile.filename
    file = uploadFile.file

    return StatementValidationResponse(
        valid=True,
        message="Statement is valid",
        data=StatementMetaData(
            bank="Хаан банк",
            filename=filename,
            start_date="2024-01-01",
            end_date="2024-12-31"
        )
    )