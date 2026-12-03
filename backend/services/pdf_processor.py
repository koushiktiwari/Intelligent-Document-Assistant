"""Safe PDF extraction service."""

import re
from typing import Dict, List

import fitz


def clean_text(text: str) -> str:
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def validate_pdf_bytes(pdf_bytes: bytes) -> None:
    if not pdf_bytes:
        raise ValueError("PDF file is empty.")
    if len(pdf_bytes) < 5 or not pdf_bytes.startswith(b"%PDF-"):
        raise ValueError("Invalid PDF file signature.")
    if b"/Encrypt" in pdf_bytes[:100000]:
        # PyMuPDF performs the authoritative encryption check below.
        pass


def extract_pdf_content(pdf_bytes: bytes, filename: str) -> Dict:
    """Extract text page-by-page and report whether OCR may be required."""

    validate_pdf_bytes(pdf_bytes)

    try:
        with fitz.open(stream=pdf_bytes, filetype="pdf") as pdf:
            if pdf.is_encrypted:
                raise ValueError("Password-protected PDFs are not supported.")

            pages: List[Dict] = []
            total_characters = 0

            for page_number, page in enumerate(pdf, start=1):
                extracted_text = page.get_text("text") or ""
                cleaned_text = clean_text(extracted_text)
                total_characters += len(cleaned_text)
                pages.append({
                    "page_number": page_number,
                    "text": cleaned_text,
                })

            total_pages = len(pdf)
            metadata = pdf.metadata or {}
            average_text_per_page = total_characters / total_pages if total_pages else 0
            ocr_required = total_pages > 0 and average_text_per_page < 40

            if total_characters == 0:
                raise ValueError(
                    "This PDF contains no extractable text. It may be a scanned PDF and require OCR."
                )

            return {
                "filename": filename,
                "total_pages": total_pages,
                "title": metadata.get("title") or filename,
                "author": metadata.get("author") or "Unknown",
                "pages": pages,
                "ocr_required": ocr_required,
                "scanned_pages": sum(1 for page in pages if not page["text"]),
                "total_characters": total_characters,
            }

    except ValueError:
        raise
    except (fitz.FileDataError, RuntimeError) as error:
        raise ValueError("The uploaded PDF is corrupted or could not be opened.") from error
    except Exception as error:
        raise ValueError("Unable to process PDF.") from error
