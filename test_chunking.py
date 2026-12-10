from app.chunking import chunk_text
from app.rag import cited_indices


def test_empty_text():
    assert chunk_text("   \n ") == []


def test_chunks_respect_size_and_overlap():
    text = ". ".join(f"Sentence number {i} about revenue" for i in range(200))
    chunks = chunk_text(text, size=300, overlap=60)
    assert len(chunks) > 3
    assert all(len(c) <= 300 for c in chunks)
    # overlap: end of one chunk reappears at the start of the next
    assert chunks[0][-30:].strip()[:15] in chunks[1]


def test_short_text_single_chunk():
    assert chunk_text("Revenue grew 12% in FY24.") == ["Revenue grew 12% in FY24."]


def test_cited_indices_filters_invalid():
    assert cited_indices("Revenue rose [1][3]. Also [9] and [1].", 3) == [1, 3]
