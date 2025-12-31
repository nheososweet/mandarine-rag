# 🍊 Mandarine RAG

**Agentic RAG Platform** - Nền tảng Retrieval-Augmented Generation với kiến trúc multi-agent, hỗ trợ quản lý tri thức theo department.

[![Python](https://img.shields.io/badge/Python-3.13+-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-green.svg)](https://fastapi.tiangolo.com)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15+-blue.svg)](https://postgresql.org)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-0.5+-orange.svg)](https://trychroma.com)

---

## 📋 Mục lục

- [Tổng quan](#-tổng-quan)
- [Kiến trúc](#-kiến-trúc)
- [Tech Stack](#-tech-stack)
- [Cài đặt](#-cài-đặt)
- [Cấu hình](#-cấu-hình)
- [Khởi chạy](#-khởi-chạy)
- [API Reference](#-api-reference)
- [Cấu trúc Project](#-cấu-trúc-project)
- [Data Flow](#-data-flow)
- [Roadmap](#-roadmap)

---

## 🎯 Tổng quan

Mandarine RAG là một nền tảng RAG (Retrieval-Augmented Generation) được thiết kế cho doanh nghiệp, cho phép:

- **📁 Multi-Department Knowledge Base**: Mỗi phòng ban có knowledge base riêng biệt
- **📄 Document Processing**: Upload và xử lý PDF, DOCX, TXT, Markdown
- **🔍 Semantic Search**: Tìm kiếm ngữ nghĩa với vector embeddings
- **🤖 Agentic RAG**: Multi-agent orchestration với LangGraph (coming soon)
- **📊 Citation Support**: Trích dẫn nguồn với page/section references

### Tính năng chính

| Feature | Mô tả | Status |
|---------|-------|--------|
| Department Management | CRUD operations cho departments | ✅ Done |
| Document Upload | Parse, chunk, embed, index documents | ✅ Done |
| Vector Search | Semantic search trong ChromaDB | ✅ Done |
| RAG `/ask` Endpoint | Query với context retrieval | 🚧 In Progress |
| LangGraph Agents | Multi-agent orchestration | 📋 Planned |
| Streaming Response | SSE streaming cho LLM responses | 📋 Planned |

---

## 🏗 Kiến trúc

```
┌─────────────────────────────────────────────────────────────────┐
│                         Client (API)                            │
└──────────────────────────────┬──────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                      FastAPI Application                        │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │ Departments │  │  Documents  │  │     RAG (coming)        │  │
│  │   Router    │  │   Router    │  │       Router            │  │
│  └─────────────┘  └─────────────┘  └─────────────────────────┘  │
└──────────────────────────────┬──────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                       Service Layer                             │
│  ┌───────────────┐  ┌───────────────┐  ┌─────────────────────┐  │
│  │  Department   │  │   Document    │  │    RAG Service      │  │
│  │   Service     │  │   Service     │  │    (coming)         │  │
│  └───────────────┘  └───────────────┘  └─────────────────────┘  │
│                                                                 │
│  ┌───────────────┐  ┌───────────────┐  ┌─────────────────────┐  │
│  │   Embedding   │  │    Vector     │  │   LangGraph Agent   │  │
│  │   Service     │  │   Service     │  │     (coming)        │  │
│  └───────────────┘  └───────────────┘  └─────────────────────┘  │
└──────────────────────────────┬──────────────────────────────────┘
                               │
              ┌────────────────┼────────────────┐
              ▼                ▼                ▼
┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐
│   PostgreSQL    │  │    ChromaDB     │  │   Gemini API    │
│   (Metadata)    │  │   (Vectors)     │  │  (Embeddings)   │
└─────────────────┘  └─────────────────┘  └─────────────────┘
```

### Sync Strategy: PostgreSQL ↔ ChromaDB

```
PostgreSQL (Source of Truth)          ChromaDB (Vector Index)
┌────────────────────────┐            ┌────────────────────────┐
│  departments           │            │  Collections           │
│  ├── id (UUID)         │───────────▶│  └── dept_{uuid}       │
│  └── name              │            │                        │
├────────────────────────┤            ├────────────────────────┤
│  documents             │            │  Vectors               │
│  ├── id                │            │  ├── id: chunk_{uuid}  │
│  └── department_id     │            │  ├── embedding[]       │
├────────────────────────┤            │  └── metadata:         │
│  chunks                │───────────▶│      ├── chunk_id      │
│  ├── id (UUID)         │            │      ├── document_id   │
│  ├── chroma_id         │◀───────────│      ├── file_name     │
│  ├── content           │            │      └── page_number   │
│  └── chunk_metadata    │            │                        │
└────────────────────────┘            └────────────────────────┘
```

---

## 🛠 Tech Stack

### Core Framework
| Component | Technology | Version |
|-----------|------------|---------|
| Web Framework | FastAPI | 0.115+ |
| ASGI Server | Uvicorn | 0.32+ |
| ORM | SQLAlchemy 2.0 | 2.0+ |
| Database Driver | asyncpg | 0.30+ |
| Migrations | Alembic | 1.14+ |

### AI/ML
| Component | Technology | Purpose |
|-----------|------------|---------|
| Embeddings | Google Gemini | text-embedding-004 (768 dims) |
| Text Splitting | LangChain | RecursiveCharacterTextSplitter |
| Vector Store | ChromaDB | Persistent vector storage |
| Agents | LangGraph | Multi-agent orchestration (planned) |

### Data Processing
| Component | Technology | Purpose |
|-----------|------------|---------|
| PDF Parsing | pypdf | Extract text from PDF |
| DOCX Parsing | python-docx | Extract text from Word |
| Validation | Pydantic | Schema validation |

---

## 📦 Cài đặt

### Prerequisites

- Python 3.13+
- PostgreSQL 15+
- Git

### 1. Clone Repository

```bash
git clone <repository-url>
cd mandarine-rag
```

### 2. Tạo Virtual Environment

```bash
python -m venv .venv

# Windows
.\.venv\Scripts\Activate.ps1

# Linux/Mac
source .venv/bin/activate
```

### 3. Cài đặt Dependencies

```bash
pip install -r requirements.txt
```

### 4. Tạo PostgreSQL Database

```sql
CREATE DATABASE mandarine_rag;
```

### 5. Chạy Migrations

```bash
alembic upgrade head
```

---

## ⚙️ Cấu hình

Tạo file `.env` tại root của project:

```env
# Application
APP_NAME=Mandarine RAG
APP_VERSION=0.1.0
DEBUG=true

# Database - PostgreSQL
DATABASE_URL=postgresql+asyncpg://postgres:123456@localhost:5432/mandarine_rag

# Database Pool
DB_POOL_SIZE=5
DB_MAX_OVERFLOW=10
DB_POOL_TIMEOUT=30

# ChromaDB
CHROMA_PERSIST_DIRECTORY=./chroma_data
CHROMA_COLLECTION_PREFIX=dept_

# Gemini Embedding
GEMINI_API_KEY=your-gemini-api-key
EMBEDDING_MODEL=text-embedding-004
EMBEDDING_DIMENSION=768

# LLM (Self-hosted OpenAI-compatible)
LLM_BASE_URL=http://localhost:8080/v1
LLM_API_KEY=optional-api-key
LLM_MODEL=local-model

# Chunking
DEFAULT_CHUNK_SIZE=512
DEFAULT_CHUNK_OVERLAP=50
```

### Biến môi trường quan trọng

| Variable | Required | Default | Mô tả |
|----------|----------|---------|-------|
| `DATABASE_URL` | ✅ | - | PostgreSQL connection string |
| `GEMINI_API_KEY` | ✅ | - | Google AI API key cho embeddings |
| `DEBUG` | ❌ | `false` | Enable debug mode |
| `DEFAULT_CHUNK_SIZE` | ❌ | `512` | Số tokens mỗi chunk |
| `DEFAULT_CHUNK_OVERLAP` | ❌ | `50` | Overlap giữa các chunks |

---

## 🚀 Khởi chạy

### Development Mode

```bash
uvicorn app.main:app --reload --port 8000
```

### Production Mode

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Truy cập API

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/health

---

## 📚 API Reference

### Health & Root

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Welcome message |
| GET | `/health` | Health check |

### Departments

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/departments` | Create department |
| GET | `/api/v1/departments` | List departments (paginated) |
| GET | `/api/v1/departments/{id}` | Get department by ID |
| PATCH | `/api/v1/departments/{id}` | Update department |
| DELETE | `/api/v1/departments/{id}` | Delete department |

### Documents

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/documents` | Upload document (multipart/form-data) |
| GET | `/api/v1/documents?department_id=` | List documents |
| GET | `/api/v1/documents/{id}` | Get document details |
| GET | `/api/v1/documents/{id}/status` | Get processing status |
| GET | `/api/v1/documents/{id}/chunks` | Get document chunks |
| DELETE | `/api/v1/documents/{id}` | Delete document |

### Example: Upload Document

```bash
curl -X POST "http://localhost:8000/api/v1/documents" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@document.pdf" \
  -F "department_id=<uuid>" \
  -F "chunking_strategy=AUTO"
```

### Chunking Strategies

| Strategy | Mô tả |
|----------|-------|
| `AUTO` | Tự động chọn dựa trên file type |
| `FIXED_SIZE` | Chunk cố định theo token count |
| `RECURSIVE` | LangChain RecursiveCharacterTextSplitter |
| `DOCUMENT_BASED` | Theo cấu trúc document (headers, sections) |

---

## 📁 Cấu trúc Project

```
mandarine-rag/
├── alembic/                    # Database migrations
│   ├── versions/               # Migration files
│   └── env.py                  # Alembic config
├── app/
│   ├── core/                   # Core configurations
│   │   ├── config.py           # Pydantic Settings
│   │   ├── database.py         # SQLAlchemy engine & session
│   │   ├── dependencies.py     # FastAPI dependencies
│   │   └── exceptions.py       # Custom exceptions
│   ├── models/                 # SQLAlchemy models
│   │   ├── base.py             # Base model with UUID + timestamps
│   │   ├── enums.py            # Enum definitions
│   │   ├── department.py       # Department model
│   │   ├── document.py         # Document model
│   │   └── chunk.py            # Chunk model
│   ├── schemas/                # Pydantic schemas
│   │   ├── common.py           # Shared schemas
│   │   ├── department.py       # Department schemas
│   │   ├── document.py         # Document schemas
│   │   ├── chunk.py            # Chunk schemas
│   │   └── rag.py              # RAG query/response schemas
│   ├── services/               # Business logic
│   │   ├── department_service.py
│   │   ├── document_service.py # Upload orchestrator
│   │   ├── embedding_service.py # Gemini embeddings
│   │   └── vector_service.py   # ChromaDB operations
│   ├── routers/                # API routes
│   │   └── v1/
│   │       ├── departments.py
│   │       └── documents.py
│   ├── utils/                  # Utilities
│   │   ├── file_parser.py      # PDF, DOCX, TXT parsing
│   │   └── chunkers.py         # Text chunking with LangChain
│   └── main.py                 # FastAPI application
├── data/                       # Uploaded files storage
├── chroma_data/                # ChromaDB persistent storage
├── docs/                       # Documentation
│   └── DATABASE.md             # Database schema docs
├── .env                        # Environment variables
├── .env.example                # Example env file
├── alembic.ini                 # Alembic configuration
├── requirements.txt            # Python dependencies
└── README.md                   # This file
```

---

## 🔄 Data Flow

### Document Upload Flow

```
1. Client uploads file (PDF/DOCX/TXT/MD)
           │
           ▼
2. Validate file type & department
           │
           ▼
3. Save file to disk (data/{dept_id}/{doc_id}/{filename})
           │
           ▼
4. Parse text content with page markers [PAGE N]
           │
           ▼
5. Chunk text using LangChain RecursiveCharacterTextSplitter
           │
           ▼
6. Generate embeddings via Gemini API (batch processing)
           │
           ▼
7. Store vectors in ChromaDB (collection: dept_{uuid})
           │
           ▼
8. Save chunks to PostgreSQL with chroma_id reference
           │
           ▼
9. Update document status to EMBEDDED
           │
           ▼
10. Return DocumentResponse to client
```

### RAG Query Flow (Coming Soon)

```
1. Client sends question + department_id
           │
           ▼
2. Generate query embedding via Gemini
           │
           ▼
3. Vector search in ChromaDB (top-k similar chunks)
           │
           ▼
4. Fetch full chunk content from PostgreSQL
           │
           ▼
5. Build prompt with context + question
           │
           ▼
6. Send to LLM (self-hosted or cloud)
           │
           ▼
7. Stream response with citations
```

---

## 🗺 Roadmap

### Phase 1: Foundation ✅
- [x] Project structure & configuration
- [x] SQLAlchemy models with Alembic migrations
- [x] Document upload flow (parse → chunk → embed → index)
- [x] Department & Document CRUD APIs
- [x] ChromaDB integration with PostgreSQL sync

### Phase 2: RAG Core 🚧
- [ ] RAG `/ask` endpoint với context retrieval
- [ ] Streaming responses (SSE)
- [ ] Citation formatting
- [ ] Query caching

### Phase 3: Agentic RAG 📋
- [ ] LangGraph multi-agent orchestration
- [ ] Router agent (query classification)
- [ ] Retriever agent (smart retrieval)
- [ ] Generator agent (response synthesis)
- [ ] Validator agent (fact-checking)

### Phase 4: Production Ready 📋
- [ ] Authentication & Authorization
- [ ] Rate limiting
- [ ] Monitoring & observability
- [ ] Docker containerization
- [ ] Kubernetes deployment

---

## 📄 License

MIT License - See [LICENSE](LICENSE) for details.

---

## 👥 Contributing

Contributions are welcome! Please read our contributing guidelines before submitting PRs.

---

## 📞 Support

- **Issues**: [GitHub Issues](https://github.com/your-repo/issues)
- **Discussions**: [GitHub Discussions](https://github.com/your-repo/discussions)
