# Text index

Every piece of text in the patch in one place. Source of truth: `docs/text-index.tsv`, cross-checked against the shipped patch stages by `tools/textindex.py` (run from `tools/check.py`'s pytest suite).
`RANGES` are ROM offsets in the post-text image; `*` means the whole write-set of `STAGE`. Notes are in the TSV only (`tools/textindex.py --dump ID`).

