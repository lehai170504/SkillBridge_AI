# Tài liệu Kiến trúc Hệ thống — SkillBridge AI

> Tài liệu tổng hợp kiến trúc kỹ thuật, mô hình dữ liệu, luồng xử lý End-to-End và các quyết định thiết kế thực tế trong repository **SkillBridge AI**.

---

## 1. Tổng quan bài toán & Kiến trúc hệ thống (System Architecture)

### 1.1. Bài toán
Ứng viên IT khi nộp hồ sơ thường gặp 3 vấn đề chính:
1. **Khó định lượng mức độ phù hợp:** So sánh thủ công giữa CV và Job Description (JD) dễ bỏ sót từ khóa kỹ thuật hoặc đánh giá cảm tính.
2. **Tìm kiếm cơ hội & trích xuất ngữ cảnh kém chính xác:** Tìm kiếm theo từ khóa đơn thuần bỏ qua ngữ nghĩa tương đương, trong khi nhồi toàn bộ CV vào prompt LLM gây loãng ngữ cảnh và tốn token.
3. **Thiếu công cụ hành động cụ thể:** Sau khi biết lỗ hổng kỹ năng (`missing_gaps`), ứng viên cần lộ trình học tập theo tuần, bản CV tối ưu ATS trung thực (không bịa đặt), và môi trường luyện phỏng vấn kỹ thuật thực chiến.

### 1.2. Sơ đồ kiến trúc tổng quan

```mermaid
flowchart LR
    User["Người dùng / Trình duyệt"] --> FE["Next.js 16 Frontend<br/>Port 3000"]
    FE -->|"REST JSON / SSE Stream / DOCX Blob<br/>JWT Bearer Token"| BE["FastAPI Backend<br/>Port 8000"]

    subgraph BackendLayers["Kiến trúc phân tầng Backend"]
        direction TB
        API["api/v1<br/>auth, jobs, analyses, interviews"] --> SVC["services<br/>Auth, CVParser, Job, AI, Analysis, Interview"]
        SVC --> CORE["core & schemas<br/>config, database, security, Pydantic"]
        SVC --> MDL["models<br/>SQLAlchemy 2.x ORM"]
    end

    BE --> BackendLayers
    MDL -->|"SQLAlchemy + psycopg"| DB[("PostgreSQL 16 + pgvector<br/>Port 5432")]
    BE -->|"REDIS_URL"| RD[("Redis 7<br/>Port 6379")]
    SVC -->|"google-genai SDK"| AI["Google Gemini API<br/>gemini-3.5-flash-lite & text-embedding-004"]
```

### 1.3. Kiến trúc phân tầng (Layered / Modular Architecture)
Toàn bộ backend nằm trong `src/skillbridge_ai/` và tách biệt rõ trách nhiệm qua 5 tầng:

- **`api/` (`api/deps.py`, `api/v1/*.py`):** Tiếp nhận HTTP request, xác thực JWT qua `get_current_user`, validate input bằng Pydantic, gọi tầng `services` và trả về response (JSON, `StreamingResponse` SSE hoặc file `.docx`). Không chứa business logic hay SQL trực tiếp (ngoại trừ truy vấn đọc danh sách đơn giản).
- **`services/`:** Đóng gói toàn bộ nghiệp vụ:
  - `auth_service.py`: Đăng ký, đăng nhập, quản lý `UserProfile` và kích hoạt index CV chunks.
  - `cv_parser_service.py`: Đọc PDF (`pypdf`), tách CV theo section ngữ nghĩa và lưu `cv_chunks`.
  - `job_service.py`: Trích xuất từ khóa kỹ thuật cơ bản (`TECH_KEYWORDS`), tạo embedding + `search_vector` cho JD.
  - `ai_service.py`: Giao tiếp `google-genai` (embedding 768 chiều, structured JSON output, SSE streaming, phỏng vấn) và thuật toán Hybrid Search + Reciprocal Rank Fusion (RRF).
  - `analysis_service.py`: Điều phối Gap Analysis (RAG + LLM + heuristic fallback), streaming SSE, Tailored CV và xuất `.docx` (`python-docx`).
  - `interview_service.py`: Quản lý phiên phỏng vấn 5 câu hỏi xoáy vào `missing_gaps`, chấm điểm 1–10 và tổng kết.
