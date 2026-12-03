import re
import zlib

import numpy as np
import pytest
from werkzeug.security import generate_password_hash

from app import create_app
from app.models import User, db
from app.rag import LLMProvider


class TestEncoder:
    identity = "test@unit"
    limit = 126

    @staticmethod
    def spans(text):
        return [match.span() for match in re.finditer(r"\S+", text)]

    @staticmethod
    def encode(texts):
        vectors = np.zeros((len(texts), 512), dtype=np.float32)
        for vector, text in zip(vectors, texts, strict=True):
            for word in re.findall(r"\w+", text.lower()):
                vector[zlib.crc32(word.encode()) % len(vector)] += 1
            norm = np.linalg.norm(vector)
            if norm:
                vector /= norm
        return vectors


class MockProvider(LLMProvider):
    mode = "mock"

    def generate(self, question, sources, settings):
        return sources[0]["text"] + " [1]"


@pytest.fixture
def app(tmp_path):
    application = create_app({
        "TESTING": True, "SECRET_KEY": "test-secret", "DATA_DIR": tmp_path,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'test.db').as_posix()}",
        "TEST_ENCODER": TestEncoder(), "TEST_PROVIDER": MockProvider(), "MAX_FILE_BYTES": 1024,
    })
    with application.app_context():
        for role in ("ADMIN", "MEMBER", "VIEWER"):
            db.session.add(User(email=f"{role.lower()}@example.test", role=role,
                                password=generate_password_hash("test-password-long")))
        db.session.commit()
    return application


@pytest.fixture
def authenticate(app):
    def as_user(role="ADMIN"):
        client = app.test_client()
        token = client.get("/api/v1/auth/session").json["csrf"]
        response = client.post("/api/v1/auth/login", headers={"X-CSRF-Token": token},
                               json={"email": f"{role.lower()}@example.test", "password": "test-password-long"})
        assert response.status_code == 200
        return client, {"X-CSRF-Token": response.json["csrf"]}
    return as_user
