"""Optional local multi-user API (FastAPI) sharing the same SQLite DB."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parents[1]
DESKTOP = ROOT / "desktop"
sys.path.insert(0, str(DESKTOP))

from app.database import Database
from app.utils.config import DB_PATH

db = Database(str(DB_PATH))
app = FastAPI(title="AMS Local API", version="11.4")


class LoginIn(BaseModel):
    username: str
    password: str


@app.get("/health")
def health():
    return {"ok": True, "db": str(DB_PATH)}


@app.post("/login")
def login(body: LoginIn):
    user = db.authenticate(body.username, body.password)
    if user and user.get("_locked"):
        raise HTTPException(status_code=403, detail="Account locked")
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return {
        "username": user["username"],
        "full_name": user["full_name"],
        "role": user["role"],
        "department_id": user.get("department_id"),
    }


@app.get("/classes")
def classes():
    return db.list_classes()


@app.get("/students")
def students(class_id: int | None = None, q: str = ""):
    return db.list_students(class_id=class_id, query=q)


@app.get("/attendance")
def attendance(class_id: int | None = None, q: str = ""):
    return db.list_attendance(class_id=class_id, query=q)


@app.get("/stats")
def stats():
    return db.dashboard_stats()