- **`models/`:** Định nghĩa ORM SQLAlchemy 2.x (`Mapped`, `mapped_column`), hỗ trợ `VECTOR(768)`, `TSVECTOR` (kèm `with_variant(Text(), "sqlite")` để test) và `JSONB`.
- **`schemas/`:** Pydantic v2 models dùng cho request/response validation và ép kiểu `response_schema` khi gọi Gemini Structured Output.
- **`core/`:** Quản lý cấu hình môi trường (`config.py` dùng `pydantic-settings`), SQLAlchemy engine/session (`database.py`), và bảo mật mật khẩu + JWT (`security.py`).

---

## 2. Mô hình dữ liệu & ERD (Database Schema)

Hệ thống sử dụng PostgreSQL 16 với extension `pgvector` và các migration được quản lý bởi Alembic (`alembic/versions/`):
- `71ba485286d3`: Khởi tạo `users`, `user_profiles`, `job_descriptions`, `analysis_reports`.
- `b3c8d9e1f2a4`: Tạo bảng `cv_chunks`, thêm cột `search_vector` cho `job_descriptions`, tạo **GIN index** cho `search_vector` và **HNSW index** (`vector_cosine_ops`) cho `embedding`.
- `c4d9e2f3a5b6`: Tạo bảng `interview_sessions`.

```mermaid
erDiagram
    users ||--o| user_profiles : "has one"
    users ||--o{ cv_chunks : "owns"
    users ||--o{ job_descriptions : "creates"
    users ||--o{ analysis_reports : "owns"
    users ||--o{ interview_sessions : "takes"
    job_descriptions ||--o{ analysis_reports : "analyzed in"
    job_descriptions ||--o{ interview_sessions : "tested in"

    users {
        int id PK
        string email UK
        string full_name
        string hashed_password
        bool is_active
        datetime created_at
    }

    user_profiles {
        int id PK
        int user_id FK
        string target_role
        int experience_years
        text cv_raw_text
        jsonb skills
        datetime updated_at
    }

    cv_chunks {
        int id PK
        int user_id FK
        string section_type
        text content
        vector_768 embedding
        tsvector search_vector
        datetime created_at
    }

    job_descriptions {
        int id PK
        int user_id FK
        string title
        string company
        text raw_content
        jsonb extracted_skills
        vector_768 embedding
        tsvector search_vector
        datetime created_at
    }

    analysis_reports {
        int id PK
        int user_id FK
        int job_id FK
        float match_score
        text summary
        jsonb matched_skills
        jsonb missing_gaps
        jsonb study_roadmap
        datetime created_at
    }

    interview_sessions {
        int id PK
        int user_id FK
        int job_id FK
        jsonb questions_json
        jsonb transcript_json
        float overall_score
        text feedback
        string status
        datetime created_at
    }
```

### Chi tiết các Index quan trọng
- **HNSW Index (`vector_cosine_ops`):** `ix_cv_chunks_embedding_hnsw` và `ix_job_descriptions_embedding_hnsw` giúp truy vấn cosine distance (`<=>`) trên vector 768 chiều đạt tốc độ cao khi dữ liệu lớn.
- **GIN Index:** `ix_cv_chunks_search_vector` và `ix_job_descriptions_search_vector` tối ưu cho toán tử Full-Text Search `@@` và hàm xếp hạng `ts_rank`.

---

## 3. Quy trình xử lý dữ liệu End-to-End (Sequence & Data Flows)

