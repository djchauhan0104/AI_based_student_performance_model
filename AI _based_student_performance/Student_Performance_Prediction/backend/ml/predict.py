"""Load the evaluated regression model and produce estimates with local what-if context."""

import pickle
from pathlib import Path
from typing import Any

import numpy as np

MODEL_PATH = Path(__file__).resolve().parent / "model.pkl"
FEATURES = ["studytime", "failures", "absences", "g1", "g2"]
FEATURE_LABELS = {
    "studytime": "Weekly study-time category",
    "failures": "Past class failures",
    "absences": "School absences",
    "g1": "First-period grade",
    "g2": "Second-period grade",
}


def load_model() -> dict[str, Any]:
    if not MODEL_PATH.is_file() or MODEL_PATH.stat().st_size == 0:
        raise FileNotFoundError(
            "The trained model is missing. Run `python -m ml.train_model` "
            "from the backend directory."
        )
    with MODEL_PATH.open("rb") as model_file:
        model = pickle.load(model_file)
    if (
        not isinstance(model, dict)
        or not isinstance(model.get("scenarios"), dict)
        or any(stage not in model["scenarios"] for stage in ("early", "late"))
    ):
        raise ValueError(f"Model artifact at {MODEL_PATH} has an unexpected format.")
    return model


def predict_score(
    model: dict[str, Any],
    inputs: dict[str, float],
) -> tuple[float, list[dict[str, Any]]]:
    stage = str(inputs.get("stage", "late"))
    if stage not in model["scenarios"]:
        raise ValueError(f"Unsupported prediction stage: {stage}")
    scenario = model["scenarios"][stage]
    features = scenario["features"]
    missing_features = [feature for feature in features if feature not in inputs]
    if missing_features:
        raise ValueError(f"Missing prediction features: {', '.join(missing_features)}")
    values = [float(inputs[feature]) for feature in features]
    raw_grade = float(scenario["estimator"].predict(np.asarray([values], dtype=float))[0])
    predicted_score = round(min(20.0, max(0.0, raw_grade)) * 5, 1)
    reference = [float(value) for value in scenario["reference"]]
    explanations = []
    for index, feature in enumerate(features):
        reference_values = values.copy()
        reference_values[index] = reference[index]
        reference_grade = float(
            scenario["estimator"].predict(np.asarray([reference_values], dtype=float))[0]
        )
        reference_score = min(20.0, max(0.0, reference_grade)) * 5
        explanations.append(
            {
                "feature": feature,
                "label": FEATURE_LABELS[feature],
                "input_value": values[index],
                "typical_value": round(reference[index], 1),
                "estimated_change_points": round(predicted_score - reference_score, 1),
            }
        )
    explanations.sort(key=lambda result: abs(result["estimated_change_points"]), reverse=True)
    return predicted_score, explanations


def performance_band(score: float) -> str:
    if score < 50:
        return "Needs support"
    if score < 75:
        return "Developing"
    return "On track"
