import logging

from flask import abort, current_app
from sqlalchemy import or_, select

from .models import AuditLog, Chunk, Collection, CollectionMember, Document, RagConfiguration, db
from .rag import chunks, extract


def audit(user, action):
    db.session.add(AuditLog(user_id=user.id, action=action))


def scope(user):
    shared = select(CollectionMember.collection_id).where(CollectionMember.user_id == user.id)
    owned = select(Collection.id).where(Collection.owner_id == user.id)
    return select(Document) if user.role == "ADMIN" else select(Document).where(or_(
        Document.owner_id == user.id, Document.collection_id.in_(shared), Document.collection_id.in_(owned)
    ))


def collections(user):
    query = select(Collection)
    if user.role == "ADMIN":
        return query
    shared = select(CollectionMember.collection_id).where(CollectionMember.user_id == user.id)
    return query.where(or_(Collection.owner_id == user.id, Collection.id.in_(shared)))


def document_for(user, document_id, write=False):
    document = db.session.scalar(scope(user).where(Document.id == document_id))
    if document is None or (write and user.role != "ADMIN" and (
            user.role != "MEMBER" or document.owner_id != user.id)):
        abort(404, "Document not found.")
    return document


def settings():
    latest = db.session.scalar(select(RagConfiguration).order_by(RagConfiguration.id.desc()).limit(1))
    return latest.values if latest else {
        "top_k": 4, "chunk_size": 112, "overlap": 18, "threshold": 0.42,
        "model": current_app.config["OLLAMA_MODEL"], "temperature": 0.1, "max_tokens": 350,
    }


def index_document(document):
    encoder = current_app.extensions["encoder"]
    configuration = settings()
    starting_status = document.status
    if starting_status != "Indexed":
        document.status = "Processing"
        db.session.commit()
    try:
        pages, parts = extract(document.kind, document.content)
        length = min(configuration["chunk_size"], encoder.limit)
        overlap = min(configuration["overlap"], length - 1)
        passages = [(page, section, passage) for page, section, text in parts
                    for passage in chunks(text, encoder.spans, length, overlap)]
        if not passages:
            raise ValueError("No indexable tokens were found.")
        if len(passages) > 5000:
            raise ValueError("Chunk count exceeds the ingestion limit.")
        vectors = encoder.encode([text for _, _, text in passages])
        identity = encoder.identity
        document.chunks.clear()
        document.chunks.extend(
            Chunk(page=page, section=section, text=text, vector=vector.astype("float32").tobytes(), model=identity)
            for (page, section, text), vector in zip(passages, vectors, strict=True)
        )
        document.pages, document.status, document.error = pages, "Indexed", None
        db.session.commit()
    except Exception as error:
        db.session.rollback()
        logging.getLogger(__name__).warning("Indexing failed for document %s (%s)", document.id, type(error).__name__)
        document.status = "Indexed" if starting_status == "Indexed" else "Failed"
        document.error = str(error)[:250] if isinstance(error, ValueError) else "Indexing unavailable. Check the embedding model and retry."
        db.session.commit()


def describe(document, include_chunks=False):
    result = {
        "id": document.id, "filename": document.filename, "kind": document.kind, "size": document.size,
        "created": document.created.isoformat(), "owner_id": document.owner_id, "pages": document.pages,
        "chunk_count": len(document.chunks), "collection_id": document.collection_id, "status": document.status,
        "error": document.error, "category": document.category, "tags": document.tags,
    }
    if include_chunks:
        result["chunks"] = [{"id": c.id, "text": c.text, "page": c.page, "section": c.section} for c in document.chunks]
    return result
