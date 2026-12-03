import io
import re
import secrets
import time
from collections import Counter, defaultdict, deque
from hashlib import sha256
from pathlib import Path
from statistics import mean
from threading import Lock
from typing import Literal

from flask import Blueprint, abort, current_app, g, jsonify, request, send_file, session
from pydantic import BaseModel, Field, ValidationError, model_validator
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from .models import (Chunk, Collection, CollectionMember, Conversation, Document, EvaluationRun,
                     Feedback, Message, MessageSource, RagConfiguration, User, db, now)
from .rag import answer_question
from .services import audit, collections, describe, document_for, index_document, scope, settings

api = Blueprint("api", __name__, url_prefix="/api/v1")
ops = Blueprint("ops", __name__, url_prefix="/api")
dummy_password = generate_password_hash(secrets.token_hex(32))


class Login(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=256)


class RoleInput(BaseModel):
    role: Literal["ADMIN", "MEMBER", "VIEWER"]


class Account(Login, RoleInput):
    password: str = Field(min_length=12, max_length=256)


class Title(BaseModel):
    title: str = Field(min_length=1, max_length=120, pattern=r"\S")


class CollectionInput(BaseModel):
    name: str = Field(min_length=1, max_length=100, pattern=r"\S")


class Share(BaseModel):
    user_id: int = Field(gt=0)


class Ask(BaseModel):
    conversation_id: int = Field(gt=0)
    question: str = Field(min_length=1, max_length=400, pattern=r"\S")
    collection_id: int | None = Field(default=None, gt=0)
    document_ids: list[int] | None = Field(default=None, max_length=100)


class Vote(BaseModel):
    message_id: int = Field(gt=0)
    value: Literal[-1, 1]


class Settings(BaseModel):
    top_k: int = Field(ge=1, le=10)
    chunk_size: int = Field(ge=24, le=512)
    overlap: int = Field(ge=0, le=128)
    threshold: float = Field(ge=0.1, le=1)
    model: str = Field(min_length=1, max_length=100, pattern=r"^[\w./:-]+$")
    temperature: float = Field(ge=0, le=1)
    max_tokens: int = Field(ge=32, le=1024)

    @model_validator(mode="after")
    def overlap_is_smaller(self):
        if self.overlap >= self.chunk_size:
            raise ValueError("Overlap must be smaller than chunk size.")
        return self


def body(schema):
    try:
        return schema.model_validate(request.get_json())
    except ValidationError as exc:
        fields = ", ".join(".".join(map(str, error["loc"])) or "request" for error in exc.errors())
        abort(400, f"Invalid fields: {fields}.")


def csrf():
    return session.setdefault("csrf", secrets.token_urlsafe(32))


def require(*roles):
    if g.user.role not in roles:
        abort(403, "Insufficient permissions.")


def limited(key, maximum, period):
    counters, lock = current_app.extensions.setdefault("rate_limits", ({}, Lock()))
    clock = time.monotonic()
    with lock:
        if len(counters) >= 4096:
            for name in [name for name, hits in counters.items() if not hits or hits[-1] <= clock - 300]:
                del counters[name]
            if key not in counters and len(counters) >= 4096:
                abort(429, "Too many requests. Try again later.")
        hits = counters.setdefault(key, deque())
        while hits and hits[0] <= clock - period:
            hits.popleft()
        if len(hits) >= maximum:
            abort(429, "Too many requests. Try again later.")
        hits.append(clock)


@api.before_request
def protect():
    g.user = db.session.get(User, session.get("uid")) if session.get("uid") else None
    if request.endpoint not in {"api.login", "api.session_token"} and g.user is None:
        abort(401, "Sign in to continue.")
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        existing = session.get("csrf", "")
        if not existing or not secrets.compare_digest(existing.encode(), request.headers.get("X-CSRF-Token", "").encode()):
            abort(403, "Invalid CSRF token.")


@api.get("/auth/session")
def session_token():
    return jsonify(csrf=csrf(), user=user_data(g.user) if g.user else None)


def user_data(user):
    return {"id": user.id, "email": user.email, "role": user.role}


@api.post("/auth/login")
def login():
    limited(("login", request.remote_addr), 8, 300)
    form = body(Login)
    user = db.session.scalar(select(User).where(User.email == form.email.strip().lower()))
    if not check_password_hash(user.password if user else dummy_password, form.password) or user is None:
        abort(401, "Invalid email or password.")
    session.clear()
    session.permanent = True
    session["uid"] = user.id
    audit(user, "login")
    db.session.commit()
    return jsonify(user=user_data(user), csrf=csrf())


