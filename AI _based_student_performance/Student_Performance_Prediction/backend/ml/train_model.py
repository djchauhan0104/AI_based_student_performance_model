"""Compare, evaluate, and save reproducible student grade regressors.

Run from the backend directory with: python -m ml.train_model
"""

import csv
import json
import pickle
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import KFold, cross_val_score, train_test_split
from sklearn.inspection import permutation_importance

from ml.predict import FEATURES, FEATURE_LABELS, MODEL_PATH

DATASET_PATH = Path(__file__).resolve().parents[2] / "dataset" / "students.csv"
TARGET = "final_grade"
DATASET_SOURCE = "https://archive.ics.uci.edu/dataset/320/student+performance"
RANDOM_STATE = 42
MINIMUM_ROWS = 100
FEATURE_MAXIMUMS = {
    "studytime": 4,
    "failures": 3,
    "absences": 93,
    "g1": 20,
    "g2": 20,
}
SCENARIOS = {
    "early": ["studytime", "failures", "absences"],
    "late": FEATURES,
}


def load_dataset() -> tuple[np.ndarray, np.ndarray]:
    if not DATASET_PATH.is_file():
        raise FileNotFoundError(f"Dataset not found: {DATASET_PATH}")
    with DATASET_PATH.open(newline="", encoding="utf-8-sig") as dataset_file:
        reader = csv.DictReader(dataset_file)
        expected_columns = set(FEATURES + [TARGET])
        if reader.fieldnames is None or not expected_columns.issubset(reader.fieldnames):
            raise ValueError(
                f"Dataset must contain these columns: {', '.join(FEATURES + [TARGET])}"
            )
        rows = list(reader)
    if len(rows) < MINIMUM_ROWS:
        raise ValueError(f"Expected at least {MINIMUM_ROWS} valid records; found {len(rows)}.")

    feature_rows: list[list[float]] = []
    target_rows: list[float] = []
    for line_number, row in enumerate(rows, start=2):
        try:
            values = [float(row[feature]) for feature in FEATURES]
            target = float(row[TARGET])
        except (TypeError, ValueError) as error:
            raise ValueError(f"Invalid numeric value on dataset row {line_number}.") from error
        if any(
            not np.isfinite(value) or value < 0 or value > FEATURE_MAXIMUMS[feature]
            for feature, value in zip(FEATURES, values)
        ) or not np.isfinite(target) or not 0 <= target <= 20:
            raise ValueError(f"Values out of range on dataset row {line_number}.")
        feature_rows.append(values)
        target_rows.append(target)
    return np.asarray(feature_rows, dtype=float), np.asarray(target_rows, dtype=float)


def candidate_models() -> dict[str, Any]:
    return {
        "Mean baseline": DummyRegressor(strategy="mean"),
        "Linear regression": LinearRegression(),
        "Random forest": RandomForestRegressor(
            n_estimators=300,
            min_samples_leaf=3,
            random_state=RANDOM_STATE,
            n_jobs=1,
        ),
        "Gradient boosting": GradientBoostingRegressor(
            n_estimators=100,
            learning_rate=0.05,
            max_depth=2,
            random_state=RANDOM_STATE,
        ),
    }


def regression_metrics(actual: np.ndarray, predicted: np.ndarray) -> dict[str, float]:
    return {
        "mae": round(float(mean_absolute_error(actual, predicted)), 3),
        "rmse": round(float(np.sqrt(mean_squared_error(actual, predicted))), 3),
        "r2": round(float(r2_score(actual, predicted)), 3),
    }


