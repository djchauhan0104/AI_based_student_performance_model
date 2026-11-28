import pytest
from fastapi import HTTPException
from fastapi.security import HTTPBasicCredentials
from starlette.requests import Request

import main


def make_request(host: str) -> Request:
    return Request(
        {
            "type": "http",
            "http_version": "1.1",
            "method": "GET",
            "scheme": "http",
            "path": "/api/admin/overview",
            "raw_path": b"/api/admin/overview",
            "query_string": b"",
            "headers": [],
            "client": (host, 54321),
            "server": ("127.0.0.1", 8000),
        }
    )


def test_admin_is_local_only(monkeypatch):
    with pytest.raises(HTTPException) as error:
        main.require_local_admin(make_request("192.0.2.10"))

    assert error.value.status_code == 403


def test_admin_requires_strong_configured_credentials(monkeypatch):
    monkeypatch.delenv("ADMIN_USERNAME", raising=False)
    monkeypatch.delenv("ADMIN_PASSWORD", raising=False)
    with pytest.raises(HTTPException) as missing_config:
        main.authenticate_local_admin(make_request("127.0.0.1"), None)
    assert missing_config.value.status_code == 503

    monkeypatch.setenv("ADMIN_USERNAME", "project-admin")
    monkeypatch.setenv("ADMIN_PASSWORD", "short")
    with pytest.raises(HTTPException) as weak_password:
        main.authenticate_local_admin(make_request("127.0.0.1"), None)
    assert weak_password.value.status_code == 503


def test_admin_rejects_missing_and_incorrect_credentials(monkeypatch):
    monkeypatch.setenv("ADMIN_USERNAME", "project-admin")
    monkeypatch.setenv("ADMIN_PASSWORD", "a-strong-local-admin-password")

    with pytest.raises(HTTPException) as missing:
        main.authenticate_local_admin(make_request("127.0.0.1"), None)
    assert missing.value.status_code == 401

    with pytest.raises(HTTPException) as incorrect:
        main.authenticate_local_admin(
            make_request("127.0.0.1"),
            HTTPBasicCredentials(username="project-admin", password="wrong-password"),
        )
    assert incorrect.value.status_code == 401


def test_admin_accepts_correct_loopback_credentials(monkeypatch):
    monkeypatch.setenv("ADMIN_USERNAME", "project-admin")
    monkeypatch.setenv("ADMIN_PASSWORD", "a-strong-local-admin-password")

    main.authenticate_local_admin(
        make_request("127.0.0.1"),
        HTTPBasicCredentials(
            username="project-admin",
            password="a-strong-local-admin-password",
        ),
    )
