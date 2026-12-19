from pypdf import PdfReader

from settings import RAW_DATA_DIR, EXTRACTED_DATA_DIR


def extract_text_from_pdf():

    for pdf_path in sorted(RAW_DATA_DIR.glob("*.pdf")):

        # Extract raw text
        with open(pdf_path, "rb") as file:
            pages = [page.extract_text() for page in PdfReader(file).pages]
        text = "\f".join(pages)

        # Save extracted text
        output_path = EXTRACTED_DATA_DIR / f"{pdf_path.stem}.txt"
        output_path.write_text(text, encoding="utf-8")
        print(f"Extracted {pdf_path}, saved as {output_path}")
