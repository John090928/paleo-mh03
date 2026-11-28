# Paleo-MH03

**A cross-document temporal-reasoning benchmark over the palaeontology literature.**

Paleo-MH03 contains 311 multiple-choice questions whose answers cannot be read off a
single abstract: each question compares the geological age of two (or three) fossil
genera or lithostratigraphic units that are described in **different** papers. Answering
requires locating a stratigraphic statement in each paper, normalising it to a
chronostratigraphic position, and then comparing — the exact capability that
retrieval-augmented generation over scientific PDFs tends to miss.

The benchmark accompanies work on *evidence cards*: instead of feeding a reader tens of
thousands of characters of retrieved text, the system assembles a compact card of
verified age statements per entity. MH03 is the evaluation set designed to measure
whether that actually helps.

```
311 questions · 704 evidence sentences · 394 source documents · 1000-document corpus
EM / F1 / P / R with the reference token-level scorer included
```

The retrieval corpus (1000 papers → 42 584 paragraphs → 4277 chunks) ships with the
benchmark, so every number in this README can be reproduced end to end.

---

## What is in this repository

| Path | Content |
|---|---|
| `data/mh03_gold_311.jsonl` | The evaluation set (311 questions). This is the set used for all reported numbers. |
| `data/mh03_candidates_399.jsonl` | The candidate pool from the construction pass (399 questions, includes the `overlap` type). Shares the `id` space with the gold set but uses the earlier question template — see the note below. |
| `data/corpus/mh03_corpus_chunks.jsonl.gz` | The retrieval corpus: 1000 documents, 4277 chunks (1200-token sliding window), gzip'd JSONL, 7.5 MB. |
| `data/corpus/docs.jsonl` | Per-document index: `doc`, `n_chunks`, `n_words`, `paras`. |
| `data/stats.json` | Counts and corpus statistics. |
| `eval/metrics.py` | The reference scorer (`normalize` / `compute_metrics`), unchanged. |
| `eval/evaluate.py` | CLI that scores a prediction file. |
| `eval/validate.py` | Re-runs every structural check reported below. |
| `examples/sample_predictions.jsonl` | Prediction-file format example. |
| `DATASET_CARD.md` | Construction pipeline, quality gates, known limitations (Chinese). |

### The corpus

`mh03_corpus_chunks.jsonl.gz` is what the retriever actually indexes: the full text of the
1000 selected papers, split into 1200-token chunks with a sliding window. Each record is

```json
{"chunk_id": "c00000", "doc": "Doc 001", "pids": [0, 1, 2, 3, 4, 5, 6, 7, 8],
 "n_words": 915, "text": "Upper Devonian (Famennian—D 2/3), Sosna River, Orel, Russia. ..."}
```

* `doc` links a chunk to `gold_docs` in the question files, so the benchmark is self-contained.
* `pids` are paragraph indices inside the source document; chunks overlap, so consecutive
  chunks share paragraph ids.
* Documents are identified only by their internal id (`Doc 001` … `Doc 1000`). The original
  PDFs are **not** included, and titles/DOIs are not stored, so the corpus cannot be traced
  back to a publisher record from this repository alone.

```bash
python - <<'PY'
import gzip, json
rows = [json.loads(l) for l in gzip.open("data/corpus/mh03_corpus_chunks.jsonl.gz", "rt")]
print(len(rows), "chunks,", len({r["doc"] for r in rows}), "documents")
PY
```

### `gold_311` vs `candidates_399`

Both files use the same question `id`s and the same subject pairs, but they come from two
different template passes. In the candidate pool a question may read *"…which genus has
been reported from the **older** geological age?"*, while the same id in the gold set reads
*"…is dated to a **later** geological age?"*. The answers therefore point to opposite
entities in **115 of the 311** shared ids. This is expected, not a bug.

Use `mh03_gold_311.jsonl` for evaluation. Use `mh03_candidates_399.jsonl` only if you want
the `overlap` question type (56 items) or the pre-annotation records.

