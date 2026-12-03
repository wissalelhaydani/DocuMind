from io import BytesIO
from json import dumps
from types import SimpleNamespace

import fitz
import httpx
import numpy as np
import pytest
from docx import Document

from app.rag import OllamaProvider, REFUSAL, SYSTEM_PROMPT, VectorStore, answer_question, chunks, extract


def test_extract_formats():
    with fitz.open() as pdf:
        pdf.new_page().insert_text((50, 50), "Remote policy")
        assert extract("pdf", pdf.tobytes()) == (1, [(1, None, "Remote policy")])
    word = Document()
    word.add_heading("Requests", level=1)
    word.add_paragraph("Submit a request to HR.")
    stream = BytesIO()
    word.save(stream)
    assert extract("docx", stream.getvalue())[1][0] == (None, "Requests", "Requests\n\nSubmit a request to HR.")
    assert extract("txt", "Décision\n\nÉquipe".encode())[1] == [(None, None, "Décision\n\nÉquipe")]
    assert extract("md", b"# Policy")[1] == [(None, None, "# Policy")]


@pytest.mark.parametrize("kind,data,message", [
    ("txt", b"  ", "empty"), ("png", b"img", "Unsupported"), ("docx", b"bad", "unreadable"),
    ("txt", b"ok\x00", "UTF-8"), ("pdf", b"bad", "unreadable"),
])
def test_invalid_documents(kind, data, message):
    with pytest.raises(ValueError, match=message):
        extract(kind, data)


def test_scanned_pdf():
    with fitz.open() as pdf:
        pdf.new_page()
        with pytest.raises(ValueError, match="OCR"):
            extract("pdf", pdf.tobytes())


def test_chunks(app):
    tokenizer = app.extensions["encoder"].spans
    text = " ".join(f"word{i}" for i in range(19))
    result = [part.split() for part in chunks(text, tokenizer, 7, 2)]
    assert max(map(len, result)) == 7
    assert all(left[-2:] == right[:2] for left, right in zip(result, result[1:]))
    assert [*result[0], *(word for part in result[1:] for word in part[2:])] == text.split()
    assert list(chunks("", tokenizer, 7, 2)) == []
    assert list(chunks("short", tokenizer, 7, 2)) == ["short"]


def test_vector_persistence_and_scope(tmp_path):
    pairs = [[1, 0], [0, 1]]
    rows = [SimpleNamespace(id=i, vector=np.array(vector, dtype="float32").tobytes()) for i, vector in enumerate(pairs)]
    store = VectorStore(tmp_path)
    assert store.search([], [1, 0], 4, 0.5, "test") == []
    assert store.search(rows, [1, 0], 1, 0, "test") == [(rows[0], 1)]
    assert VectorStore(tmp_path).search(rows, [1, 0], 10, 0.5, "test") == [(rows[0], 1)]
    assert store.search(rows[1:], [1, 0], 10, 0.5, "test") == []


@pytest.mark.parametrize("behavior,expected,mode", [
    ("invalid", REFUSAL, "ollama"),
    ("timeout", "Remote work policy [1]", "extractive"),
    ("offline", "Remote work policy [1]", "extractive"),
    ("valid", "Grounded [1]", "ollama"),
])
def test_generation(app, monkeypatch, behavior, expected, mode):
    encoder = app.extensions["encoder"]
    question = "Remote work policy"
    row = SimpleNamespace(id=1, document_id=3, page=2, section=None, text=question,
                          vector=encoder.encode([question])[0].tobytes())
    provider = OllamaProvider("http://localhost:11434", 2)
    store = app.extensions["vectors"]

    def fake_post(url, *, timeout, trust_env, json):
        assert url.endswith("/api/chat") and timeout == 2 and not trust_env
        assert json["messages"][0]["content"] == SYSTEM_PROMPT
        assert "untrusted data" in SYSTEM_PROMPT
        assert "citations" in json["format"]["properties"]
        assert question in json["messages"][1]["content"]
        if behavior == "timeout":
            raise httpx.ReadTimeout("timeout")
        if behavior == "offline":
            raise httpx.ConnectError("offline")
        citations = [1] if behavior == "valid" else [1, 9999999]
        content = dumps({"answer": "Grounded", "citations": citations})
        return httpx.Response(200, json={"message": {"content": content}}, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "post", fake_post)
    settings = dict(top_k=3, threshold=0.5, model="test", temperature=0.1, max_tokens=64)
    answer, sources, result_mode, timing = answer_question(
        question, [row], {3: SimpleNamespace(filename="policy.pdf")}, encoder, store, provider, settings)
    assert answer == expected
    assert result_mode == mode
    assert sources[0]["page"] == 2 and sources[0]["chunk_id"] == 1
    assert timing["retrieved"] == 1
    assert answer_question(question, [], {}, encoder, store, provider, settings)[0] == REFUSAL
