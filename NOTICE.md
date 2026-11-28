# NOTICE

Paleo-MH03 bundles two different kinds of material:

1. **Benchmark annotations** — the questions, gold answers, normalised ages, annotated
   verdicts and document/chunk indices. Authored for this benchmark, released under
   CC BY 4.0 (see `LICENSE`).

2. **Third-party text** — the full text of the 1000 selected papers
   (`data/corpus/mh03_corpus_chunks.jsonl.gz`) and the `evidence_sent` quotations in the
   question files. Copyright in this text belongs to the original authors and publishers.
   It is included unmodified, solely so that the reported retrieval and QA numbers can be
   reproduced, and it is offered for research use only. No license is granted over it, of
   any kind, express or implied.

Documents are identified only by an internal id (`Doc 001` … `Doc 1000`). Titles, authors,
DOIs and the original PDFs are not part of this release.

## Takedown

If you hold rights in one of the bundled documents and want it removed, open an issue in
this repository. The document, its chunks and every question that depends on it will be
withdrawn, and the change will be recorded in `data/corpus/CHANGES.md` together with the
updated question counts.