@api.post("/auth/logout")
def logout():
    audit(g.user, "logout")
    db.session.commit()
    session.clear()
    return "", 204


@api.get("/auth/me")
def me():
    return jsonify(user_data(g.user))


@api.route("/users", methods=["GET", "POST"])
def users():
    require("ADMIN")
    if request.method == "GET":
        return jsonify([user_data(user) for user in db.session.scalars(select(User).order_by(User.email))])
    form = body(Account)
    email = form.email.strip().lower()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        abort(400, "Invalid email address.")
    user = User(email=email, password=generate_password_hash(form.password), role=form.role)
    db.session.add(user)
    audit(g.user, "user.create")
    commit_unique("Email already exists.")
    return jsonify(user_data(user)), 201


@api.patch("/users/<int:user_id>")
def user_role(user_id):
    require("ADMIN")
    user = db.session.get(User, user_id)
    if user is None:
        abort(404, "Account not found.")
    role = body(RoleInput).role
    if user.id == g.user.id and role != "ADMIN":
        abort(400, "You cannot remove your own administrator role.")
    user.role = role
    audit(g.user, "user.role.update")
    db.session.commit()
    return jsonify(user_data(user))


def commit_unique(message):
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        abort(409, message)


@api.route("/collections", methods=["GET", "POST"])
def collection_list():
    if request.method == "GET":
        return jsonify([{"id": c.id, "name": c.name, "owner_id": c.owner_id}
                        for c in db.session.scalars(collections(g.user).order_by(Collection.name))])
    require("ADMIN", "MEMBER")
    collection = Collection(name=body(CollectionInput).name.strip(), owner_id=g.user.id)
    db.session.add(collection)
    audit(g.user, "collection.create")
    commit_unique("Collection name already exists.")
    return jsonify(id=collection.id, name=collection.name), 201


@api.post("/collections/<int:collection_id>/members")
def collection_share(collection_id):
    require("ADMIN")
    user_id = body(Share).user_id
    if db.session.get(Collection, collection_id) is None or db.session.get(User, user_id) is None:
        abort(404, "Collection or user not found.")
    db.session.merge(CollectionMember(collection_id=collection_id, user_id=user_id))
    audit(g.user, "collection.share")
    db.session.commit()
    return "", 204


@api.get("/documents")
def documents():
    return jsonify([describe(row) for row in db.session.scalars(scope(g.user).order_by(Document.created.desc()))])


@api.post("/documents/upload")
def upload():
    require("ADMIN", "MEMBER")
    limited(("upload", g.user.id), 15, 60)
    files = request.files.getlist("files")
    if not 1 <= len(files) <= current_app.config["MAX_FILES"]:
        abort(400, "Choose a supported number of files.")
    collection = None
    if request.form.get("collection_id"):
        collection_id = request.form.get("collection_id", type=int)
        collection = db.session.scalar(collections(g.user).where(Collection.id == collection_id))
        if collection is None or (collection.owner_id != g.user.id and g.user.role != "ADMIN"):
            abort(403, "You cannot upload to this collection.")
    created, errors = [], []
    for file in files:
        filename = secure_filename(file.filename or "")[:255]
        kind = Path(filename).suffix.lower().lstrip(".")
        if kind == "markdown":
            kind = "md"
        limit = current_app.config["MAX_FILE_BYTES"]
        data = file.stream.read(limit + 1)
        if kind not in {"pdf", "docx", "txt", "md"} or not 0 < len(data) <= limit:
            errors.append({"filename": filename, "message": "Unsupported format, empty file or file exceeds the size limit."})
            continue
        document = Document(owner_id=g.user.id, collection_id=collection.id if collection else None,
                            filename=filename, content=data, digest=sha256(data).hexdigest(), kind=kind, size=len(data),
                            status="Pending", category=request.form.get("category", "")[:100],
                            tags=[tag.strip()[:40] for tag in request.form.get("tags", "").split(",")[:12] if tag.strip()])
        db.session.add(document)
        audit(g.user, "document.upload")
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            errors.append({"filename": filename, "message": "Duplicate document."})
            continue
        index_document(document)
        created.append(describe(document))
    return jsonify(documents=created, errors=errors), 201 if created else 400


