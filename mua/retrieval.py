"""Hybrid retrieval over the chunks of one deal: TF-IDF (keywords), bge-small embeddings (meaning),
fused by reciprocal rank (RRF, k = 60). If the embedding model cannot load, TF-IDF carries on alone."""
from __future__ import annotations

import hashlib
import threading

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from . import config as C
from .chunking import Chunk

EMBED_MODEL = "BAAI/bge-small-en-v1.5"
RRF_K = 60
_MODEL = None
_LOCK = threading.Lock()
EMBED_ERROR: str | None = None


def document(c: Chunk) -> str:
    """What both retrievers index: the label (section number and heading) with the text."""
    return f"{c.label}\n{c.text}"


def _model():
    global _MODEL, EMBED_ERROR
    if _MODEL is None and EMBED_ERROR is None:
        try:
            from fastembed import TextEmbedding
            _MODEL = TextEmbedding(EMBED_MODEL, cache_dir=str(C.DATA / "fastembed"))
        except Exception as e:  # noqa: BLE001 - reported in the run record
            EMBED_ERROR = f"{type(e).__name__}: {e}"
    return _MODEL


class Retriever:
    def __init__(self, chunks: list[Chunk], embeddings: bool = True):
        self.chunks = chunks
        docs = [document(c) for c in chunks]
        self.tfidf = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
        self.tf = self.tfidf.fit_transform(docs)
        self.emb = None
        if embeddings and _model() is not None:
            digest = hashlib.sha256("\0".join([EMBED_MODEL, *docs]).encode()).hexdigest()[:16]
            path = C.DATA / "vectors" / f"{digest}.npy"
            if path.exists():
                v = np.load(path)
            else:
                with _LOCK:
                    v = np.array(list(_MODEL.embed(docs)), dtype=np.float32)
                path.parent.mkdir(parents=True, exist_ok=True)
                np.save(path, v)
            self.emb = v / np.linalg.norm(v, axis=1, keepdims=True)

    @property
    def method(self) -> str:
        return "hybrid" if self.emb is not None else "tfidf"

    def search(self, query: str, k: int = 5, doc: str | None = None) -> list[dict]:
        """Top-k chunks, best first, each with its rank under both retrievers."""
        mask = np.array([doc is None or c.doc == doc for c in self.chunks])
        cand = np.flatnonzero(mask)
        tf = (self.tf @ self.tfidf.transform([query]).T).toarray().ravel()
        rank_tf = [int(i) for i in cand[np.argsort(-tf[cand], kind="stable")] if tf[i] > 0]
        rankings = {"tfidf": rank_tf}
        emb = None
        if self.emb is not None:
            with _LOCK:
                q = next(iter(_MODEL.query_embed([query])))
            emb = self.emb @ (q / np.linalg.norm(q))
            rankings["embedding"] = [int(i) for i in cand[np.argsort(-emb[cand], kind="stable")]]
        fused: dict[int, float] = {}
        for r in rankings.values():
            for pos, i in enumerate(r, start=1):
                fused[i] = fused.get(i, 0.0) + 1.0 / (RRF_K + pos)
        top = sorted(fused, key=lambda i: -fused[i])[:k]
        where = {name: {i: p for p, i in enumerate(r, start=1)} for name, r in rankings.items()}
        return [{"id": self.chunks[i].id, "label": self.chunks[i].label, "score": round(fused[i], 5),
                 "rank_tfidf": where["tfidf"].get(i), "rank_embedding": where.get("embedding", {}).get(i),
                 "snippet": self.chunks[i].text[:300]} for i in top]
