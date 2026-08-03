import os
import shutil
from datetime import datetime
from typing import List

import pandas as pd
from fastapi import BackgroundTasks, Depends, FastAPI, File, Request, UploadFile
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from starlette.responses import JSONResponse

from api.auth.auth import authorizor
from api.db import crud, dto, models, schemas
from api.db.database import SessionLocal, engine
from api.tasks.report import create_report, process_report
from api.utils.helpers import pdf_to_image
from api.utils.statement.excel import validate_excel
from api.utils.statement.interfaces import StatementValidationResponse
from api.utils.statement.validations import validate_pdf
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s - %(name)s - %(lineno)d",
)

logger = logging.getLogger(__name__)

models.Base.metadata.create_all(bind=engine)

tags_metadata = [
    {
        "name": "common",
        "description": "Түгээмэл үйлдлүүд",
    },
    {
        "name": "statement",
        "description": "Дансны хуулгатай холбоотой үйлдлүүд",
    },
    {
        "name": "report",
        "description": "Тайлантай холбоотой үйлдлүүд",
    },
]

app = FastAPI(
    title="Finsight - Дансны хуулгын анализ",
    description="Хиймэл оюунд суурилсан дансны хуулга анализ хийх систем",
    openapi_tags=tags_metadata,
    version="1.2.0",
    # root_path_in_servers=False,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create an 'uploads' directory if it doesn't exist
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get(
    "/business-types",
    dependencies=[Depends(authorizor)],
    tags=["common"],
    name="Бизнессийн төрлүүд татах",
    response_model=List[schemas.BusinessType],
)
def read_business_types(
    request: Request,
    db: Session = Depends(get_db),
):
    user_id = request.state.user["uuid"]

    logger.info(f"user_id {user_id}")

    try:
        data = crud.get_business_types(db, skip=0, limit=100)
        return JSONResponse(status_code=200, content=jsonable_encoder(data))
    except Exception as e:
        logger.exception("Failed to get business types")

        return JSONResponse(
            status_code=400, content={"message": "Failed to get business types"}
        )


@app.get(
    "/statement",
    dependencies=[Depends(authorizor)],
    tags=["report"],
    name="Тайлангийн жагсаалт",
    response_model=List[schemas.Statement],
)
def read_statements(
    request: Request,
    db: Session = Depends(get_db),
):
    user_id = request.state.user["uuid"]

    try:
        data = crud.get_statements(db, user_id, skip=0, limit=100)
        return JSONResponse(status_code=200, content=jsonable_encoder(data))
    except Exception as e:
        logger.exception("Failed to get statemetns")

        return JSONResponse(
            status_code=400, content={"message": "Failed to get statements"}
        )


@app.get(
    "/statement/{statement_id}/{slug}",
    dependencies=[Depends(authorizor)],
    tags=["report"],
    name="Тайлангийн задаргаа",
)
def read_statement(
    request: Request,
    statement_id: int,
    slug: models.StatementSlug,
    db: Session = Depends(get_db),
):
    user_id = request.state.user["uuid"]
    content = None

    try:
        if slug == models.StatementSlug.statement:
            content = {"statement": None}
            statement = crud.get_statement(db, statement_id, user_id)
            if statement:
                content["statement"] = jsonable_encoder(statement)
        elif slug == models.StatementSlug.label_summary:
            content = {
                "expenses": [],
                "incomes": [],
                "total_expenses": 0,
                "total_incomes": 0,
                "total_avg_expenses": 0,
                "total_avg_incomes": 0,
            }
            expenses = crud.get_label_summary_by_txn_type(
                db, user_id, statement_id, "Expense"
            )
            content["expenses"] = jsonable_encoder(expenses) or []
            incomes = crud.get_label_summary_by_txn_type(
                db, user_id, statement_id, "Income"
            )
            content["incomes"] = jsonable_encoder(incomes) or []

            # group expenses by txn_label and find average
            expenses_df = pd.DataFrame(jsonable_encoder(expenses))
            if "txn_label" in expenses_df.columns:
                grouped_expenses_df = expenses_df.groupby(
                    "txn_label", as_index=False
                ).agg({"txn_amount": ["sum", "mean"]})
                grouped_expenses_df.columns = ["txn_label", "sum", "mean"]
                content["total_avg_expenses"] = grouped_expenses_df["mean"].sum()
                content["total_expenses"] = grouped_expenses_df["sum"].sum()
                content["grouped_expenses"] = jsonable_encoder(
                    grouped_expenses_df.to_dict(orient="records")
                )
            else:
                content["total_avg_expenses"] = 0
                content["total_expenses"] = 0
                content["grouped_expenses"] = []

            # group incomes by txn_label and find average
            incomes_df = pd.DataFrame(jsonable_encoder(incomes))
            if "txn_label" in incomes_df.columns:
                grouped_incomes_df = incomes_df.groupby(
                    "txn_label", as_index=False
                ).agg({"txn_amount": ["sum", "mean"]})
                grouped_incomes_df.columns = ["txn_label", "sum", "mean"]
                content["total_avg_incomes"] = grouped_incomes_df["mean"].sum()
                content["total_incomes"] = grouped_incomes_df["sum"].sum()
                content["grouped_incomes"] = jsonable_encoder(
                    grouped_incomes_df.to_dict(orient="records")
                )
            else:
                content["total_avg_incomes"] = 0
                content["total_incomes"] = 0
                content["grouped_incomes"] = []

        elif slug == models.StatementSlug.transaction_date_range:
            content = {"transaction_date_range": None}
            transaction_date_range = crud.get_transaction_date_range(
                db, user_id, statement_id
            )

            if transaction_date_range:
                content["transaction_date_range"] = jsonable_encoder(
                    transaction_date_range
                )
        elif slug == models.StatementSlug.bank_accounts:
            content = {"bank_accounts": []}
            bank_accounts = crud.get_bank_accounts(
                db, user_id, statement_id, skip=0, limit=100
            )
            content["bank_accounts"] = jsonable_encoder(bank_accounts) or []
        elif slug == models.StatementSlug.frequency:
            content = {"expense_frequency": [], "income_frequency": []}
            expense_frequency = crud.get_expense_frequency(db, statement_id)
            content["expense_frequency"] = jsonable_encoder(expense_frequency) or []
            income_frequency = crud.get_income_frequency(db, statement_id)
            content["income_frequency"] = jsonable_encoder(income_frequency) or []

        return JSONResponse(status_code=200, content=content)
    except Exception:
        logger.exception("Failed to get statement")

        return JSONResponse(
            status_code=400, content={"message": "Failed to get statement"}
        )


@app.delete(
    "/statement/{statement_id}",
    dependencies=[Depends(authorizor)],
    tags=["report"],
    name="Тайлан устгах",
    response_model=dto.StatementDeleteOut,
)
def delete_statement(
    request: Request,
    statement_id: int,
    db: Session = Depends(get_db),
):
    user_id = request.state.user["uuid"]

    try:
        result = crud.delete_statement(db, statement_id, user_id)

        if not result:
            raise Exception("Could not delete statement")

        return JSONResponse(
            status_code=200, content={"message": "Statement deleted successfully"}
        )
    except Exception as e:
        logger.exception("Failed to delete the statement")

        return JSONResponse(
            status_code=400, content={"message": "Failed to delete the statement"}
        )


@app.post(
    "/validate",
    dependencies=[Depends(authorizor)],
    tags=["statement"],
    name="Хуулга баталгаажуулах",
    response_model=StatementValidationResponse,
)
def validate_statement(_request: Request, file: UploadFile):
    try:
        # Generate a unique foldername using timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        original_file_name = os.path.splitext(file.filename)[0]
        file_extension = os.path.splitext(file.filename)[1]
        file_len = len(original_file_name) if (len(original_file_name) < 20) else 20
        new_filename = f"{original_file_name[:file_len]}--{timestamp}{file_extension}"

        # Create the file path
        file_path = os.path.join(UPLOAD_DIR, new_filename)

        # Save the file
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        file_type = file.content_type
        logger.info(f"File type: {file_type}")

        is_pdf = file_type in ["application/pdf", "application/octet-stream"] and file_extension.lower() == ".pdf"
        is_excel = file_type in [
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "application/vnd.ms-excel",
            "text/csv",
        ]

        if is_pdf:
            res = validate_pdf(file_path)
        elif is_excel:
            res = validate_excel(file_path, file_type)
        else:
            return JSONResponse(
                status_code=400,
                content={"message": "Unsupported file type"},
            )

        os.remove(file_path)

        return JSONResponse(status_code=200, content=res.model_dump(mode="json"))
    except Exception as e:
        logger.exception("Failed to validate statement")

        return JSONResponse(
            status_code=400, content={"message": "Failed to validate the statement"}
        )


@app.post(
    "/report",
    dependencies=[Depends(authorizor)],
    tags=["report"],
    name="Тайлан үүсгэх",
    response_model=dto.ReportOut,
)
def generate_report(
    request: Request,
    body: dto.ReportIn,
    db: Session = Depends(get_db),
    background_tasks: BackgroundTasks = BackgroundTasks(),
    returnurl: str = "",
):
    user_id = request.state.user["uuid"]
    name = body.name
    businessType = body.businessType
    file_paths = body.file_paths
    try:
        statement_id = create_report(file_paths, name, businessType, user_id, db)

        background_tasks.add_task(
            process_report,
            file_paths,
            name,
            businessType,
            statement_id,
            returnurl,
            db,
        )

        data = schemas.AccessLogCreate(
            user_id=user_id,
            ip_address=request.client.host,
            meta_data={
                "statement_id": statement_id,
            },
        )
        crud.write_access_log(db, data=data)

        return JSONResponse(
            status_code=200,
            content={
                "message": "Report generation started",
                "statement_id": statement_id,
            },
        )
    except Exception as e:
        logger.exception("Failed to generate report")

        return JSONResponse(status_code=400, content={"message": str(e)})


@app.post(
    "/upload",
    dependencies=[Depends(authorizor)],
    tags=["report"],
    name="Хуулга байршуулах",
    response_model=dto.UploadOut,
)
async def upload_file(request: Request, file: UploadFile = File(...)):
    _user_id = request.state.user["uuid"]

    try:
        # Generate a unique foldername using timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        original_file_name = os.path.splitext(file.filename)[0]
        file_extension = os.path.splitext(file.filename)[1]
        file_len = len(original_file_name) if (len(original_file_name) < 20) else 20
        new_filename = f"{original_file_name[:file_len]}--{timestamp}{file_extension}"

        # Create the file path
        file_path = os.path.join(UPLOAD_DIR, new_filename)

        # Save the file
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        logger.error(f"User with ID: {_user_id} has uploaded a file at: {file_path}")

        # convert first page of pdf to image and save it to 'images' directory
        pdf_to_image(file_path)

        return JSONResponse(content={"file_path": file_path}, status_code=200)
    except Exception as e:
        logger.exception("Failed to get statement")
        return JSONResponse(content={"error": str(e)}, status_code=500)
