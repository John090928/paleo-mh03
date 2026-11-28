"""Official scoring functions for Paleo-MH03.

These are the exact token-level metric definitions used in the paper. Do not
"improve" them: they are kept byte-for-byte compatible with the reference
implementation so that reported numbers stay comparable.

Definitions
-----------
normalize     lowercase -> drop a/an/the -> strip punctuation -> collapse spaces
precision     |multiset(pred) & multiset(gold)| / |pred|
recall        |multiset(pred) & multiset(gold)| / |gold|
f1            2PR / (P + R)
exact_match   1 if the normalized token lists are identical
"""

import re
import string
from collections import Counter


def normalize(text):
    lowered = (text or "").lower()
    lowered = re.sub(r"\b(a|an|the)\b", " ", lowered)
    lowered = "".join(ch for ch in lowered if ch not in string.punctuation)
    return " ".join(lowered.split())


def compute_metrics(prediction, gold):
    """Return (exact_match, f1, precision, recall) for a single pair."""
    prediction_tokens = normalize(prediction).split()
    gold_tokens = normalize(gold).split()

    if not prediction_tokens or not gold_tokens:
        exact_match = int(prediction_tokens == gold_tokens)
        return exact_match, 0.0, 0.0, 0.0

    common = Counter(prediction_tokens) & Counter(gold_tokens)
    overlap = sum(common.values())
    if overlap == 0:
        return 0, 0.0, 0.0, 0.0

    precision = overlap / len(prediction_tokens)
    recall = overlap / len(gold_tokens)
    f1_score = 2 * precision * recall / (precision + recall)
    exact_match = int(prediction_tokens == gold_tokens)
    return exact_match, f1_score, precision, recall
