from contextlib import asynccontextmanager

import psycopg
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel

from config import get_settings


def connect():
    return psycopg.connect(**get_settings().connection_kwargs)


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.version = get_settings().app_version
    with connect() as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS messages ("
            "id SERIAL PRIMARY KEY, author TEXT, text TEXT)"
        )
    yield


app = FastAPI(lifespan=lifespan)


@app.middleware("http")
async def version_header(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-App-Version"] = get_settings().app_version
    return response


class Message(BaseModel):
    author: str
    text: str


@app.get("/")
def index():
    return {"message": get_settings().greeting}


@app.get("/health")
def health():
    try:
        with connect() as conn:
            conn.execute("SELECT 1")
    except psycopg.Error:
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    return {"status": "ok", "version": get_settings().app_version}


@app.get("/messages")
def list_messages():
    with connect() as conn:
        rows = conn.execute(
            "SELECT author, text FROM messages ORDER BY id DESC"
        ).fetchall()
    return [{"author": author, "text": text} for author, text in rows]


@app.post("/messages")
def add_message(message: Message):
    with connect() as conn:
        conn.execute(
            "INSERT INTO messages (author, text) VALUES (%s, %s)",
            (message.author, message.text),
        )
    return {"ok": True}
