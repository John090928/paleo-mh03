#!/usr/bin/env python3
"""Self-consistency checks for the released Paleo-MH03 files.

    python eval/validate.py

Checks
------
1. counts: 311 gold questions / 399 candidates / 1000 documents / 4277 chunks
2. `answer` is always one of `subject`
3. `answer` is always the extreme of `age_ma` implied by `direction`
4. question ids are unique and every gold id exists in the candidate pool
5. evidence coverage: how many `evidence_sent` strings appear verbatim in the
   released corpus (expected 642 / 704, see README)

Exit code is non-zero only if 1-4 fail; check 5 is reported, not asserted,
because a handful of evidence sentences come from source passages that the
final 1000-document chunk set did not retain.
"""

import gzip
import json
import os
import re
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GOLD = os.path.join(HERE, "data", "mh03_gold_311.jsonl")
CAND = os.path.join(HERE, "data", "mh03_candidates_399.jsonl")
CORPUS = os.path.join(HERE, "data", "corpus", "mh03_corpus_chunks.jsonl.gz")
DOCS = os.path.join(HERE, "data", "corpus", "docs.jsonl")

EXPECT = {"gold": 311, "candidates": 399, "docs": 1000, "chunks": 4277, "evidence_hit": 642}


def read_jsonl(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(x) for x in fh if x.strip()]


def norm(s):
    s = re.sub(r"[\u2010-\u2015]", "-", s or "")
    return re.sub(r"\s+", " ", s).strip().lower()


def main():
    gold = read_jsonl(GOLD)
    cand = read_jsonl(CAND)
    docs = read_jsonl(DOCS)
    with gzip.open(CORPUS, "rt", encoding="utf-8") as fh:
        chunks = [json.loads(x) for x in fh if x.strip()]

    fails = []

    def check(name, got, want):
        ok = got == want
        print("  %-28s %-6s %s" % (name, got, "OK" if ok else "EXPECTED %s" % want))
        if not ok:
            fails.append(name)

    print("counts")
    check("gold questions", len(gold), EXPECT["gold"])
    check("candidate questions", len(cand), EXPECT["candidates"])
    check("documents", len(docs), EXPECT["docs"])
    check("chunks", len(chunks), EXPECT["chunks"])

    print("\ninvariants")
    ids = [g["id"] for g in gold]
    check("unique ids", len(set(ids)), len(ids))
    missing = [g["id"] for g in gold if g["id"] not in {c["id"] for c in cand}]
    check("gold ids missing from pool", len(missing), 0)

    not_subject = [g["id"] for g in gold if g["answer"] not in (g.get("subject") or [])]
    check("answer not in subject", len(not_subject), 0)

    bad_dir = []
    for g in gold:
        am = g.get("age_ma") or {}
        if set(am) != set(g.get("subject") or []):
            bad_dir.append(g["id"])
            continue
        a = g["answer"]
        if g["direction"] == "older":
            if am[a] != max(am.values()):
                bad_dir.append(g["id"])
        elif am[a] != min(am.values()):
            bad_dir.append(g["id"])
    check("not the age extreme", len(bad_dir), 0)

    print("\nevidence coverage (informational)")
    by_doc = defaultdict(list)
    for c in chunks:
        by_doc[c["doc"]].append(norm(c["text"]))
    pool = {k: " ".join(v) for k, v in by_doc.items()}
    hit = total = 0
    for g in gold:
        text = " ".join(pool.get(d, "") for d in (g.get("gold_docs") or []))
        for s in g.get("evidence_sent") or []:
            if not norm(s):
                continue
            total += 1
            hit += norm(s) in text
    print("  %-28s %d / %d (%.1f%%) %s" % (
        "evidence sentences in corpus", hit, total, 100.0 * hit / total,
        "OK" if hit == EXPECT["evidence_hit"] else "differs from %d" % EXPECT["evidence_hit"]))

    if fails:
        print("\nFAILED: %s" % ", ".join(fails))
        return 1
    print("\nall structural checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
