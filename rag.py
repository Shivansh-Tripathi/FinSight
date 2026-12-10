import re
from anthropic import Anthropic
from .config import LLM_MODEL, TOP_K, MAX_DISTANCE, NOT_FOUND_MESSAGE
from .vectorstore import get_collection

SYSTEM_PROMPT = f"""You answer questions about financial documents (annual reports, filings).
Rules:
1. Use ONLY the numbered context passages provided. Never use outside knowledge.
2. Cite every claim with the passage number in square brackets, e.g. [1] or [2][3].
3. Quote figures exactly as written, with units and the period they refer to.
4. If the passages do not contain the answer, reply exactly: {NOT_FOUND_MESSAGE}
5. Be concise. Do not speculate or give investment advice."""

_llm = None


def _client() -> Anthropic:
    global _llm
    if _llm is None:
        _llm = Anthropic()  # reads ANTHROPIC_API_KEY from the environment
    return _llm


def retrieve(question: str, doc_id: str | None = None) -> list[dict]:
    where = {"doc_id": doc_id} if doc_id else None
    res = get_collection().query(query_texts=[question], n_results=TOP_K, where=where)
    hits = []
    for text, meta, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0]):
        if dist <= MAX_DISTANCE:  # drop weak matches so irrelevant questions hit the fallback
            hits.append({"text": text, "filename": meta["filename"], "page": meta["page"], "distance": round(dist, 3)})
    return hits


def build_context(hits: list[dict]) -> str:
    return "\n\n".join(f"[{i}] ({h['filename']}, page {h['page']})\n{h['text']}" for i, h in enumerate(hits, 1))


def cited_indices(answer: str, n: int) -> list[int]:
    return sorted({int(x) for x in re.findall(r"\[(\d+)\]", answer) if 1 <= int(x) <= n})


def answer_question(question: str, doc_id: str | None = None) -> dict:
    hits = retrieve(question, doc_id)
    if not hits:
        return {"answer": NOT_FOUND_MESSAGE, "sources": []}

    msg = _client().messages.create(
        model=LLM_MODEL,
        max_tokens=800,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": f"Context:\n{build_context(hits)}\n\nQuestion: {question}"}],
    )
    answer = "".join(b.text for b in msg.content if b.type == "text").strip()

    if answer.startswith(NOT_FOUND_MESSAGE[:30]):
        return {"answer": NOT_FOUND_MESSAGE, "sources": []}

    used = cited_indices(answer, len(hits)) or list(range(1, len(hits) + 1))
    sources = [{"ref": i, **{k: hits[i - 1][k] for k in ("filename", "page", "text")}} for i in used]
    return {"answer": answer, "sources": sources}
