"""Probe real embedding retrieval and Ollama without writing application data."""

from tempfile import TemporaryDirectory
from types import SimpleNamespace

from . import create_app
from .rag import VectorStore, answer_question
from .services import settings


def main():
    app = create_app()
    with app.app_context(), TemporaryDirectory() as directory:
        provider = app.extensions["provider"]
        if provider.mode == "extractive":
            print("Extractive mode configured. Ollama generation was not tested.")
            return
        config = settings()
        if not provider.available(config["model"]):
            raise SystemExit("The configured Ollama model is unavailable.")
        encoder = app.extensions["encoder"]
        context = "Northline's weekly remote work allowance is two days per week."
        vector = encoder.encode([context])[0].astype("float32")
        row = SimpleNamespace(id=1, document_id=1, page=1, section=None, text=context, vector=vector.tobytes())
        answer, _, mode, _ = answer_question("How many days each week may staff work remotely?", [row],
                                            {1: SimpleNamespace(filename="probe.txt")}, encoder,
                                            VectorStore(directory), provider,
                                            {**config, "threshold": 0.3, "temperature": 0})
        if mode != "ollama" or "[1]" not in answer or not ("two" in answer.casefold() or "2" in answer):
            raise SystemExit("The Ollama probe did not return the expected cited answer.")
        print("Semantic retrieval and a cited Ollama answer passed.")


if __name__ == "__main__":
    main()
