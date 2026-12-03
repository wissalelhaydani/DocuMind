# DocuMind AI

**Your knowledge. Connected. Accessible. Intelligent.**

DocuMind AI helps teams find answers in internal policies and procedures. It indexes PDF, Word, text and Markdown documents, retrieves passages from the user's authorized collections and links answers back to their evidence.

![Python 3.12](https://img.shields.io/badge/Python-3.12-624A73)
![Flask](https://img.shields.io/badge/backend-Flask-30263D)
![Jenkins](https://img.shields.io/badge/CI%2FCD-Jenkins-624A73)

## What you can do

- Import, filter, preview and reindex documents. Assign categories, tags and collections.
- Ask questions in English or French, inspect source passages and leave feedback.
- Use the local Ollama provider or the explicitly labeled extractive mode.
- Review measured activity, RAG latency, evaluation scores and component status.
- Manage user accounts and grant access to collections as an administrator.

## Architecture

```mermaid
flowchart LR
    Browser --> Flask[Flask UI and REST API]
    Flask --> SQLite[(SQLite)]
    Flask --> Embeddings[Sentence Transformers]
    Embeddings --> FAISS[FAISS cosine search]
    FAISS --> Provider[Ollama or extractive provider]
    Provider --> Flask
```

Flask serves an HTML and JavaScript client with Chart.js and Lucide. SQLAlchemy persists accounts, document bytes, chunk vectors and answer history. PyMuPDF and python-docx extract source metadata. FAISS searches normalized embeddings over the authorized document scope. Gunicorn serves the Linux container. Pytest exercises the core flow with a deterministic test encoder and a test-only provider.

See [system architecture](docs/architecture/system-architecture.md), [RAG pipeline](docs/architecture/rag-pipeline.md), [database ERD](docs/architecture/database-erd.md) and [REST API](docs/api/README.md).

## Run locally on Windows

```powershell
./scripts/setup.ps1
$python = '.venv/Scripts/python.exe'
& $python -m scripts.seed_demo
& $python -m flask --app wsgi run --host 127.0.0.1 --port 8092
```

Open [DocuMind AI](http://127.0.0.1:8092). The seed command creates `demo@documind.example` and prints its randomly generated password on first use. It indexes the fictional Northline Systems documents. To create an account with a password prompt, run `python -m flask --app wsgi add-user admin@example.test`.

The first indexing operation downloads the multilingual embedding model. The cache and SQLite data are stored under `data/runtime`. Copy `.env.example` to `.env` to override defaults.

### Local generation with Ollama

With an approved Ollama installation or a local Ollama container, prepare `qwen2.5:1.5b`. Set `LLM_PROVIDER=ollama`, `OLLAMA_MODEL=qwen2.5:1.5b` and `OLLAMA_BASE_URL=http://127.0.0.1:11434` before starting Flask. Use `http://host.docker.internal:11434` from Docker Desktop when Ollama runs on Windows. Check the System Status page for the selected model's availability. The system can fall back to document excerpts if generation fails.

### Docker and Jenkins

```powershell
docker compose up -d --build
docker compose exec documind flask --app wsgi add-user admin@example.test
python scripts/smoke_test.py
```

Compose keeps data in a named volume. Jenkins checks out the repository, installs dependencies, runs unit tests, builds, pushes and explicitly pulls the versioned image, deploys it, and probes the deployed frontend and API. See the [Windows Jenkins guide](docs/devops/JENKINS_SETUP.md), [Docker Hub setup](docs/devops/DOCKER_HUB_SETUP.md) and [pipeline explanation](docs/devops/PIPELINE_EXPLANATION.md).

## Tests and evaluation

```powershell
python -m pytest --junitxml=reports/junit.xml --cov=app --cov-report=term-missing --cov-report=xml:reports/coverage.xml
python -m evaluation.evaluate --generation extractive --record
python -m evaluation.evaluate --generation ollama --record
$env:RUN_REAL_RAG = '1'
python -m pytest -m real_rag
```

The evaluation set contains 48 questions on synthetic documents. The evaluator compares lexical rankings and FAISS retrieval and can score answer phrases, gold source hits, citation IDs, refusals and timing. Phrase matches and citation checks are proxies for correctness and groundedness. See the [system card](RAG_SYSTEM_CARD.md) and [evaluation report](evaluation/results/report.md).

## Security and limits

Use an HTTPS reverse proxy with `COOKIE_SECURE=1` for an authenticated deployment. Configure a protected session secret, restrict access to the volume and back it up. Use a private Ollama service authorized to process the uploaded documents. Documents are untrusted evidence. The model receives no execution tools. Session limits are per process. Citation validation verifies source IDs and operators should verify important claims against those sources. Scanned PDFs require OCR before upload.

Local SQLite and a single web worker suit demos and small teams. A production rollout needs reviewed identity lifecycle, rate limits at the gateway, retention and backup policies, deployment rollback and a corpus representative of the organization.

## Screenshots and demo

![DocuMind sign-in](docs/screenshots/login.png)

[Overview](docs/screenshots/overview.png), [Knowledge Base](docs/screenshots/knowledge-base.png),
[Document preview](docs/screenshots/document-preview.png), [Answer with citations](docs/screenshots/answer-with-citations.png),
[RAG Analytics](docs/screenshots/rag-analytics.png),
[Evaluation](docs/screenshots/evaluation.png), and [System Status](docs/screenshots/system.png).

Use the [demo and capture guide](docs/portfolio.md) to reproduce the application and CI/CD flow. See the [academic compliance matrix](docs/academic-compliance.md) for the results observed in this workspace.
