"""Abstain gate (outside the model) + answer generation via Ollama."""
import time

import requests

from . import config
from .retrieve import Retriever

SYSTEM = (
    "You answer questions about Indian DGCA Civil Aviation Requirements using ONLY the excerpts provided. "
    "Each excerpt starts with a bracket giving document, version, status and paragraph. "
    "Rules: (1) Quote the exact words of the clause that supports your answer. "
    "(2) Cite as (document, version, para). (3) Check the excerpt applies to the operator type in the question. "
    "(4) If the excerpts do not contain the answer, reply exactly: NOT FOUND. "
    "(5) Never use outside knowledge. Never cite an excerpt marked draft as binding; say it is a draft."
)


def build_prompt(question, hits):
    ctx = "\n\n".join(f"--- Excerpt {i + 1} ---\n{h['text']}" for i, h in enumerate(hits))
    return f"{ctx}\n\n--- Question ---\n{question}\n\nAnswer:"


def gate(hits):
    """True = enough evidence to call the model. Thresholds come from config (calibrate them)."""
    if not hits:
        return False
    top = hits[0]
    if top["dense"] is not None and top["dense"] < config.MIN_DENSE_COS:
        return False
    if top["bm25"] is not None and top["bm25"] < config.MIN_BM25:
        return False
    return True


def generate(model, prompt, think=False):
    t = time.time()
    r = requests.post(f"{config.OLLAMA}/api/chat", json={
        "model": model, "stream": False, "think": think,
        "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}],
        "options": {"temperature": 0, "num_ctx": 6144, "num_predict": 700},
    }, timeout=1800)
    r.raise_for_status()
    j = r.json()
    meta = {k: j.get(k) for k in ("done_reason", "prompt_eval_count", "eval_count")}
    return j["message"]["content"].strip(), round(time.time() - t, 2), j["message"].get("thinking"), meta


def ask(question, retriever: Retriever, model="qwen3.5:4b", think=False, mode="hybrid", k=config.TOP_K,
        status=None, op_filter=False):
    t0 = time.time()
    hits = retriever.search(question, mode=mode, k=k, status=status, op_filter=op_filter)
    trace = {"question": question, "model": model, "think": think, "mode": mode, "k": k, "op_filter": op_filter,
             "retrieved": [{kk: v for kk, v in h.items()} for h in hits]}
    if not gate(hits):
        trace.update(prompt=None, answer="NOT FOUND (abstained by gate, model not called)", abstained=True)
    else:
        prompt = build_prompt(question, hits)
        ans, lat, thinking, meta = generate(model, prompt, think)
        trace.update(prompt=prompt, answer=ans, abstained=False, gen_latency_s=lat, thinking=thinking, gen_meta=meta)
    trace["total_latency_s"] = round(time.time() - t0, 2)
    return trace
