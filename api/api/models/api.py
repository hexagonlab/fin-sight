from enum import Enum


class BankEnum(str, Enum):
    kb_ib = "kb_ib"
    kb_kiosk = "kb_kiosk"
    tdb = "tdb"
    xac = "xac"
    golomt = "golomt"
