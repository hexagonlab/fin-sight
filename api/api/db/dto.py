from pydantic import BaseModel


class ReportOut(BaseModel):
    message: str = "Report generation started"
    statement_id: int = 1


class StatementDeleteOut(BaseModel):
    message: str = "Statement deleted successfully"
