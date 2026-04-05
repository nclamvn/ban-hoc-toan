# Bạn Học Toán 📚

AI Tutoring Chatbot giúp học sinh cấp 3 hiểu Toán (không phải chép Toán).

## Tech Stack

- **Frontend:** Next.js 14 + React 18 + Tailwind CSS + TypeScript
- **Backend:** FastAPI (Python 3.11) + SQLAlchemy async + Alembic
- **Database:** PostgreSQL 15
- **AI:** Claude API (Anthropic) — Sonnet 4
- **Orchestration:** Docker Compose

---

## Quick Start (Development)

```bash
# 1. Copy env template
cp .env.example .env

# 2. (Optional) Thêm ANTHROPIC_API_KEY thật vào .env
#    Hoặc để MOCK_AI=true (default) để test mà không cần key

# 3. Start all services
docker compose up --build

# 4. (Lần đầu) Migrate database
docker compose exec backend alembic upgrade head

# 5. (Lần đầu) Seed demo data
docker compose exec backend python -m app.seed

# 6. Open browser
# Frontend:  http://localhost:3000
# API docs:  http://localhost:8000/docs
```

### Demo Credentials

- **Giáo viên:** `huong@demo.com` / `demo123`
- **Học sinh:** Mã lớp `ABC123`, nhập tên bất kỳ

---

## Production Deploy

```bash
# 1. Setup env
cp .env.example .env

# 2. Generate SECRET_KEY (32 random bytes)
python -c "import secrets; print(secrets.token_hex(32))"
# → Paste kết quả vào SECRET_KEY trong .env

# 3. Sửa .env:
#    - SECRET_KEY: random key vừa generate
#    - ANTHROPIC_API_KEY: API key thật
#    - MOCK_AI=false
#    - CORS_ORIGINS: domain production
#    - NEXT_PUBLIC_API_URL: URL backend production

# 4. Build + start production
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build

# 5. Migrate + seed (lần đầu)
docker compose exec backend alembic upgrade head
docker compose exec backend python -m app.seed
```

### Production Checklist

- [ ] `SECRET_KEY` đã đổi thành random 32-byte string
- [ ] `ANTHROPIC_API_KEY` đã set, `MOCK_AI=false`
- [ ] `CORS_ORIGINS` chỉ chứa domain production
- [ ] HTTPS enabled (clipboard copy cần secure context)
- [ ] Database backup schedule
- [ ] Monitoring + logs

---

## Testing

```bash
# Run all tests (MOCK_AI=true, no external API calls)
docker compose exec backend pytest

# Run E2E flow test
docker compose exec backend pytest tests/test_e2e_flow.py -v

# Run specific test
docker compose exec backend pytest tests/test_scaffolding.py::test_complete_all_steps -v
```

---

## Project Structure

```
ban-hoc-toan/
├── docker-compose.yml         # Dev config
├── docker-compose.prod.yml    # Production overrides
├── .env.example               # Env template
│
├── frontend/                  # Next.js 14 App Router
│   ├── src/app/              # Pages (student, teacher, chat)
│   ├── src/components/       # Reusable UI components
│   └── src/lib/              # api, auth, format, timeago
│
├── backend/                   # FastAPI
│   ├── app/
│   │   ├── models/           # SQLAlchemy models
│   │   ├── routers/          # API endpoints
│   │   ├── schemas/          # Pydantic schemas
│   │   ├── services/         # Business logic (scaffolding, AI)
│   │   ├── core/             # security, deps
│   │   ├── main.py           # FastAPI app
│   │   └── seed.py           # Demo data
│   ├── alembic/              # DB migrations
│   └── tests/                # pytest
│
└── database/
    └── init.sql
```

---

## Key Features

- ✅ GV đăng ký / đăng nhập (JWT)
- ✅ HS join lớp bằng mã 6 ký tự (không cần password)
- ✅ GV tạo lớp / bài giao / câu hỏi
- ✅ AI generate bài tập PT bậc hai (via Claude API)
- ✅ Scaffolding Engine: bot gợi ý 3 mức theo blueprint, KHÔNG cho đáp án
- ✅ Chat UI mobile-first cho HS
- ✅ Escalation system: HS kẹt 3 hints → báo GV
- ✅ GV dashboard: xem HS kẹt, mở lại bài cho HS
- ✅ MOCK_AI mode: test / demo không cần API key
