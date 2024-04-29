import copy
from typing import Annotated, List
from fastapi import BackgroundTasks, Depends, FastAPI, Form, Request, UploadFile
import numpy as np

from api.models.api import BankEnum
from api.tasks.report import create_report, process_report
from api.utils.db.insert import insert_statement
from api.utils.statement.converters import kb_ib_convert, kb_kiosk_convert, golomt_convert, xac_ib_convert, tdb_process_pdf
from api.utils.statement.validations import validate_pdf
from .supabase.client import supabase
from .auth.jwt import JWTBearer
from starlette.requests import Request
from starlette.responses import JSONResponse

from fastapi.middleware.cors import CORSMiddleware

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

@app.get("/")
def read_root():
    return {"Hello": "World"}


@app.post("/statement/{bank}", dependencies=[Depends(JWTBearer())])
def upload_statement(request: Request, bank: BankEnum, file: UploadFile):
    pdf = file.file
    df = None
    current_user = request.state.user

    try:
        if bank == "kb_ib":
            df = kb_ib_convert(pdf)
        elif bank == "kb_kiosk":
            df = kb_kiosk_convert(pdf)
        elif bank == "golomt":
            df = golomt_convert(pdf)
        elif bank == "xac":
            df = xac_ib_convert(pdf)
        elif bank == "tdb":
            df = tdb_process_pdf(pdf)
    except Exception as e:
        print(str(e))

        return JSONResponse(
            status_code=400, 
            content={
                "message": "Failed to convert the statement"
                }
            )
    
    # clean df to serializable dictionary
    df = df.replace(np.nan, '', regex=True)
    df["datetime_column"] = df["datetime_column"].dt.strftime('%Y-%m-%d %H:%M:%S')
    df = df.assign(bank=bank)

    statement_id = insert_statement(current_user["uuid"], file.filename, df)

    if statement_id:
        return JSONResponse(
            status_code=200, 
            content={
                "message": "Statement uploaded successfully",
                "statement_id": statement_id
                }
            )

    return JSONResponse(
        status_code=400, 
        content={
            "message": "Failed to upload the statement",
            "statement_id": statement_id
            }
        )

@app.get("/statement", dependencies=[Depends(JWTBearer())])
def get_statements(request: Request):
    current_user = request.state.user

    try:

        res = supabase.table("statements").select("*").eq('user_id', current_user["uuid"] ).order("created_at", desc=True).execute()

        return JSONResponse(
            status_code=200, 
            content=res.data
            )
    except Exception as e:
        print(str(e))

        return JSONResponse(
            status_code=400, 
            content={
                "message": "Failed to get statements"
                }
            )
    
@app.get("/statement/{statement_id}", dependencies=[Depends(JWTBearer())])
def get_statement(request: Request, statement_id: int):
    current_user = request.state.user
    content = {
            'statement': None,
            'expenses': [],
            'incomes': [],
            'transaction_date_range': None,
            'bank_accounts': []
        }

    try:
        res = supabase.table("statements").select("*, transactions(*)").eq('id', statement_id).eq('user_id', current_user["uuid"] ).maybe_single().execute()
        if res:
            content["statement"] = res.data

        res = supabase.table("label_summary").select("*").eq('statement_id', statement_id).eq('txn_type', 'Expense').eq('user_id', current_user["uuid"] ).order('txn_year', desc=False).order('txn_month', desc=False).execute()

        content["expenses"] = res.data or []
        
        res = supabase.table("label_summary").select("*").eq('statement_id', statement_id).eq('txn_type', 'Income').eq('user_id', current_user["uuid"] ).order('txn_year', desc=False).order('txn_month', desc=False).execute()

        content["incomes"] = res.data or []

        res = supabase.table("transaction_date_range").select("min_txn_date, max_txn_date").eq('statement_id', statement_id).eq('user_id', current_user["uuid"] ).maybe_single().execute()

        if res:
            content["transaction_date_range"] = res.data

        res = supabase.table("bank_accounts").select("bank, user_account_no, last_name, first_name").eq('statement_id', statement_id).eq('user_id', current_user["uuid"] ).execute()

        content["bank_accounts"] = res.data or []
        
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
    
@app.delete("/statement/{statement_id}", dependencies=[Depends(JWTBearer())])
def delete_statement(request: Request, statement_id: int):
    current_user = request.state.user

    try:
        supabase.table("statements").delete().eq('id', statement_id).eq('user_id', current_user["uuid"] ).execute()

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

@app.post('/validate', dependencies=[Depends(JWTBearer())])
def validate_statement(request: Request, file: UploadFile):
    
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
    


@app.post('/report', dependencies=[Depends(JWTBearer())])
def generate(request: Request, files: List[UploadFile], name: Annotated[str, Form()], businessType: Annotated[str, Form()], background_tasks: BackgroundTasks):
    current_user = request.state.user
    try:
        statement_id = create_report(files, name, businessType, current_user["uuid"])

        copied_files = []
        for f in files:
            copied_file = copy.deepcopy(f)
            copied_files.append(copied_file)
        background_tasks.add_task(process_report, copied_files, name, businessType, statement_id)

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
                "message": "Failed to generate the report"
                }
            )