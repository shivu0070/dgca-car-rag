"""Checks questions.jsonl against the extracted PDF text. Exit code 1 if anything fails.

For answerable questions:
  1. the expected paragraph exists as a chunk in the right document (same rule retrieval is scored with)
  2. the verbatim evidence snippet occurs inside that chunk
  3. the gold answer satisfies its own must_contain / must_not_contain patterns
For 'not found' questions:
  4. none of the listed absent terms occurs in the corpus (or in the named document)
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from rag.eval import is_hit  # noqa: E402


def norm(t):
    t = t.lower().replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    t = t.replace("–", "-").replace("—", "-")
    t = re.sub(r"-\s+", "-", t)
    return re.sub(r"\s+", " ", t).strip()


chunks = json.loads((ROOT / "data" / "chunks.json").read_text(encoding="utf-8"))
for c in chunks:
    c["_n"] = norm(c["text"])
by_doc = {}
for c in chunks:
    by_doc.setdefault(c["doc_id"], []).append(c["_n"])
all_text = " ".join(c["_n"] for c in chunks)

fails, n_ok = [], 0
for line in (ROOT / "questions.jsonl").read_text(encoding="utf-8").splitlines():
    q = json.loads(line)
    qid = q["id"]
    if q["not_found"]:
        hay = " ".join(by_doc[q["absent_in"]]) if q.get("absent_in") else all_text
        for t in q.get("absent_terms", []):
            if norm(t) in hay:
                fails.append((qid, f"NF term present in corpus: {t!r}"))
        n_ok += 1
        continue
    pairs = [(q["expected"], q["evidence"])] + list(zip(q["expected_all"][1:], q["evidence_also"]))
    for exp, ev in pairs:
        cands = [c for c in chunks if is_hit(c, exp)]
        if not cands:
            fails.append((qid, f"no chunk for {exp}"))
        elif not any(norm(ev) in c["_n"] for c in cands):
            where = [c["chunk_id"] for c in chunks if norm(ev) in c["_n"] and c["doc"] == exp["doc"]]
            fails.append((qid, f"evidence not in chunk for {exp['section']}: {ev!r} (found in {where})"))
    ans = q["gold_answer"]
    for pat in q["must_contain"]:
        if not re.search(pat, ans):
            fails.append((qid, f"gold answer lacks must_contain {pat!r}"))
    for pat in q["must_not_contain"]:
        if re.search(pat, ans):
            fails.append((qid, f"gold answer hits must_not_contain {pat!r}"))
    n_ok += 1

print(f"checked {n_ok} questions, {len(fails)} problems")
for qid, msg in fails:
    print(" ", qid, msg)
sys.exit(1 if fails else 0)
