import argparse
import json
import os
import re
import tempfile
from pathlib import Path
from statistics import mean
from types import SimpleNamespace

from app.rag import (ExtractiveProvider, OllamaProvider, REFUSAL, SemanticEncoder, VectorStore,
                     answer_question, chunks, extract)
from evaluation.corpus import ROOT


def tokens(text):
    return set(re.findall(r"[^\W_]+", text.casefold()))


def relevant(question, row):
    return (row.document_id in question["relevant_document_ids"]
            and (not question["relevant_pages"] or row.page in question["relevant_pages"])
            and (not question["relevant_sections"] or row.section in question["relevant_sections"]))


def metrics(rankings):
    scores = {}
    for k in (1, 3, 5):
        scores[f"recall_at_{k}"] = mean(sum(ranks[:k]) / total for ranks, total in rankings)
        scores[f"precision_at_{k}"] = mean(sum(ranks[:k]) / k for ranks, _ in rankings)
    scores["mrr"] = mean(next((1 / i for i, match in enumerate(ranks, 1) if match), 0) for ranks, _ in rankings)
    return scores


def evaluate(semantic, generation, record):
    dataset = json.loads((ROOT / "evaluation" / "dataset.json").read_text(encoding="utf-8"))
    documents, rows = {}, []
    encoder = SemanticEncoder(os.getenv("EMBEDDING_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"),
                              os.getenv("EMBEDDING_REVISION")) if semantic else None
    for path in sorted((ROOT / "data" / "demo_documents").iterdir()):
        if path.suffix not in {".txt", ".md", ".docx", ".pdf"}:
            continue
        documents[path.stem] = SimpleNamespace(filename=path.name)
        _, parts = extract(path.suffix[1:], path.read_bytes())
        tokenize = encoder.spans if encoder else lambda text: [word.span() for word in re.finditer(r"\S+", text)]
        length = min(112, encoder.limit) if encoder else 112
        for page, section, text in parts:
            for passage in chunks(text, tokenize, length, 18):
                rows.append(SimpleNamespace(id=len(rows) + 1, document_id=path.stem, page=page,
                                            section=section, text=passage, words=tokens(passage), vector=None))
    if encoder:
        batch = encoder.encode([row.text for row in rows])
        for row, vector in zip(rows, batch, strict=True):
            row.vector = vector.astype("float32").tobytes()
    provider = ExtractiveProvider()
    config = {"top_k": 4, "threshold": 0.42, "temperature": 0, "max_tokens": 180,
              "model": os.getenv("OLLAMA_MODEL", "qwen2.5:1.5b")}
    if generation == "ollama":
        provider = OllamaProvider(os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"), 60)
        if not provider.available(config["model"]):
            raise SystemExit("Ollama and the selected model must be available before generation evaluation.")
    lexical_rankings, semantic_rankings, outputs = [], [], []
    with tempfile.TemporaryDirectory() as directory:
        store = VectorStore(directory)
        for question in dataset:
            asked = question["question"]
            words = tokens(asked)
            if question["answerable"]:
                total = sum(relevant(question, row) for row in rows)
                if total == 0:
                    raise ValueError(f"Missing gold evidence for {question['id']}.")
                lexical = sorted(rows, key=lambda row: -len(words & row.words))
                lexical_rankings.append(([relevant(question, row) for row in lexical], total))
                if encoder:
                    matches = store.search(rows, encoder.encode([asked])[0], len(rows), -1.01, encoder.identity)
                    semantic_rankings.append(([relevant(question, row) for row, _ in matches], total))
            if encoder and generation != "skip":
                answer, sources, mode, timing = answer_question(asked, rows, documents, encoder, store, provider, config)
                ranks = {int(rank) for rank in re.findall(r"\[(\d+)\]", answer)}
                cited = [source for source in sources if source["rank"] in ranks]
                outputs.append({
                    "id": question["id"], "answer": answer, "mode": mode, "answerable": question["answerable"],
                    "refused": answer == REFUSAL, "phrase_match": bool(question["expected_phrase"]
                    and question["expected_phrase"].casefold() in answer.casefold()),
                    "gold_source_hit": any(relevant(question, rows[source["chunk_id"] - 1]) for source in cited),
                    "valid_citations": bool(ranks) and len(cited) == len(ranks), "latency_ms": timing["total_ms"],
                })
    results = {"lexical": metrics(lexical_rankings)}
    if semantic_rankings:
        results["semantic"] = metrics(semantic_rankings)
    if outputs:
        answered = [row for row in outputs if not row["refused"]]
        results["generation"] = {
            "answer_phrase_match": mean(row["phrase_match"] for row in outputs if row["answerable"]),
            "gold_source_hit_on_answerable": mean(row["gold_source_hit"] for row in outputs if row["answerable"]),
            "citation_validity": mean(row["valid_citations"] for row in answered) if answered else None,
            "refusal_accuracy": mean(row["refused"] for row in outputs if not row["answerable"]),
            "mean_latency_ms": mean(row["latency_ms"] for row in outputs),
            "extractive_count": sum(row["mode"] == "extractive" for row in outputs),
        }
    source = {"dataset_size": len(dataset), "answerable": sum(q["answerable"] for q in dataset),
              "embedding_model": encoder.identity if encoder else None, "generation": generation,
              "top_k": config["top_k"], "threshold": config["threshold"]}
    if record:
        from app import create_app
        from app.models import EvaluationResult, EvaluationRun, db
        with create_app().app_context():
            db.session.add(EvaluationRun(configuration=source, results=[
                EvaluationResult(name=name, metrics=values) for name, values in results.items()]))
            db.session.commit()
    return {"configuration": source, "metrics": results, "answers": outputs}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--lexical-only", action="store_true")
    parser.add_argument("--generation", choices=["skip", "extractive", "ollama"], default="skip")
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--output", type=Path, default=ROOT / "evaluation" / "results" / "results.json")
    args = parser.parse_args()
    if args.lexical_only and args.generation != "skip":
        parser.error("Generation evaluation requires semantic retrieval.")
    result = evaluate(not args.lexical_only, args.generation, args.record)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result["metrics"], indent=2))


if __name__ == "__main__":
    main()
