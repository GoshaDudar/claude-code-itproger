import os

import bcrypt
from fastapi import FastAPI, Request, Depends, Form
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from starlette.middleware.sessions import SessionMiddleware
from typing import Optional

from database import Base, engine, get_db
from models import Book, User

Base.metadata.create_all(bind=engine)

MIN_PASSWORD_LENGTH = 6

app = FastAPI(title="BookShelf")

app.add_middleware(
    SessionMiddleware,
    secret_key=os.environ.get("SECRET_KEY", "dev-secret-change-me"),
)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode(), password_hash.encode())


def get_current_user(request: Request, db: Session) -> Optional[User]:
    user_id = request.session.get("user_id")
    if user_id is None:
        return None
    return db.query(User).filter(User.id == user_id).first()


def render(request: Request, db: Session, template: str, **context):
    return templates.TemplateResponse(
        template, {"request": request, "user": get_current_user(request, db), **context}
    )


def seed_if_empty(db: Session):
    if db.query(Book).count() == 0:
        demo_books = [
            Book(
                title="Мастер и Маргарита",
                author="Михаил Булгаков",
                genre="Магический реализм",
                year=1967,
                rating=4.8,
                cover_url="",
                description="Роман о визите дьявола в атеистическую Москву, "
                "переплетённый с историей Понтия Пилата и Иешуа.",
            ),
            Book(
                title="1984",
                author="Джордж Оруэлл",
                genre="Антиутопия",
                year=1949,
                rating=4.7,
                cover_url="",
                description="Классическая антиутопия о тоталитарном обществе "
                "под властью Большого Брата.",
            ),
            Book(
                title="Тонкое искусство пофигизма",
                author="Марк Мэнсон",
                genre="Нон-фикшн",
                year=2016,
                rating=4.3,
                cover_url="",
                description="Книга о том, как перестать гнаться за позитивом "
                "и научиться выбирать свои битвы.",
            ),
        ]
        db.add_all(demo_books)
        db.commit()


_db = next(get_db())
seed_if_empty(_db)
_db.close()


@app.get("/")
def index(request: Request, db: Session = Depends(get_db)):
    books = db.query(Book).order_by(Book.created_at.desc()).all()
    return render(request, db, "index.html", books=books)


@app.get("/about")
def about(request: Request, db: Session = Depends(get_db)):
    return render(request, db, "about.html")


@app.get("/book/new")
def new_book_form(request: Request, db: Session = Depends(get_db)):
    if get_current_user(request, db) is None:
        return RedirectResponse(url="/login", status_code=303)
    return render(request, db, "book_form.html", book=None, action="/book/new")


@app.post("/book/new")
def create_book(
    request: Request,
    title: str = Form(...),
    author: str = Form(...),
    genre: str = Form(""),
    year: Optional[int] = Form(None),
    rating: Optional[float] = Form(None),
    cover_url: str = Form(""),
    description: str = Form(""),
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)
    if user is None:
        return RedirectResponse(url="/login", status_code=303)

    book = Book(
        title=title,
        author=author,
        genre=genre,
        year=year,
        rating=rating,
        cover_url=cover_url,
        description=description,
        owner_id=user.id,
    )
    db.add(book)
    db.commit()
    db.refresh(book)
    return RedirectResponse(url=f"/book/{book.id}", status_code=303)


@app.get("/book/{book_id}")
def view_book(book_id: int, request: Request, db: Session = Depends(get_db)):
    book = db.query(Book).filter(Book.id == book_id).first()
    if book is None:
        return RedirectResponse(url="/", status_code=303)
    return render(request, db, "book_detail.html", book=book)


@app.get("/book/{book_id}/edit")
def edit_book_form(book_id: int, request: Request, db: Session = Depends(get_db)):
    book = db.query(Book).filter(Book.id == book_id).first()
    if book is None:
        return RedirectResponse(url="/", status_code=303)
    return render(request, db, "book_form.html", book=book, action=f"/book/{book_id}/edit")


@app.post("/book/{book_id}/edit")
def update_book(
    book_id: int,
    title: str = Form(...),
    author: str = Form(...),
    genre: str = Form(""),
    year: Optional[int] = Form(None),
    rating: Optional[float] = Form(None),
    cover_url: str = Form(""),
    description: str = Form(""),
    db: Session = Depends(get_db),
):
    book = db.query(Book).filter(Book.id == book_id).first()
    if book is None:
        return RedirectResponse(url="/", status_code=303)
    book.title = title
    book.author = author
    book.genre = genre
    book.year = year
    book.rating = rating
    book.cover_url = cover_url
    book.description = description
    db.commit()
    return RedirectResponse(url=f"/book/{book_id}", status_code=303)


@app.post("/book/{book_id}/delete")
def delete_book(book_id: int, db: Session = Depends(get_db)):
    book = db.query(Book).filter(Book.id == book_id).first()
    if book is not None:
        db.delete(book)
        db.commit()
    return RedirectResponse(url="/", status_code=303)


@app.get("/register")
def register_form(request: Request, db: Session = Depends(get_db)):
    return render(request, db, "register.html", error=None, email="")


@app.post("/register")
def register(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    email = email.strip().lower()

    if len(password) < MIN_PASSWORD_LENGTH:
        return render(
            request,
            db,
            "register.html",
            error=f"Пароль слишком короткий (минимум {MIN_PASSWORD_LENGTH} символов).",
            email=email,
        )

    if db.query(User).filter(User.email == email).first() is not None:
        return render(
            request,
            db,
            "register.html",
            error="Этот email уже зарегистрирован.",
            email=email,
        )

    user = User(email=email, password_hash=hash_password(password))
    db.add(user)
    db.commit()
    db.refresh(user)
    request.session["user_id"] = user.id
    return RedirectResponse(url="/account", status_code=303)


@app.get("/login")
def login_form(request: Request, db: Session = Depends(get_db)):
    return render(request, db, "login.html", error=None, email="")


@app.post("/login")
def login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    email = email.strip().lower()
    user = db.query(User).filter(User.email == email).first()

    if user is None or not verify_password(password, user.password_hash):
        return render(
            request,
            db,
            "login.html",
            error="Неверный email или пароль.",
            email=email,
        )

    request.session["user_id"] = user.id
    return RedirectResponse(url="/account", status_code=303)


@app.post("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/", status_code=303)


@app.get("/account")
def account(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if user is None:
        return RedirectResponse(url="/login", status_code=303)

    error = None
    success = None
    email_error = request.query_params.get("email_error")
    if email_error == "duplicate":
        error = "Этот email уже используется другим пользователем."
    elif request.query_params.get("email_ok"):
        success = "Email успешно изменён."

    return render(request, db, "account.html", error=error, success=success)


@app.post("/account/email")
def change_email(
    request: Request,
    new_email: str = Form(...),
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)
    if user is None:
        return RedirectResponse(url="/login", status_code=303)

    new_email = new_email.strip().lower()
    duplicate = (
        db.query(User)
        .filter(User.email == new_email, User.id != user.id)
        .first()
    )
    if duplicate is not None:
        return RedirectResponse(url="/account?email_error=duplicate", status_code=303)

    user.email = new_email
    db.commit()
    return RedirectResponse(url="/account?email_ok=1", status_code=303)
