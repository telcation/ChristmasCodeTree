import re
import sqlite3
import uuid

import pytest

from app import create_app
from tests.test_app import QUESTIONS


@pytest.fixture
def account_app(tmp_path):
    roster = tmp_path / "roster.sqlite3"
    connection = sqlite3.connect(roster)
    with connection:
        connection.execute("CREATE TABLE students (student_id TEXT PRIMARY KEY, created_at TEXT NOT NULL)")
        connection.executemany("INSERT INTO students VALUES (?, CURRENT_TIMESTAMP)", [("000001",), ("000002",)])
    connection.close()
    app = create_app(settings=dict(TESTING=True, SECRET_KEY="local-test-secret-" * 3,
                                   STUDENTS_DB=roster, LEARNING_DB=tmp_path / "learning.sqlite3"))
    yield app
    connection = sqlite3.connect(roster)
    assert connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall() == [("students",)]
    assert connection.execute("SELECT COUNT(*) FROM students").fetchone()[0] == 2
    connection.close()


def log_in(client, sid):
    html = client.get("/login").get_data(as_text=True)
    csrf = re.search('name="csrf" value="([^"]+)"', html)[1]
    return client.post("/login", data=dict(csrf=csrf, student=sid))


def csrf(client):
    with client.session_transaction() as current:
        return current["csrf"]


def change(client, action, value=None, revision=0):
    return client.post("/api/progress", json=dict(action=action, value=value, revision=revision),
                       headers={"X-CSRF-Token": csrf(client)})


def test_login_and_shared_progress(account_app):
    app = account_app
    first, mobile, other = [app.test_client() for _ in range(3)]
    assert first.get("/api/progress").status_code == 401
    assert log_in(first, "000003").status_code == 401
    assert log_in(first, "00001").status_code == 401
    for client, sid in [(first, "000001"), (mobile, "000001"), (other, "000002")]:
        assert log_in(client, sid).status_code == 303
        assert client.get("/").status_code == 200
    assert first.post("/api/progress", json={"action": "reset"}).status_code == 403
    q = QUESTIONS[0]
    answer = dict(question=q["id"], choice=q["correctChoiceId"], operation=uuid.uuid4().hex)
    assert change(first, "answer", answer).json["first"] is True
    assert change(mobile, "answer", answer).json["state"]["history"][q["id"]]["attempts"] == 1
    answer["operation"] = uuid.uuid4().hex
    assert change(mobile, "answer", answer).json["first"] is False
    snapshot = first.get("/api/progress").json
    assert snapshot["state"]["history"][q["id"]]["attempts"] == 2
    assert other.get("/api/progress").json["state"]["history"] == {}
    assert change(first, "replace", {"version": 1}, snapshot["revision"]).status_code == 400
    assert change(first, "reset", revision=0).status_code == 409
    assert change(first, "reset", revision=snapshot["revision"]).json["state"]["history"] == {}
    assert change(mobile, "answer", answer).json["state"]["history"] == {}
    assert first.post("/logout", data={"csrf": csrf(first)}).status_code == 303
    assert first.get("/api/progress").status_code == 401


def test_registry_revocation_and_login_rate_limit(account_app):
    app = account_app
    client = app.test_client()
    assert log_in(client, "000001").status_code == 303
    with client.session_transaction() as current:
        current["student"] = "000099"  # Session identity absent from the fixture roster.
    assert client.get("/api/progress").status_code == 401
    for _ in range(30):
        log_in(client, "000003")
    assert log_in(client, "000002").status_code == 429


def test_healthz_without_login(account_app):
    assert account_app.test_client().get("/healthz").status_code == 200


def test_session_cookie_path(tmp_path, account_app):
    app = create_app(behind_proxy=True, settings=dict(
        TESTING=True, SECRET_KEY="local-test-secret-" * 3,
        STUDENTS_DB=account_app.config["STUDENTS_DB"], LEARNING_DB=tmp_path / "proxy-learning.sqlite3"))
    response = app.test_client().get("/login", headers={"X-Forwarded-Prefix": "/christmas",
                                                         "X-Forwarded-Proto": "https"})
    cookie = response.headers["Set-Cookie"]
    assert cookie.startswith("christmas_session=")
    assert "Path=/christmas/" in cookie
    assert "Secure" in cookie and "HttpOnly" in cookie and "SameSite=Lax" in cookie
