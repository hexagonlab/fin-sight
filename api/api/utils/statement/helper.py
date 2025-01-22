import PyPDF2
import logging


def count_pdf_pages(pdf):
    pdf_reader = PyPDF2.PdfReader(pdf)
    num_pages = len(pdf_reader.pages)

    logging.error(f"Number of pages in the PDF: {num_pages}")
    return num_pages


def extract_transfer_account_name(description):
    if isinstance(description, float):
        return None  # Return None if the description is not a string
    if "ХААНААС: " in description:
        words = description.split()
        index = words.index("ХААНААС:") + 1
        while index < len(words) and not words[index].isalpha():
            index += 1
            if index < len(words):
                return " ".join(words[index : index + 2])
    return None