@api.route("/documents/<int:document_id>", methods=["GET", "DELETE"])
def document_detail(document_id):
    document = document_for(g.user, document_id, write=request.method == "DELETE")
    if request.method == "DELETE":
        db.session.delete(document)
        audit(g.user, "document.delete")
        db.session.commit()
        return "", 204
    return jsonify(describe(document, include_chunks=True))


@api.get("/documents/<int:document_id>/download")
def download(document_id):
    document = document_for(g.user, document_id)
    return send_file(io.BytesIO(document.content), mimetype="application/octet-stream", as_attachment=True,
                     download_name=document.filename)


@api.post("/documents/<int:document_id>/reindex")
def reindex(document_id):
    document = document_for(g.user, document_id, write=True)
    limited(("upload", g.user.id), 15, 60)
    audit(g.user, "document.reindex")
    db.session.commit()
    index_document(document)
    return jsonify(describe(document)), 422 if document.error else 200


def conversation_for(conversation_id):
    conversation = db.session.scalar(select(Conversation).where(
        Conversation.id == conversation_id, Conversation.owner_id == g.user.id))
    if conversation is None:
        abort(404, "Conversation not found.")
    return conversation


def conversation_data(conversation):
    return {"id": conversation.id, "title": conversation.title, "created": conversation.created.isoformat()}


@api.route("/conversations", methods=["GET", "POST"])
def conversations():
    if request.method == "GET":
        rows = db.session.scalars(select(Conversation).where(
            Conversation.owner_id == g.user.id).order_by(Conversation.id.desc()))
        return jsonify([conversation_data(row) for row in rows])
    conversation = Conversation(owner_id=g.user.id, title=body(Title).title.strip())
    db.session.add(conversation)
    db.session.commit()
    return jsonify(conversation_data(conversation)), 201


@api.route("/conversations/<int:conversation_id>", methods=["PATCH", "DELETE"])
def conversation_detail(conversation_id):
    conversation = conversation_for(conversation_id)
    if request.method == "DELETE":
        db.session.delete(conversation)
        db.session.commit()
        return "", 204
    conversation.title = body(Title).title.strip()
    db.session.commit()
    return jsonify(conversation_data(conversation))


def message_data(message):
    return {"id": message.id, "question": message.question, "answer": message.answer, "mode": message.mode,
            "metrics": message.metrics, "sources": [dict(source.evidence, document_id=source.document_id)
                                                     for source in message.sources],
            "feedback": message.feedback.value if message.feedback else None}


@api.get("/conversations/<int:conversation_id>/messages")
def messages(conversation_id):
    return jsonify([message_data(message) for message in conversation_for(conversation_id).messages])


@api.post("/chat")
def chat():
    form = body(Ask)
    conversation = conversation_for(form.conversation_id)
    limited(("chat", g.user.id), 20, 60)
    query = scope(g.user).where(Document.status == "Indexed")
    if form.collection_id is not None:
        query = query.where(Document.collection_id == form.collection_id)
    if form.document_ids is not None:
        query = query.where(Document.id.in_(form.document_ids))
    visible = {document.id: document for document in db.session.scalars(query)}
    encoder = current_app.extensions["encoder"]
    config = settings()
    provider = current_app.extensions["provider"]
    try:
        rows = list(db.session.scalars(select(Chunk).where(
            Chunk.document_id.in_(visible), Chunk.model == encoder.identity).order_by(Chunk.id))) if visible else []
        answer, sources, mode, metrics = answer_question(
            form.question.strip(), rows, visible, encoder, current_app.extensions["vectors"], provider, config)
    except (OSError, RuntimeError, ImportError):
        current_app.logger.warning("Retrieval unavailable")
        abort(503, "Retrieval is unavailable. Check model setup.")
    message = Message(conversation_id=conversation.id, question=form.question.strip(), answer=answer,
                      mode=mode, metrics=metrics, configuration={**config, "provider": provider.mode,
                      "embedding_model": encoder.identity if rows else None})
    message.sources.extend(MessageSource(rank=source["rank"], document_id=source["document_id"], evidence=source)
                           for source in sources)
    db.session.add(message)
    db.session.commit()
    return jsonify(message_data(message)), 201


@api.post("/feedback")
def feedback():
    form = body(Vote)
    message = db.session.get(Message, form.message_id)
    if message is None:
        abort(404, "Message not found.")
    conversation_for(message.conversation_id)
    db.session.merge(Feedback(message_id=message.id, value=form.value, created=now()))
    db.session.commit()
    return "", 204


