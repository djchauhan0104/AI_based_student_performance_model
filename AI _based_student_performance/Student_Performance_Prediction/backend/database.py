"""Persistence for local SQLite development and hosted PostgreSQL."""

import hashlib
import os
import time
from pathlib import Path
from typing import Any

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine

from models import metadata

DATABASE_PATH = Path(__file__).resolve().parent / "student_performance.db"
SESSION_LIFETIME_SECONDS = 7 * 24 * 60 * 60


def build_engine() -> Engine:
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        if os.environ.get("RENDER"):
            raise RuntimeError(
                "DATABASE_URL is required on Render. Configure a managed PostgreSQL database "
                "before deploying so app data is not lost on restart."
            )
        database_url = f"sqlite:///{DATABASE_PATH.as_posix()}"
    elif database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql+psycopg://", 1)
    elif database_url.startswith("postgresql://"):
        database_url = database_url.replace("postgresql://", "postgresql+psycopg://", 1)

    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite:") else {}
    return create_engine(database_url, pool_pre_ping=True, connect_args=connect_args)


engine = build_engine()


def initialize_database() -> None:
    metadata.create_all(engine)

    session_columns = {
        column["name"] for column in inspect(engine).get_columns("sessions")
    }
    if "token_hash" not in session_columns:
        with engine.begin() as connection:
            connection.execute(text("DROP TABLE sessions"))
        metadata.create_all(engine)
        session_columns = {
            column["name"] for column in inspect(engine).get_columns("sessions")
        }
    if "expires_at" not in session_columns:
        with engine.begin() as connection:
            connection.execute(
                text("ALTER TABLE sessions ADD COLUMN expires_at BIGINT NOT NULL DEFAULT 0")
            )
            connection.execute(text("DELETE FROM sessions"))

    with engine.begin() as connection:
        connection.execute(
            text("DELETE FROM sessions WHERE expires_at <= :now"),
            {"now": int(time.time())},
        )


def create_user(name: str, email: str, password_hash: str, password_salt: str) -> int:
    with engine.begin() as connection:
        result = connection.execute(
            text(
                """
                INSERT INTO users (name, email, password_hash, password_salt)
                VALUES (:name, :email, :password_hash, :password_salt)
                RETURNING id
                """
            ),
            {
                "name": name,
                "email": email,
                "password_hash": password_hash,
                "password_salt": password_salt,
            },
        )
        return int(result.scalar_one())


def get_user_by_email(email: str) -> dict[str, Any] | None:
    with engine.connect() as connection:
        row = connection.execute(
            text(
                """
                SELECT id, name, email, password_hash, password_salt
                FROM users WHERE email = :email
                """
            ),
            {"email": email},
        ).mappings().first()
        return dict(row) if row else None


def create_session(token: str, user_id: int) -> None:
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    expires_at = int(time.time()) + SESSION_LIFETIME_SECONDS
    with engine.begin() as connection:
        connection.execute(
            text(
                """
                INSERT INTO sessions (token_hash, user_id, expires_at)
                VALUES (:token_hash, :user_id, :expires_at)
                """
            ),
            {"token_hash": token_hash, "user_id": user_id, "expires_at": expires_at},
        )


def get_user_id_for_session(token: str) -> int | None:
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    now = int(time.time())
    with engine.begin() as connection:
        row = connection.execute(
            text(
                """
                SELECT user_id FROM sessions
                WHERE token_hash = :token_hash AND expires_at > :now
                """
            ),
            {"token_hash": token_hash, "now": now},
        ).first()
        if row:
            return int(row[0])
        connection.execute(
            text("DELETE FROM sessions WHERE token_hash = :token_hash"),
            {"token_hash": token_hash},
        )
        return None


def delete_session(token: str) -> None:
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    with engine.begin() as connection:
        connection.execute(
            text("DELETE FROM sessions WHERE token_hash = :token_hash"),
            {"token_hash": token_hash},
        )


