"""Evaluation. Retrieval is scored separately from generation.

  python -m rag.eval retrieval            hit@1/3/5 for bm25 / dense / hybrid, operator filter off/on, plus per-kind table
  python -m rag.eval calibrate            top-1 scores of answerable vs not-found questions -> choose gate thresholds
  python -m rag.eval run --model qwen3.5:2b [--think] [--opfilter] [--tag name] [--resume]
                                          full pipeline over every question, one JSON trace per question
  python -m rag.eval score <tag> [<tag>]  per-kind table of retrieval hit and automatic answer pass for a run

questions.jsonl (built by testset/build_testset.py, checked by testset/validate_testset.py) per line:
  id, kind, difficulty, question, operator_type, not_found,
  expected {doc, section}, expected_all [{doc, section}...]   (multi-evidence questions need all of them),
  evidence, gold_answer, must_contain [regex], must_not_contain [regex]

Automatic answer check (a *first filter*, not the final grade): an answerable question passes if every
must_contain pattern matches the answer and no must_not_contain pattern does; a not-found question passes
if the answer says NOT FOUND. Read the failures by hand; regexes can be too strict or too loose.
"""
import argparse
import json
import re
import statistics
import sys
from collections import defaultdict

from .answer import ask
from .config import ROOT, TOP_K, TRACE_DIR
from .retrieve import Retriever

QFILE = ROOT / "questions.jsonl"


def load_questions():
    return [json.loads(l) for l in QFILE.read_text(encoding="utf-8").splitlines() if l.strip()]


def _lab(x):
    return re.sub(r"[\s\-_.]", "", str(x)).lower()


def is_hit(hit, exp):
    """Right document AND the exact expected paragraph number starts a line in the retrieved chunk,
    or (for Annexure/Appendix labels) the chunk's own section label equals it."""
    if not exp or hit["doc"] != exp["doc"]:
        return False
    e = str(exp["section"])
    if _lab(hit["section"]) == _lab(e):
        return True
    return bool(re.search(rf"(?m)^\s*{re.escape(e)}\.?\s", hit["text"]))


def all_hit(hits, q):
    """Multi-evidence questions need every expected paragraph somewhere in the retrieved set."""
    need = q.get("expected_all") or ([q["expected"]] if q["expected"] else [])
    return bool(need) and all(any(is_hit(h, e) for h in hits) for e in need)


def auto_pass(answer, q):
    if q["not_found"]:
        return "NOT FOUND" in answer.upper()
    return (all(re.search(p, answer) for p in q["must_contain"])
            and not any(re.search(p, answer) for p in q["must_not_contain"]))


def retrieval(args):
    qs = [q for q in load_questions() if not q["not_found"]]
    r = Retriever()
    perkind = defaultdict(lambda: defaultdict(lambda: [0, 0]))   # kind -> config -> [hits@5, n]
    n = len(qs)
    for mode in ("bm25", "dense", "hybrid"):
        for opf in (False, True):
            tot = {1: 0, 3: 0, TOP_K: 0}
            misses = []
            for q in qs:
                res = r.search(q["question"], mode=mode, k=TOP_K, op_filter=opf)
                for k in tot:
                    tot[k] += all_hit(res[:k], q)
                ok5 = all_hit(res, q)
                cfg = f"{mode}/{'opf' if opf else 'raw'}"
                perkind[q["kind"]][cfg][0] += ok5
                perkind[q["kind"]][cfg][1] += 1
                if not ok5:
                    misses.append((q["id"], q["kind"], [f"{h['doc'][4:14]} {h['section']}" for h in res[:3]]))
            print(f"{mode:7s} op_filter={'on ' if opf else 'off'}  "
                  + "  ".join(f"hit@{k}={v}/{n}" for k, v in tot.items()))
            if mode == "hybrid" and opf:
                for qid, kind, top in misses:
                    print(f"    MISS {qid} [{kind}]: top3 = {top}")
    print("\nhit@5 by question kind (bm25 / dense / hybrid, each raw -> operator filter):")
    for kind, cfgs in sorted(perkind.items()):
        cells = []
        for mode in ("bm25", "dense", "hybrid"):
            a, b = cfgs[f"{mode}/raw"], cfgs[f"{mode}/opf"]
            cells.append(f"{mode} {a[0]}->{b[0]}/{a[1]}")
        print(f"  {kind:14s} " + "   ".join(cells))


