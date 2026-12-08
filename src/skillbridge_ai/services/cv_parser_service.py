import re
from io import BytesIO
from typing import Any

from fastapi import HTTPException, status
from pypdf import PdfReader
from sqlalchemy import func
from sqlalchemy.orm import Session

from skillbridge_ai.models.cv_chunk import CVChunk
from skillbridge_ai.models.user import User
from skillbridge_ai.services.ai_service import AIService

SECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "summary",
        re.compile(
            r"^(?:#+\s*)?(?:professional\s+)?(?:summary|profile|about(?:\s+me)?|objective|career\s+objective|"
            r"giới\s+thiệu|mục\s+tiêu(?:\s+nghề\s+nghiệp)?|tóm\s+tắt)\s*:?\s*$",
            re.IGNORECASE,
        ),
    ),
    (
        "skills",
        re.compile(
            r"^(?:#+\s*)?(?:technical\s+)?(?:skills|core\s+competencies|technologies|tech\s+stack|"
            r"kỹ\s+năng(?:\s+chuyên\s+môn)?)\s*:?\s*$",
            re.IGNORECASE,
        ),
    ),
    (
        "experience",
        re.compile(
            r"^(?:#+\s*)?(?:work\s+|professional\s+)?(?:experience|employment(?:\s+history)?|"
            r"kinh\s+nghiệm(?:\s+làm\s+việc)?)\s*:?\s*$",
            re.IGNORECASE,
        ),
    ),
    (
        "projects",
        re.compile(
            r"^(?:#+\s*)?(?:personal\s+|key\s+|selected\s+)?(?:projects|"
            r"dự\s+án(?:\s+nổi\s+bật|\s+cá\s+nhân)?)\s*:?\s*$",
            re.IGNORECASE,
        ),
    ),
    (
        "education",
        re.compile(
            r"^(?:#+\s*)?(?:education(?:al\s+background)?|academic(?:\s+background)?|certifications?|"
            r"học\s+vấn|trình\s+độ\s+học\s+vấn|bằng\s+cấp)\s*:?\s*$",
            re.IGNORECASE,
        ),
    ),
]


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

        pages_text = [(page.extract_text() or "").strip() for page in reader.pages]
        combined = "\n\n".join(text for text in pages_text if text).strip()
        if not combined:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Could not extract text from PDF (file may be scanned image)",
            )
        return combined

    @staticmethod
    def _detect_section(line: str) -> str | None:
        cleaned = line.strip()
        if not cleaned or len(cleaned) > 80:
            return None
        for section_type, pattern in SECTION_PATTERNS:
            if pattern.match(cleaned):
                return section_type
        return None

    @staticmethod
    def _split_long_text(text: str, max_chunk_chars: int = 1200) -> list[str]:
        cleaned = text.strip()
        if not cleaned:
            return []
        if len(cleaned) <= max_chunk_chars:
            return [cleaned]

        chunks: list[str] = []
        current_lines: list[str] = []
        current_len = 0

        for line in cleaned.splitlines():
            line_len = len(line) + 1
            if current_lines and current_len + line_len > max_chunk_chars:
                chunks.append("\n".join(current_lines).strip())
                current_lines = [line]
                current_len = line_len
            else:
                current_lines.append(line)
                current_len += line_len

        if current_lines:
            tail = "\n".join(current_lines).strip()
            if tail:
                chunks.append(tail)
        return chunks

    @classmethod
    def chunk_cv_text(cls, cv_text: str, max_chunk_chars: int = 1200) -> list[tuple[str, str]]:
        if not cv_text or not cv_text.strip():
            return []

        sections: list[tuple[str, list[str]]] = []
        current_section = "summary"
        current_lines: list[str] = []

        for raw_line in cv_text.splitlines():
            detected = cls._detect_section(raw_line)
            if detected:
                if current_lines and "\n".join(current_lines).strip():
                    sections.append((current_section, current_lines))
                current_section = detected
                current_lines = [raw_line.strip()]
            else:
                current_lines.append(raw_line)

        if current_lines and "\n".join(current_lines).strip():
            sections.append((current_section, current_lines))

        result: list[tuple[str, str]] = []
        for section_type, lines in sections:
            block = "\n".join(lines).strip()
            for piece in cls._split_long_text(block, max_chunk_chars=max_chunk_chars):
                result.append((section_type, piece))
        return result

    @staticmethod
    def _build_search_vector(db: Session, text: str) -> Any:
        bind = db.get_bind()
        if bind is not None and bind.dialect.name == "postgresql":
            return func.to_tsvector("simple", text)
        return text.lower()

    @classmethod
    def index_cv_chunks(
        cls,
        db: Session,
        user: User,
        cv_text: str | None,
        skills: list[str] | dict[str, Any] | None = None,
    ) -> list[CVChunk]:
        db.query(CVChunk).filter(CVChunk.user_id == user.id).delete()

        chunks = cls.chunk_cv_text(cv_text or "")
        skills_list: list[str] = []
        if isinstance(skills, list):
            skills_list = [str(s).strip() for s in skills if str(s).strip()]
        elif isinstance(skills, dict):
            skills_list = [f"{k}: {v}" for k, v in skills.items()]

        if skills_list and not any(section == "skills" for section, _ in chunks):
            chunks.append(("skills", "Skills: " + ", ".join(skills_list)))

        created_chunks: list[CVChunk] = []
        for section_type, content in chunks:
            embedding: list[float] | None = None
            try:
                embedding = AIService.embed_text(content)
            except Exception:
                embedding = None

            chunk = CVChunk(
                user_id=user.id,
                section_type=section_type,
                content=content,
                embedding=embedding,
                search_vector=cls._build_search_vector(db, content),
            )
            db.add(chunk)
            created_chunks.append(chunk)

        db.commit()
        for chunk in created_chunks:
            db.refresh(chunk)
        return created_chunks
