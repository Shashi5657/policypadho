"""PDF file -> list of pages. The page number is kept, because every answer must cite it."""

from dataclasses import dataclass

import pypdfium2 as pdfium

from .errors import DocumentRejected
from .settings import MAX_PAGES, MAX_UPLOAD_BYTES


@dataclass
class Page:
    number: int  # 1 = first page of the file, the same number a PDF viewer shows
    text: str


def read_pages(data: bytes) -> list[Page]:
    if len(data) > MAX_UPLOAD_BYTES:
        raise DocumentRejected(
            f"This file is too large. The limit is {MAX_UPLOAD_BYTES // (1024 * 1024)} MB."
        )
    # Check the content, not the file name: anyone can rename photo.jpg to policy.pdf.
    if b"%PDF-" not in data[:1024]:
        raise DocumentRejected("This is not a PDF file. Please upload your policy as a PDF.")

    try:
        pdf = pdfium.PdfDocument(data)
    except pdfium.PdfiumError:
        raise DocumentRejected(
            "This PDF could not be opened. It may be damaged or password protected."
        ) from None

    try:
        if len(pdf) > MAX_PAGES:
            raise DocumentRejected(f"This PDF has too many pages. The limit is {MAX_PAGES}.")
        pages = []
        for index in range(len(pdf)):
            text = pdf[index].get_textpage().get_text_bounded()
            # PostgreSQL text cannot hold NUL characters.
            text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")
            pages.append(Page(number=index + 1, text=text))
    finally:
        pdf.close()

    if sum(len(page.text.strip()) for page in pages) < 200:
        raise DocumentRejected(
            "No readable text was found. This looks like a scanned image; "
            "please upload the original digital PDF."
        )
    return pages
