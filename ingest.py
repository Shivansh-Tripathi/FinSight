import io
import uuid
from pypdf import PdfReader
from .chunking import chunk_text
from .config import CHUNK_SIZE, CHUNK_OVERLAP
from .vectorstore import get_collection


class IngestError(Exception):
    pass


def extract_pages(data: bytes) -> list[tuple[int, str]]:
    try:
        reader = PdfReader(io.BytesIO(data))
        return [(i + 1, (p.extract_text() or "")) for i, p in enumerate(reader.pages)]
    except Exception as e:  # corrupt / encrypted PDFs
        raise IngestError(f"Could not read PDF: {e}") from e


def ingest_pdf(filename: str, data: bytes) -> dict:
    pages = extract_pages(data)
    doc_id = uuid.uuid4().hex[:12]
    ids, docs, metas = [], [], []
    for page_no, text in pages:
        for i, chunk in enumerate(chunk_text(text, CHUNK_SIZE, CHUNK_OVERLAP)):
            ids.append(f"{doc_id}-p{page_no}-c{i}")
            docs.append(chunk)
            metas.append({"doc_id": doc_id, "filename": filename, "page": page_no})
    if not docs:
        raise IngestError("No extractable text found (scanned PDFs need OCR first).")
    get_collection().add(ids=ids, documents=docs, metadatas=metas)
    return {"doc_id": doc_id, "filename": filename, "pages": len(pages), "chunks": len(docs)}


def list_documents() -> list[dict]:
    data = get_collection().get(include=["metadatas"])
    docs: dict[str, dict] = {}
    for m in data["metadatas"] or []:
        d = docs.setdefault(m["doc_id"], {"doc_id": m["doc_id"], "filename": m["filename"], "chunks": 0})
        d["chunks"] += 1
    return sorted(docs.values(), key=lambda d: d["filename"])


def delete_document(doc_id: str) -> None:
    get_collection().delete(where={"doc_id": doc_id})
