# DocuMind AI RAG system card

## Intended use

Assist employees with finding passages in an authorized document collection. Readers can inspect the original page, section or chunk before relying on an answer.

## Components

Multilingual MiniLM embeds documents and questions on CPU. FAISS ranks normalized vectors with cosine similarity. A configurable threshold filters candidates. A local Ollama model produces cited text when configured. Extractive mode returns selected passages and identifies them as excerpts.

## Evaluation

The fictional bilingual Northline Systems set contains 36 answerable and 12 unanswerable questions. Retrieval uses gold document IDs and page or section where available. Generation checks phrase matches, retrieval of cited gold evidence, valid citation ranks and refusal on unanswerable queries. A manual reviewer should check every material claim against its cited passage when measuring correctness and groundedness beyond these proxies.

## Limitations

Small models can miss cross-language evidence, misinterpret policies or cite valid passages for unrelated claims. The refusal threshold is calibrated separately from similarity measurements and should be evaluated again for a new corpus. PDF extraction does not include OCR. DOCX is section-based. Tables are flattened. Synthetic evaluation does not estimate performance on confidential enterprise documents.

The configured Ollama endpoint receives retrieved passages. Use an authorized local endpoint and restrict its network reachability. Avoid uploading personal or confidential material to the demo.
