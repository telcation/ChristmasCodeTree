import json
import os
from collections import Counter
from pathlib import Path
import sqlite3
import subprocess
import sys

import pytest

from app import create_app


DATA = Path(__file__).resolve().parents[1] / "static" / "data"
QUESTIONS = json.loads((DATA / "questions.json").read_text(encoding="utf-8"))
GIFTS = json.loads((DATA / "gifts.json").read_text(encoding="utf-8"))
COUNTS = dict(basics=20, java=30, python=30, vba=20, sql=20, web=20, git=20, vscode=20, it=20)


def code_questions(language):
    return [q for q in QUESTIONS if q.get("language") == language]


def expected(question):
    return next(c["text"] for c in question["choices"] if c["id"] == question["correctChoiceId"])


def test_question_bank():
    assert len(QUESTIONS) == 200
    assert Counter(q["category"] for q in QUESTIONS) == COUNTS
    assert len({q["id"] for q in QUESTIONS}) == 200
    for category, count in COUNTS.items():
        assert Counter(q["difficulty"] for q in QUESTIONS if q["category"] == category) == {
            "beginner": count * 6 // 10, "intermediate": count * 3 // 10, "advanced": count // 10,
        }
    for q in QUESTIONS:
        assert q["id"].startswith(q["category"] + "-")
        assert q["prompt"].strip() and q["explanation"].strip()
        assert len(q["choices"]) == 4
        assert len({c["text"].strip() for c in q["choices"] if c["text"].strip()}) == 4
        choices = {c["id"] for c in q["choices"]}
        assert len(choices) == 4 and q["correctChoiceId"] in choices
        assert bool(q.get("code")) == bool(q.get("language"))


def test_gifts():
    assert len(GIFTS) == len({g["id"] for g in GIFTS}) >= 40
    assert all(g["topic"].strip() and g["message"].strip() for g in GIFTS)


@pytest.mark.parametrize("proxy", [False, True])
def test_routes(proxy):
    client = create_app(behind_proxy=proxy).test_client()
    headers = {"X-Forwarded-Prefix": "/christmas", "X-Forwarded-Proto": "https"}
    prefix = "/christmas" if proxy else ""
    response = client.get("/", headers=headers)
    assert response.status_code == 200
    assert "default-src 'self'" in response.headers["Content-Security-Policy"]
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    for asset in ("css/app.css", "js/app.js", "data/questions.json", "data/gifts.json"):
        assert f'"{prefix}/static/{asset}"' in response.get_data(as_text=True)
        assert client.get(f"/static/{asset}").status_code == 200
    assert len(client.get("/static/data/questions.json").json) == 200
    assert client.get("/missing").status_code == 404


@pytest.mark.parametrize("q", code_questions("python"), ids=lambda q: q["id"])
def test_python_output(q):
    result = subprocess.run([sys.executable, "-X", "utf8", "-c", q["code"]],
                            capture_output=True, encoding="utf-8", timeout=10)
    answer = expected(q)
    if answer.endswith("Error"):
        assert result.returncode != 0
        assert result.stderr.splitlines()[-1].startswith(answer + ":")
    else:
        result.check_returncode()
        assert result.stdout.rstrip("\r\n") == answer


@pytest.mark.parametrize("q", code_questions("sql"), ids=lambda q: q["id"])
def test_sql_output(q):
    with sqlite3.connect(":memory:") as db:
        assert db.execute(q["code"]).fetchall() == [(int(expected(q)),)]


def test_java_output(tmp_path):
    java_home = os.environ.get("JAVA21_HOME")
    if not java_home:
        pytest.skip("JAVA21_HOME must point to a Java 21 JDK")
    java = Path(java_home) / "bin" / "java"
    snippets = code_questions("java")
    body = "\n".join(
        '{\n' + q["code"] + '\nSystem.out.println("\\nEND");\n}'
        for q in snippets
    )
    source = tmp_path / "Samples.java"
    source.write_text(
        "class Samples { public static void main(String[] args) {\n"
        "System.setOut(new java.io.PrintStream(System.out, true, java.nio.charset.StandardCharsets.UTF_8));\n"
        + body + "\n}}", encoding="utf-8",
    )
    run = subprocess.run([str(java), "-Dfile.encoding=UTF-8", str(source)],
                         capture_output=True, encoding="utf-8", check=True, timeout=30)
    actual = [part.strip() for part in run.stdout.split("\nEND\n")][:-1]
    assert actual == [expected(q) for q in snippets]


@pytest.mark.parametrize("proxy", [False, True])
def test_healthz(proxy):
    response = create_app(behind_proxy=proxy).test_client().get("/healthz")
    assert response.status_code == 200
    assert response.get_data(as_text=True) == "ok"
    assert response.headers["Cache-Control"] == "no-store"


def test_cookie_path_in_production():
    # 本番（nginx の /christmas/ の下）では、Cookie を /christmas/ にだけ送る
    assert create_app(behind_proxy=True).config["SESSION_COOKIE_PATH"] == "/christmas/"
    assert create_app(behind_proxy=False).config["SESSION_COOKIE_PATH"] is None
