"""Database table definitions shared by SQLite development and PostgreSQL hosting."""

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    String,
    Table,
    text,
)

metadata = MetaData()

users = Table(
    "users",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("name", String(80), nullable=False),
    Column("email", String(320), nullable=False, unique=True),
    Column("password_hash", String(128), nullable=False),
    Column("password_salt", String(32), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=text("CURRENT_TIMESTAMP")),
)

sessions = Table(
    "sessions",
    metadata,
    Column("token_hash", String(64), primary_key=True),
    Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("expires_at", BigInteger, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=text("CURRENT_TIMESTAMP")),
)

predictions = Table(
    "predictions",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("study_hours", Float, nullable=False),
    Column("attendance", Float, nullable=False),
    Column("previous_score", Float, nullable=False),
    Column("assignment_completion", Float, nullable=False),
    Column("sleep_hours", Float, nullable=False),
    Column("predicted_score", Float, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=text("CURRENT_TIMESTAMP")),
    CheckConstraint("study_hours BETWEEN 0 AND 24", name="ck_predictions_study_hours"),
    CheckConstraint("attendance BETWEEN 0 AND 100", name="ck_predictions_attendance"),
    CheckConstraint("previous_score BETWEEN 0 AND 100", name="ck_predictions_previous_score"),
    CheckConstraint(
        "assignment_completion BETWEEN 0 AND 100",
        name="ck_predictions_assignment_completion",
    ),
    CheckConstraint("sleep_hours BETWEEN 0 AND 24", name="ck_predictions_sleep_hours"),
    CheckConstraint("predicted_score BETWEEN 0 AND 100", name="ck_predictions_predicted_score"),
)
Index("predictions_user_created", predictions.c.user_id, predictions.c.created_at.desc())

student_score_predictions = Table(
    "student_score_predictions",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("user_id", Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("stage", String(16), nullable=False),
    Column("studytime", Integer, nullable=False),
    Column("failures", Integer, nullable=False),
    Column("absences", Integer, nullable=False),
    Column("g1", Integer),
    Column("g2", Integer),
    Column("predicted_score", Float, nullable=False),
    Column("predicted_grade", Float, nullable=False),
    Column("model_name", String(80), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=text("CURRENT_TIMESTAMP")),
    CheckConstraint("studytime BETWEEN 1 AND 4", name="ck_student_scores_studytime"),
    CheckConstraint("failures BETWEEN 0 AND 3", name="ck_student_scores_failures"),
    CheckConstraint("absences BETWEEN 0 AND 93", name="ck_student_scores_absences"),
    CheckConstraint("g1 BETWEEN 0 AND 20", name="ck_student_scores_g1"),
    CheckConstraint("g2 BETWEEN 0 AND 20", name="ck_student_scores_g2"),
    CheckConstraint("predicted_score BETWEEN 0 AND 100", name="ck_student_scores_prediction"),
    CheckConstraint("stage IN ('early', 'late')", name="ck_student_scores_stage"),
)
Index(
    "student_scores_user_created",
    student_score_predictions.c.user_id,
    student_score_predictions.c.created_at.desc(),
)
