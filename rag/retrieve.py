"""BM25 + dense (FAISS) + reciprocal rank fusion."""
import json
import re

import faiss
import numpy as np
import requests
from rank_bm25 import BM25Okapi

from .config import (DATA_DIR, DOC_PREFIX, EMBED_MODEL, OLLAMA, QUERY_PREFIX,
                     RRF_K, TOP_K)


def tokenize(s: str):
    # keep dotted paragraph numbers ("4.2.1") and hyphenated ids as single tokens
    return re.findall(r"[a-z0-9]+(?:[.\-/][a-z0-9]+)*", s.lower())


def detect_operator(q: str):
    """Rule-based: which operator type does the question name? None = not stated -> no filtering.
    Order matters: 'non-scheduled cargo' is a cargo question; 'non-scheduled' must be tested before 'scheduled'."""
    ql = q.lower()
    if "cargo" in ql:
        return "Cargo"
    if re.search(r"\bnsop\b|non[-\s]?scheduled", ql):
        return "NSOP"
    if re.search(r"\bscheduled\b", ql):
        return "Scheduled"
    return None


_QCACHE = {}


def embed(texts, prefix, batch=16):
    """Single queries are cached (the evaluator asks the same question under many configurations)."""
    if len(texts) == 1:
        key = (prefix, texts[0])
        if key not in _QCACHE:
            _QCACHE[key] = _embed(texts, prefix, batch)
        return _QCACHE[key]
    return _embed(texts, prefix, batch)


def _embed(texts, prefix, batch=16):
    out = []
    for i in range(0, len(texts), batch):
        r = requests.post(f"{OLLAMA}/api/embed",
                          json={"model": EMBED_MODEL, "input": [prefix + t for t in texts[i:i + batch]],
                                # keep the embedder on CPU so the GPU stays free for the answer model
                                "options": {"num_gpu": 0}}, timeout=600)
        r.raise_for_status()
        out += r.json()["embeddings"]
    v = np.array(out, dtype="float32")
    faiss.normalize_L2(v)
    return v


def build_index():
    chunks = json.loads((DATA_DIR / "chunks.json").read_text(encoding="utf-8"))
    vecs = embed([c["text"] for c in chunks], DOC_PREFIX)
    index = faiss.IndexFlatIP(vecs.shape[1])
    index.add(vecs)
    faiss.write_index(index, str(DATA_DIR / "dense.faiss"))
    print(f"indexed {len(chunks)} chunks, dim={vecs.shape[1]}")


class Retriever:
    def __init__(self):
        self.chunks = json.loads((DATA_DIR / "chunks.json").read_text(encoding="utf-8"))
        self.bm25 = BM25Okapi([tokenize(c["text"]) for c in self.chunks])
        self.dense = faiss.read_index(str(DATA_DIR / "dense.faiss"))

    def _bm25(self, q, n):
        s = self.bm25.get_scores(tokenize(q))
        idx = np.argsort(-s)[:n]
        return [(int(i), float(s[i])) for i in idx]

    def _dense(self, q, n):
        s, idx = self.dense.search(embed([q], QUERY_PREFIX), n)
        return [(int(i), float(x)) for i, x in zip(idx[0], s[0]) if i >= 0]

    def search(self, q, mode="hybrid", k=TOP_K, status=None, pool=20, op_filter=False):
        """mode: bm25 | dense | hybrid. status: restrict to e.g. 'final' (filters drafts out).
        Returns hits with the raw bm25/dense scores of the *same chunk* from both indexes,
        because the abstain gate needs calibrated raw scores, not the RRF number."""
        op = detect_operator(q) if op_filter else None
        n = len(self.chunks) if op else pool * 3          # rank everything, then keep only allowed chunks
        ok = (lambda i: self.chunks[i]["operator_type"] in (op, "All")) if op else (lambda i: True)
        b = {i: v for i, v in self._bm25(q, n) if ok(i)} if mode != "dense" else {}
        d = {i: v for i, v in self._dense(q, n) if ok(i)} if mode != "bm25" else {}
        # raw scores for every candidate, even if only one index ranked it
        cand = set(b) | set(d)
        qv = embed([q], QUERY_PREFIX) if mode != "bm25" else None
        bs = self.bm25.get_scores(tokenize(q)) if mode != "dense" else None
        fused = {}
        for ranking in ([b] if b else []) + ([d] if d else []):
            for r, i in enumerate(sorted(ranking, key=ranking.get, reverse=True)):
                fused[i] = fused.get(i, 0.0) + 1.0 / (RRF_K + r + 1)
        hits = []
        for i in sorted(fused, key=fused.get, reverse=True):
            c = self.chunks[i]
            if status and c["status"] != status:
                continue
            hits.append({
                "chunk_id": c["chunk_id"], "doc": c["doc"], "version": c["version"],
                "status": c["status"], "section": c["section"], "page": c["page"],
                "rrf": round(fused[i], 5),
                "bm25": round(float(bs[i]), 3) if bs is not None else None,
                "dense": round(float(self.dense.reconstruct(i) @ qv[0]), 4) if qv is not None else None,
                "text": c["text"],
            })
            if len(hits) == k:
                break
        return hits
