# ✅ NoteDown — Full-Stack Task Manager

**NoteDown** is a production-ready, responsive full-stack task manager built with **Django 6, PostgreSQL, HTML5, CSS3, Vanilla JavaScript, and Bootstrap 5.3** following the Django MVT (Model–View–Template) architecture.

> *Previously built as a decoupled PERN (PostgreSQL, Express, React, Node) note-taking app, NoteDown was converted into a unified, server-rendered Django MVT monolith for stronger default security, lower architectural complexity, faster first paint, and richer task-management features.*

---

## ✨ Features

### Task Management
- **KPI Dashboard** with live aggregated counters (`Total`, `In Progress`, `Completed`, `Overdue`) and an overall completion progress bar.
- **Responsive 3-Column Kanban Board** (`/board/`) with **HTML5 drag-and-drop** status updates backed by AJAX/CSRF requests, plus one-click move menus for touch devices.
- **Full Task CRUD** with title, rich notes/description, status (`To Do`, `In Progress`, `Completed`), priority (`Low`, `Medium`, `High`, `Urgent`), optional due date, and color-coded category.
- **Instant Completion Toggle** via AJAX directly from task cards (updates badge, strikethrough, overdue state, and KPI stats without reloading the page).
- **Smart Search, Filtering & Sorting** — search titles/descriptions, filter by status, priority, category, or due status (`overdue`, `today`, `upcoming`), sort by newest, due date, priority, updated time, or title, with query-preserving pagination.
- **Color-Coded Categories** with per-user case-insensitive uniqueness and safe deletion (tasks remain intact without a category).
- **Bulk Clear Completed** action with Bootstrap confirmation modal.

### Authentication & Security
- **Email-first Authentication** — register with full name + email, sign in with email (case-insensitive) or username, and choose *Keep me signed in*.
- **Profile & Security Settings** — edit account details and change password without dropping the active session.
- **Session & CSRF Hardening** — `HttpOnly`, `SameSite=Lax` cookies, CSRF tokens on every form and `fetch` call, `POST`-only state-changing actions, open-redirect protection on `next` URLs, and production HTTPS/HSTS flags when `DEBUG=False`.
- **Strict Per-User Isolation** — every query and mutation is scoped to `request.user`.
- **Django Admin** customized for managing users, categories, and tasks.

### User Experience
- **Light & Dark Mode** toggle persisted in `localStorage` and applied before first paint (no theme flash).
- **Fully Responsive** across desktop, tablet, and mobile viewports.
- **Custom Error Pages** (`403`, `404`, `500`), live description character counter, password visibility toggles, reusable delete confirmation modal, and toast notifications.

---

## 🏗️ Project Structure

```text
notedown/                   # Django project settings, URLs, WSGI/ASGI, /health/ endpoint
accounts/                   # Authentication, email backend, forms, profile & security views
tasks/                      # Category & Task models, services, forms, CRUD, board & AJAX views
templates/
├── base.html               # Master responsive layout with navbar, theme toggle & messages
├── accounts/               # Split-screen auth pages & profile management
├── tasks/                  # Dashboard, Kanban board, forms, detail, categories & partials
└── 403.html, 404.html, 500.html
static/
├── css/style.css           # Custom design system built on Bootstrap 5.3
├── js/app.js               # Theme switcher, AJAX toggles, Kanban drag-and-drop, modals, toasts
└── favicon.svg
manage.py
requirements.txt
Procfile
build.sh
.env.example
```

---

## 🚀 Local Setup

### Prerequisites
- **Python 3.12+** (tested on Python 3.14)
- **PostgreSQL 14+** (tested on PostgreSQL 18)

### 1. Clone & Create a Virtual Environment

```bash
git clone <your-repo-url>
cd note-down
python -m venv .venv
```

Activate the virtual environment:
- **Windows (PowerShell):** `.\.venv\Scripts\Activate.ps1`
- **macOS / Linux:** `source .venv/bin/activate`

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Copy `.env.example` to `.env` and fill in your PostgreSQL connection string and secret key:

```bash
cp .env.example .env
```

Generate a strong `SECRET_KEY`:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Create your PostgreSQL database:

```sql
CREATE DATABASE notedown_db;
```

### 4. Apply Migrations & Run the Server

```bash
python manage.py migrate
python manage.py createsuperuser   # optional, for /admin/
python manage.py runserver
```

Open `http://127.0.0.1:8000/` in your browser.

---

## 🧪 Running Tests

```bash
python manage.py test
```

The test suite covers registration, duplicate email protection, case-insensitive email login, `POST`-only logout, open-redirect prevention, profile/password updates, strict cross-user isolation, full Task CRUD, search/filtering, overdue metrics, AJAX completion toggles, Kanban JSON status updates, category uniqueness, and the `/health/` readiness probe.

---

## 🚢 Deployment Notes

Includes `Procfile` and `build.sh` for one-step deployment (e.g. Render, Railway, Fly.io) using **Gunicorn** and **WhiteNoise**:

- **Build command:** `./build.sh` (installs requirements, runs `collectstatic`, runs `migrate`)
- **Start command:** `gunicorn notedown.wsgi:application --log-file -`
- **Health check path:** `/health/`
- **Required production environment variables:**
  - `SECRET_KEY` – long random string
  - `DEBUG=False`
  - `DATABASE_URL` – managed PostgreSQL connection URL
  - `ALLOWED_HOSTS` – comma-separated domain(s)
  - `CSRF_TRUSTED_ORIGINS` – comma-separated `https://...` origin(s)
  - `SECURE_SSL_REDIRECT=True` (behind HTTPS)
  - `DB_SSL_REQUIRE=True` (for cloud Postgres providers that require TLS)

---

## 📄 License

MIT License
