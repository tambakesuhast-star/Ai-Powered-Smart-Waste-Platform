from __future__ import annotations

import hashlib
import json
import math
import re
from typing import List, Tuple

from sqlalchemy.orm import Session

from app.db.models.ai import KnowledgeChunk, KnowledgeDocument


EMBED_DIM = 128


def clean_text(text: str) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    return text


def chunk_text(text: str, chunk_size: int = 450, overlap: int = 80) -> List[str]:
    cleaned = clean_text(text)
    if not cleaned:
        return []
    words = cleaned.split(" ")
    chunks: List[str] = []
    start = 0
    while start < len(words):
        end = min(len(words), start + chunk_size)
        chunks.append(" ".join(words[start:end]))
        if end >= len(words):
            break
        start = max(0, end - overlap)
    return chunks


def compute_embedding(text: str) -> List[float]:
    """
    Deterministic lightweight 128-dim character/word hashed n-gram embedding.
    Compatible with FAISS or PostgreSQL pgvector storage without requiring heavy local ML runtime.
    """
    vec = [0.0] * EMBED_DIM
    tokens = re.findall(r"[a-z0-9\u0900-\u0d7f]+", (text or "").lower())
    if not tokens:
        return vec
    for tok in tokens:
        # unigram + character trigram hashing
        features = [tok]
        if len(tok) >= 4:
            features.extend(tok[i : i + 3] for i in range(len(tok) - 2))
        for feat in features:
            digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
            idx = int.from_bytes(digest[:4], "little") % EMBED_DIM
            sign = 1.0 if (digest[4] & 1) == 0 else -1.0
            vec[idx] += sign

    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 6) for v in vec]


def cosine_similarity(a: List[float], b: List[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    return sum(x * y for x, y in zip(a, b))


def index_document_chunks(db: Session, document: KnowledgeDocument) -> int:
    # Remove old chunks if re-indexing
    db.query(KnowledgeChunk).filter(KnowledgeChunk.document_id == document.id).delete()
    chunks = chunk_text(document.raw_text, chunk_size=120, overlap=25)
    for idx, content in enumerate(chunks):
        emb = compute_embedding(f"{document.title} {document.waste_category} {document.applicable_region} {content}")
        db.add(
            KnowledgeChunk(
                document_id=document.id,
                chunk_index=idx,
                content=content,
                embedding_json=json.dumps(emb),
            )
        )
    db.flush()
    return len(chunks)


def retrieve_relevant_chunks(
    db: Session,
    query: str,
    city: str | None = None,
    top_k: int = 4,
) -> List[Tuple[KnowledgeChunk, KnowledgeDocument, float]]:
    q_emb = compute_embedding(query)
    q_tokens = set(re.findall(r"[a-z0-9]+", query.lower()))

    rows = (
        db.query(KnowledgeChunk, KnowledgeDocument)
        .join(KnowledgeDocument, KnowledgeChunk.document_id == KnowledgeDocument.id)
        .filter(KnowledgeDocument.is_deleted.is_(False))
        .all()
    )

    scored: List[Tuple[KnowledgeChunk, KnowledgeDocument, float]] = []
    for chunk, doc in rows:
        try:
            c_emb = json.loads(chunk.embedding_json or "[]")
        except Exception:
            c_emb = []
        vec_score = cosine_similarity(q_emb, c_emb)
        doc_tokens = set(re.findall(r"[a-z0-9]+", f"{doc.title} {doc.waste_category} {chunk.content}".lower()))
        overlap = len(q_tokens & doc_tokens) / max(1, len(q_tokens))
        region_boost = 0.08 if city and city.lower() in (doc.applicable_region or "").lower() else 0.0
        total = (0.65 * vec_score) + (0.35 * overlap) + region_boost
        if total > 0.08:
            scored.append((chunk, doc, round(total, 4)))

    scored.sort(key=lambda item: item[2], reverse=True)
    return scored[:top_k]
