from fastapi import FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel, Field
from .ingest import IngestError, delete_document, ingest_pdf, list_documents
from .rag import answer_question

app = FastAPI(title="FinSight RAG Service")
MAX_BYTES = 25 * 1024 * 1024


class AskBody(BaseModel):
    question: str = Field(min_length=3, max_length=1000)
    doc_id: str | None = None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/documents")
async def upload(file: UploadFile = File(...)):
    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF files are supported.")
    data = await file.read()
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "File too large (max 25 MB).")
    try:
        return ingest_pdf(file.filename, data)
    except IngestError as e:
        raise HTTPException(422, str(e))


@app.get("/documents")
def documents():
    return list_documents()


@app.delete("/documents/{doc_id}")
def remove(doc_id: str):
    delete_document(doc_id)
    return {"deleted": doc_id}


@app.post("/ask")
def ask(body: AskBody):
    try:
        return answer_question(body.question.strip(), body.doc_id)
    except Exception as e:
        raise HTTPException(502, f"LLM request failed: {e}")
