"""python -m rag.cli build            # ingest -> chunk -> index
   python -m rag.cli ask "question" [--model M] [--think] [--mode bm25|dense|hybrid]"""
import argparse
import json
import time

from . import chunk, ingest, retrieve
from .answer import ask
from .config import TRACE_DIR


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build")
    a = sub.add_parser("ask")
    a.add_argument("question")
    a.add_argument("--model", default="qwen3.5:4b")
    a.add_argument("--think", action="store_true")
    a.add_argument("--mode", default="hybrid")
    a.add_argument("--status", default=None, help="e.g. 'final' to exclude drafts")
    args = ap.parse_args()
    if args.cmd == "build":
        ingest.main(); chunk.main(); retrieve.build_index()
        return
    tr = ask(args.question, retrieve.Retriever(), args.model, args.think, args.mode, status=args.status)
    TRACE_DIR.mkdir(exist_ok=True)
    (TRACE_DIR / f"ask_{int(time.time())}.json").write_text(json.dumps(tr, indent=1), encoding="utf-8")
    for h in tr["retrieved"]:
        print(f"  {h['chunk_id']}  {h['doc']} {h['version']} [{h['status']}] para {h['section']}  "
              f"bm25={h['bm25']} dense={h['dense']} rrf={h['rrf']}")
    print("\n" + tr["answer"])
    print(f"\n({tr['total_latency_s']}s)")


if __name__ == "__main__":
    main()
