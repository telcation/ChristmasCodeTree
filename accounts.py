import json
import re
import secrets
import sqlite3
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

import click
from flask import abort, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash


SCHEMA = """
CREATE TABLE IF NOT EXISTS credentials (student TEXT PRIMARY KEY, hash TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS progress (student TEXT PRIMARY KEY, revision INTEGER NOT NULL, data TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS answers (
    student TEXT NOT NULL, operation TEXT NOT NULL, question TEXT NOT NULL, choice TEXT NOT NULL,
    first_correct INTEGER NOT NULL, PRIMARY KEY (student, operation)
);
CREATE TABLE IF NOT EXISTS login_limits (address TEXT PRIMARY KEY, window INTEGER NOT NULL, attempts INTEGER NOT NULL);
"""
THEMES = {"auto", "christmas", "new-year", "sakura", "knowledge"}


def blank():
    return dict(version=1, welcomeSeen=False, history={}, mastered=[], favorites=[],
                readGifts=[], theme="auto", reducedMotion=False)


@contextmanager
def database(path, *, readonly=False):
    target = Path(path).resolve().as_uri() + "?mode=ro" if readonly else path
    connection = sqlite3.connect(target, uri=readonly)
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def registered(path, student):
    with database(path, readonly=True) as db:
        return db.execute("SELECT 1 FROM students WHERE student_id = ?", (student,)).fetchone() is not None


def load_state(db, student):
    row = db.execute("SELECT revision, data FROM progress WHERE student = ?", (student,)).fetchone()
    return (row[0], json.loads(row[1])) if row else (0, blank())


def validate_backup(data, questions, gifts):
    def ids(key, allowed):
        values = data.get(key)
        return (isinstance(values, list) and all(isinstance(v, str) and v in allowed for v in values)
                and len(values) == len(set(values)))

    if (not isinstance(data, dict) or type(data.get("version")) is not int or data["version"] != 1
            or type(data.get("welcomeSeen")) is not bool or type(data.get("reducedMotion")) is not bool
            or not isinstance(data.get("theme"), str) or data["theme"] not in THEMES
            or not isinstance(data.get("history"), dict)
            or not ids("mastered", questions) or not ids("favorites", questions) or not ids("readGifts", gifts)):
        raise ValueError
    cleaned = {key: data[key] for key in blank()}
    cleaned["history"] = {}
    for key, row in data["history"].items():
        if key not in questions or not isinstance(row, dict):
            raise ValueError
        attempts, correct, last, timestamp = (row.get(k) for k in ("attempts", "correct", "lastCorrect", "lastAt"))
        if (type(attempts) is not int or type(correct) is not int or not 0 <= correct <= attempts < 2**45
                or attempts == 0 or type(last) is not bool or (last and not correct)
                or (not last and correct == attempts) or not isinstance(timestamp, str)):
            raise ValueError
        if datetime.fromisoformat(timestamp).tzinfo is None:
            raise ValueError
        cleaned["history"][key] = dict(attempts=attempts, correct=correct, lastCorrect=last, lastAt=timestamp)
    if set(cleaned["mastered"]) != {key for key, row in cleaned["history"].items() if row["correct"]}:
        raise ValueError
    return cleaned


