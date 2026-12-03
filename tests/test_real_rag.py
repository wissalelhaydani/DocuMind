import os
from types import SimpleNamespace

import pytest

from app.rag import OllamaProvider, SemanticEncoder, VectorStore, answer_question


@pytest.mark.real_rag
@pytest.mark.skipif(os.getenv("RUN_REAL_RAG") != "1", reason="Enable the local model integration explicitly.")
def test_multilingual_embeddings_with_ollama(tmp_path):
    encoder = SemanticEncoder("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
    provider = OllamaProvider(os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"), 60)
    model = os.getenv("OLLAMA_MODEL", "qwen2.5:1.5b")
    assert provider.available(model), f"Start Ollama and prepare {model} first."
    context = "Le télétravail est autorisé deux jours par semaine. Ces deux jours sont approuvés par le responsable."
    vector = encoder.encode([context])[0]
    chunk = SimpleNamespace(id=1, page=1, section=None, document_id=1, text=context, vector=vector.tobytes())
    outcome = answer_question("How many remote working days are allowed each week?", [chunk],
                              {1: SimpleNamespace(filename="policy.pdf")}, encoder, VectorStore(tmp_path),
                              provider, dict(top_k=1, threshold=0.3, model=model, temperature=0, max_tokens=100))
    assert outcome[2] == "ollama"
    assert "[1]" in outcome[0] and ("two" in outcome[0].lower() or "2" in outcome[0])