### 3.1. Luồng Authentication & Bảo mật JWT (`pwdlib` + `PyJWT`)
1. **Đăng ký (`POST /api/v1/auth/register`):** `AuthService.register` kiểm tra trùng `email`, băm mật khẩu bằng `pwdlib.PasswordHash.recommended()` (Argon2/bcrypt), tạo bản ghi `User` và tự động khởi tạo `UserProfile` rỗng trong cùng transaction.
2. **Đăng nhập (`POST /api/v1/auth/login`):** `AuthService.login` xác thực mật khẩu qua `verify_password`, kiểm tra `is_active`, sau đó sinh JWT (`HS256`, `sub=str(user.id)`, `exp` theo `ACCESS_TOKEN_EXPIRE_MINUTES`) qua `PyJWT`.
3. **Bảo vệ route (`get_current_user`):** Trích xuất `Bearer <token>`, giải mã JWT và truy vấn `User` từ DB. Trên Frontend, `apiClient` (Axios) tự động gắn `Authorization` header từ `localStorage` (`skillbridge_token`) và tự động chuyển hướng `/login` nếu nhận `401`.

### 3.2. Luồng Nạp hồ sơ & Trích xuất CV PDF (`pypdf` + Chunking & Embedding)
1. **Upload PDF (`POST /api/v1/auth/me/profile/cv-pdf`):** Kiểm tra `content_type == "application/pdf"`, đọc bytes và gọi `CVParserService.extract_text_from_pdf` (dùng `pypdf.PdfReader`; trả `400` nếu rỗng/hỏng, `422` nếu PDF dạng ảnh scan không có text).
2. **Cập nhật & Chunking (`PUT /api/v1/auth/me/profile` hoặc sau khi parse PDF):**
   - `CVParserService.chunk_cv_text` dùng regex nhận diện tiêu đề cả tiếng Anh và tiếng Việt để tách CV thành các section ngữ nghĩa: `summary`, `skills`, `experience`, `projects`, `education` (nếu một mục dài hơn 1200 ký tự sẽ được tách nhỏ theo dòng).
   - `CVParserService.index_cv_chunks` xóa `cv_chunks` cũ của user, gọi `AIService.embed_text(content)` sinh vector 768 chiều (`text-embedding-004`), đồng thời tạo `search_vector` (`to_tsvector('simple', content)` trên PostgreSQL) và lưu vào bảng `cv_chunks`.

### 3.3. Luồng Lưu JD & Tìm kiếm Hybrid Search (`pgvector` + `ts_rank` + RRF)

```mermaid
sequenceDiagram
    participant C as Client / Frontend
    participant API as FastAPI /jobs/similar
    participant AI as AIService
    participant DB as PostgreSQL + pgvector

    C->>API: GET /api/v1/jobs/similar?q=...&limit=5
    API->>AI: find_similar_jobs(db, user, q, limit)
    AI->>AI: embed_text(q) -> vector 768d
    AI->>DB: Semantic Search (ORDER BY embedding <=> query_vec)
    AI->>DB: Keyword Search (search_vector @@ plainto_tsquery, ts_rank DESC)
    DB-->>AI: semantic_ids + keyword_ids
    AI->>AI: Reciprocal Rank Fusion (1 / (60 + rank))
    AI-->>API: Top-K JobDescription
    API-->>C: 200 OK [JobResponse]
```

- Khi tạo JD (`POST /api/v1/jobs/`), `JobService.create_job` trích xuất `extracted_skills`, tạo embedding 768 chiều từ `title + company + raw_content` và lưu `search_vector`.
- Khi tìm kiếm (`GET /api/v1/jobs/similar`), `AIService._hybrid_rank_models` chạy song song:
  - **Semantic Search:** Cosine distance (`<=>`) trên `embedding`.
  - **Keyword Full-Text Search:** `plainto_tsquery('simple', query)` kết hợp `ts_rank` trên `search_vector`.
  - **Fusion:** Gộp hai danh sách bằng công thức **Reciprocal Rank Fusion (RRF)**: $\text{score}(d) = \sum \frac{1}{60 + \text{rank}(d)}$. Nếu môi trường là SQLite (khi chạy test), hệ thống tự động dùng fallback tính cosine similarity + đếm token trong Python.

