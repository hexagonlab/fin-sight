from enum import Enum
from fastapi import UploadFile
from pydantic import BaseModel

class BankEnum(str, Enum):
    kb_ib = 'kb_ib'
    kb_kiosk = 'kb_kiosk'
    tdb = 'tdb'
    xac = 'xac'
    golomt = 'golomt'

class Statement(BaseModel):
    bank: BankEnum
    file: UploadFile