# BookShelf

FastAPI web app for managing a catalog of books. Server-rendered with Jinja2 templates (no frontend framework/build step) and SQLite via SQLAlchemy.

## Setup

```bash
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
```

## Run

```bash
./venv/bin/uvicorn main:app --reload --port 8034
```

Visit `http://127.0.0.1:8034`.

## Architecture

- `main.py` — FastAPI app: route handlers, form handling, and startup DB seeding.
- `database.py` — SQLAlchemy engine/session setup targeting `sqlite:///./books.db`.
- `models.py` — `Book` SQLAlchemy model (title, author, genre, year, rating, cover_url, description, created_at).
- `templates/` — Jinja2 templates (`base.html` layout, `index.html`, `book_detail.html`, `book_form.html`).
- `static/css/style.css` — stylesheet for the dark theme.

### Routes

- `GET /` — list all books
- `GET /book/new`, `POST /book/new` — create form / create action
- `GET /book/{book_id}` — book detail view
- `GET /book/{book_id}/edit`, `POST /book/{book_id}/edit` — edit form / update action
- `POST /book/{book_id}/delete` — delete action
