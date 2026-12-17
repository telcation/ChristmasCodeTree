import os

from flask import Flask, render_template
from werkzeug.middleware.proxy_fix import ProxyFix

from accounts import enable_accounts


def create_app(*, behind_proxy=False, settings=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.getenv("CHRISTMAS_SECRET_KEY"),
        STUDENTS_DB=os.getenv("CHRISTMAS_STUDENTS_DB"),
        LEARNING_DB=os.getenv("CHRISTMAS_LEARNING_DB"),
        MAX_CONTENT_LENGTH=2 * 1024 * 1024,
        SESSION_COOKIE_NAME="christmas_session",
        SESSION_COOKIE_SECURE=behind_proxy,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    app.config.update(settings or {})
    if behind_proxy:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_prefix=1)

    if app.config.get("REQUIRE_ACCOUNTS") or any(app.config[name] for name in ("STUDENTS_DB", "LEARNING_DB")):
        enable_accounts(app)
    else:
        @app.get("/")
        def index():
            return render_template("index.html")

    @app.after_request
    def security_headers(response):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    return app


behind_proxy = os.getenv("CHRISTMAS_TRUST_PROXY") == "1"
app = create_app(behind_proxy=behind_proxy, settings={"REQUIRE_ACCOUNTS": behind_proxy})
