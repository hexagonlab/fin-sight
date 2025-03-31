import logging
from re import A

from api.utils.statement.excel import (
    determine_bank_type,
    run_convertors,
    validate_excel,
)

logging.basicConfig(
    filename="./test.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s - %(name)s - %(lineno)d",
)
logger = logging.getLogger(__name__)


def main():
    logger.info("starting to convert ")
    file_path = (
        "/Users/mvvl2za/Documents/work/sainscore/statement/Khanbank mobile excel.xls"
    )
    file_path = "/Users/mvvl2za/Documents/work/sainscore/statement/Khanbank excel.xls"
    file_path = "/Users/mvvl2za/Documents/work/sainscore/statement/Khanbank csv.xls"
    # result = run_convertors([file_path])
    # final = result
    # logger.info("head %s", result.iloc[0])
    # result.to_csv("./result.csv")
    # bank_type, keywords = determine_bank_type(file_path)
    # print(f"Bank type: {bank_type} keywords: {keywords}")
    result = validate_excel(file_path)
    print(f"Validation result: {result}")


if __name__ == "__main__":
    main()
