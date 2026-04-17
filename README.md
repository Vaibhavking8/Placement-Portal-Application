# Placement Portal

A full-stack college placement management system built with **Flask** (backend) and **Vue.js** (frontend). It supports three roles — Admin, Company, and Student — with JWT-based authentication, Redis caching, async Celery tasks, and scheduled background jobs.

---

## Quick Start

### Pre-requisites

| Tool | Purpose |
|------|---------|
| Python 3.10+ | Backend runtime |
| Node.js 18+ | Frontend build |
| Redis | Caching + Celery broker |
| MailHog | Local email testing |

Install MailHog (captures all outgoing emails in a web UI):
```bash
# Windows (via Scoop)
scoop install mailhog

# macOS
brew install mailhog

# Or run via Docker
docker run -d -p 1025:1025 -p 8025:8025 mailhog/mailhog
```

---

### 1. Backend Setup

```bash
cd backend
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
```

Copy and configure environment variables:
```bash
# Edit backend/.env — defaults work for local dev with MailHog
```

Initialize the database and create the admin user:
```bash
python app.py        # creates DB + admin on first run, 
python seed_data.py
```

### 2. Start Services

Open separate terminals for each:

```bash
# Terminal 1 – Redis 
redis-server

# Terminal 2 – Flask backend
cd backend && python app.py

# Terminal 3 – Celery worker
cd backend && celery -A celery_app.celery worker --pool=solo --loglevel=info

# Terminal 4 – Celery Beat 
cd backend && celery -A celery_app.celery beat --loglevel=info

# Terminal 5 – MailHog 
mailhog
```

### 3. Frontend Setup

```bash
cd frontend
npm install
npm run serve
```

### 4. Access the App

| Service | URL |
|---------|-----|
| Frontend | http://localhost:8080 |
| Backend API | http://localhost:5000 |
| MailHog UI | http://localhost:8025 |

**Default admin credentials:**
- Email: `admin@placement.com`
- Password: `admin123`

---

## Architecture

### Backend (`/backend`)

| File | Purpose |
|------|---------|
| `app.py` | Flask app factory, DB init, admin seed |
| `models.py` | SQLAlchemy models (User, Admin, Company, Student, PlacementDrive, Application) |
| `routes.py` | All REST API endpoints |
| `cache.py` | Redis cache helpers (`cache_get`, `cache_set`, `cache_delete`) |
| `tasks.py` | Celery tasks (reminders, monthly report, CSV export) |
| `celery_app.py` | Celery + Beat schedule configuration |

### Frontend (`/frontend/src`)

| File | Purpose |
|------|---------|
| `App.vue` | Root component |
| `routes.js` | Vue Router configuration |
| `api.js` | Axios instance with JWT interceptor |
| `components/AppLogin.vue` | Login page |
| `components/AppRegister.vue` | Registration (student/company) |
| `components/AdminDashboard.vue` | Admin panel |
| `components/CompanyDashboard.vue` | Company panel |
| `components/StudentDashboard.vue` | Student panel |

---

## Features

### Caching (Redis)
Frequently accessed endpoints are cached with automatic invalidation:

| Cache Key | TTL | Invalidated On |
|-----------|-----|----------------|
| `admin:dashboard` | 2 min | Any approval/blacklist action |
| `admin:companies:<search>` | 1 min | Company status change |
| `admin:students:<search>` | 1 min | Student blacklist |
| `student:drives:<search>` | 5 min | Drive approve/reject/create |

### Background Jobs (Celery)

| Task | Trigger | Description |
|------|---------|-------------|
| `send_daily_reminders` | Daily (9 AM) | Google Chat webhook for upcoming deadlines |
| `generate_monthly_report` | 1st of month | HTML report emailed to admin via MailHog |
| `export_applications_csv` | User-triggered | Async CSV export, email notification on completion |

### Email (MailHog)
All emails are captured by MailHog locally. View them at http://localhost:8025.

Configure `backend/.env` for production SMTP:
```
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your@email.com
SMTP_PASSWORD=your-app-password
```

---

## API Reference

See [`openapi.yaml`](./openapi.yaml) for the full OpenAPI 3.0 specification.

Key endpoint groups:

- `POST /api/login` — authenticate, returns JWT
- `POST /api/register/student` — student self-registration
- `POST /api/register/company` — company registration (pending approval)
- `GET /api/admin/dashboard` — stats (cached)
- `GET /api/admin/companies?search=` — company list (cached)
- `GET /api/admin/students?search=` — student list (cached)
- `POST /api/admin/company/<id>/approve|reject|blacklist`
- `POST /api/admin/drive/<id>/approve|reject`
- `GET /api/student/drives?search=` — approved drives (cached)
- `POST /api/student/apply/<drive_id>` — apply to drive
- `POST /api/student/export-applications` — trigger async CSV export
- `GET /api/student/export-status/<task_id>` — poll export status
- `GET /api/student/download/<filename>` — download CSV

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Flask 3, SQLAlchemy 2, Flask-JWT-Extended |
| Database | SQLite (dev) / PostgreSQL (prod) |
| Cache / Queue | Redis |
| Background Jobs | Celery 5 + Celery Beat |
| Email | SMTP (MailHog for dev) |
| Frontend | Vue.js 2, Vue Router, Axios, Bootstrap 5 |
| Charts | Chart.js |
