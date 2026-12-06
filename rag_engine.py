import io
import math
import re
from collections import Counter
from pypdf import PdfReader


def extract_text_from_upload(uploaded_file) -> str:
    """Extract clean text from PDF, TXT, or Markdown curriculum files."""
    name = (uploaded_file.name or "").lower()
    raw_bytes = uploaded_file.getvalue()
    if name.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(raw_bytes))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n\n".join(pages).strip()
    return raw_bytes.decode("utf-8", errors="ignore").strip()


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 150) -> list[str]:
    """Split curriculum text into overlapping chunks for accurate retrieval."""
    cleaned = re.sub(r"\s+", " ", text).strip()
    if not cleaned:
        return []
    chunks = []
    start = 0
    while start < len(cleaned):
        end = start + chunk_size
        chunks.append(cleaned[start:end])
        start += chunk_size - overlap
    return chunks


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-zA-Z0-9]{2,}", text.lower())


def retrieve_relevant_chunks(chunks: list[str], query: str, top_k: int = 3) -> list[str]:
    """Lightweight TF-IDF cosine similarity retriever (fast & zero-C++ dependencies)."""
    if not chunks:
        return []
    query_tokens = _tokenize(query)
    if not query_tokens:
        return chunks[:top_k]

    doc_tokens = [_tokenize(c) for c in chunks]
    num_docs = len(doc_tokens)
    df = Counter()
    for tokens in doc_tokens:
        for t in set(tokens):
            df[t] += 1

    def tfidf_vec(tokens: list[str]) -> dict[str, float]:
        tf = Counter(tokens)
        vec = {}
        for term, count in tf.items():
            idf = math.log((num_docs + 1) / (df[term] + 1)) + 1.0
            vec[term] = (count / max(len(tokens), 1)) * idf
        return vec

    q_vec = tfidf_vec(query_tokens)
    q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0

    scored = []
    for idx, tokens in enumerate(doc_tokens):
        d_vec = tfidf_vec(tokens)
        d_norm = math.sqrt(sum(v * v for v in d_vec.values())) or 1.0
        dot = sum(q_vec[t] * d_vec.get(t, 0.0) for t in q_vec)
        score = dot / (q_norm * d_norm)
        scored.append((score, idx))

    scored.sort(key=lambda x: x[0], reverse=True)
    best = [chunks[idx] for score, idx in scored[:top_k] if score > 0]
    return best if best else chunks[:top_k]
