from .interfaces import StatementIdentifier
import fitz
import logging

logger = logging.getLogger(__name__)


class PDFStatementIdentifier(StatementIdentifier):
    """Identifies bank statement types from PDFs"""

    def __init__(self):
        self.keywords = {
            "golomt": [
                "Хэвлэсэн огноо",
                "FIVUSR",
                "Данс",
                "Харилцагчийн нэр",
                "IBAN",
                "Хамрах хугацаа",
            ],
            "khan": ["Интервал", "Хэрэглэгч", "Дансны дугаар", "Printed Date"],
            "khan_kiosk": [
                "Харилцагчийн нэр",
                "Хамтран эзэмшигч",
                "Дансны төрөл",
                "Дансны дугаар",
                "IBAN no",
                "Валютын төрөл",
                "Салбар",
                "www.khanbank.com",
            ],
            "khan_kiosk2": [
                "Харилцагчийн нэр:",
                "Интервал:",
                "Дансны дугаар:",
                "IBAN no:",
            ],
            "tdb": [
                "Харилцагч",
                "Дансны дугаар",
                "Эхний үлдэгдэл",
                "Эцсийн үлдэгдэл",
                "Битүүмж",
                "Боломжит үлдэгдэл",
                "Хэвлэсэн огноо",
                "Хамрах хугацаа",
            ],
            "state": [
                "Харилцагч",
                "Дансны нэр",
                "Дансны дугаар",
                "Хамрах хугацаа",
                "Хэвлэсэн огноо",
            ],
            "arig": [
                "Данс эзэмшигч",
                "Данс",
                "Дансны төрөл",
                "Эхлэх огноо",
                "Дуусах огноо",
            ],
            "capitron": [
                "Дансны нэр",
                "Дансны дугаар",
                "Хуулганы огноо",
                "Огноо",
                "Эхний үлдэгдэл",
                "Эцсийн үлдэгдэл",
            ],
            "capitron2": [
                "Хугацаа",
                "Дансны дугаар",
                "Дансны нэр",
                "Эхний үлдэгдэл",
                "Эцсийн үлдэгдэл",
            ],
            "mbank": [
                "Хэвлэсэн огноо",
                "Дансны дугаар",
                "Дансны эзэмшигчийн нэр",
                "Хамрах хугацаа",
            ],
            "xac_ib": [
                "Үндсэн эзэмшигч",
                "Хамтран эзэмшигч",
                "Дансны дугаар",
                "Бүтээгдэхүүн",
                "Валют",
                "Нийт орлого",
                "Нийт зарлага",
                "Эхлэх өдөр",
                "Дуусах огноо",
            ],
            "xac_ib_org": [
                "Дансны дугаар",
                "Валютын төрөл",
                "Данс эзэмшигчийн нэр",
                "Эхлэсэн огноо",
                "Дууссан огноо",
            ],
        }

    def identify(self, file_path: str) -> str:
        """Identify bank type from PDF content"""
        text = self._extract_first_page_text(file_path)
        logger.debug("texts %s", text)
        return self._identify_from_text(text)

    def _extract_first_page_text(self, file_path: str) -> str:
        """Extract text from first page"""
        doc = fitz.open(file_path)
        first_page = doc[0]
        page_height = first_page.rect.height
        top_third_height = page_height / 3
        top_third_rect = fitz.Rect(0, 0, first_page.rect.width, top_third_height)
        return first_page.get_text("text", clip=top_third_rect)

    def _identify_from_text(self, text: str) -> str:
        """Identify bank from text content"""
        # transformed = text.replace("\n", " ")
        # logger.info("transformed %s", transformed)
        # Check specific formats before general ones
        specific_order = [
            "xac_ib_org",  # Most specific XAC format (organization IB)
            "xac_ib",  # More specific than regular (personal IB)
            "khan_kiosk",  # More specific than regular Khan
            "khan_kiosk2",
            "khan",  # Regular Khan format
            "xac",  # Regular XAC format
            "golomt",
            "tdb",
            "state",
            "arig",
            "capitron",
            "capitron2",
            "mbank",
        ]

        # First try ordered specific checks
        for category in specific_order:
            if category in self.keywords:
                matching_words = [
                    keyword for keyword in self.keywords[category] if keyword in text
                ]
                logger.debug("matching words %s %s", category, matching_words)
                if all(word in text for word in self.keywords[category]):
                    return category

        # Then check any remaining categories not in the specific order
        for category, words in self.keywords.items():
            if category not in specific_order:  # Skip already checked
                matching_words2 = [
                    keyword for keyword in self.keywords[category] if keyword in text
                ]
                logger.debug("matching words2 %s %s", category, matching_words2)
                if all(word in text for word in words):
                    return category

        return "unknown"
