"""FastAPI application for student score estimates."""

import ipaddress
import csv
import hashlib
import hmac
import io
import os
import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import IntegrityError

import database
from ml.predict import load_model, performance_band, predict_score
from schemas import (
    AuthResponse,
    AdminOverview,
    LoginRequest,
    ModelInfo,
    PredictionHistoryItem,
    PredictionRequest,
    PredictionResponse,
    RegisterRequest,
    FeatureExplanation,
    ScenarioInfo,
)


def hash_password(password: str, salt: bytes) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 310_000).hex()


@asynccontextmanager
async def lifespan(_: FastAPI):
    database.initialize_database()
    yield


app = FastAPI(
    title="Student Score Prediction API",
    description="An educational demo that estimates scores using study-related inputs.",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500",
        "http://127.0.0.1:8000",
        "http://localhost:8000",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-Session-Token"],
)

_model: dict | None = None


def get_model() -> dict:
    global _model
    if _model is None:
        _model = load_model()
    return _model


def current_user_id(
    session_token: Annotated[str | None, Header(alias="X-Session-Token")] = None,
) -> int:
    if not session_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Please sign in.")
    user_id = database.get_user_id_for_session(session_token)
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Your session is invalid. Please sign in again.",
        )
    return user_id


def require_local_admin(request: Request) -> None:
    client_host = request.client.host if request.client else ""
    try:
        is_loopback = ipaddress.ip_address(client_host).is_loopback
    except ValueError:
        is_loopback = False
    if not is_loopback:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The administrator dashboard is available only from this computer.",
        )


def authenticate_local_admin(
    request: Request,
    credentials: Annotated[
        HTTPBasicCredentials | None,
        Depends(HTTPBasic(auto_error=False)),
    ],
) -> None:
    require_local_admin(request)
    expected_username = os.environ.get("ADMIN_USERNAME")
    expected_password = os.environ.get("ADMIN_PASSWORD")
    if not expected_username or not expected_password or len(expected_password) < 16:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Set ADMIN_USERNAME and an ADMIN_PASSWORD of at least 16 characters "
                "before using the local admin dashboard."
            ),
        )
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Administrator sign-in required.",
            headers={"WWW-Authenticate": "Basic"},
        )
    username_matches = secrets.compare_digest(
        credentials.username.encode("utf-8"),
        expected_username.encode("utf-8"),
    )
    password_matches = secrets.compare_digest(
        credentials.password.encode("utf-8"),
        expected_password.encode("utf-8"),
    )
    if not (username_matches and password_matches):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Administrator username or password is incorrect.",
            headers={"WWW-Authenticate": "Basic"},
        )


@app.get("/api/health")
def health() -> dict[str, str]:
    get_model()
    return {"status": "ok", "model": "ready"}


@app.get("/api/model-info", response_model=ModelInfo)
def model_info() -> ModelInfo:
    model = get_model()
    scenarios = {
        stage: ScenarioInfo(
            model_type=scenario["selected_model"],
            features=scenario["features"],
            metrics=scenario["metrics"],
            model_comparison=scenario["model_comparison"],
            feature_importance=scenario["feature_importance"],
        )
        for stage, scenario in model["scenarios"].items()
    }
    return ModelInfo(
        model_type=model["selected_model"],
        features=model["scenarios"]["late"]["features"],
        metrics=model["scenarios"]["late"]["metrics"],
        data_note=model["data_note"],
        evaluation_note=model["evaluation_note"],
        dataset_name=model["dataset_name"],
        dataset_source=model["dataset_source"],
        dataset_license=model["dataset_license"],
        training_rows=model["training_rows"],
        target=model["target"],
        model_comparison=model["scenarios"]["late"]["model_comparison"],
        feature_importance=model["scenarios"]["late"]["feature_importance"],
        scenarios=scenarios,
    )


