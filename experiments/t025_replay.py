"""Replays the failing question t025 with its exact wording under three contexts, to locate the first wrong step.
Run: python -m experiments.t025_replay"""
import json

from rag.answer import build_prompt, generate
from rag.config import ROOT

trace = json.loads((ROOT / "traces" / "v3_100q_2b_nothink_opfilter" / "t025.json").read_text(encoding="utf-8"))
q, hits = trace["question"], trace["retrieved"]
chunk = next(h for h in hits if h["section"] == "4")
raw = chunk["text"]
i, j = raw.index("Fleet Strength"), raw.index("Note1")
rows = (raw[:i] + "Minimum paid-up capital by fleet strength (Rs crore):\n"
        "- Up to 2 aeroplanes/helicopters: Rs 2.00 crore\n"
        "- More than 2 and up to 5 aeroplanes/helicopters: Rs 5.00 crore\n"
        "- More than 5 and up to 10 aeroplanes/helicopters: Rs 10.00 crore\n"
        "- More than 10 aeroplanes/helicopters: Rs 15.00 crore\n" + raw[j:])
out = {}
for name, ctx in (("all_5_chunks", hits), ("correct_chunk_only", [chunk]),
                  ("correct_chunk_as_rows", [dict(chunk, text=rows)])):
    ans, lat, _, meta = generate("qwen3.5:2b", build_prompt(q, ctx))
    out[name] = {"answer": ans, "latency_s": lat, **meta}
    print(f"--- {name}\n{ans[:60]!r} ... {ans[-160:]!r}", flush=True)
(ROOT / "experiments" / "t025_replay_results.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
