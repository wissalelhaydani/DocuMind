from datetime import datetime, timezone

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.engine import Engine
import sqlite3

db = SQLAlchemy()


@event.listens_for(Engine, "connect")
def enable_sqlite_constraints(connection, _record):
    if isinstance(connection, sqlite3.Connection):
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA busy_timeout=5000")


def now():
    return datetime.now(timezone.utc)


class Role(db.Model):
    __tablename__ = "roles"
    name = db.Column(db.String(12), primary_key=True)


class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(254), nullable=False, unique=True)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.ForeignKey("roles.name"), nullable=False)
    created = db.Column(db.DateTime, default=now, nullable=False)


class Collection(db.Model):
    __tablename__ = "collections"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    owner_id = db.Column(db.ForeignKey("users.id"), nullable=False)
    __table_args__ = (db.UniqueConstraint("owner_id", "name"),)


class CollectionMember(db.Model):
    __tablename__ = "collection_members"
    collection_id = db.Column(db.ForeignKey("collections.id", ondelete="CASCADE"), primary_key=True)
    user_id = db.Column(db.ForeignKey("users.id"), primary_key=True)


class Document(db.Model):
    __tablename__ = "documents"
    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.ForeignKey("users.id"), nullable=False, index=True)
    collection_id = db.Column(db.ForeignKey("collections.id"), index=True)
    filename = db.Column(db.String(255), nullable=False)
    digest = db.Column(db.String(64), nullable=False)
    size = db.Column(db.Integer, nullable=False)
    content = db.deferred(db.Column(db.LargeBinary, nullable=False))
    kind = db.Column(db.String(8), nullable=False)
    category = db.Column(db.String(100), nullable=False, default="")
    tags = db.Column(db.JSON, nullable=False, default=list)
    created = db.Column(db.DateTime, default=now, nullable=False)
    pages = db.Column(db.Integer)
    status = db.Column(db.String(12), nullable=False)
    error = db.Column(db.String(250))
    chunks = db.relationship("Chunk", cascade="all, delete-orphan", order_by="Chunk.id")
    __table_args__ = (db.UniqueConstraint("owner_id", "digest"),)


class Chunk(db.Model):
    __tablename__ = "document_chunks"
    id = db.Column(db.Integer, primary_key=True)
    document_id = db.Column(db.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    page = db.Column(db.Integer)
    section = db.Column(db.String(250))
    text = db.Column(db.Text, nullable=False)
    vector = db.deferred(db.Column(db.LargeBinary, nullable=False))
    model = db.Column(db.String(300), nullable=False)
    __table_args__ = ({"sqlite_autoincrement": True},)


class Conversation(db.Model):
    __tablename__ = "conversations"
    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.ForeignKey("users.id"), nullable=False, index=True)
    title = db.Column(db.String(120), nullable=False)
    created = db.Column(db.DateTime, default=now, nullable=False)
    messages = db.relationship("Message", cascade="all, delete-orphan", order_by="Message.id")


class Message(db.Model):
    __tablename__ = "messages"
    id = db.Column(db.Integer, primary_key=True)
    conversation_id = db.Column(db.ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True)
    question = db.Column(db.Text, nullable=False)
    answer = db.Column(db.Text, nullable=False)
    mode = db.Column(db.String(20), nullable=False)
    created = db.Column(db.DateTime, default=now, nullable=False)
    metrics = db.Column(db.JSON, nullable=False)
    configuration = db.Column(db.JSON, nullable=False)
    sources = db.relationship("MessageSource", cascade="all, delete-orphan", order_by="MessageSource.rank")
    feedback = db.relationship("Feedback", cascade="all, delete-orphan", uselist=False)


class MessageSource(db.Model):
    __tablename__ = "message_sources"
    message_id = db.Column(db.ForeignKey("messages.id", ondelete="CASCADE"), primary_key=True)
    rank = db.Column(db.Integer, primary_key=True)
    document_id = db.Column(db.ForeignKey("documents.id", ondelete="SET NULL"))
    evidence = db.Column(db.JSON, nullable=False)


class Feedback(db.Model):
    __tablename__ = "feedback"
    message_id = db.Column(db.ForeignKey("messages.id", ondelete="CASCADE"), primary_key=True)
    value = db.Column(db.Integer, db.CheckConstraint("value IN (-1, 1)"), nullable=False)
    created = db.Column(db.DateTime, default=now, nullable=False)


class RagConfiguration(db.Model):
    __tablename__ = "rag_configurations"
    id = db.Column(db.Integer, primary_key=True)
    values = db.Column(db.JSON, nullable=False)
    created = db.Column(db.DateTime, default=now, nullable=False)


class EvaluationRun(db.Model):
    __tablename__ = "evaluation_runs"
    id = db.Column(db.Integer, primary_key=True)
    created = db.Column(db.DateTime, default=now, nullable=False)
    configuration = db.Column(db.JSON, nullable=False)
    results = db.relationship("EvaluationResult", cascade="all, delete-orphan")


class EvaluationResult(db.Model):
    __tablename__ = "evaluation_results"
    run_id = db.Column(db.ForeignKey("evaluation_runs.id", ondelete="CASCADE"), primary_key=True)
    name = db.Column(db.String(80), primary_key=True)
    metrics = db.Column(db.JSON, nullable=False)


class AuditLog(db.Model):
    __tablename__ = "audit_logs"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.ForeignKey("users.id"), index=True)
    action = db.Column(db.String(80), nullable=False)
    created = db.Column(db.DateTime, default=now, nullable=False)
