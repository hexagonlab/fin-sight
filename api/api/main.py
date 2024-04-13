from fastapi import Depends, FastAPI, Request, UploadFile
import numpy as np
from pydantic import BaseModel

from api.models.statement import BankEnum, Statement
from api.utils.statement.converters import kb_ib_convert, kb_kiosk_convert, golomt_convert, xac_ib_convert, tdb_convert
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
def read_item(request: Request, bank: BankEnum, file: UploadFile):

    user = supabase.auth.get_user()
    
    pdf = file.file
    df = None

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
            df = tdb_convert(pdf)
    except Exception as e:
        print(str(e))

        return JSONResponse(
            status_code=400, 
            content={
                "message": "Failed to convert the statement"
                }
            )
    
    # convert df to json table
    df = df.replace(np.nan, '', regex=True)
    df["datetime_column"] = df["datetime_column"].dt.strftime('%Y-%m-%d %H:%M:%S')
    

    return JSONResponse(
        status_code=200, 
        content={
            "data": df.to_dict(orient='records'),
            "user": user.user.email
            }
        )