@api.route("/settings", methods=["GET", "PUT"])
def config_api():
    require("ADMIN")
    if request.method == "PUT":
        db.session.add(RagConfiguration(values=body(Settings).model_dump()))
        audit(g.user, "settings.update")
        db.session.commit()
    return jsonify(settings())


@api.get("/dashboard/kpis")
@api.get("/analytics")
def analytics():
    visible = list(db.session.scalars(scope(g.user)))
    query = select(Conversation)
    if g.user.role != "ADMIN":
        query = query.where(Conversation.owner_id == g.user.id)
    chats = list(db.session.scalars(query))
    messages = list(db.session.scalars(select(Message).where(
        Message.conversation_id.in_([c.id for c in chats])).order_by(Message.id)))
    feedback = [message.feedback.value for message in messages if message.feedback]
    days = Counter(message.created.date().isoformat() for message in messages)
    votes = defaultdict(list)
    groups = defaultdict(list)
    accessed = Counter(source.document_id for message in messages for source in message.sources if source.document_id)
    for message in messages:
        configuration = message.configuration
        groups[(configuration["top_k"], configuration["threshold"], message.mode)].append(message.metrics["total_ms"])
        if message.feedback:
            votes[message.feedback.created.date().isoformat()].append(message.feedback.value)
    runs = list(db.session.scalars(select(EvaluationRun).order_by(EvaluationRun.id.desc()).limit(10)))
    metrics = {key: mean(values) if (values := [m.metrics[key] for m in messages if m.metrics[key] is not None]) else None
               for key in ("total_ms", "retrieval_ms", "generation_ms", "retrieved", "similarity")}
    return jsonify(
        documents=len(visible), indexed=sum(d.status == "Indexed" for d in visible), chunks=sum(len(d.chunks) for d in visible),
        conversations=len(chats), answered=sum(bool(re.search(r"\[\d+\]", m.answer)) for m in messages), questions=len(messages),
        metrics=metrics, feedback_rate=len(feedback) / len(messages) if messages else None,
        positive_feedback=feedback.count(1), negative_feedback=feedback.count(-1), days=days,
        kinds=Counter(d.kind.upper() for d in visible), latency=[m.metrics["total_ms"] for m in messages[-30:]],
        activity=[{"title": d.filename, "status": d.status, "created": d.created.isoformat()}
                  for d in sorted(visible, key=lambda d: d.created, reverse=True)[:6]],
        top_documents=[{"filename": d.filename, "count": accessed[d.id]}
                       for d in sorted(visible, key=lambda row: accessed[row.id], reverse=True)[:5] if accessed[d.id]],
        votes={day: mean(value) for day, value in sorted(votes.items())},
        configurations=[{"label": f"K={k} · {threshold:g} · {mode}", "latency": mean(latencies)}
                        for (k, threshold, mode), latencies in groups.items()],
        evaluations=[{"created": run.created.isoformat(), "configuration": run.configuration,
                      "results": {result.name: result.metrics for result in run.results}} for run in runs],
    )


@ops.get("/health")
def health():
    cfg = current_app.config
    return jsonify(status="ok", version=cfg["VERSION"], build=cfg["BUILD"], commit=cfg["COMMIT"])


@ops.get("/ready")
def ready():
    return system_status()


@api.get("/system")
def system_status():
    app = current_app
    try:
        db.session.execute(text("SELECT 1"))
        database = "ok"
    except SQLAlchemyError:
        database = "unavailable"
    store = app.extensions["vectors"]
    vector = "ok" if store.directory.is_dir() else "unavailable"
    encoder = app.extensions["encoder"]
    provider = app.extensions["provider"]
    config = app.config
    available = provider.available(settings()["model"]) if provider.mode == "ollama" and database == "ok" else None
    healthy = database == vector == "ok"
    data = dict(health().get_json(), status="ready" if healthy else "unavailable", database=database, vector_store=vector,
                embeddings="loaded" if getattr(encoder, "_model", None) is not None else "not loaded",
                embedding_model=config["EMBEDDING_MODEL"], provider=provider.mode, ollama_available=available,
                uptime_s=int(time.monotonic() - app.extensions["started"]))
    if request.blueprint == "api":
        data["jenkins_url"] = config["JENKINS_URL"]
    return jsonify(data), 200 if healthy else 503
