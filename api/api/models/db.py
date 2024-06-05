from pydantic import BaseModel


class Profile(BaseModel):
    id: str
    first_name: str
    last_name: str


class Statement(BaseModel):
    id: int
    file_name: str
    created_at: str


class UsersStatements(BaseModel):
    id: str
    user_id: str
    statement_id: int
    created_at: str


class Transaction(BaseModel):
    id: int
    created_at: str
    txn_date: str
    txn_description: str
    txn_amount: float
    txn_type: str
    balance: float
    transfer_acc_no: str
    transfer_acc_name: str
    branch_no: str
    bank: str
    statement_id: int
