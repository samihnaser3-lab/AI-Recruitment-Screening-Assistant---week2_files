import io
import numpy as np
from pydantic import BaseModel
from pypdf import PdfReader

class Chunk(BaseModel):
    id: str
    page: int
    source: str
    text: str

def split(text, size=800, overlap=150):
    text = " ".join(text.split())
    return [text[i:i + size] for i in range(0, len(text), size - overlap)]

def read_pdf(data, name):
    if len(data) > 10 * 1024 * 1024:
        raise ValueError("PDF is larger than 10 MB.")
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise ValueError("PDF is encrypted.")
        pages = [page.extract_text() or "" for page in reader.pages]
    except ValueError:
        raise
    except Exception:
        raise ValueError("Invalid or corrupted PDF.")
    chunks = [
        Chunk(id=f"p{p}-c{i}", page=p, source=name, text=part)
        for p, text in enumerate(pages, 1)
        for i, part in enumerate(split(text), 1)
    ]
    if not chunks:
        raise ValueError("No text found. The PDF may contain images only.")
    return len(pages), chunks

def search(vector, vectors, chunks, k=3):
    scores = vectors @ vector / (np.linalg.norm(vectors, axis=1) * np.linalg.norm(vector))
    return [(chunks[i], float(scores[i])) for i in np.argsort(scores)[::-1][:k]]

def valid_sources(ids, found):
    return [f"{c.source}, page {c.page} ({c.id})" for c, _ in found if c.id in ids]
