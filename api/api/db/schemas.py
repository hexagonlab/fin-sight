import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel


# tables
class User(BaseModel):
    id: uuid.UUID
    name: str
    api_key: str
    is_enabled: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.strftime(r"%Y-%m-%d %H:%M"),
        }


class AccessLogBase(BaseModel):
    user_id: uuid.UUID
    ip_address: str
    meta_data: dict


class AccessLogCreate(AccessLogBase):
    pass


class AccessLog(AccessLogBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.strftime(r"%Y-%m-%d %H:%M"),
        }


class BusinessType(BaseModel):
    id: int
    created_at: datetime

    main_category: str
    sub_category: str
    is_enabled: bool

    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.strftime(r"%Y-%m-%d %H:%M"),
        }


class TransactionBase(BaseModel):
    txn_date: datetime
    txn_amount: Optional[float]
    txn_type: Optional[str]
    balance: Optional[float]
    txn_description: Optional[str]
    transfer_acc_no: Optional[str]
    transfer_acc_name: Optional[str]
    branch_no: Optional[str]
    bank: Optional[str]
    txn_label: Optional[str]
    user_account_no: Optional[str]
    last_name: Optional[str]
    first_name: Optional[str]
    txn_self: Optional[str]


class TransactionCreate(BaseModel):
    statement_id: int
    txn_date: datetime
    txn_description: Optional[str]
    txn_amount: float
    txn_type: str
    txn_label: str
    balance: float
    transfer_acc_no: str
    transfer_acc_name: Optional[str]
    branch_no: str
    bank: str
    user_account_no: str
    first_name: str
    last_name: str
    date_error: Optional[str]  # Store original value if date conversion failed
    amount_error: Optional[str]  # Store original values if numeric conversion failed
    income_orig: Optional[str]
    expense_orig: Optional[str]


class Transaction(TransactionBase):
    id: int
    created_at: datetime
    statement_id: int

    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.strftime(r"%Y-%m-%d %H:%M"),
        }


class StatementBase(BaseModel):
    name: str
    business_type: str
    files: list[dict]
    status: str


class StatementCreate(StatementBase):
    pass


class Statement(StatementBase):
    id: int
    created_at: datetime
    user_id: str
    transactions: list[Transaction] = []

    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.strftime(r"%Y-%m-%d %H:%M"),
        }


# views
class BankAccount(BaseModel):
    statement_id: int
    user_id: str
    bank: str
    user_account_no: str
    last_name: str
    first_name: str

    class Config:
        from_attributes = True


class LabelSummary(BaseModel):
    user_id: str
    statement_id: int
    txn_type: str
    txn_label: str
    txn_amount: float
    txn_month: int
    txn_year: int

    class Config:
        from_attributes = True


class TransactionDateRange(BaseModel):
    user_id: str
    statement_id: int
    min_txn_date: datetime
    max_txn_date: datetime

    class Config:
        from_attributes = True
        json_encoders = {
            datetime: lambda v: v.strftime(r"%Y-%m-%d %H:%M"),
        }


class ExpenseFrequency(BaseModel):
    statement_id: int
    transfer_acc_no: Optional[str]
    transfer_acc_name: Optional[str]
    total_amount: Optional[float]
    transaction_frequency: Optional[int]

    class Config:
        from_attributes = True


class IncomeFrequency(BaseModel):
    statement_id: int
    transfer_acc_no: Optional[str]
    transfer_acc_name: Optional[str]
    total_amount: Optional[float]
    transaction_frequency: Optional[int]

    class Config:
        from_attributes = True
