from pathlib import Path

import numpy as np
import pytest
from pydantic import ValidationError

from ml import predict, train_model
from schemas import PredictionRequest


def test_uci_feature_subset_loads_and_obeys_documented_ranges():
    features, targets = train_model.load_dataset()

    assert features.shape == (649, 5)
    assert targets.shape == (649,)
    assert np.all((targets >= 0) & (targets <= 20))
    assert np.all((features[:, 0] >= 1) & (features[:, 0] <= 4))
    assert np.all((features[:, 1] >= 0) & (features[:, 1] <= 3))


def test_late_estimate_requires_both_prior_grades():
    common = {"studytime": 2, "failures": 0, "absences": 2}

    with pytest.raises(ValidationError):
        PredictionRequest(stage="late", **common)

    early = PredictionRequest(stage="early", **common)
    assert early.g1 is None
    assert early.g2 is None

    late = PredictionRequest(stage="late", **common, g1=12, g2=14)
    assert late.stage == "late"


def test_training_compares_models_and_explains_both_scenarios(tmp_path: Path, monkeypatch):
    artifact_path = tmp_path / "model.pkl"
    monkeypatch.setattr(train_model, "MODEL_PATH", artifact_path)

    artifact = train_model.train_and_save_model()

    assert artifact_path.is_file()
    assert artifact_path.with_name("evaluation.json").is_file()
    assert set(artifact["scenarios"]) == {"early", "late"}
    for stage, scenario in artifact["scenarios"].items():
        assert scenario["training_rows"] == 649
        assert len(scenario["model_comparison"]) == 4
        assert scenario["metrics"]["mae"] >= 0
        assert scenario["metrics"]["rmse"] >= scenario["metrics"]["mae"]
        assert scenario["feature_importance"]
        assert (len(scenario["features"]) == 3) == (stage == "early")

    early_inputs = {"stage": "early", "studytime": 2, "failures": 0, "absences": 2}
    late_inputs = {**early_inputs, "stage": "late", "g1": 12, "g2": 14}
    early_score, early_explanations = predict.predict_score(artifact, early_inputs)
    late_score, late_explanations = predict.predict_score(artifact, late_inputs)

    assert 0 <= early_score <= 100
    assert 0 <= late_score <= 100
    assert len(early_explanations) == 3
    assert len(late_explanations) == 5


def test_dataset_validation_rejects_out_of_range_rows(tmp_path: Path, monkeypatch):
    dataset = tmp_path / "students.csv"
    dataset.write_text(
        "studytime,failures,absences,g1,g2,final_grade\n"
        + ("2,0,2,10,11,12\n" * 99)
        + "5,0,2,10,11,12\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(train_model, "DATASET_PATH", dataset)

    with pytest.raises(ValueError, match="out of range"):
        train_model.load_dataset()