---

## Statistics

| | |
|---|---|
| Questions (gold) | **311** |
| `order2` — which of two units is older | 135 |
| `genus_order2` — same, for fossil genera | 94 |
| `order3` — which of three units is oldest | 82 |
| Two-choice / three-choice | 229 / 82 |
| `older` / `younger` phrasing | 196 / 115 |
| Evidence sentences per question | 2 (229 q) or 3 (82 q) — 704 in total |
| Distinct source documents referenced | 394 |
| Answer length | 1–4 words, median 2, mean 1.87 |
| Corpus behind the questions | 1000 papers, 4.13 M tokens, 4277 chunks (1200-token window) |

Answer position is balanced (A 112, B 117; the 82 three-choice items are not
A/B-positioned), so a constant-guess baseline scores ≈ 31 % EM.

---

## Question schema

Each line of `mh03_gold_311.jsonl`:

| Field | Type | Meaning |
|---|---|---|
| `id` | str | `MH3-####`. Stable across releases. |
| `query` | str | The question, in English. Written from a template so that the two or three candidate names appear in a fixed order. |
| `answer` | str | Gold answer: the subject name itself (never an age, never a letter). |
| `acceptable` | list[str] | Alternative accepted spellings/forms (present for the 229 two-choice items). |
| `question_type` | str | `temporal` throughout. |
| `subtype` | str | `order2` / `genus_order2` / `order3`. |
| `direction` | str | `older` or `younger` — which end of the comparison the answer sits at. |
| `answer_pos` | str | `A` / `B` (absent for three-choice items). |
| `subject` | list[str] | The entities being compared, in question order. |
| `n_choices` | int | 2 or 3. |
| `age_list` | list[obj] | Normalised age of each subject: `{ent, age, ma}`, e.g. `{"ent": "Osachila", "age": "Miocene", "ma": 23.0}`. `ma` is the *base* of the interval in Ma. Present for the 229 two-choice items. |
| `age_ma` | dict | `{subject: base_age_Ma}` for **every** question. For the 82 three-choice items this was derived from `gold_detail`; no stage name is available there, so use `age_list` when you need one. |
| `evidence_sent` | list[str] | The verbatim sentence(s) that carry the age statement, one or more per subject. |
| `gold_detail` | str | Human-readable derivation, e.g. `Neotrirachodon=Middle Triassic(247.2) vs Osachila=Miocene(23.0)`. |
| `gold_docs` | list[str] | Opaque internal document ids (`Doc 291`). Retained for provenance; the full texts are **not** redistributed (see Licensing). |
| `answer_len_words` | int | Token count of `answer`, for filtering convenience. |

Example:

```json
{"id": "MH3-0002",
 "query": "Which of Osachila and Neotrirachodon is dated to a later geological age?",
 "answer": "Osachila",
 "acceptable": ["Osachila"],
 "subtype": "genus_order2",
 "direction": "younger",
 "answer_pos": "A",
 "subject": ["Osachila", "Neotrirachodon"],
 "age_list": [{"ent": "Osachila", "age": "Miocene", "ma": 23.0},
              {"ent": "Neotrirachodon", "age": "Middle Triassic", "ma": 247.2}],
 "age_ma": {"Osachila": 23.0, "Neotrirachodon": 247.2},
 "evidence_sent": ["Included fossil species.—Osachila tiechi Studer, 1898, Miocene of Switzerland; ...",
                   "A possible trirachodontid from Eurasia is Neotrirachodon expectatus from the Middle Triassic ..."],
 "gold_detail": "Neotrirachodon=Middle Triassic(247.2) vs Osachila=Miocene(23.0)",
 "gold_docs": ["Doc 291", "Doc 569"]}
```

