import logging

from pandas import DataFrame

from api.utils.statement.kb_kiosk_convertors import kb_kiosk_convert

logging.basicConfig(
    filename="./test.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s - %(name)s - %(lineno)d",
)
logger = logging.getLogger(__name__)


def main():
    logger.info("starting to convert ")
    result: DataFrame = kb_kiosk_convert(
        "/Users/mvvl2za/Documents/work/sainscore/statement/statement_files/Ò®Ð Ð´Ð°Ð½ÑÐ½Ñ ÑÑÑÐ»Ð³Ð° 1 1--20241029_170311.pdf"
    )

    logger.info("head %s", result.iloc[0])
    result.to_csv("./result.csv")


if __name__ == "__main__":
    main()
