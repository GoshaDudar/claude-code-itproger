# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

FastAPI web app for managing a catalog of books ("BookShelf"). Server-rendered with Jinja2 templates (no frontend framework/build step) and SQLite via SQLAlchemy.

## Commands

Set up (first time):
```bash
python3 -m venv venv
./venv/bin/pip install -r requirements.txt
```

Run the dev server:
```bash
./venv/bin/uvicorn main:app --reload --port 8034
```
Visit `http://127.0.0.1:8034`.

There are no lint, test, or build scripts configured in this project.

## Architecture

- `main.py` — the entire FastAPI app: route handlers, form handling, and startup DB seeding all live here (not split into routers). On import, it calls `Base.metadata.create_all` and seeds three demo books if the `books` table is empty.
- `database.py` — SQLAlchemy engine/session setup targeting `sqlite:///./books.db` (file created in the working directory the app is run from). `get_db()` is the FastAPI dependency used in every route that touches the DB.
- `models.py` — single `Book` SQLAlchemy model (title, author, genre, year, rating, cover_url, description, created_at).
- `templates/` — Jinja2 templates rendered via `Jinja2Templates(directory="templates")`. `base.html` is the shared layout (topbar + footer); `index.html`, `book_detail.html`, and `book_form.html` extend it via `{% block content %}`. `book_form.html` is shared by both the "create" and "edit" flows — the template branches on whether a `book` variable was passed and posts to whatever `action` URL the route supplies.
- `static/css/style.css` — single stylesheet (CSS variables for the dark theme, no preprocessor/bundler) served via `StaticFiles` mounted at `/static`.

### Routes (all in `main.py`)

- `GET /` — list all books
- `GET /book/new`, `POST /book/new` — create form / create action
- `GET /book/{book_id}` — book detail view
- `GET /book/{book_id}/edit`, `POST /book/{book_id}/edit` — edit form / update action
- `POST /book/{book_id}/delete` — delete action

Forms use standard HTML `<form method="post">` (not JSON/AJAX), so handlers use `Form(...)` params rather than Pydantic request bodies. After mutations, handlers issue a `RedirectResponse` (303) rather than returning JSON.

### Data flow

Browser → Jinja2-rendered HTML form → `POST` (url-encoded) → FastAPI route → SQLAlchemy `Session` (via `get_db` dependency) → SQLite file `books.db`. There is no separate API/schema layer (no Pydantic response models) — routes query the `Book` ORM model directly and pass it into templates.