def calibrate(args):
    r = Retriever()
    rows = {"answerable": [], "not_found": []}
    for q in load_questions():
        h = r.search(q["question"], "hybrid", 1, op_filter=True)[0]
        rows["not_found" if q["not_found"] else "answerable"].append((q["id"], q["kind"], h["dense"], h["bm25"]))
    for name, v in rows.items():
        ds = sorted(x[2] for x in v)
        bs = sorted(x[3] for x in v)
        print(f"{name:11s} n={len(v)}  dense min/p10/median/max = {ds[0]}/{ds[len(ds)//10]}/{statistics.median(ds)}/{ds[-1]}"
              f"   bm25 min/p10/median/max = {bs[0]}/{bs[len(bs)//10]}/{statistics.median(bs)}/{bs[-1]}")
    for kind in ("nf_near", "nf_far"):
        v = [x for x in rows["not_found"] if x[1] == kind]
        print(f"  {kind}: dense {sorted(x[2] for x in v)}  bm25 {sorted(x[3] for x in v)}")
    print("Pick thresholds in rag/config.py; if the distributions overlap, say so in the write-up.")


def run(args):
    tag = args.tag or f"{args.model.replace(':', '_')}_{'think' if args.think else 'nothink'}"
    out = TRACE_DIR / tag
    out.mkdir(parents=True, exist_ok=True)
    r = Retriever()
    for q in load_questions():
        f = out / f"{q['id']}.json"
        if args.resume and f.exists():
            continue
        tr = ask(q["question"], r, args.model, args.think, "hybrid", op_filter=args.opfilter)
        tr["id"], tr["kind"], tr["expected"], tr["not_found"] = q["id"], q["kind"], q["expected"], q["not_found"]
        tr["retrieval_hit"] = None if q["not_found"] else all_hit(tr["retrieved"], q)
        tr["auto_pass"] = auto_pass(tr["answer"], q)
        f.write_text(json.dumps(tr, indent=1), encoding="utf-8")
        print(q["id"], q["kind"], "abstained" if tr["abstained"] else f"{tr['gen_latency_s']}s",
              "hit=", tr["retrieval_hit"], "pass=", tr["auto_pass"])
        sys.stdout.flush()


def score(args):
    for tag in args.tags:
        rows = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((TRACE_DIR / tag).glob("t*.json"))]
        by = defaultdict(list)
        for t in rows:
            by[t["kind"]].append(t)
        print(f"\n== {tag}  ({len(rows)} questions)")
        print(f"{'kind':14s} {'n':>3s} {'retr_hit':>9s} {'auto_pass':>10s} {'mean_s':>7s}")
        def line(name, ts):
            hit = [t["retrieval_hit"] for t in ts if t["retrieval_hit"] is not None]
            lat = [t.get("gen_latency_s") for t in ts if t.get("gen_latency_s")]
            print(f"{name:14s} {len(ts):3d} {(f'{sum(hit)}/{len(hit)}' if hit else '-'):>9s} "
                  f"{sum(t['auto_pass'] for t in ts):>4d}/{len(ts):<5d} {(f'{statistics.mean(lat):.1f}' if lat else '-'):>7s}")
        for kind, ts in sorted(by.items()):
            line(kind, ts)
        line("ANSWERABLE", [t for t in rows if not t["not_found"]])
        line("NOT FOUND", [t for t in rows if t["not_found"]])
        line("ALL", rows)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("retrieval"); sub.add_parser("calibrate")
    p = sub.add_parser("run")
    p.add_argument("--model", default="qwen3.5:4b"); p.add_argument("--think", action="store_true")
    p.add_argument("--tag"); p.add_argument("--opfilter", action="store_true"); p.add_argument("--resume", action="store_true")
    s = sub.add_parser("score"); s.add_argument("tags", nargs="+")
    a = ap.parse_args()
    {"retrieval": retrieval, "calibrate": calibrate, "run": run, "score": score}[a.cmd](a)


if __name__ == "__main__":
    main()
