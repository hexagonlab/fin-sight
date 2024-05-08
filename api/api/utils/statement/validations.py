import copy
import re
from typing import BinaryIO
from fastapi import UploadFile
import pandas as pd
from pydantic import BaseModel
import tabula

from api.utils.statement.converters import categorize_bankpdf

def categorize_bank(pdf):
    label = None
    df = tabula.read_pdf(pdf, pages=1, stream=True,
                             encoding='utf-8', pandas_options={'header': None},
                             area=(00.00,0.00,100.00,820.00),
                             multiple_tables=True, silent=True)
    df = pd.concat(df, ignore_index=True)

    num_rows, num_cols = df.shape

    if num_rows > 9:
        label = "kb_kiosk"
    elif num_rows == 6:
        label = "tdb_qr"
    elif num_rows == 1:
        label = "sbm"
    elif num_rows == 3 and num_cols == 3:
        label = "kb_ib"
    elif num_rows == 3 and num_cols == 4:
        label = "tdb"
    elif num_rows == 2 and num_cols == 4:
        if df.iloc[0, 0] == "ГОЛОМТ БАНК":
            label = "golomt"
        elif df.iloc[1, 0] == "Үндсэн эзэмшигч:":
            label = "xac"
    return label

class StatementMetaData(BaseModel):
    bank: str
    filename: str
    start_date: str
    end_date: str
    username: str | None

class StatementValidationResponse(BaseModel):
    valid: bool
    message: str
    data: StatementMetaData

def validate_pdf(uploadFile: UploadFile) -> StatementValidationResponse:
    filename = uploadFile.filename
    pdf = uploadFile.file

    banks = categorize_bankpdf([pdf])
    
    if len(banks) == 0:
        
        return StatementValidationResponse(
            valid=False,
            message="Unknown bank",
            data=StatementMetaData(
                bank="Unknown bank",
                filename=filename,
                start_date="",
                end_date="",
                username=None
            )
        )

    username = extract_user_name(copy.deepcopy(pdf), banks[0])
    return StatementValidationResponse(
        valid=True,
        message="Statement is valid",
        data=StatementMetaData(
            bank=banks[0],
            filename=filename,
            start_date="2024-01-01",
            end_date="2024-12-31",
            username=username
        )
    )

def extract_user_name(pdf: BinaryIO, bank: str):
    df = tabula.read_pdf(pdf, pages=1, stream=True,
                            encoding='utf-8', pandas_options={'header': None},
                            area=(00.00,0.00,170.00,820.00),
                            multiple_tables=True, silent=True)
    df = pd.concat(df, ignore_index=True)
    
    if bank == "kb_ib":
        return str(df.iloc[2, 1])
    if bank == "kb_kiosk":
        return str(df.iloc[0, 1])
    if bank == "xac":
        return str(df.iloc[1, 1])
    if bank == "golomt":
        return str(df.iloc[4, 1])
    if bank == "tdb_no_qr":
        tmp = df.iloc[2, 0] or ""
        if tmp.startswith("Харилцагч"):
            match = re.search(r'Харилцагч:\s*(\S+)\s*(\S+)\s*\(\d+\)', tmp)
            return f"{match.group(1)} {match.group(2)}"
    if bank == "tdb_qr":
        tmp = df.iloc[5, 0] or ""
        if tmp.startswith("Харилцагч"):
            match = re.search(r'Харилцагч:\s*(\S+)\s*(\S+)\s*\(\d+\)', tmp)
            return f"{match.group(1)} {match.group(2)}"
    if bank == "tdb":
        tmp = df.iloc[2, 0] or ""
        if tmp.startswith("Харилцагч"):
            match = re.search(r'Харилцагч:\s*(\S+)\s*(\S+)\s*\(\d+\)', tmp)
            return f"{match.group(1)} {match.group(2)}"
        tmp = df.iloc[5, 0] or ""
        if tmp.startswith("Харилцагч"):
            match = re.search(r'Харилцагч:\s*(\S+)\s*(\S+)\s*\(\d+\)', tmp)
            return f"{match.group(1)} {match.group(2)}"
    return None




