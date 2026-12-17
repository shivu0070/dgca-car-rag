"""Section-aware chunking with a breadcrumb prefix.

A new chunk starts at a heading line. Heading patterns are a first guess
(numbered paragraphs like "4.", "4.2", "4.2.1", and Annexure/Appendix/Attachment/
Chapter/Part lines) and MUST be checked against the real PDFs: run
`python -m rag.chunk --inspect <doc_id>` and read the chunk titles.

Annexures/tables stay attached to their own heading: an "Annexure"/"Appendix"
heading is a top-level section, so a table is never split from the line that
names it (unless it exceeds MAX_CHUNK_CHARS, then it splits on blank lines and
every piece keeps the same breadcrumb).
"""
import json
import re
import sys

from .config import DATA_DIR, MAX_CHUNK_CHARS

BARE_NUM = re.compile(r"^\s*(?:\d{1,2}\.|\d{1,2}(?:\.\d{1,2})+\.?)\s*$")           # needs a dot, so lone page numbers don't match
TOP = re.compile(r"^\s*(\d{1,2})\.?\s+([^\n]{2,70})$")                                # "1. INTRODUCTION"
SUB = re.compile(r"^\s*(\d{1,2}(?:\.\d{1,2})+)\.?\s+(?=[A-Za-z(\[])")                                   # "4.2 text", "7.3. text"
# Annexure-type headings need an identifier (I, II, 3, A...) and must be short, so body sentences that merely
# mention "Appendix M of ..." or "Schedule VI A and/or ..." are not headings.
TOPLEVEL = re.compile(r"^\s*((?:ANNEXURE|APPENDIX|ATTACHMENT|SCHEDULE)[\s\-]+(?:[IVX]{1,5}|\d{1,2}|[A-Z])\b[^\n]{0,30})$", re.I)


def join_bare_numbers(text):
    """Some PDFs put the paragraph number on its own line; glue it to the following text line."""
    lines, out, i = text.splitlines(), [], 0
    while i < len(lines):
        # "2.00", "10.00" are table amounts (Rs crore), never paragraph numbers: joining them scrambles the table
        if BARE_NUM.match(lines[i]) and not re.search(r"\.00\s*$", lines[i]):
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            if j < len(lines):
                out.append(lines[i].strip() + " " + lines[j].strip())
                i = j + 1
                continue
        out.append(lines[i])
        i += 1
    return out


def is_top_heading(line):
    m = TOP.match(line)
    if not m or SUB.match(line):
        return None
    title = m.group(2).strip()
    # real headings are short and are not sentences
    words = len(title.split())
    if title.endswith((";", ",")) or words > 9:
        return None
    if title.endswith(".") and (words > 7 or "," in title):   # "4. Manual Preparation and Approval." ok; sentences not
        return None
    return m.group(1), title


def split_at_subparas(lines, limit):
    """Split a section's lines into pieces <= limit chars, only at sub-paragraph starts."""
    pieces, cur = [], []
    for ln in lines:
        if cur and SUB.match(ln) and sum(len(x) + 1 for x in cur) + len(ln) > limit:
            pieces.append(cur)
            cur = []
        cur.append(ln)
    if cur:
        pieces.append(cur)
    out = []
    for pc in pieces:        # a single huge paragraph/table: fall back to blank-line split
        out += [("\n".join(pc))] if len("\n".join(pc)) <= limit * 1.5 else split_long("\n".join(pc), limit)
    return out


def split_long(text, limit):
    if len(text) <= limit:
        return [text]
    parts, cur = [], ""
    for para in re.split(r"\n\s*\n", text):
        if cur and len(cur) + len(para) > limit:
            parts.append(cur)
            cur = ""
        cur += ("\n\n" if cur else "") + para
    if cur:
        parts.append(cur)
    return parts


def chunk_doc(doc):
    sections = []   # (label, title, page_start, lines)
    label, title, page0, buf = "front", "", 1, []
    in_annex, last_top = False, 0
    for pno, page in enumerate(doc["pages"], start=1):
        for line in join_bare_numbers(page):
            m_top = TOPLEVEL.match(line.strip()) if len(line.strip()) < 50 and not line.strip().endswith((".", ",")) else None
            # inside an annexure, numbered rows are table/form rows, not new sections
            h = None if (m_top or in_annex) else is_top_heading(line)
            if h and int(h[0]) != last_top + 1:   # top-level numbers run 1,2,3...; anything else is a wrapped cross-reference
                h = None
            if m_top:
                in_annex = True
            if h:
                last_top = int(h[0])
            if m_top or h:
                if buf:
                    sections.append((label, title, page0, buf))
                label, title = (m_top.group(1).strip(), "") if m_top else h
                page0, buf = pno, [line]
            else:
                buf.append(line)
    if buf:
        sections.append((label, title, page0, buf))

    chunks = []
    for i, (label, title, page0, lines) in enumerate(sections):
        if len("\n".join(lines).strip()) < 40:
            continue
        for j, piece in enumerate(split_at_subparas(lines, MAX_CHUNK_CHARS)):
            paras = sorted({m.group(1) for ln in piece.splitlines() if (m := SUB.match(ln))},
                           key=lambda x: [int(n) for n in x.split(".")])
            span = f" (paras {paras[0]}-{paras[-1]})" if paras else ""
            crumb = f"[{doc['short']} | {doc['version']} | {doc['status']} | section {label}"
            crumb += (f" {title}" if title else "") + span + "]"
            chunks.append({
                "chunk_id": f"{doc['id']}:{i:03d}:{j}",
                "doc_id": doc["id"], "doc": doc["short"], "version": doc["version"],
                "status": doc["status"], "operator_type": doc.get("operator_type", ""),
                "section": label, "paras": paras, "page": page0,
                "text": f"{crumb}\n{piece.strip()}",
            })
    return chunks


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "--inspect":
        chunks = json.loads((DATA_DIR / f"chunks_{sys.argv[2]}.json").read_text(encoding="utf-8"))
        for c in chunks:
            print(f"{c['chunk_id']} p{c['page']:>3} len={len(c['text']):5d}  {c['text'].splitlines()[0][:110]}")
        return
    allc = []
    for f in sorted(DATA_DIR.glob("pages_*.json")):
        doc = json.loads(f.read_text(encoding="utf-8"))
        ch = chunk_doc(doc)
        (DATA_DIR / f"chunks_{doc['id']}.json").write_text(json.dumps(ch), encoding="utf-8")
        print(f"{doc['id']}: {len(ch)} chunks")
        allc += ch
    (DATA_DIR / "chunks.json").write_text(json.dumps(allc), encoding="utf-8")


if __name__ == "__main__":
    main()
