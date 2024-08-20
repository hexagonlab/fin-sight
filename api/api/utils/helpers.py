def convert_to_bank_group(label: str) -> str:
    if label in ["tdb", "tdb_qr", "tdb_no_qr"]:
        return "tdb"
    if label in ["kb_ib", "kb_kiosk"]:
        return "kb"
    if label in ["golomt_pos", "golomt"]:
        return "golomt"
    if label in ["sb", "sb_mini"]:
        return "sb"
    return label
