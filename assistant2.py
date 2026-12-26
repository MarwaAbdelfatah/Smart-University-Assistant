import hmac
import os
import secrets
from datetime import timedelta
from functools import wraps

from flask import Flask, abort, jsonify, redirect, render_template, request, session, url_for
from openai import OpenAIError

from assistant import ask_with_tools_and_usage


def required_setting(name):
    value = os.getenv(name)
    if not value:
        raise ValueError(f"{name} must be set in the .env file.")
    return value

STAFF_USERNAME = required_setting("STAFF_USERNAME")
STAFF_PASSWORD = required_setting("STAFF_PASSWORD")

app = Flask(__name__)
app.config.update(
    SECRET_KEY=required_setting("FLASK_SECRET_KEY"),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
    MAX_CONTENT_LENGTH=16 * 1024,
)


def csrf_token():
    token = session.get("csrf_token")
    if token is None:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return token


def valid_csrf_token(token):
    expected = session.get("csrf_token")
    return bool(token and expected and hmac.compare_digest(token, expected))


def staff_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("staff_authenticated"):
            if request.path.startswith("/api/"):
                return jsonify(error="Please log in to continue."), 401
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        if not valid_csrf_token(request.form.get("csrf_token")):
            abort(400, "Invalid form token. Reload the page and try again.")

        username = request.form.get("username", "")
        password = request.form.get("password", "")
        username_matches = hmac.compare_digest(username, STAFF_USERNAME)
        password_matches = hmac.compare_digest(password, STAFF_PASSWORD)
        if username_matches and password_matches:
            session.clear()
            session["staff_authenticated"] = True
            session["csrf_token"] = secrets.token_urlsafe(32)
            session.permanent = True
            return redirect(url_for("index"))
        error = "Invalid username or password."

    return render_template("login.html", csrf_token=csrf_token(), error=error)


@app.get("/")
@staff_required
def index():
    return render_template("chat.html", csrf_token=csrf_token())


@app.post("/logout")
@staff_required
def logout():
    if not valid_csrf_token(request.form.get("csrf_token")):
        abort(400, "Invalid form token. Reload the page and try again.")
    session.clear()
    return redirect(url_for("login"))


@app.post("/api/chat")
@staff_required
def chat():
    if not valid_csrf_token(request.headers.get("X-CSRF-Token")):
        return jsonify(error="Invalid request token. Reload the page and try again."), 400

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="Send a JSON object with a question."), 400

    question = payload.get("question")
    if not isinstance(question, str) or not question.strip():
        return jsonify(error="Enter a question."), 400
    question = question.strip()
    if len(question) > 2000:
        return jsonify(error="Questions must be 2000 characters or fewer."), 400

    try:
        answer, usage = ask_with_tools_and_usage(question)
    except OpenAIError:
        app.logger.exception("The assistant API request failed.")
        return jsonify(error="The assistant service is unavailable. Please try again."), 502

    return jsonify(answer=answer, usage=usage)


if __name__ == "__main__":
    import webbrowser
    from waitress import create_server

    url = "http://127.0.0.1:8000/login"
    server = create_server(app, host="127.0.0.1", port=8000)
    if not webbrowser.open(url):
        print(f"Open this address in your browser: {url}")
    server.run()
