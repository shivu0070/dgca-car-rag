# Question answering over DGCA Civil Aviation Requirements (RAG prototype)

Command-line tool that answers from five DGCA CARs, quotes the clause, cites document / version / paragraph, and is
instructed to say NOT FOUND when the excerpts do not answer.

Built in December 2026 with AI coding tools. A new project, not a continuation of an earlier one.
Source documents are public DGCA regulatory text (not included in this repo).

## Setup
1. Install [Ollama](https://ollama.com/download), then `ollama pull nomic-embed-text` and `ollama pull qwen3.5:2b`
   (optional: `qwen3.5:4b`, which does not fit in 4 GB VRAM). Tested with Ollama 0.40.22, Python 3.10.
2. `pip install pymupdf rank-bm25 faiss-cpu numpy requests python-docx`
3. Put the CAR PDFs in `documents/` (download them from the DGCA website) with the file names listed in `documents/manifest.json`.
   Version and status in the manifest are read from each PDF by a person, never guessed by code.

## Run
    python -m rag.cli build                                   # extract, strip headers, chunk, embed, index
    python -m rag.chunk --inspect S3-C-III                    # check chunk titles
    python -m rag.cli ask "Can a cargo operator carry passengers?" --model qwen3.5:2b
    python -m rag.eval retrieval                              # hit@1/3/5, operator filter off/on
    python testset/validate_testset.py                        # check ground truth against the PDF text
    python -m rag.eval run --model qwen3.5:2b --opfilter --tag myrun
    python -m rag.eval score myrun
    python -m experiments.t025_replay                         # where the table-lookup failure starts
    python -m experiments.table_format                        # table as extracted vs one row per band

Note: `rag.cli ask` does not apply the operator filter; the evaluation run does with `--opfilter`.

## Layout
| Path | Contents |
|---|---|
| `rag/` | ingest, chunk, retrieve (BM25 + FAISS + RRF + operator filter), answer (gate + Ollama), eval |
| `questions.jsonl`, `GROUND_TRUTH.md`, `testset/` | 100 questions (83 answerable, 17 not), sources, validator |
| `traces/` | one JSON per question per run: retrieved chunks and scores, prompt, answer, latency |
| `experiments/` | the two table-lookup experiments and their results |

## Results (qwen3.5:2b, thinking off, 100 questions)
| | |
|---|---|
| Right paragraph in top 5: hybrid without / with operator filter | 74/83 / 77/83 |
| Same, BM25 only / dense only, with filter | 77/83 / 68/83 |
| Automatic answer check | 81/100 (answerable 67/83, not-found 14/17) |

The automatic check is pattern matching: 3 of its 19 failures were correct answers, and passes were not all read.
The questions were AI-written from the same documents, so scores are optimistic.

## Known limits
- Fleet-size band lookups from tables are unreliable (see `experiments/`).
- Long sections can hide a single sentence (NSOP para 7.6 is missed).
- The abstain gate is inactive (thresholds are 0.0, not calibrated).
- "What does para X say?" questions often miss; there is no direct paragraph lookup.
- Image-only pages are invisible (scheduled CAR annexure forms); cargo para 4.4.2 lost its first lines.
- Old-versus-new versions are untested: only current revisions are loaded.
