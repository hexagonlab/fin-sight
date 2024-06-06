def convert_to_bank_group(label: str) -> str:
    if label in ["tdb", "tdb_qr"]:
        return "tdb"
    if label in ["kb_ib", "kb_kiosk"]:
        return "kb"
    return label