Two invariants hold over all 311 questions and are worth using as a sanity check when you
re-implement anything: `answer` is always one of `subject`, and it is always the extreme of
`age_ma` implied by `direction` (`older` → the maximum `ma`, `younger` → the minimum).

---

## Scoring

Predictions are a JSONL file, one line per question:

```json
{"id": "MH3-0002", "prediction": "Osachila"}
```

```bash
python eval/evaluate.py --pred examples/sample_predictions.jsonl --by-subtype
```

```
{
 "n_gold": 311, "n_pred": 5, "compared": 5, "missing": 0, "unmatched": 0,
 "EM": 100.0, "F1": 100.0, "Precision": 100.0, "Recall": 100.0
}
```

Metric definitions (`eval/metrics.py`, kept identical to the reference implementation):

* `normalize` — lowercase, drop `a/an/the`, strip punctuation, collapse whitespace
* `precision` / `recall` — multiset overlap over prediction / gold tokens
* `F1` — `2PR/(P+R)`
* `EM` — normalised token lists are identical

Scores are macro-averaged over the compared questions; rows with an empty prediction or
one starting with `[Error]` are counted as *missing* and dropped from the denominator.

Two properties of a token-level F1 are worth stating explicitly, because they are easy to
misread: a shorter prediction mechanically earns a higher precision, and an answer that
names the *wrong* entity still collects partial credit for shared tokens
(`Cape Phillips` vs `Deadwood` scores 0.40). **Report EM alongside F1.**

---

## Reference numbers

GLM-4-9B as the reader, the same prompt on every row, 311 questions:

| Method | Evidence per query | EM | F1 |
|---|---|---|---|
| Flat chunks, bge-m3 index | ~37 k characters | 45.98 | 56.60 |
| Evidence cards, bge-m3 index | ~1.5 k characters | 59.16 | 67.06 |
| Evidence cards + time normalisation, bge-m3 | ~1.8 k characters | 72.03 | 77.94 |
| Evidence cards + time normalisation, PaleoSTE | ~1.8 k characters | 70.42 | 76.66 |

The gap between row 1 and row 3 is the point of the benchmark: the reader gets *less*
text and answers more questions correctly. See `DATASET_CARD.md` for how these were
produced and for the caveats attached to them.

---

## Construction in one paragraph

1000 full-text papers were selected from a 3,275-paper palaeontology corpus by age-statement
density (≥ 2 000 words, ≥ 40 paragraphs, ≥ 10 sentences carrying an age, at least one
genus–age and one strong unit–age statement; md5-deduplicated; no era over 45 %). Every
candidate question had to be answerable from two *different* documents with a unique gold
answer and a margin larger than 3 Ma between the two ages. Four gates were applied:
19 in-construction checks, an independent 14-check audit that re-derived every gold answer
from the raw text, a second independently implemented interval/comparison routine (which
caught a truth-function bug that had silently marked all `overlap` items as *no*), and a
readability check in which a model was shown only ±240 characters around the evidence
sentences. 399/400 candidates passed readability; one item was removed by annotation,
and the question template was later rewritten and re-verified, giving the 311-item gold set.
Full details, including the systematic extraction errors that were found and eliminated,
are in `DATASET_CARD.md`.

---

## Limitations

1. **The corpus is provided, the PDFs are not, and documents are anonymous.** The 1000
   papers are identified only by an internal id; titles, authors and DOIs are not part of
   the release, so a claim cannot be checked against the publisher's version of the paper
   from this repository alone. See the licensing section before redistributing the corpus.
2. **62 of the 704 evidence sentences are not in the released chunk set.** 642 (91.2 %)
   can be found verbatim in the chunks of the document they are attributed to; the
   remaining 62 come from passages that the final 1000-document chunking did not retain.
   Run `python eval/validate.py` to reproduce that number. Quote-level grounding for those
   items still exists in `evidence_sent`, but not in the corpus shipped here.
