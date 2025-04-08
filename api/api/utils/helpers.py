import os
import uuid

import pdfplumber
import logging

logger = logging.getLogger(__name__)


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


def pdf_to_image(pdf_path: str) -> str:
    try:
        # Ensure the upload directory exists
        IMAGE_DIR = "images"
        os.makedirs(IMAGE_DIR, exist_ok=True)

        # Generate a unique filename
        unique_filename = f"{uuid.uuid4()}.png"
        output_path = os.path.join(IMAGE_DIR, unique_filename)

        # Open the PDF file
        with pdfplumber.open(pdf_path) as pdf:
            # Check if the PDF has at least one page
            if len(pdf.pages) > 0:
                # Get the first page
                first_page = pdf.pages[0]
                # Convert the first page to an image
                image = first_page.to_image()
                # Save the image
                image.save(output_path, format="PNG")
            else:
                logger.error("The PDF file has no pages.")
                return None
    except Exception:
        logger.exception("error on pdf to images")
        return None

    return output_path
