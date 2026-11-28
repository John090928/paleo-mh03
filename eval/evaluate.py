#!/usr/bin/env python3
"""Score a prediction file against Paleo-MH03.

Usage
-----
    python eval/evaluate.py --pred examples/sample_predictions.jsonl
    python eval/evaluate.py --pred my_predictions.jsonl --gold data/mh03_gold_311.jsonl
    python eval/evaluate.py --pred my_predictions.jsonl --by-subtype

Prediction file: JSONL, one object per question, with

    {"id": "MH3-0002", "prediction": "Osachila"}

`id` is matched against the gold file; if a row has no `id`, it is matched by
`query` instead. Rows whose prediction is null / empty / starts with "[Error]"
are counted as missing and excluded from the denominator, exactly as in the
reference implementation.

Scores are macro-averaged over the compared questions.
"""

import argparse
import json
import os
import sys
from collections import OrderedDict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metrics import compute_metrics  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_GOLD = os.path.join(HERE, "data", "mh03_gold_311.jsonl")


def read_jsonl(path):
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def is_missing(pred):
    if pred is None:
        return True
    text = str(pred).strip()
    return (not text) or text.startswith("[Error]")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pred", required=True)
    ap.add_argument("--gold", default=DEFAULT_GOLD)
    ap.add_argument("--by-subtype", action="store_true")
    ap.add_argument("--dump", default="", help="write the per-question scores to this JSONL")
    args = ap.parse_args()

    gold = read_jsonl(args.gold)
    preds = read_jsonl(args.pred)

    by_id = {g["id"]: g for g in gold}
    by_query = {g["query"]: g for g in gold}

    em = f1 = prec = rec = 0.0
    compared = 0
    missing = 0
    unmatched = []
    per_type = OrderedDict()
    rows_out = []

    for p in preds:
        g = by_id.get(p.get("id")) if p.get("id") else None
        if g is None:
            g = by_query.get(p.get("query"))
        if g is None:
            unmatched.append(p.get("id") or p.get("query"))
            continue
        pred = p.get("prediction", p.get("result"))
        if is_missing(pred):
            missing += 1
            continue
        e, f, pp, rr = compute_metrics(str(pred), g["answer"])
        em += e
        f1 += f
        prec += pp
        rec += rr
        compared += 1
        sub = g.get("subtype") or "unknown"
        d = per_type.setdefault(sub, {"n": 0, "em": 0.0, "f1": 0.0, "p": 0.0, "r": 0.0})
        d["n"] += 1
        d["em"] += e
        d["f1"] += f
        d["p"] += pp
        d["r"] += rr
        rows_out.append({"id": g["id"], "prediction": str(pred), "gold": g["answer"],
                         "em": e, "f1": round(f, 6)})

    def pct(x):
        return round(100.0 * x, 2)

    res = OrderedDict([
        ("n_gold", len(gold)),
        ("n_pred", len(preds)),
        ("compared", compared),
        ("missing", missing),
        ("unmatched", len(unmatched)),
        ("EM", pct(em / compared) if compared else 0.0),
        ("F1", pct(f1 / compared) if compared else 0.0),
        ("Precision", pct(prec / compared) if compared else 0.0),
        ("Recall", pct(rec / compared) if compared else 0.0),
    ])
    print(json.dumps(res, ensure_ascii=False, indent=1))

    if unmatched:
        print("\n[warn] %d 行未能匹配到 gold，例如：%s" % (len(unmatched), unmatched[:3]),
              file=sys.stderr)

    if args.by_subtype and per_type:
        print("\nby subtype:")
        print("%-16s %5s %7s %7s %7s %7s" % ("subtype", "n", "EM", "F1", "P", "R"))
        for k, v in per_type.items():
            n = v["n"]
            print("%-16s %5d %7.2f %7.2f %7.2f %7.2f" % (
                k, n, pct(v["em"] / n), pct(v["f1"] / n), pct(v["p"] / n), pct(v["r"] / n)))

    if args.dump:
        with open(args.dump, "w", encoding="utf-8", newline="\n") as fh:
            for r in rows_out:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        print("\nper-question scores -> %s" % args.dump)


if __name__ == "__main__":
    main()
