# DocIntel AI — improved local edition

This document assistant uses Groq for chat and local Sentence Transformers embeddings, with a persistent JSON vector index and hybrid cosine/keyword ranking.

## Windows — Docker (recommended if Docker Desktop is running)
Extract the ZIP into a fresh directory, open CMD in that directory, and run:

```cmd
docker compose up --build -d
docker compose ps
```

Open http://localhost:8501, then select Build / refresh index or upload a document. Swagger: http://localhost:8000/docs. Stop with `docker compose down`. The included .env uses native Windows addresses; Compose overrides service addresses. If missing, run `copy .env.example .env`.

## Windows — without Docker
```cmd
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
python -m uvicorn api:app --host 127.0.0.1 --port 8000
```
Second CMD, same directory:
```cmd
.venv\Scripts\activate.bat
python -m streamlit run frontend.py --server.address 127.0.0.1
```

Set `GROQ_API_KEY` in `.env`. The default chat model is `openai/gpt-oss-120b`, configurable with `GROQ_MODEL`. The embedding model downloads on first use and runs locally. After upgrading, select Build / refresh index to rebuild existing documents with the new embedding model.

## Tests
```cmd
python -m pip install -r requirements.txt -r requirements-addon.txt
python -m pytest tests -q
```
Tests use mocked model calls and temporary data. For live evaluation, index only data/sample.txt, then run `python evaluate_rag.py` (or `docker compose exec api python evaluate_rag.py`). The evaluator uses regex heuristics, not verified factual scoring.

## Migration and limitations
Use a new folder; copy trusted original documents into data/ and build a fresh index. Old keyword index is not reused. Old JSON chat history can be backed up separately; old messages lack saved source metadata. Avoid copying private data to GitHub. The supplied .env contains no secrets; do not commit future private settings.

Single trusted local user, one backend worker. All sessions share a corpus. No authentication, OCR, malware scanning, citation entailment verification, calibrated relevance threshold or encryption. Sources are retrieval candidates; hallucinations and document prompt injection remain possible. Deleting documents does not erase previous answers or history. Index uses file size and modification time to detect ordinary external changes; do not edit files concurrently with indexing. JSON vector search is linear and intended for small corpora. Dependency versions are not locked. Not suitable for public deployment without further security work.
"# Ai-Document-Assistant" 
