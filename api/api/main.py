import copy
from typing import Annotated, List

from fastapi import (BackgroundTasks, Depends, FastAPI, Form, Request,
                     UploadFile)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from api.tasks.report import create_report, process_report
from api.utils.db.insert import (get_bank_accounts, get_frequency,
                                 get_label_summary, get_raw_statement,
                                 get_transaction_date_range)
from api.utils.statement.validations import validate_pdf

from .auth.jwt import JWTBearer
from .supabase.client import supabase

app = FastAPI()

origins = ["*"]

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


@app.get("/business-types", dependencies=[Depends(JWTBearer())])
def get_business_types(request: Request):
    current_user = request.state.user
    print(f"current user: {current_user["uuid"]}")

    try:

        res = supabase.table("business_types").select("*").execute()

        return JSONResponse(status_code=200, content=res.data)
    except Exception as e:
        print(str(e))

        return JSONResponse(
            status_code=400, content={"message": "Failed to get business types"}
        )


@app.get("/statement", dependencies=[Depends(JWTBearer())])
def get_statements(request: Request):
    current_user = request.state.user

    try:

        res = (
            supabase.table("statements")
            .select("*")
            .eq("user_id", current_user["uuid"])
            .order("created_at", desc=True)
            .execute()
        )

        return JSONResponse(status_code=200, content=res.data)
    except Exception as e:
        print(str(e))

        return JSONResponse(
            status_code=400, content={"message": "Failed to get statements"}
        )


@app.get("/statement/{statement_id}/{slug}", dependencies=[Depends(JWTBearer())])
def get_statement(request: Request, statement_id: int, slug: str):
    current_user = request.state.user
    content = None
    try:
        if slug == "statement":
            content = get_raw_statement(current_user["uuid"], statement_id)
        elif slug == "label_summary":
            content = get_label_summary(current_user["uuid"], statement_id)
        elif slug == "transaction_date_range":
            content = get_transaction_date_range(current_user["uuid"], statement_id)
        elif slug == "bank_accounts":
            content = get_bank_accounts(current_user["uuid"], statement_id)
        elif slug == "frequency":
            content = get_frequency(statement_id)

        return JSONResponse(status_code=200, content=content)
    except Exception as e:
        print(str(e))

        return JSONResponse(
            status_code=400, content={"message": "Failed to get statement"}
        )


@app.delete("/statement/{statement_id}", dependencies=[Depends(JWTBearer())])
def delete_statement(request: Request, statement_id: int):
    current_user = request.state.user

    try:
        supabase.table("statements").delete().eq("id", statement_id).eq(
            "user_id", current_user["uuid"]
        ).execute()

        return JSONResponse(
            status_code=200, content={"message": "Statement deleted successfully"}
        )
    except Exception as e:
        print(str(e))

        return JSONResponse(
            status_code=400, content={"message": "Failed to delete the statement"}
        )


@app.post("/validate", dependencies=[Depends(JWTBearer())])
def validate_statement(request: Request, file: UploadFile):
    current_user = request.state.user
    print(f"current user: {current_user["uuid"]}")

    try:
        res = validate_pdf(file)

        return JSONResponse(status_code=200, content=res.model_dump(mode="json"))
    except Exception as e:
        print(str(e))

        return JSONResponse(
            status_code=400, content={"message": "Failed to validate the statement"}
        )


@app.post("/report", dependencies=[Depends(JWTBearer())])
def generate(
    request: Request,
    files: List[UploadFile],
    name: Annotated[str, Form()],
    businessType: Annotated[str, Form()],
    background_tasks: BackgroundTasks,
):
    current_user = request.state.user
    try:
        statement_id = create_report(files, name, businessType, current_user["uuid"])

        copied_files = []
        for f in files:
            copied_file = copy.deepcopy(f)
            copied_files.append(copied_file)
        background_tasks.add_task(
            process_report, copied_files, name, businessType, statement_id
        )

        return JSONResponse(
            status_code=200,
            content={
                "message": "Report generation started",
                "statement_id": statement_id,
            },
        )
    except Exception as e:
        print(str(e))

        return JSONResponse(status_code=400, content={"message": str(e)})
