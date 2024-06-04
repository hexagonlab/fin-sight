import copy
from typing import Annotated, List
from fastapi import BackgroundTasks, Depends, FastAPI, Form, UploadFile
from sqlalchemy.orm import Session

from api.auth.oauth2 import has_role, valid_access_token
from api.db.database import SessionLocal, engine
from api.tasks.report import create_report, process_report
from starlette.responses import JSONResponse
from api.db import crud, models, schemas
from fastapi.encoders import jsonable_encoder

from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware

from typing import Annotated

from api.utils.statement.validations import validate_pdf

models.Base.metadata.create_all(bind=engine)


app = FastAPI()

origins = [
    "*"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/business-types")
def read_business_types(token_data: Annotated[dict, Depends(valid_access_token)], db: Session = Depends(get_db)):
    user_id = token_data["sub"]

    print(f"user_id {user_id}")

    try:

        data = crud.get_business_types(db, skip=0, limit=100)
        return JSONResponse(
            status_code=200,
            content=jsonable_encoder(data)
            )
    except Exception as e:
        print(str(e))

        return JSONResponse(
            status_code=400,
            content={
                "message": "Failed to get business types"
                }
            )

@app.get("/statement")
def read_statements(token_data: Annotated[dict, Depends(valid_access_token)], db: Session = Depends(get_db)):
    user_id = token_data["sub"]

    try:

        data = crud.get_statements(db, user_id, skip=0, limit=100)
        return JSONResponse(
            status_code=200, 
            content=jsonable_encoder(data)
            )
    except Exception as e:
        print(str(e))

        return JSONResponse(
            status_code=400, 
            content={
                "message": "Failed to get statements"
                }
            )
    
@app.get("/statement/{statement_id}")
def read_statement(token_data: Annotated[dict, Depends(valid_access_token)], statement_id: int, db: Session = Depends(get_db)):
    user_id = token_data["sub"]
    content = {
            'statement': None,
            'expenses': [],
            'incomes': [],
            'transaction_date_range': None,
            'bank_accounts': []
        }

    try:
        statement = crud.get_statement(db, statement_id, user_id)

        if statement:
            content["statement"] = jsonable_encoder(statement)

        expenses = crud.get_label_summary_by_txn_type(db, user_id, statement_id, 'Expense')

        content["expenses"] = jsonable_encoder(expenses) or []
        
        incomes = crud.get_label_summary_by_txn_type(db, user_id, statement_id, 'Income')

        content["incomes"] = jsonable_encoder(incomes) or []

        transaction_date_range = crud.get_transaction_date_range(db, user_id, statement_id)

        if transaction_date_range:
            content["transaction_date_range"] = jsonable_encoder(transaction_date_range)

        bank_accounts = crud.get_bank_accounts(db, user_id, statement_id, skip=0, limit=100)

        content["bank_accounts"] = jsonable_encoder(bank_accounts) or []
        
        return JSONResponse(
            status_code=200, 
            content=content
            )
    except Exception as e:
        print(str(e))

        return JSONResponse(
            status_code=400, 
            content={
                "message": "Failed to get statement"
                }
            )
    
@app.delete("/statement/{statement_id}")
def delete_statement(token_data: Annotated[dict, Depends(valid_access_token)], statement_id: int, db: Session = Depends(get_db)):
    user_id = token_data["sub"]

    try:
        result = crud.delete_statement(db, statement_id, user_id)

        if not result:
            raise Exception("Could not delete statement")

        return JSONResponse(
            status_code=200, 
            content={
                "message": "Statement deleted successfully"
                }
            )
    except Exception as e:
        print(str(e))

        return JSONResponse(
            status_code=400, 
            content={
                "message": "Failed to delete the statement"
                }
            )

@app.post('/validate')
def validate_statement(token_data: Annotated[dict, Depends(valid_access_token)], file: UploadFile):
    
    try:
        res = validate_pdf(file)

        return JSONResponse(
            status_code=200, 
            content=res.model_dump(mode='json')
            )
    except Exception as e:
        print(str(e))

        return JSONResponse(
            status_code=400, 
            content={
                "message": "Failed to validate the statement"
                }
            )
    

@app.post('/report')
def generate(token_data: Annotated[dict, Depends(valid_access_token)], 
             files: List[UploadFile], 
             name: Annotated[str, Form()], 
             businessType: Annotated[str, Form()], 
             background_tasks: BackgroundTasks,
             db: Session = Depends(get_db)):
    
    user_id = token_data["sub"]
    try:
        statement_id = create_report(files, name, businessType, user_id, db)

        copied_files = []
        for f in files:
            copied_file = copy.deepcopy(f)
            copied_files.append(copied_file)
        background_tasks.add_task(process_report, copied_files, name, businessType, statement_id, db)

        return JSONResponse(
            status_code=200, 
            content={
                "message": "Report generation started",
                "statement_id": statement_id
                }
            )
    except Exception as e:
        print(str(e))

        return JSONResponse(
            status_code=400, 
            content={
                "message": str(e)
                }
            )