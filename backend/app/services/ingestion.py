"""PDF text extraction with image preprocessing and optional Tesseract OCR."""
from __future__ import annotations
from pathlib import Path
import pdfplumber

def extract_pdf(path: str | Path) -> tuple[str, int, bool]:
    pages: list[str] = []
    scanned = False
    with pdfplumber.open(str(path)) as pdf:
        page_count = len(pdf.pages)
        for page in pdf.pages:
            text = page.extract_text() or ""
            if len(text.strip()) < 20:
                scanned = True
                try:
                    import pytesseract
                    from PIL import ImageFilter, ImageOps
                    image = page.to_image(resolution=300).original.convert("L")
                    image = ImageOps.autocontrast(image).filter(ImageFilter.MedianFilter(size=3))
                    image = image.point(lambda pixel: 255 if pixel > 185 else 0)
                    text = pytesseract.image_to_string(image, config="--oem 3 --psm 6")
                except (ImportError, OSError, RuntimeError):
                    text = text or ""
            pages.append(text)
    return "\n\n".join(pages), page_count, scanned
