"""
Advanced Python Engineering — Task Management API
A compact, single-file FastAPI + SQLite portfolio project.

Install:
    python -m pip install fastapi uvicorn

Run:
    uvicorn advanced_python_engineering:app --reload

Interactive API documentation:
    http://127.0.0.1:8000/docs
"""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Iterator

from fastapi import FastAPI, HTTPException, Query, Response, status
from pydantic import BaseModel, ConfigDict, Field


DATABASE_PATH = Path(os.getenv("TASKS_DB_PATH", "tasks.db"))


class TaskStatus(str, Enum):
    OPEN = "open"
    COMPLETED = "completed"


class TaskCreate(BaseModel):
    title: str = Field(min_length=3, max_length=120)
    description: str = Field(default="", max_length=2_000)


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    status: TaskStatus
    created_at: datetime
    completed_at: datetime | None = None


class TaskRepository:
    """SQLite persistence layer; SQL values are always parameterized."""

    def __init__(self, database_path: Path = DATABASE_PATH) -> None:
        self.database_path = database_path
        self.initialize()

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def initialize(self) -> None:
        with self.connection() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL DEFAULT '',
                    status TEXT NOT NULL CHECK(status IN ('open', 'completed')),
                    created_at TEXT NOT NULL,
                    completed_at TEXT
                )
                """
            )

    @staticmethod
    def serialize(row: sqlite3.Row) -> dict:
        return {
            "id": row["id"],
            "title": row["title"],
            "description": row["description"],
            "status": row["status"],
            "created_at": datetime.fromisoformat(row["created_at"]),
            "completed_at": (
                datetime.fromisoformat(row["completed_at"])
                if row["completed_at"] else None
            ),
        }

    def create(self, payload: TaskCreate) -> dict:
        now = datetime.now(timezone.utc).isoformat()
        with self.connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO tasks (title, description, status, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (payload.title, payload.description, TaskStatus.OPEN.value, now),
            )
            row = connection.execute(
                "SELECT * FROM tasks WHERE id = ?", (cursor.lastrowid,)
            ).fetchone()
        return self.serialize(row)

    def get(self, task_id: int) -> dict:
        with self.connection() as connection:
            row = connection.execute(
                "SELECT * FROM tasks WHERE id = ?", (task_id,)
            ).fetchone()
        if row is None:
            raise KeyError(task_id)
        return self.serialize(row)

    def list(self, task_status: TaskStatus | None = None) -> list[dict]:
        query = "SELECT * FROM tasks"
        parameters: tuple[str, ...] = ()
        if task_status is not None:
            query += " WHERE status = ?"
            parameters = (task_status.value,)
        query += " ORDER BY id DESC"
        with self.connection() as connection:
            rows = connection.execute(query, parameters).fetchall()
        return [self.serialize(row) for row in rows]

    def complete(self, task_id: int) -> dict:
        now = datetime.now(timezone.utc).isoformat()
        with self.connection() as connection:
            cursor = connection.execute(
                """
                UPDATE tasks
                SET status = ?, completed_at = ?
                WHERE id = ?
                """,
                (TaskStatus.COMPLETED.value, now, task_id),
            )
            if cursor.rowcount == 0:
                raise KeyError(task_id)
        return self.get(task_id)

    def delete(self, task_id: int) -> None:
        with self.connection() as connection:
            cursor = connection.execute(
                "DELETE FROM tasks WHERE id = ?", (task_id,)
            )
            if cursor.rowcount == 0:
                raise KeyError(task_id)


def create_app(repository: TaskRepository | None = None) -> FastAPI:
    """Application factory allows isolated repositories in automated tests."""
    repo = repository or TaskRepository()
    application = FastAPI(
        title="Advanced Python Engineering API",
        version="1.0.0",
        description=(
            "A task-management REST API demonstrating Python, FastAPI, "
            "SQLite persistence, validation, and automated-test-friendly design."
        ),
    )

    @application.get("/health", tags=["Operations"])
    def health_check() -> dict[str, str]:
        return {"status": "ok"}

    @application.post(
        "/tasks",
        response_model=TaskRead,
        status_code=status.HTTP_201_CREATED,
        tags=["Tasks"],
    )
    def create_task(payload: TaskCreate) -> dict:
        return repo.create(payload)

    @application.get("/tasks", response_model=list[TaskRead], tags=["Tasks"])
    def list_tasks(
        task_status: TaskStatus | None = Query(default=None, alias="status"),
    ) -> list[dict]:
        return repo.list(task_status)

    @application.get("/tasks/{task_id}", response_model=TaskRead, tags=["Tasks"])
    def get_task(task_id: int) -> dict:
        try:
            return repo.get(task_id)
        except KeyError as error:
            raise HTTPException(status_code=404, detail="Task not found") from error

    @application.post(
        "/tasks/{task_id}/complete",
        response_model=TaskRead,
        tags=["Tasks"],
    )
    def complete_task(task_id: int) -> dict:
        try:
            return repo.complete(task_id)
        except KeyError as error:
            raise HTTPException(status_code=404, detail="Task not found") from error

    @application.delete(
        "/tasks/{task_id}",
        status_code=status.HTTP_204_NO_CONTENT,
        tags=["Tasks"],
    )
    def delete_task(task_id: int) -> Response:
        try:
            repo.delete(task_id)
        except KeyError as error:
            raise HTTPException(status_code=404, detail="Task not found") from error
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    return application


app = create_app()