@app.post("/api/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest) -> AuthResponse:
    salt = secrets.token_bytes(16)
    email = str(payload.email).lower()
    try:
        user_id = database.create_user(
            payload.name,
            email,
            hash_password(payload.password, salt),
            salt.hex(),
        )
    except IntegrityError as error:
        raise HTTPException(status_code=409, detail="An account with this email already exists.") from error
    token = secrets.token_urlsafe(32)
    database.create_session(token, user_id)
    return AuthResponse(token=token, name=payload.name, email=email)


@app.post("/api/login", response_model=AuthResponse)
def login(payload: LoginRequest) -> AuthResponse:
    user = database.get_user_by_email(str(payload.email).lower())
    if user is None:
        raise HTTPException(status_code=401, detail="Email or password is incorrect.")
    salt = bytes.fromhex(user["password_salt"])
    expected_hash = hash_password(payload.password, salt)
    if not hmac.compare_digest(expected_hash, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Email or password is incorrect.")
    token = secrets.token_urlsafe(32)
    database.create_session(token, int(user["id"]))
    return AuthResponse(token=token, name=user["name"], email=user["email"])


@app.post("/api/predict", response_model=PredictionResponse)
def predict(
    payload: PredictionRequest,
    user_id: Annotated[int, Depends(current_user_id)],
) -> PredictionResponse:
    values = payload.model_dump(exclude_none=True)
    model = get_model()
    score, explanations = predict_score(model, values)
    predicted_grade = round(score / 5, 1)
    scenario = model["scenarios"][values["stage"]]
    prediction_id = database.save_prediction(
        user_id,
        values,
        score,
        predicted_grade,
        scenario["selected_model"],
        values["stage"],
    )
    return PredictionResponse(
        id=prediction_id,
        stage=values["stage"],
        model_name=scenario["selected_model"],
        predicted_score=score,
        predicted_grade=predicted_grade,
        performance_band=performance_band(score),
        note=(
            "This is a research estimate of the dataset's final grade, rescaled to 0–100. "
            "It is not a real grade or a decision about a student."
        ),
        explanation_note=(
            "Each what-if compares this estimate with one input changed to its training-set "
            "median while all other inputs stay fixed. These are associations, not causes, "
            "and the changes are not additive."
        ),
        explanations=[FeatureExplanation(**item) for item in explanations],
    )


@app.get("/api/history", response_model=list[PredictionHistoryItem])
def history(user_id: Annotated[int, Depends(current_user_id)]) -> list[PredictionHistoryItem]:
    return [
        PredictionHistoryItem(**row)
        for row in database.get_prediction_history(user_id)
    ]


@app.get("/api/history.csv")
def download_history(user_id: Annotated[int, Depends(current_user_id)]) -> Response:
    rows = database.get_prediction_history(user_id, limit=1000)
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(
        [
            "created_at",
            "prediction_stage",
            "studytime_category",
            "past_failures",
            "absences",
            "first_period_grade",
            "second_period_grade",
            "predicted_score_percent",
            "predicted_grade_out_of_20",
            "model",
        ]
    )
    for row in rows:
        writer.writerow(
            [
                row["created_at"],
                row["stage"],
                row["studytime"],
                row["failures"],
                row["absences"],
                row["g1"],
                row["g2"],
                row["predicted_score"],
                row["predicted_grade"],
                row["model_name"],
            ]
        )
    return Response(
        content=output.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="student-score-history.csv"'},
    )


@app.post("/api/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    session_token: Annotated[str, Header(alias="X-Session-Token")],
    _: Annotated[int, Depends(current_user_id)],
) -> None:
    database.delete_session(session_token)


@app.get(
    "/api/admin/overview",
    response_model=AdminOverview,
    dependencies=[Depends(authenticate_local_admin)],
)
def admin_overview(
    response: Response,
    account_limit: Annotated[int, Query(ge=1, le=500)] = 100,
    prediction_limit: Annotated[int, Query(ge=1, le=1000)] = 500,
) -> AdminOverview:
    response.headers["Cache-Control"] = "no-store"
    response.headers["Vary"] = "Authorization"
    return AdminOverview(**database.get_admin_overview(account_limit, prediction_limit))


FRONTEND_DIRECTORY = Path(__file__).resolve().parents[1] / "frontend"
PROJECT_DOCUMENTATION_DIRECTORY = Path(__file__).resolve().parents[1] / "docs"
app.mount(
    "/project-docs",
    StaticFiles(directory=PROJECT_DOCUMENTATION_DIRECTORY),
    name="project-documentation",
)
app.mount("/", StaticFiles(directory=FRONTEND_DIRECTORY, html=True), name="frontend")