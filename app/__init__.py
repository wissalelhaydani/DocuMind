import json
import logging
import os
import secrets
import time
from pathlib import Path

import click
from dotenv import load_dotenv
from flask import Flask, g, jsonify, render_template, request
from werkzeug.exceptions import HTTPException
from werkzeug.security import generate_password_hash

from .models import Role, User, db
from .rag import ExtractiveProvider, OllamaProvider, SemanticEncoder, VectorStore


def create_app(config=None):
    load_dotenv()
    app = Flask(__name__)
    directory = Path(os.getenv("DATA_DIR", "data/runtime")).resolve()
    app.config.from_mapping(
        DATA_DIR=directory, SQLALCHEMY_DATABASE_URI=f"sqlite:///{(directory / 'documind.sqlite').as_posix()}",
        SECRET_KEY=os.getenv("SECRET_KEY"), SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("COOKIE_SECURE") == "1", PERMANENT_SESSION_LIFETIME=28800,
        MAX_CONTENT_LENGTH=int(os.getenv("MAX_REQUEST_BYTES", "52428800")),
        MAX_FILE_BYTES=int(os.getenv("MAX_FILE_BYTES", "10485760")), MAX_FILES=int(os.getenv("MAX_FILES", "5")),
        EMBEDDING_MODEL=os.getenv("EMBEDDING_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"),
        EMBEDDING_REVISION=os.getenv("EMBEDDING_REVISION"), PROVIDER=os.getenv("LLM_PROVIDER", "extractive"),
        OLLAMA_URL=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"),
        OLLAMA_MODEL=os.getenv("OLLAMA_MODEL", "qwen2.5:1.5b"), VERSION=os.getenv("APP_VERSION", "0.1.0"),
        BUILD=os.getenv("APP_BUILD", "local"), COMMIT=os.getenv("APP_COMMIT", ""), JENKINS_URL=os.getenv("JENKINS_URL"),
        REQUEST_LOGS=os.getenv("APP_REQUEST_LOGS") == "1",
    )
    app.config.update(config or {})
    directory = Path(app.config["DATA_DIR"])
    directory.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("HF_HOME", str(directory / "model-cache"))
    if not app.secret_key:
        path = directory / "session.key"
        try:
            descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(descriptor, "w") as stream:
                stream.write(secrets.token_hex(32))
        except FileExistsError:
            pass
        app.secret_key = path.read_text().strip()
        if len(app.secret_key) < 32:
            raise RuntimeError("Session key is incomplete.")
    if app.config["PROVIDER"] not in {"extractive", "ollama"}:
        raise ValueError("LLM_PROVIDER must be extractive or ollama.")
    db.init_app(app)
    app.extensions.update(
        encoder=app.config.get("TEST_ENCODER") or SemanticEncoder(app.config["EMBEDDING_MODEL"], app.config["EMBEDDING_REVISION"]),
        vectors=VectorStore(directory / "vectors"),
        provider=app.config.get("TEST_PROVIDER") or (
            OllamaProvider(app.config["OLLAMA_URL"], float(os.getenv("OLLAMA_TIMEOUT", "45")))
            if app.config["PROVIDER"] == "ollama" else ExtractiveProvider()
        ),
        started=time.monotonic(),
    )
    with app.app_context():
        db.create_all()
        with db.engine.begin() as connection:
            connection.exec_driver_sql("PRAGMA journal_mode=WAL")
            connection.exec_driver_sql("INSERT OR IGNORE INTO roles(name) VALUES ('ADMIN'), ('MEMBER'), ('VIEWER')")

    from .api import api, ops
    app.register_blueprint(api)
    app.register_blueprint(ops)

    @app.get("/")
    def home():
        return render_template("index.html")

    @app.errorhandler(HTTPException)
    def http_error(error):
        return jsonify(error={"code": error.code, "message": error.description}), error.code

    if app.config["REQUEST_LOGS"]:
        app.logger.setLevel(logging.INFO)

    @app.before_request
    def request_clock():
        g.started = time.perf_counter()

    @app.after_request
    def headers(response):
        response.headers.update({
            "Content-Security-Policy": "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
                                       "object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
            "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer",
        })
        if not response.cache_control.public:
            response.headers["Cache-Control"] = "no-store"
        if app.config["REQUEST_LOGS"] and request.blueprint in {"api", "ops"}:
            app.logger.info(json.dumps({
                "event": "http.request", "endpoint": request.endpoint, "method": request.method,
                "status": response.status_code, "duration_ms": round((time.perf_counter() - g.started) * 1000, 2),
            }))
        return response

    @app.cli.command("add-user")
    @click.argument("email")
    @click.option("--role", type=click.Choice(["ADMIN", "MEMBER", "VIEWER"]), default="ADMIN")
    @click.password_option()
    def add_user(email, role, password):
        if len(password) < 12 or "@" not in email or len(email) > 254:
            raise click.ClickException("Use a valid email and a password of at least 12 characters.")
        db.session.add(User(email=email.strip().lower(), password=generate_password_hash(password), role=role))
        db.session.commit()
        click.echo("Account created.")

    return app
