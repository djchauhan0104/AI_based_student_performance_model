from sqlalchemy import create_engine

import database


def test_sessions_and_stage_aware_history_are_user_scoped(tmp_path, monkeypatch):
    test_engine = create_engine(f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
    monkeypatch.setattr(database, "engine", test_engine)
    database.initialize_database()

    user_id = database.create_user("Demo Student", "demo@example.com", "hash", "salt")
    database.create_session("secret-session", user_id)
    assert database.get_user_id_for_session("secret-session") == user_id

    prediction_id = database.save_prediction(
        user_id,
        {"stage": "early", "studytime": 2, "failures": 0, "absences": 2},
        predicted_score=62.5,
        predicted_grade=12.5,
        model_name="Gradient boosting",
        stage="early",
    )
    history = database.get_prediction_history(user_id)

    assert history[0]["id"] == prediction_id
    assert history[0]["stage"] == "early"
    assert history[0]["g1"] is None
    assert history[0]["g2"] is None
    assert history[0]["predicted_score"] == 62.5
    overview = database.get_admin_overview()
    assert overview["account_count"] == 1
    assert overview["prediction_count"] == 1
    assert overview["accounts"][0]["email"] == "demo@example.com"
    assert overview["accounts"][0]["prediction_count"] == 1
    assert overview["recent_predictions"][0]["user_email"] == "demo@example.com"
    assert "password_hash" not in overview["accounts"][0]
    assert "password_salt" not in overview["accounts"][0]
    assert "token_hash" not in overview["accounts"][0]

    database.delete_session("secret-session")
    assert database.get_user_id_for_session("secret-session") is None
    assert database.get_prediction_history(user_id + 1) == []
    test_engine.dispose()
