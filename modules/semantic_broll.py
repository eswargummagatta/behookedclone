"""
semantic_broll.py — Semantic B-roll matching using sentence-transformers.
Scores B-roll candidates by semantic similarity to narration text.
"""

_sentence_transformers_available = True
try:
    from sentence_transformers import SentenceTransformer
    import numpy as np
    _SEMANTIC_MODEL = None
except ImportError:
    _sentence_transformers_available = False


def is_available() -> bool:
    return _sentence_transformers_available


def get_model():
    """Lazy-load the semantic model."""
    global _SEMANTIC_MODEL
    if not _sentence_transformers_available:
        return None
    if _SEMANTIC_MODEL is None:
        try:
            _SEMANTIC_MODEL = SentenceTransformer(
                "sentence-transformers/all-MiniLM-L6-v2"
            )
        except Exception as e:
            print(f"  [semantic_broll] Failed to load model: {e}")
            return None
    return _SEMANTIC_MODEL


def cosine_similarity(a, b):
    """Compute cosine similarity between two vectors."""
    if a is None or b is None:
        return 0.0
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return np.dot(a, b) / (norm_a * norm_b)


def embed_text(text: str):
    """Get embedding vector for text."""
    model = get_model()
    if model is None:
        return None
    return model.encode(text)


def score_broll_candidates(text: str, candidates: list) -> list:
    """
    Score B-roll candidates by semantic similarity to text.

    Args:
        text: narration text
        candidates: list of dicts with "url", "source", "keywords" fields

    Returns:
        Sorted list of (candidate, score) tuples, highest first
    """
    if not _sentence_transformers_available or not candidates:
        return [(c, 0.5) for c in candidates]

    text_emb = embed_text(text)
    if text_emb is None:
        return [(c, 0.5) for c in candidates]

    scored = []
    for cand in candidates:
        keywords_text = " ".join(cand.get("keywords", []))
        cand_emb = embed_text(keywords_text)
        if cand_emb is not None:
            score = cosine_similarity(text_emb, cand_emb)
        else:
            score = 0.5
        scored.append((cand, float(score)))

    scored.sort(key=lambda x: x[1], reverse=True)
    return scored
