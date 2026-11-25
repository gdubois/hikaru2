# Patch stages

Applied by `build.py` in the order listed in its `GFX_STAGES` tuple; `tools/audit.py` and
`tests/test_stage_shape.py` read that tuple, so a stage file that is not listed fails the check.

Empty at seeding (2026-11-25) - Phase 1 has not found a target yet. A text patch, when it
exists, is a `.bps`; each drawn-label pass is a `gfx_<name>.tsv` of
`decimal_offset<TAB>old_hex<TAB>new_hex` rows with equal hex lengths. The worked example is
`../hikaru/patches/`.