3. **`overlap` questions are not in the gold set**, though they are in the candidate pool.
   Deciding "is the Lochkovian inside the Devonian?" needs chronostratigraphic hierarchy
   knowledge that the evidence sentence alone does not contain, which made the type a
   poor fit for a short-answer benchmark. It is still available in
   `mh03_candidates_399.jsonl` for anyone who wants it.
4. **Granularity is uneven.** A question may compare `Triassic` with `Anisian` (coarse vs
   fine). Statements that could flip after coarsening were rejected during construction,
   but the residual asymmetry is real.
5. **Name extraction is regex-based.** Units whose names start with `d'`, or that were
   broken by PDF layout, were rejected; a small number of usable entities are missing for
   that reason.
6. **Readability is not correctness.** The readability gate shows that the evidence
   suffices for a reader, not that the gold answer matches the geological consensus. Gold
   correctness rests on re-derivation against the ICS table plus the raw text.
7. **311 questions is small.** Subtype-level differences below ~3 pp are inside the noise
   floor for this size (8-word answers give roughly ±0.03 on F1).

---

## Licensing

Three tiers, because the three kinds of material are not ours in the same way:

| Material | Terms |
|---|---|
| **Questions, gold answers, ages, annotations** (`data/*.jsonl`) | [CC BY 4.0](LICENSE) — attribution required. |
| **Code** (`eval/`) | [MIT](LICENSE-CODE). |
| **Corpus text** (`data/corpus/`) and **`evidence_sent` quotes** | **Research use only.** No license is granted over this text: copyright remains with the original publishers and authors. It is redistributed here as the retrieval substrate of the benchmark, so that results can be reproduced. Do not re-publish it as a standalone corpus, and do not use it commercially. |

We do not hold rights to the 1000 source papers and cannot grant them. If you are a rights
holder and want a document removed, open an issue — the document and every question that
depends on it will be withdrawn, and the affected counts will be documented in
`data/corpus/CHANGES.md`.

If you only need the benchmark and not the retrieval corpus, `data/mh03_gold_311.jsonl`
plus the evidence sentences are the parts covered by CC BY 4.0.

---

## Citation

```bibtex
@misc{paleomh03,
  title        = {Paleo-MH03: A Cross-Document Temporal Reasoning Benchmark for the
                  Palaeontology Literature},
  author       = {Liu, Gongjiang},
  year         = {2026},
  howpublished = {\url{https://github.com/John090928/paleo-mh03}},
  note         = {311 questions, 704 evidence sentences, 1000-document corpus}
}
```

Please also cite the paper once it is available. See `CITATION.cff`.

---

## 中文速览

Paleo-MH03 是一个**跨文献时间推理**测试集：每个问题比较两个（或三个）属 / 地层单位的
地质年代，而这些年代分别写在**不同的论文**里。共 311 题，覆盖「两者谁更老」「三者谁最老」
「两个属谁更古」三种问法，每题附 2–3 条证据句与标准化后的年代，答案中位 2 个词。

仓库自带官方打分脚本：

```bash
python eval/evaluate.py --pred your_predictions.jsonl --by-subtype
```

**重要提醒**：词袋 F1 对短答案天然友好，答错实体也可能拿到 0.4 分，因此**必须与 EM 并列报告**；
311 题的规模下，3 个百分点以内的差异不具备解释力。

若只想要测试集、不需要检索语料，`data/mh03_gold_311.jsonl` 与其中的证据句采用 CC BY 4.0。

`mh03_candidates_399.jsonl` 是构造阶段的候选池，与 gold 共用 `id` 但不共用题面模板
（311 个 id 中有 115 个的方向被改写），不要混用。

`data/corpus/` 是 1000 篇文献的分块语料（4277 块），随仓发布以便复现指标；这部分文字版权属
原出版方，**仅限研究用途，不得单独再分发或商用**。另需注意：704 条证据句中有 62 条不在该语料内
（来自最终分块未保留的段落），可用 `python eval/validate.py` 复核。
