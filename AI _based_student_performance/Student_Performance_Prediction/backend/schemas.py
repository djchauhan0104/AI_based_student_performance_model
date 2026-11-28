"""Validated API request and response models."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 2:
            raise ValueError("Name must contain at least two non-space characters.")
        return normalized


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class AuthResponse(BaseModel):
    token: str
    name: str
    email: str


class PredictionRequest(BaseModel):
    stage: Literal["early", "late"] = "late"
    studytime: int = Field(ge=1, le=4)
    failures: int = Field(ge=0, le=3)
    absences: int = Field(ge=0, le=93)
    g1: int | None = Field(default=None, ge=0, le=20)
    g2: int | None = Field(default=None, ge=0, le=20)

    @model_validator(mode="after")
    def require_prior_grades_for_late_estimate(self) -> "PredictionRequest":
        if self.stage == "late" and (self.g1 is None or self.g2 is None):
            raise ValueError("First- and second-period grades are required for a late estimate.")
        return self


class FeatureExplanation(BaseModel):
    feature: str
    label: str
    input_value: float
    typical_value: float
    estimated_change_points: float


class PredictionResponse(BaseModel):
    id: int
    stage: Literal["early", "late"]
    model_name: str
    predicted_score: float
    predicted_grade: float
    performance_band: str
    note: str
    explanation_note: str
    explanations: list[FeatureExplanation]


class PredictionHistoryItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    stage: Literal["early", "late"]
    studytime: int
    failures: int
    absences: int
    g1: int | None
    g2: int | None
    predicted_score: float
    predicted_grade: float
    model_name: str
    created_at: str


class ModelComparisonItem(BaseModel):
    name: str
    cv_mae: float
    cv_mae_std: float
    mae: float
    rmse: float
    r2: float


class FeatureImportanceItem(BaseModel):
    feature: str
    label: str
    importance: float


class ScenarioInfo(BaseModel):
    model_type: str
    features: list[str]
    metrics: dict[str, float]
    model_comparison: list[ModelComparisonItem]
    feature_importance: list[FeatureImportanceItem]


class ModelInfo(BaseModel):
    model_type: str
    features: list[str]
    metrics: dict[str, float]
    data_note: str
    evaluation_note: str
    dataset_name: str
    dataset_source: str
    dataset_license: str
    training_rows: int
    target: str
    model_comparison: list[ModelComparisonItem]
    feature_importance: list[FeatureImportanceItem]
    scenarios: dict[str, ScenarioInfo]


class AdminAccountItem(BaseModel):
    id: int
    name: str
    email: EmailStr
    created_at: str
    prediction_count: int


class AdminPredictionItem(BaseModel):
    id: int
    created_at: str
    user_name: str
    user_email: EmailStr
    stage: Literal["early", "late"]
    studytime: int
    failures: int
    absences: int
    g1: int | None
    g2: int | None
    predicted_score: float
    predicted_grade: float
    model_name: str


class AdminOverview(BaseModel):
    account_count: int
    prediction_count: int
    accounts: list[AdminAccountItem]
    recent_predictions: list[AdminPredictionItem]