### 3.4. Luồng Phân tích Gap, SSE Streaming, Tailored CV & AI Interviewer
1. **RAG Context Retrieval:** Trước khi gọi Gemini, `AnalysisService.prepare_gap_analysis_context` gọi `AIService.retrieve_relevant_cv_chunks` để lấy **top-5 `cv_chunks`** khớp nhất với JD làm ngữ cảnh chính xác.
2. **Structured Output & Fallback (`POST /api/v1/analyses/jobs/{job_id}`):** `AIService.generate_gap_analysis_with_llm` ép Gemini trả JSON đúng schema `SkillGapAnalysisResult` (`match_score`, `summary`, `matched_skills`, `missing_gaps`, `study_roadmap`). Nếu API lỗi hoặc chưa cấu hình `GEMINI_API_KEY`, `AnalysisService._analyze_heuristic` tự tính điểm khớp và lộ trình dự phòng.
3. **Real-Time SSE (`POST /api/v1/analyses/jobs/{job_id}/stream`):** Dùng `client.models.generate_content_stream` đẩy từng event `data: {"type": "chunk", ...}` về `ReadableStream` ở Next.js, sau đó lưu `AnalysisReport` và phát event `done`.
4. **Tailored CV & Export DOCX (`POST /api/v1/analyses/jobs/{job_id}/tailor-cv` & `/export-docx`):** Viết lại bullet CV chuẩn ATS theo `TailoredCVResponse` với prompt chống bịa đặt, hiển thị diff Before → After trên UI và xuất file Word A4 qua `python-docx`.
5. **AI Interviewer (`POST /api/v1/interviews/jobs/{job_id}/start` & `/{session_id}/answer`):** Sinh 5 câu hỏi xoáy vào `missing_gaps`, chấm từng câu (1–10), chỉ ra `missing_points`, đưa `senior_sample_answer` và tổng kết `overall_score`.

---

## 4. Quyết định kỹ thuật & Xử lý ngoại lệ (Engineering Trade-offs & Resilience)

- **Chống sập hệ thống khi External AI API gặp sự cố (Graceful Degradation):**
  Mọi lời gọi Gemini (`embed_text`, `generate_gap_analysis_with_llm`, `stream_gap_analysis_with_llm`, `generate_tailored_cv`, `generate_interview_questions`, `evaluate_interview_answer`) đều được bọc `try/except` và có **heuristic fallback** tương ứng trong `AnalysisService`, `JobService`, và `InterviewService`. Ứng dụng vẫn hoạt động thông suốt kể cả khi không có `GEMINI_API_KEY` hoặc khi API ngoài bị timeout/rate-limit.
- **Tương thích song song PostgreSQL (Production) và SQLite (Test):**
  Cột `TSVECTOR` sử dụng `TSVECTOR().with_variant(Text(), "sqlite")` và logic truy vấn kiểm tra `bind.dialect.name == "postgresql"` để vừa tận dụng `pgvector` HNSW + PostgreSQL GIN trên production, vừa chạy `pytest` in-memory cực nhanh không cần DB server ngoài.
- **Cô lập môi trường Test & Đánh giá LLM:**
  - `tests/conftest.py` override `get_db` bằng SQLite in-memory (`StaticPool`) và monkeypatch `AIService.embed_text` + `AIService.generate_gap_analysis_with_llm` bằng `classmethod(...)` để test chạy offline, ổn định.
  - `tests/eval_prompts.py` kiểm tra tính hợp lệ của Pydantic schema và đo tỷ lệ hallucination (`matched_skills` / `matched_keywords` phải tồn tại trong CV gốc).
- **Chất lượng code, Đóng gói & CI/CD:**
  - `ruff` kiểm tra lint/import/style (`line-length = 100`, Python 3.12).
  - `docker-compose.yml` điều phối 4 container (`db` `pgvector/pgvector:pg16`, `redis` `redis:7-alpine`, `backend` tự chạy `alembic upgrade head && uvicorn`, `frontend` Next.js).
  - `.github/workflows/ci.yml` tự động chạy `ruff`, `alembic upgrade head`, `pytest` (với service `pgvector/pgvector:pg16`), và `npm run lint && npm run build` cho mỗi push/PR vào `main`.
