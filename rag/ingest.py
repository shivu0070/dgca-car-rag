"""PDF -> cleaned per-page text, with repeated headers/footers stripped.

Header detection is statistical, not hard-coded: a line that (after digits are
normalised) appears on >= HEADER_FRAC of pages is a running header/footer.
Everything removed is logged to data/stripped_<doc_id>.txt so it can be audited.
"""
import json
import re
import sys
from collections import Counter

import fitz  # pymupdf

from .config import DATA_DIR, DOCS_DIR, MANIFEST

HEADER_FRAC = 0.4


def norm_line(s: str) -> str:
    return re.sub(r"\d+", "#", re.sub(r"\s+", " ", s.strip())).lower()


def extract_pages(pdf_path):
    with fitz.open(pdf_path) as doc:
        return [p.get_text("text") for p in doc]


def strip_running_lines(pages):
    n = len(pages)
    counts = Counter()
    for p in pages:
        # only look at the first/last 4 lines of each page, where headers/footers live
        lines = [l for l in p.splitlines() if l.strip()]
        for l in set(norm_line(x) for x in lines[:4] + lines[-4:]):
            counts[l] += 1
    thresh = max(3, int(n * HEADER_FRAC))
    running = {l for l, c in counts.items() if c >= thresh}
    cleaned, removed = [], Counter()
    for p in pages:
        lines = p.splitlines()
        nonblank = [i for i, l in enumerate(lines) if l.strip()]
        edge = set(nonblank[:4] + nonblank[-4:])
        keep = []
        for i, l in enumerate(lines):
            if i in edge and norm_line(l) in running:
                removed[l.strip()] += 1
                continue
            keep.append(l)
        cleaned.append("\n".join(keep))
    return cleaned, removed


def main():
    DATA_DIR.mkdir(exist_ok=True)
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for entry in manifest:
        pdf = DOCS_DIR / entry["file"]
        pages = extract_pages(pdf)
        chars = sum(len(p) for p in pages)
        if chars < 200 * len(pages) * 0.2:
            print(f"WARNING {entry['id']}: only {chars} chars over {len(pages)} pages - scanned PDF? needs OCR",
                  file=sys.stderr)
        cleaned, removed = strip_running_lines(pages)
        out = {**entry, "pages": cleaned}
        (DATA_DIR / f"pages_{entry['id']}.json").write_text(json.dumps(out), encoding="utf-8")
        (DATA_DIR / f"stripped_{entry['id']}.txt").write_text(
            "\n".join(f"{c:4d}  {t}" for t, c in removed.most_common()), encoding="utf-8")
        print(f"{entry['id']}: {len(pages)} pages, {chars} chars, {len(removed)} distinct header/footer lines stripped")


if __name__ == "__main__":
    main()
