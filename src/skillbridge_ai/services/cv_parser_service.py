from io import BytesIO

from fastapi import HTTPException, status
from pypdf import PdfReader


class CVParserService:
    @staticmethod
    def extract_text_from_pdf(file_bytes: bytes) -> str:
        if not file_bytes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded PDF file is empty",
            )
        try:
            reader = PdfReader(BytesIO(file_bytes))
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or corrupted PDF file",
            ) from exc

        pages_text = [
            (page.extract_text() or "").strip() for page in reader.pages
        ]
        combined = "\n\n".join(text for text in pages_text if text).strip()
        if not combined:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Could not extract text from PDF (file may be scanned image)",
            )
        return combined