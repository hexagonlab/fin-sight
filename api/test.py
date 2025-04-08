import logging

from pandas import DataFrame

from api.utils.statement.converters import type_2_bolon_danshoorond
from api.utils.statement.factory import StatementConverterFactory
from api.utils.statement.identifier import PDFStatementIdentifier

logging.basicConfig(
    filename="./test.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s - %(name)s - %(lineno)d",
)
logger = logging.getLogger(__name__)


def main():
    logger.info("starting to convert ")
    file_path = "/Users/mvvl2za/Documents/work/sainscore/statement/statement_files/2024-09-27_Ð·Ð°Ð³Ð´ÑÐ¾ÑÐ»Ð¾Ð¾-ÑÑÑÐ½Ð°ÑÐ°Ð½_ÑÐ°ÑÐ¸Ð»ÑÐ°Ñ_-Ð¸ÑÐ³ÑÐ´-_-mnt_Ð´Ð°Ð½ÑÐ½Ñ-ÑÑÑÐ»Ð³Ð° (3)--20240927_153126.pdf"  # khan
    file_path = "/Users/mvvl2za/Documents/work/sainscore/statement/statement_files/2024.04.16-2024.04.30--20241003_145903.pdf"  # khan irgen
    file_path = "/Users/mvvl2za/Documents/work/sainscore/statement/statement_files/2023.10.01-2023.12.31$--20241202_122118.pdf"  # golomt
    file_path = "/Users/mvvl2za/Documents/work/sainscore/statement/statement_files/5,1-7,1--20241020_114331.pdf"  # khan irgen
    file_path = "/Users/mvvl2za/Documents/work/sainscore/statement/statement_files/9-Ñ ÑÐ°Ñ ÑÐ°Ñ Ð¿Ð¾Ñ--20241010_120529.pdf"  # xac
    file_path = "/Users/mvvl2za/Documents/work/sainscore/statement/statement_files/AccountStatement--20240927_123039.pdf"  # xac2
    file_path = "/Users/mvvl2za/Documents/work/sainscore/statement/statement_files5/Хас-банкны-хуулга-Космо--20250102_143517.pdf"  # xac org
    file_path = "/Users/mvvl2za/Documents/work/sainscore/statement/statement_files/Turiin bank MNT  2023 хуулга --20241210_104918.pdf"  # state
    file_path = "/Users/mvvl2za/Documents/work/sainscore/statement/statement_files/Turiin bank MNT 2023.07.01-2023.09.30--20241210_104306.pdf"  # state 2
    file_path = "/Users/mvvl2za/Documents/work/sainscore/statement/statement_files/М Банк 1--20241202_100843.pdf"  # mbank
    file_path = "/Users/mvvl2za/Documents/work/sainscore/statement/statement_files/М Банк 2--20241202_100435.pdf"  # mbank loan statement
    file_path = "/Users/mvvl2za/Documents/work/sainscore/statement/statement_files/М Банк 3--20241202_100843.pdf"  # mbank 2
    file_path = "/Users/mvvl2za/Documents/work/sainscore/statement/statement_files/Хуулга MNT--20241203_154000.pdf"  # capitron
    file_path = "/Users/mvvl2za/Documents/work/sainscore/statement/statement_files/Хуулга USD--20241203_154007.pdf"  # capitron 2
    file_path = "/Users/mvvl2za/Documents/work/sainscore/statement/statement_files/statement-2024-12-02 01_24_49--20241202_132854.pdf"  # capitron 3
    file_path = "/Users/mvvl2za/Documents/work/sainscore/statement/statement_files/499106441 Ð¥Ð¥Ð ÑÑÑÐ»Ð³Ð° 2023.10.01-2024.10.29--20241106_092959.pdf"  # tdb
    # file_path = '/Users/mvvl2za/Documents/work/sainscore/statement/statement_files4/1734925961947--20241223_115312.PDF' # tdb irgen
    file_path = "/Users/mvvl2za/Documents/work/sainscore/statement/statement_files/ÐÐ°Ð½ÑÐ½Ñ-ÑÑÑÐ»Ð³Ð°-Ð¥Ð¥Ð-04.01-07.31--20241128_150708.pdf"  # tdb company
    file_path = "/Users/mvvl2za/Documents/work/sainscore/statement/statement_files/Ð.ÐÐ°ÑÑÐ³Ð°Ð»Ð°Ð½--20241022_141708.pdf"  # khan kiosk old
    file_path = "/Users/mvvl2za/Documents/work/sainscore/statement/statement_files/Ò®Ð Ð´Ð°Ð½ÑÐ½Ñ ÑÑÑÐ»Ð³Ð° 6--20241030_100003.pdf"  # xac error
    file_path = "/Users/mvvl2za/Documents/work/sainscore/statement/statement_files/Golomt  2024.01-03 yun ++++--20241210_105200.pdf"  # golomt error
    file_path = "/Users/mvvl2za/Documents/work/sainscore/statement/statement_files/Golomt-Ebank-2024-10-07T13_50_17.726594--20241007_141452.pdf"  # golomt 3
    identifier = PDFStatementIdentifier()
    bank_type = identifier.identify(file_path)
    logger.info("bank_type %s", bank_type)
    converter = StatementConverterFactory.get_converter(bank_type)
    result: DataFrame = converter.convert(file_path)
    final = type_2_bolon_danshoorond(result)
    # final = result
    logger.info("head %s", final.iloc[0])
    final.to_csv("./result.csv")


if __name__ == "__main__":
    main()
