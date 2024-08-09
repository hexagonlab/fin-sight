from sqlalchemy.orm import Session

from . import models, schemas


def get_user_by_api_key(db: Session, api_key: str):
    return db.query(models.User).filter(models.User.api_key == api_key).first()


def write_access_log(db: Session, data: schemas.AccessLogCreate):
    db_log = models.AccessLog(**data.model_dump())
    db.add(db_log)
    db.commit()
    db.refresh(db_log)
    return db_log


def get_statement(db: Session, statement_id: int, user_id: str):
    return (
        db.query(models.Statement)
        .filter(
            models.Statement.id == statement_id, models.Statement.user_id == user_id
        )
        .first()
    )


def create_statement(db: Session, statement: schemas.StatementCreate, user_id: str):
    db_statement = models.Statement(user_id=user_id, **statement.model_dump())
    db.add(db_statement)
    db.commit()
    db.refresh(db_statement)
    return db_statement


def create_transactions(
    db: Session, transactions: list[schemas.TransactionCreate], statement_id: int
):
    for transaction in transactions:
        db_transaction = models.Transaction(
            statement_id=statement_id, **transaction.model_dump()
        )
        db.add(db_transaction)
    db.commit()
    db.refresh(db_transaction)
    return db_transaction


def get_business_types(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.BusinessType).offset(skip).limit(limit).all()


def get_transactions(db: Session, statement_id: int, skip: int = 0, limit: int = 100):
    return (
        db.query(models.Transaction)
        .filter(models.Transaction.statement_id == statement_id)
        .offset(skip)
        .limit(limit)
        .all()
    )


def get_statements(db: Session, user_id: str, skip: int = 0, limit: int = 100):
    return (
        db.query(models.StatementBase)
        .filter(models.Statement.user_id == user_id)
        .offset(skip)
        .limit(limit)
        .all()
    )


def delete_statement(db: Session, statement_id: int, user_id: str):
    db.query(models.Statement).filter(
        models.Statement.id == statement_id, models.Statement.user_id == user_id
    ).delete()
    db.commit()
    return True


def update_statement_status(db: Session, statement_id: int, status: str):
    db.query(models.Statement).filter(models.Statement.id == statement_id).update(
        {models.Statement.status: status}
    )
    db.commit()
    return True


def get_bank_accounts(
    db: Session, user_id: str, statement_id: int, skip: int = 0, limit: int = 100
):
    return (
        db.query(models.BankAccount)
        .filter(
            models.BankAccount.user_id == user_id,
            models.BankAccount.statement_id == statement_id,
        )
        .offset(skip)
        .limit(limit)
        .all()
    )


def get_label_summary_by_txn_type(
    db: Session, user_id: str, statement_id: int, txn_type: str
):
    return (
        db.query(models.LabelSummary)
        .filter(
            models.LabelSummary.statement_id == statement_id,
            models.LabelSummary.user_id == user_id,
            models.LabelSummary.txn_type == txn_type,
        )
        .order_by(
            models.LabelSummary.txn_year.desc(), models.LabelSummary.txn_month.desc()
        )
        .all()
    )


def get_transaction_date_range(db: Session, user_id: str, statement_id: int):
    return (
        db.query(models.TransactionDateRange)
        .filter(
            models.TransactionDateRange.statement_id == statement_id,
            models.TransactionDateRange.user_id == user_id,
        )
        .first()
    )


def get_expense_frequency(db: Session, statement_id: int):
    return (
        db.query(models.ExpenseFrequency)
        .filter(models.ExpenseFrequency.statement_id == statement_id)
        .order_by(models.ExpenseFrequency.transaction_frequency.desc())
        .all()
    )


def get_income_frequency(db: Session, statement_id: int):
    return (
        db.query(models.IncomeFrequency)
        .filter(models.IncomeFrequency.statement_id == statement_id)
        .order_by(models.IncomeFrequency.transaction_frequency.desc())
        .all()
    )
