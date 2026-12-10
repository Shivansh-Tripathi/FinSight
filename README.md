# FinSight: RAG-Based Financial Document Q&A Assistant

Upload annual reports or filings (PDF) and ask questions in plain English. Answers are generated **only from the retrieved passages** and cite the **file and page** they came from. If the documents don't contain the answer, FinSight says so instead of guessing.

## Architecture

```
React (Vite)  ──►  Node / Express API  ──►  Python FastAPI RAG service  ──►  ChromaDB (vectors)
 chat + upload       validation, upload        PDF parse → chunk → embed       + Claude API (answer)
 :5173               proxy  :4000              retrieve → grounded prompt  :8000
```

**Ingestion:** PDF → text per page (`pypdf`) → overlapping chunks (~900 chars, 150 overlap, snapped to sentence boundaries) → embeddings (Chroma's built-in all-MiniLM-L6-v2) → stored with `filename` and `page` metadata.

**Query:** question → top-K similar chunks (cosine) → chunks beyond `MAX_DISTANCE` are dropped → numbered context + strict system prompt → LLM answer with `[n]` citations → citations mapped back to file + page.

**Hallucination controls**
- The prompt allows only the supplied passages and requires `[n]` citations.
- If retrieval returns nothing close enough, the LLM is never called and the "couldn't find" fallback is returned.
- If the model itself reports the passages are insufficient, the fallback is returned with no sources.

## Run it

Requirements: Python 3.10+, Node 18+, an Anthropic API key.

```bash
# 1. RAG service
cd rag-service
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                   # add ANTHROPIC_API_KEY
uvicorn app.main:app --reload --port 8000

# 2. API layer (new terminal)
cd server && npm install && cp .env.example .env && npm start

# 3. Web app (new terminal)
cd client && npm install && npm run dev                # http://localhost:5173
```

The first upload downloads the embedding model (~80 MB) once.

## Tests

```bash
cd rag-service && pytest
```

## API (Node layer)

| Method | Endpoint | Description |
| --- | --- | --- |
| GET | `/api/documents` | List uploaded documents |
| POST | `/api/documents` | Upload a PDF (multipart field `file`, max 25 MB) |
| DELETE | `/api/documents/:id` | Remove a document and its vectors |
| POST | `/api/ask` | `{ "question": "...", "doc_id": "optional" }` → `{ answer, sources[] }` |

## Known limits / next steps
- Scanned PDFs need OCR before upload (no text layer = rejected with a clear error).
- Tables are extracted as plain text; a table-aware parser would improve numeric questions.
- Tune `TOP_K` and `MAX_DISTANCE` in `rag-service/.env` against your own documents.
- Ideas: hybrid (BM25 + vector) search, a reranker, an evaluation set of question/answer/page triples.
