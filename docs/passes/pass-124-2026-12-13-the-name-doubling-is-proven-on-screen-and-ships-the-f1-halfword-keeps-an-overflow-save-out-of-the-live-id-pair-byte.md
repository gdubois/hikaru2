## Pass 124 (2026-12-13): the name doubling is proven on-screen and ships - the F1 halfword keeps an overflow save out of the live id-pair byte

## What happened
The user asked: "have you implemented the 8 char name entry and rendering with narrow font?"
The answer (RE passes 115/121): the name renders WIDE (full-width CJK), the engine has no
narrow-font path for it (pass 115: no smaller glyph set exists, the printer is at the CJK
floor), and 8 chars at full width would need a save-format change. The feasible target is the
pinned doubling 3 -> 6 full-width chars (the 13-byte save field already fits 6 + terminator).
That doubling's only remaining gate was the on-screen scratch-ROM proof (§6 of
`docs/re/name-entry-doubling.md`), never analysis alone.

## The proof (subagent `NamedoubleProof`, shots under `work/qa/namedouble/`)
Scratch = copy of the EN build + `patches/code_namedouble.tsv`. All six steps green:
1. six glyphs type and render (pixel-counted glyph runs per shot, f1172..f1262);
2. the OK-confirm dialog reads all six ("Name: WWWWWW." / "Is that OK?", f1460-1480 - the
   route's f1440 suggestion catches the dialog mid typewriter);
3. commit + save + reload keeps the name; the file-select row 2 draws the six Ws;
4. rank record: see the caveat below;
5. 3-char regression clean (entry, dialog, save field, render);
6. press 7 clamps at 6 (cursor jumps to OK; one cosmetic transient, see below).
Caveats recorded: a cold-boot rankrec draws the engine default name row identically on
UNPATCHED v1 with proper saves - engine-internal, not patch-caused; the reproducible
on-screen saved-name display is the file-select row 2. Raw exit-writeback savs are rejected
by the game's own LOAD validation (engine flash requirement, same on v1) - reload-proof savs
must come from a cold-SRAM commit run.

## The F1 halfword (the one TSV divergence, adopted)
`patches/code_namedouble.tsv` addr 225066 (`0x36F2A`, site-2 memcpy len): the plan's
`0d22` (movs r2,#13) let an overflow press-7 pair (`82 76` at input+0x12/+0x13) copy past the
6-glyph field into SRAM offset 10525 - the live trailing id-pair byte of the same 20-byte
record (pass-32) - and the corrupted save is REJECTED at LOAD (v1-era `ovr7.sav`: 10525=`76`,
rank record blank). F1 = `0c22` (#12): the strlen-driven save writer (source pinned:
`0x07B0A8` reads input+0x12 at f1543) then terminates at 6 glyphs and appends the
terminator - overflow save clean (10525=`00`), 6-char save+reload intact. One halfword;
both increment+clamp sites and every other TSV row untouched. Re-proven on a second scratch
(`scratch2.gba`, sha1 `6e16da7e...`): all six steps green, overflow save clean.
Residual cosmetic: between press 7 and the scene reset a clipped 7th glyph flashes at the box
edge (the glyph WRITE index is not clamped like the counter); it self-heals - site 1's
confirmed->input reset restores input+0x12 from the clean NUL slot. The committed save is
unaffected with F1.

## The gate-breach record (honest)
`build.py:45` lists `patches/code_namedouble.tsv` as the last engine-code stage since
`880d3b9` - the tree the published v0.6.1 ROM built from - while the TSV itself stayed
untracked. Consequences: v0.6.1 shipped the doubling before its gate (the user's playtest ran
on patched code), and a fresh clone of v0.6.1 or master could not rebuild either ROM (the
stage list names a file absent from the tree). The TSV is committed (`bb79d6f`) restoring
clone reproducibility; the proof above is the retroactive gate; F1 rides with this pass.

## Gates
- Coordinator rebuild after F1: `build/Hikaru no Go 2 (English).gba` sha1
  `6e16da7e2920e14fe985ca47ff2f53c1d1c1e733` - BYTE-IDENTICAL to the proven `scratch2.gba`,
  so the shipped pipeline reproduces the proven ROM exactly. 34 gfx stages, old-byte asserts.
- `tools/check.py`: 535 passed, 12 skipped.
- Battery: kana 45/45 shots match `tools/qa_kana.tsv`; baseline 26/26 rows match
  `tools/qa_baseline.tsv` (the cap change moves no tour row).

## Notes
- The six proven routes ride with this pass: `tools/routes/name_commit.txt`, `name_commit6.txt`,
  `name_overflow7.txt`, `name_overflow7_confirm.txt`, `reload_load.txt`, `reload_freeplay.txt`
  (headers document exact commands + frame maps).
- Not pushed, not released: the next release waits for the user's go and its notes must carry
  the 6-char name entry (live since v0.6.1), the science-room card fix (pass 123) and the
  overflow quirk above.