# Database Documentation - Mandarine RAG

## Mục lục

- [Tổng quan](#tổng-quan)
- [Cài đặt PostgreSQL](#cài-đặt-postgresql)
- [Cấu hình kết nối](#cấu-hình-kết-nối)
- [Schema Database](#schema-database)
- [Alembic Migrations](#alembic-migrations)
- [Workflow phát triển](#workflow-phát-triển)
- [Troubleshooting](#troubleshooting)

---

## Tổng quan

### Tech Stack
- **Database**: PostgreSQL 15+
- **ORM**: SQLAlchemy 2.0 (async với asyncpg)
- **Migration**: Alembic
- **Driver runtime**: `asyncpg` (async)
- **Driver migration**: `psycopg2-binary` (sync)

### Nguyên tắc thiết kế
- PostgreSQL là **Single Source of Truth**
- Tất cả primary key dùng **UUID**
- Timestamps tự động: `created_at`, `updated_at`
- Soft delete qua status thay vì xóa thật
- Chroma vector DB là derived index, có thể rebuild từ PostgreSQL

---

## Cài đặt PostgreSQL

### Windows (Installer)
1. Download từ https://www.postgresql.org/download/windows/
2. Cài đặt với default port `5432`
3. Ghi nhớ password cho user `postgres`

### Windows (Docker)
```powershell
docker run -d `
  --name mandarine-postgres `
  -e POSTGRES_PASSWORD=123456 `
  -e POSTGRES_DB=mandarine_rag `
  -p 5432:5432 `
  postgres:15
```

### Tạo database
```sql
-- Connect với psql hoặc pgAdmin
CREATE DATABASE mandarine_rag;
```

---

## Cấu hình kết nối

### File `.env`
```env
# Format: postgresql+asyncpg://user:password@host:port/database
DATABASE_URL=postgresql+asyncpg://postgres:123456@localhost:5432/mandarine_rag
```

### Giải thích URL
| Phần | Giá trị | Mô tả |
|------|---------|-------|
| Driver | `postgresql+asyncpg` | Async driver cho runtime |
| User | `postgres` | Database user |
| Password | `123456` | Password (đổi trong production!) |
| Host | `localhost` | Database host |
| Port | `5432` | PostgreSQL default port |
| Database | `mandarine_rag` | Tên database |

> ⚠️ **Lưu ý**: Alembic tự động chuyển sang `postgresql://` (psycopg2) khi chạy migrations.

---

## Schema Database

### Entity Relationship Diagram

```
┌─────────────────┐       ┌─────────────────────────────────┐
│   departments   │       │           documents             │
├─────────────────┤       ├─────────────────────────────────┤
│ id (UUID, PK)   │◄──┐   │ id (UUID, PK)                   │
│ name (unique)   │   │   │ department_id (FK) ─────────────┘
│ description     │   │   │ file_name                       │
│ created_at      │   │   │ file_path                       │
│ updated_at      │   │   │ file_size                       │
└─────────────────┘   │   │ mime_type                       │
                      │   │ chunking_strategy (ENUM)        │
                      │   │ chunked_by (ENUM)               │
                      │   │ status (ENUM)                   │
                      │   │ error_message                   │
                      │   │ chunk_count                     │
                      │   │ created_at                      │
                      │   │ updated_at                      │
                      │   └─────────────────────────────────┘
                      │                    │
                      │                    │ 1:N
                      │                    ▼
                      │   ┌─────────────────────────────────┐
                      │   │            chunks               │
                      │   ├─────────────────────────────────┤
                      │   │ id (UUID, PK)                   │
                      │   │ document_id (FK) ───────────────┘
                      │   │ content (TEXT)                  │
                      │   │ chunk_index (INT)               │
                      │   │ token_count (INT)               │
                      │   │ chroma_id (unique)              │
                      │   │ chunk_metadata (JSONB)          │
                      │   │ created_at                      │
                      │   │ updated_at                      │
                      │   └─────────────────────────────────┘
```

### Tables Chi tiết

#### `departments`
| Column | Type | Constraints | Mô tả |
|--------|------|-------------|-------|
| id | UUID | PK, default uuid4 | Primary key |
| name | VARCHAR(255) | UNIQUE, NOT NULL, INDEX | Tên department |
| description | TEXT | NULL | Mô tả |
| created_at | TIMESTAMPTZ | NOT NULL, default now() | Thời điểm tạo |
| updated_at | TIMESTAMPTZ | NOT NULL, auto-update | Thời điểm cập nhật |

#### `documents`
| Column | Type | Constraints | Mô tả |
|--------|------|-------------|-------|
| id | UUID | PK | Primary key |
| department_id | UUID | FK → departments.id, INDEX | Thuộc department nào |
| file_name | VARCHAR(255) | NOT NULL | Tên file gốc |
| file_path | VARCHAR(1024) | NOT NULL | Đường dẫn lưu trữ |
| file_size | BIGINT | NOT NULL | Kích thước (bytes) |
| mime_type | VARCHAR(127) | NOT NULL | MIME type |
| chunking_strategy | ENUM | NOT NULL | User's intent |
| chunked_by | ENUM | NULL | Actual execution |
| status | ENUM | NOT NULL, INDEX | Trạng thái xử lý |
| error_message | TEXT | NULL | Thông báo lỗi nếu có |
| chunk_count | INT | NOT NULL, default 0 | Số chunks đã tạo |
| created_at | TIMESTAMPTZ | NOT NULL | Thời điểm tạo |
| updated_at | TIMESTAMPTZ | NOT NULL | Thời điểm cập nhật |

#### `chunks`
| Column | Type | Constraints | Mô tả |
|--------|------|-------------|-------|
| id | UUID | PK | Primary key |
| document_id | UUID | FK → documents.id, INDEX | Thuộc document nào |
| content | TEXT | NOT NULL | Nội dung chunk |
| chunk_index | INT | NOT NULL | Thứ tự trong document (0-based) |
| token_count | INT | NOT NULL | Số tokens |
| chroma_id | VARCHAR(255) | UNIQUE, INDEX | ID trong Chroma vector DB |
| chunk_metadata | JSONB | NOT NULL | Metadata linh hoạt |
| created_at | TIMESTAMPTZ | NOT NULL | Thời điểm tạo |
| updated_at | TIMESTAMPTZ | NOT NULL | Thời điểm cập nhật |

### Enums

#### `chunking_strategy_enum` (User Intent)
| Value | Mô tả |
|-------|-------|
| `AUTO` | Hệ thống tự chọn strategy phù hợp |
| `FIXED_SIZE` | Chia theo kích thước cố định |
| `RECURSIVE` | Recursive text splitter (future) |
| `DOCUMENT_BASED` | Theo cấu trúc document (future) |

#### `chunked_by_enum` (Execution)
| Value | Mô tả |
|-------|-------|
| `FIXED_SIZE` | Đã chia theo kích thước cố định |
| `RECURSIVE` | Đã dùng recursive splitter |
| `DOCUMENT_BASED` | Đã chia theo cấu trúc |

> **Tại sao cần cả hai?**
> - `chunking_strategy`: User muốn gì
> - `chunked_by`: Hệ thống thực sự làm gì
> - Hiện tại: `AUTO` → `FIXED_SIZE` (fallback)

#### `document_status_enum`
| Value | Mô tả |
|-------|-------|
| `PENDING` | Vừa upload, chờ xử lý |
| `PROCESSING` | Đang chunk và embed |
| `EMBEDDED` | Hoàn thành, đã index vào Chroma |
| `FAILED` | Xử lý thất bại |
| `DELETED` | Đã xóa (soft delete) |

### chunk_metadata (JSONB) Structure
```json
{
  "file_name": "report.pdf",
  "page": 5,
  "section": "Introduction",
  "department_id": "uuid-string",
  "document_id": "uuid-string",
  "start_char": 1000,
  "end_char": 1500
}
```

---

## Alembic Migrations

### Cấu trúc thư mục
```
mandarine-rag/
├── alembic.ini              # Config chính
└── alembic/
    ├── env.py               # Environment setup
    ├── script.py.mako       # Template cho migration files
    └── versions/            # Migration files
        └── 20251231_171146_initial_schema.py
```

### Commands thường dùng

#### Xem trạng thái hiện tại
```powershell
# Revision hiện tại
.\.venv\Scripts\alembic.exe current

# Lịch sử migrations
.\.venv\Scripts\alembic.exe history

# Chi tiết một revision
.\.venv\Scripts\alembic.exe show <revision_id>
```

#### Tạo migration mới
```powershell
# Tự động detect từ model changes (RECOMMENDED)
.\.venv\Scripts\alembic.exe revision --autogenerate -m "add_user_table"

# Tạo migration trống (manual)
.\.venv\Scripts\alembic.exe revision -m "custom_migration"
```

#### Apply migrations
```powershell
# Apply tất cả pending migrations
.\.venv\Scripts\alembic.exe upgrade head

# Apply 1 migration tiếp theo
.\.venv\Scripts\alembic.exe upgrade +1

# Apply đến revision cụ thể
.\.venv\Scripts\alembic.exe upgrade <revision_id>
```

#### Rollback migrations
```powershell
# Rollback 1 migration
.\.venv\Scripts\alembic.exe downgrade -1

# Rollback về base (xóa tất cả)
.\.venv\Scripts\alembic.exe downgrade base

# Rollback về revision cụ thể
.\.venv\Scripts\alembic.exe downgrade <revision_id>
```

#### Xem SQL sẽ chạy (dry run)
```powershell
# Xem SQL của upgrade
.\.venv\Scripts\alembic.exe upgrade head --sql

# Xem SQL của downgrade
.\.venv\Scripts\alembic.exe downgrade -1 --sql
```

---

## Workflow phát triển

### Khi thêm/sửa model

```powershell
# 1. Sửa file trong app/models/
# Ví dụ: thêm field "priority" vào Document

# 2. Tạo migration
.\.venv\Scripts\alembic.exe revision --autogenerate -m "add_priority_to_documents"

# 3. Review file migration mới trong alembic/versions/
# QUAN TRỌNG: Kiểm tra xem Alembic detect đúng không

# 4. Apply migration
.\.venv\Scripts\alembic.exe upgrade head

# 5. Test
.\.venv\Scripts\python.exe -c "from app.models import Document; print('OK')"
```

### Khi clone project mới

```powershell
# 1. Tạo virtual environment
py -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Copy và cấu hình .env
Copy-Item .env.example .env
# Sửa DATABASE_URL trong .env

# 4. Tạo database (nếu chưa có)
# Dùng psql hoặc pgAdmin: CREATE DATABASE mandarine_rag;

# 5. Apply tất cả migrations
.\.venv\Scripts\alembic.exe upgrade head
```

### Khi pull code có migration mới

```powershell
# 1. Pull code
git pull origin main

# 2. Check có migration mới không
.\.venv\Scripts\alembic.exe current
.\.venv\Scripts\alembic.exe history

# 3. Apply migrations mới
.\.venv\Scripts\alembic.exe upgrade head
```

---

## Troubleshooting

### Lỗi "Target database is not up to date"

```powershell
# Nguyên nhân: Database chưa apply hết migrations
# Giải pháp:
.\.venv\Scripts\alembic.exe upgrade head
```

### Lỗi "Can't locate revision"

```powershell
# Nguyên nhân: Database có revision không tồn tại trong code
# Giải pháp 1: Stamp lại revision
.\.venv\Scripts\alembic.exe stamp head

# Giải pháp 2: Reset hoàn toàn (CẢNH BÁO: MẤT DATA)
.\.venv\Scripts\alembic.exe downgrade base
.\.venv\Scripts\alembic.exe upgrade head
```

### Lỗi "Enum already exists"

```powershell
# Nguyên nhân: Alembic không tự drop enum khi downgrade
# Giải pháp: Thêm vào downgrade() của migration
op.execute("DROP TYPE IF EXISTS enum_name CASCADE")
```

### Lỗi "Relation already exists"

```powershell
# Nguyên nhân: Table đã tồn tại, migration chạy lại
# Giải pháp: Kiểm tra alembic_version table
SELECT * FROM alembic_version;

# Nếu cần reset
TRUNCATE alembic_version;
-- Sau đó stamp lại
.\.venv\Scripts\alembic.exe stamp head
```

### Reset database hoàn toàn

```powershell
# CẢNH BÁO: XÓA TẤT CẢ DATA

# Cách 1: Qua Alembic
.\.venv\Scripts\alembic.exe downgrade base

# Cách 2: Drop và tạo lại database
# Trong psql:
DROP DATABASE mandarine_rag;
CREATE DATABASE mandarine_rag;

# Sau đó:
.\.venv\Scripts\alembic.exe upgrade head
```

### Kiểm tra kết nối database

```powershell
.\.venv\Scripts\python.exe -c "
from app.core.config import get_settings
settings = get_settings()
print('Database URL:', settings.sync_database_url)

from sqlalchemy import create_engine, text
engine = create_engine(settings.sync_database_url)
with engine.connect() as conn:
    result = conn.execute(text('SELECT version()'))
    print('PostgreSQL:', result.fetchone()[0])
"
```

---

## Best Practices

### DO ✅
- Luôn review migration file trước khi apply
- Commit migration files vào git
- Test downgrade() hoạt động đúng
- Dùng `--autogenerate` thay vì viết tay
- Đặt tên migration có ý nghĩa

### DON'T ❌
- Sửa migration đã apply vào production
- Xóa migration files đã commit
- Dùng `stamp` trong production (trừ emergency)
- Bỏ qua review migration files
- Merge branch có conflict migrations

---

## Liên hệ

Nếu gặp vấn đề với database:
1. Check troubleshooting section trên
2. Xem logs: `alembic.exe upgrade head --verbose`
3. Liên hệ team backend