def save_prediction(
    user_id: int,
    inputs: dict[str, Any],
    predicted_score: float,
    predicted_grade: float,
    model_name: str,
    stage: str,
) -> int:
    with engine.begin() as connection:
        result = connection.execute(
            text(
                """
                INSERT INTO student_score_predictions (
                    user_id, stage, studytime, failures, absences, g1, g2,
                    predicted_score, predicted_grade, model_name
                ) VALUES (
                    :user_id, :stage, :studytime, :failures, :absences, :g1, :g2,
                    :predicted_score, :predicted_grade, :model_name
                )
                RETURNING id
                """
            ),
            {
                "user_id": user_id,
                "stage": stage,
                "studytime": inputs["studytime"],
                "failures": inputs["failures"],
                "absences": inputs["absences"],
                "g1": inputs.get("g1"),
                "g2": inputs.get("g2"),
                "predicted_score": predicted_score,
                "predicted_grade": predicted_grade,
                "model_name": model_name,
            },
        )
        return int(result.scalar_one())


def get_prediction_history(
    user_id: int, limit: int = 20
) -> list[dict[str, Any]]:
    with engine.connect() as connection:
        rows = connection.execute(
            text(
                """
                SELECT id, stage, studytime, failures, absences, g1, g2,
                       predicted_score, predicted_grade, model_name, created_at
                FROM student_score_predictions
                WHERE user_id = :user_id
                ORDER BY created_at DESC, id DESC
                LIMIT :limit
                """
            ),
            {"user_id": user_id, "limit": limit},
        ).mappings().all()
        return [
            {
                **dict(row),
                "created_at": row["created_at"].isoformat(sep=" ")
                if hasattr(row["created_at"], "isoformat")
                else str(row["created_at"]),
            }
            for row in rows
        ]


def get_admin_overview(
    account_limit: int = 100, prediction_limit: int = 500
) -> dict[str, Any]:
    with engine.connect() as connection:
        account_count = int(connection.execute(text("SELECT COUNT(*) FROM users")).scalar_one())
        prediction_count = int(
            connection.execute(text("SELECT COUNT(*) FROM student_score_predictions")).scalar_one()
        )
        accounts = connection.execute(
            text(
                """
                SELECT users.id, users.name, users.email, users.created_at,
                       COUNT(student_score_predictions.id) AS prediction_count
                FROM users
                LEFT JOIN student_score_predictions
                    ON student_score_predictions.user_id = users.id
                GROUP BY users.id, users.name, users.email, users.created_at
                ORDER BY users.created_at DESC, users.id DESC
                LIMIT :limit
                """
            ),
            {"limit": account_limit},
        ).mappings().all()
        recent_predictions = connection.execute(
            text(
                """
                SELECT student_score_predictions.id,
                       student_score_predictions.created_at,
                       users.name AS user_name,
                       users.email AS user_email,
                       student_score_predictions.stage,
                       student_score_predictions.studytime,
                       student_score_predictions.failures,
                       student_score_predictions.absences,
                       student_score_predictions.g1,
                       student_score_predictions.g2,
                       student_score_predictions.predicted_score,
                       student_score_predictions.predicted_grade,
                       student_score_predictions.model_name
                FROM student_score_predictions
                JOIN users ON users.id = student_score_predictions.user_id
                ORDER BY student_score_predictions.created_at DESC,
                         student_score_predictions.id DESC
                LIMIT :limit
                """
            ),
            {"limit": prediction_limit},
        ).mappings().all()

    def serialize_timestamp(value: Any) -> str:
        return value.isoformat(sep=" ") if hasattr(value, "isoformat") else str(value)

    return {
        "account_count": account_count,
        "prediction_count": prediction_count,
        "accounts": [
            {
                **dict(row),
                "created_at": serialize_timestamp(row["created_at"]),
            }
            for row in accounts
        ],
        "recent_predictions": [
            {
                **dict(row),
                "created_at": serialize_timestamp(row["created_at"]),
            }
            for row in recent_predictions
        ],
    }
