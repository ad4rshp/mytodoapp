# MyTodoApp

A full-stack Django task management web application with session authentication, per-user JSON API endpoints, and a Liquid Glass UI built with a restrained 3-color light/dark palette.

## Features

- **Task CRUD**: Create, view, edit, and delete tasks with optional due dates and automatic `complete_date` tracking.
- **Status Workflow**: Cycle tasks between `In progress`, `On hold`, and `Complete` directly from each card or via the edit modal.
- **Filtering, Search & Sorting**:
  - Custom animated dropdowns to filter by status (`All`, `In progress`, `On hold`, `Completed`) with live counts.
  - Sort by newest first, due soonest, or status.
  - Instant client-side search (`/` shortcut).
- **Progress Tracking**: Live completion summary bar (`X of Y tasks completed`) and overdue / due-today indicators.
- **Authentication & Security**:
  - Session-based sign up, sign in, and `POST`-only sign out.
  - CSRF protection enabled across all forms and API endpoints.
  - Per-user object-level authorization (`401` JSON for unauthenticated API calls, `404` for unauthorized task access).
  - XSS-safe DOM rendering (`textContent`).
- **UI & Accessibility**:
  - Frosted Liquid Glass surfaces over subtle background vector illustrations.
  - Strict 3-color light and dark themes with persistent `localStorage` preference.
  - Skeleton loading states, empty/error recovery states, 2-step delete confirmation, and keyboard shortcuts (`n` for new task, `/` for search, `Escape` to close modals).

## Tech Stack

- **Backend**: Python 3.11+, Django 5.2, SQLite
- **Frontend**: Django Templates, Tailwind CSS (CDN), Vanilla JavaScript, Custom Inline SVGs

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/ad4rshp/mytodoapp.git
cd mytodoapp
```

### 2. Create a virtual environment and install dependencies

```bash
python -m venv .venv
```

Activate the environment:
- **Windows (PowerShell)**:
  ```powershell
  .\.venv\Scripts\Activate.ps1
  ```
- **macOS / Linux**:
  ```bash
  source .venv/bin/activate
  ```

Install requirements:

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables (optional for local dev)

`mytodoapp/settings.py` reads the following environment variables with local development defaults:
- `DJANGO_SECRET_KEY`
- `DJANGO_DEBUG` (`True` by default)
- `DJANGO_ALLOWED_HOSTS` (`localhost,127.0.0.1` by default, comma-separated)

### 4. Run migrations and start the server

```bash
python manage.py migrate
python manage.py createsuperuser  # optional, for /admin/
python manage.py runserver
```

Open `http://127.0.0.1:8000/` in your browser.

## Running Tests

```bash
python manage.py check
python manage.py test
```

## Routes & API

| Path | Description |
| --- | --- |
| `/` | Task workspace (login required) |
| `/signup/` | User registration |
| `/login/` | User sign in |
| `/logout/` | User sign out (`POST` only) |
| `/api/tasks/` | `GET` list user's tasks, `POST` create task |
| `/api/tasks/<id>/` | `GET`, `PUT`, `PATCH`, `DELETE` single task |
| `/api/get-csrf-token/` | `GET` CSRF token |
| `/admin/` | Django admin interface |
