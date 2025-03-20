from typing import List

from pydantic import BaseModel


class ReportOut(BaseModel):
    message: str = "Report generation started"
    statement_id: int = 1


class StatementDeleteOut(BaseModel):
    message: str = "Statement deleted successfully"


class ReportFileIn(BaseModel):
    bank: str
    file_path: str


class ReportIn(BaseModel):
    name: str
    businessType: str
    file_paths: List[ReportFileIn]


class UploadOut(BaseModel):
    file_path: str