def enable_accounts(app):
    roster, learning = (app.config[key] for key in ("STUDENTS_DB", "LEARNING_DB"))
    if not roster or not learning or not app.secret_key or len(app.secret_key) < 32:
        raise RuntimeError("Set CHRISTMAS_STUDENTS_DB, CHRISTMAS_LEARNING_DB and a secret of at least 32 characters.")
    roster, learning = Path(roster).resolve(), Path(learning).resolve()
    if roster == learning or (learning.exists() and roster.exists() and roster.samefile(learning)):
        raise RuntimeError("The roster and learning SQLite files must be distinct.")
    with database(learning) as db:
        db.executescript(SCHEMA)
    data_dir = Path(app.static_folder) / "data"
    questions = {q["id"]: q for q in json.loads((data_dir / "questions.json").read_text(encoding="utf-8"))}
    gifts = {g["id"] for g in json.loads((data_dir / "gifts.json").read_text(encoding="utf-8"))}
    dummy_hash = generate_password_hash(secrets.token_urlsafe(24))

    def csrf():
        if "csrf" not in session:
            session["csrf"] = secrets.token_urlsafe(32)
        return session["csrf"]

    def check_csrf(value):
        if not isinstance(value, str) or not value.isascii() or not secrets.compare_digest(csrf(), value):
            abort(403)

    def student():
        sid = session.get("student")
        return sid if sid and registered(roster, sid) else None

    @app.errorhandler(sqlite3.Error)
    def unavailable(_error):
        return "学習サービスは一時的に利用できません。", 503

    @app.after_request
    def private(response):
        if request.endpoint != "static":
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/")
    def index():
        if not student():
            return redirect(url_for("login"))
        return render_template("index.html", account_csrf=csrf())

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "GET":
            return render_template("login.html", csrf=csrf())
        check_csrf(request.form.get("csrf"))
        sid = request.form.get("student", "").strip()
        code = request.form.get("code", "")
        now = int(time.time()) // 900
        address = request.remote_addr or "local"
        with database(learning) as db:
            db.execute("DELETE FROM login_limits WHERE window < ?", (now,))
            attempts = db.execute(
                """INSERT INTO login_limits VALUES (?, ?, 1)
                   ON CONFLICT(address) DO UPDATE SET attempts = attempts + 1
                   RETURNING attempts""", (address, now),
            ).fetchone()[0]
            credential = db.execute("SELECT hash FROM credentials WHERE student = ?", (sid,)).fetchone()
        if attempts > 30:
            return render_template("login.html", csrf=csrf(), error="時間をおいて再試行してください。"), 429
        exists = re.fullmatch(r"[0-9]{6}", sid) and registered(roster, sid)
        verified = len(code) <= 128 and check_password_hash(credential[0] if credential else dummy_hash, code)
        if not (exists and credential and verified):
            return render_template("login.html", csrf=csrf(), error="受講者番号またはアクセスコードを確認してください。"), 401
        session.clear()
        session["student"] = sid
        return redirect(url_for("index"), code=303)

    @app.post("/logout")
    def logout():
        check_csrf(request.form.get("csrf"))
        session.clear()
        return redirect(url_for("login"), code=303)

    @app.route("/api/progress", methods=["GET", "POST"])
    def progress():
        sid = student()
        if not sid:
            return jsonify(error="再ログインしてください。"), 401
        if request.method == "POST":
            check_csrf(request.headers.get("X-CSRF-Token"))
            body = request.get_json(silent=True)
            if not isinstance(body, dict):
                abort(400)
        with database(learning) as db:
            if request.method == "GET":
                revision, state = load_state(db, sid)
                return jsonify(state=state, revision=revision)
            db.execute("BEGIN IMMEDIATE")
            revision, state = load_state(db, sid)
            action = body.get("action")
            value = body.get("value")
            first = False
            if action == "answer":
                if not isinstance(value, dict):
                    abort(400)
                qid, choice, operation = (value.get(k) for k in ("question", "choice", "operation"))
                if not all(isinstance(v, str) for v in (qid, choice, operation)) or not re.fullmatch(r"[0-9a-f]{32}", operation):
                    abort(400)
                q = questions.get(qid)
                if not q or choice not in {c["id"] for c in q["choices"]}:
                    abort(400)
                previous = db.execute("SELECT question, choice, first_correct FROM answers WHERE student = ? AND operation = ?",
                                      (sid, operation)).fetchone()
                if previous:
                    if previous[:2] != (qid, choice):
                        abort(409)
                    return jsonify(state=state, revision=revision, first=bool(previous[2]))
                correct = choice == q["correctChoiceId"]
                row = state["history"].get(qid, {"attempts": 0, "correct": 0})
                first = correct and row["correct"] == 0
                if first:
                    state["mastered"].append(qid)
                state["history"][qid] = dict(attempts=row["attempts"] + 1, correct=row["correct"] + int(correct),
                                             lastCorrect=correct, lastAt=datetime.now(timezone.utc).isoformat())
                db.execute("INSERT INTO answers VALUES (?, ?, ?, ?, ?)", (sid, operation, qid, choice, first))
            elif action in ("replace", "reset"):
                if type(body.get("revision")) is not int or body["revision"] != revision:
                    return jsonify(state=state, revision=revision, error="別の端末で更新されました。内容を確認して再試行してください。"), 409
                try:
                    state = blank() if action == "reset" else validate_backup(value, questions, gifts)
                except ValueError:
                    abort(400)
            elif action == "welcome":
                state["welcomeSeen"] = True
            elif action == "theme" and isinstance(value, str) and value in THEMES:
                state["theme"] = value
            elif action == "motion" and type(value) is bool:
                state["reducedMotion"] = value
            elif action == "gift" and isinstance(value, str) and value in gifts:
                if value not in state["readGifts"]:
                    state["readGifts"].append(value)
            elif action == "favorite" and isinstance(value, dict):
                qid, enabled = value.get("question"), value.get("enabled")
                if not isinstance(qid, str) or qid not in questions or type(enabled) is not bool:
                    abort(400)
                favorites = state["favorites"]
                if enabled and qid not in favorites:
                    favorites.append(qid)
                if not enabled and qid in favorites:
                    favorites.remove(qid)
            else:
                abort(400)
            revision += 1
            db.execute("""INSERT INTO progress VALUES (?, ?, ?) ON CONFLICT(student)
                          DO UPDATE SET revision = excluded.revision, data = excluded.data""",
                       (sid, revision, json.dumps(state, ensure_ascii=False)))
        return jsonify(state=state, revision=revision, first=first)

    @app.cli.command("issue-code")
    @click.argument("student_number")
    def issue_code(student_number):
        """Issue or rotate a registered student's access code."""
        if not re.fullmatch(r"[0-9]{6}", student_number) or not registered(roster, student_number):
            raise click.ClickException("登録済みの6桁の受講者番号を指定してください。")
        code = secrets.token_urlsafe(15)
        with database(learning) as db:
            db.execute("""INSERT INTO credentials VALUES (?, ?) ON CONFLICT(student)
                          DO UPDATE SET hash = excluded.hash""", (student_number, generate_password_hash(code)))
        click.echo(code)
