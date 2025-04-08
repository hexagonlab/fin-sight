from datetime import datetime, timezone
from enum import Enum

from sqlalchemy import (
    TIMESTAMP,
    UUID,
    Boolean,
    Column,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from .database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=func.uuid_generate_v4)
    name = Column(String, default="")
    api_key = Column(String, default="")
    is_enabled = Column(Boolean, default=True)
    created_at = Column(TIMESTAMP, default=lambda: datetime.now(tz=timezone.utc))
    updated_at = Column(
        TIMESTAMP,
        default=lambda: datetime.now(tz=timezone.utc),
        onupdate=lambda: datetime.now(tz=timezone.utc),
    )

    __table_args__ = (UniqueConstraint("name", "api_key", name="name_api_key_unique"),)


class AccessLog(Base):
    __tablename__ = "access_logs"

    id = Column(Integer, primary_key=True)
    user_id = Column(UUID(as_uuid=True))
    ip_address = Column(String)
    meta_data = Column(JSONB, default={})
    created_at = Column(TIMESTAMP, default=lambda: datetime.now(tz=timezone.utc))


class BankEnum(str, Enum):
    kb_ib = "kb_ib"
    kb_kiosk = "kb_kiosk"
    tdb = "tdb"
    xac = "xac"
    golomt = "golomt"


class StatementSlug(str, Enum):
    statement = "statement"
    label_summary = "label_summary"
    transaction_date_range = "transaction_date_range"
    bank_accounts = "bank_accounts"
    frequency = "frequency"


class BusinessType(Base):
    __tablename__ = "business_types"

    id = Column(Integer, primary_key=True)
    created_at = Column(TIMESTAMP, default=lambda: datetime.now(tz=timezone.utc))

    main_category = Column(String, default="")
    sub_category = Column(String, default="")
    is_enabled = Column(Boolean, default=True)


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True)
    created_at = Column(TIMESTAMP, default=lambda: datetime.now(tz=timezone.utc))

    txn_date = Column(TIMESTAMP)
    txn_amount = Column(Float)
    txn_type = Column(String, default="")
    balance = Column(Float)
    txn_description = Column(String, default="")
    transfer_acc_no = Column(String, default="")
    transfer_acc_name = Column(String, default="")
    branch_no = Column(String, default="")
    bank = Column(String, default="")

    txn_label = Column(String, default="")
    user_account_no = Column(String, default="")
    last_name = Column(String, default="")
    first_name = Column(String, default="")
    txn_self = Column(String, default="")
    statement_id = Column(
        Integer, ForeignKey("statements.id", ondelete="CASCADE"), nullable=False
    )
    statement = relationship("Statement", back_populates="transactions")
    date_error = Column(String, default="")
    amount_error = Column(String, default="")
    income_orig = Column(String, default="")
    expense_orig = Column(String, default="")


class StatementBase(Base):
    __tablename__ = "statements"

    id = Column(Integer, primary_key=True)
    created_at = Column(TIMESTAMP, default=lambda: datetime.now(tz=timezone.utc))

    user_id = Column(UUID)
    name = Column(String)
    business_type = Column(String, default="")
    files = Column(JSONB)
    status = Column(String, default="PROCESSING")


class Statement(StatementBase):
    transactions = relationship(
        "Transaction", back_populates="statement", lazy="joined"
    )


class BankAccount(Base):
    __tablename__ = "bank_accounts"
    __table_args__ = {"info": dict(is_view=True)}

    statement_id = Column(Integer, primary_key=True)
    user_id = Column(UUID, primary_key=True)
    bank = Column(String, primary_key=True)
    user_account_no = Column(String, primary_key=True)
    last_name = Column(String, primary_key=True)
    first_name = Column(String, primary_key=True)


class LabelSummary(Base):
    __tablename__ = "label_summary"
    __table_args__ = {"info": dict(is_view=True)}

    user_id = Column(UUID)
    statement_id = Column(Integer, primary_key=True)
    txn_type = Column(String, primary_key=True)
    txn_label = Column(String, primary_key=True)
    txn_amount = Column(Float, primary_key=True)
    txn_month = Column(Integer, primary_key=True)
    txn_year = Column(Integer, primary_key=True)


class TransactionDateRange(Base):
    __tablename__ = "transaction_date_range"
    __table_args__ = {"info": dict(is_view=True)}

    user_id = Column(UUID)
    statement_id = Column(Integer, primary_key=True)
    min_txn_date = Column(TIMESTAMP, primary_key=True)
    max_txn_date = Column(TIMESTAMP, primary_key=True)


class ExpenseFrequency(Base):
    __tablename__ = "expense_frequency"
    __table_args__ = {"info": dict(is_view=True)}

    statement_id = Column(Integer, primary_key=True)
    transfer_acc_no = Column(String, primary_key=True)
    transfer_acc_name = Column(String, primary_key=True)
    total_amount = Column(Float, primary_key=True)
    transaction_frequency = Column(Integer, primary_key=True)


class IncomeFrequency(Base):
    __tablename__ = "income_frequency"
    __table_args__ = {"info": dict(is_view=True)}

    statement_id = Column(Integer, primary_key=True)
    transfer_acc_no = Column(String, primary_key=True)
    transfer_acc_name = Column(String, primary_key=True)
    total_amount = Column(Float, primary_key=True)
    transaction_frequency = Column(Integer, primary_key=True)
