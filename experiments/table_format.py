"""Does the flattened PDF table cause the band-lookup errors (t025)?
Same model, same prompt, same single correct chunk (NSOP section 4), same fleet sizes; only the table layout differs.
Full answers are saved so they can be graded by reading.  Run: python -m experiments.table_format"""
import json

from rag.answer import build_prompt, generate
from rag.config import ROOT
from rag.retrieve import Retriever

SIZES = (1, 2, 3, 5, 6, 7, 10, 11, 12)

r = Retriever()
chunk = next(h for h in r.search("What is the minimum paid-up capital for an NSOP applicant?", "hybrid", 5, op_filter=True)
             if h["doc"].startswith("CAR S3 C-III") and h["section"] == "4")
raw = chunk["text"]
i, j = raw.index("Fleet Strength"), raw.index("Note1")
rows = (raw[:i] + "Minimum paid-up capital by fleet strength (Rs crore):\n"
        "- Up to 2 aeroplanes/helicopters: Rs 2.00 crore\n"
        "- More than 2 and up to 5 aeroplanes/helicopters: Rs 5.00 crore\n"
        "- More than 5 and up to 10 aeroplanes/helicopters: Rs 10.00 crore\n"
        "- More than 10 aeroplanes/helicopters: Rs 15.00 crore\n" + raw[j:])
out = []
for n in SIZES:
    q = f"What is the minimum paid-up capital for a non-scheduled operator permit applicant with {n} aeroplanes?"
    for name, text in (("as_extracted", raw), ("as_rows", rows)):
        ans, lat, _, meta = generate("qwen3.5:2b", build_prompt(q, [dict(chunk, text=text)]))
        want = "2.00" if n <= 2 else "5.00" if n <= 5 else "10.00" if n <= 10 else "15.00"
        out.append({"n": n, "layout": name, "expected_crore": want, "answer": ans, "latency_s": lat, **meta})
        print(f"--- n={n} {name} expected {want}\n{ans[:80]!r}\n ...{ans[-220:]!r}", flush=True)
(ROOT / "experiments" / "table_format_results.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