def train_scenario(
    features: np.ndarray,
    targets: np.ndarray,
    selected_features: list[str],
) -> dict[str, Any]:
    indices = [FEATURES.index(feature) for feature in selected_features]
    scenario_features = features[:, indices]
    x_train, x_test, y_train, y_test = train_test_split(
        scenario_features, targets, test_size=0.2, random_state=RANDOM_STATE
    )
    cross_validation = KFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    comparisons: list[dict[str, Any]] = []
    fitted_models: dict[str, Any] = {}

    for name, estimator in candidate_models().items():
        cv_scores = -cross_val_score(
            estimator,
            x_train,
            y_train,
            cv=cross_validation,
            scoring="neg_mean_absolute_error",
            n_jobs=1,
        )
        estimator.fit(x_train, y_train)
        fitted_models[name] = estimator
        holdout_prediction = estimator.predict(x_test)
        comparisons.append(
            {
                "name": name,
                "cv_mae": round(float(np.mean(cv_scores)), 3),
                "cv_mae_std": round(float(np.std(cv_scores)), 3),
                **regression_metrics(y_test, holdout_prediction),
            }
        )

    selected = min(comparisons, key=lambda result: result["cv_mae"])
    selected_name = selected["name"]
    estimator = fitted_models[selected_name]
    reference = np.median(x_train, axis=0).tolist()
    importance_result = permutation_importance(
        estimator,
        x_test,
        y_test,
        scoring="neg_mean_absolute_error",
        n_repeats=15,
        random_state=RANDOM_STATE,
        n_jobs=1,
    )
    importance_scores = np.asarray(importance_result["importances_mean"], dtype=float)
    feature_importance = [
        {
            "feature": feature,
            "label": FEATURE_LABELS[feature],
            "importance": round(float(importance), 4),
        }
        for feature, importance in zip(selected_features, importance_scores)
    ]
    feature_importance.sort(key=lambda result: result["importance"], reverse=True)

    final_estimator = candidate_models()[selected_name]
    final_estimator.fit(scenario_features, targets)
    return {
        "estimator": final_estimator,
        "features": selected_features,
        "reference": reference,
        "selected_model": selected_name,
        "metrics": {key: selected[key] for key in ("mae", "rmse", "r2")},
        "model_comparison": comparisons,
        "feature_importance": feature_importance,
        "training_rows": int(len(targets)),
    }


def train_and_save_model() -> dict[str, Any]:
    features, targets = load_dataset()
    scenarios = {
        name: train_scenario(features, targets, scenario_features)
        for name, scenario_features in SCENARIOS.items()
    }
    late_scenario = scenarios["late"]
    artifact: dict[str, Any] = {
        "scenarios": scenarios,
        "features": late_scenario["features"],
        "selected_model": late_scenario["selected_model"],
        "metrics": late_scenario["metrics"],
        "model_comparison": late_scenario["model_comparison"],
        "feature_importance": late_scenario["feature_importance"],
        "training_rows": int(len(targets)),
        "target": "Final Portuguese-course grade G3 (0 to 20), displayed as a percentage",
        "target_scale": 5.0,
        "dataset_name": "UCI Student Performance — Portuguese language course",
        "data_note": (
            "649 public UCI records. G1 and G2 are previous-period grades and strongly "
            "correlate with G3; this is a later-term estimate, not early-term forecasting. "
            "The records come from two Portuguese secondary schools and may not generalize."
        ),
        "dataset_source": DATASET_SOURCE,
        "dataset_license": "CC BY 4.0; attribute UCI Machine Learning Repository and the cited authors.",
        "evaluation_note": (
            "A fixed 20% holdout is reported separately from 5-fold cross-validation on "
            "the training split. Metrics are in native grade points (0 to 20)."
        ),
        "random_state": RANDOM_STATE,
    }
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    with MODEL_PATH.open("wb") as model_file:
        pickle.dump(artifact, model_file)

    metrics_path = MODEL_PATH.with_name("evaluation.json")
    metrics_path.write_text(
        json.dumps(
            {
                key: value
                for key, value in artifact.items()
                if key != "scenarios"
            }
            | {
                "scenarios": {
                    name: {
                        key: value
                        for key, value in scenario.items()
                        if key != "estimator"
                    }
                    for name, scenario in scenarios.items()
                }
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return artifact


if __name__ == "__main__":
    result = train_and_save_model()
    print(f"Dataset: {result['dataset_name']} ({result['training_rows']} records)")
    for scenario_name, scenario in result["scenarios"].items():
        print(
            f"{scenario_name.title()} prediction model: {scenario['selected_model']} "
            f"(holdout metrics, grade points /20): {scenario['metrics']}"
        )
    print(f"Saved trained model: {MODEL_PATH}")
    print(f"Saved evaluation report: {MODEL_PATH.with_name('evaluation.json')}")
