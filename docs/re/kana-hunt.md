# Exhaustive JP hunt — game 2 (2026-11-29)

Tool: `tools/shared/tools/kana_ink.py` (shape matching, geometry from the caller).
Driver: `tools/kanahunt.py` — writes `work/gfx/p86/kanamap.tsv` (1194 templates, 257 of them
SJIS-labelled) and runs both modes over `work/qa/shots/*_en.png` (26), the user's state saves
(`work/qa/ss0/*.png`, `build/*.ss0`, 5) and both ROMs. Verbatim output: `work/gfx/p86/hunt.txt`.
Geometry and the SJIS mapping: `docs/re/kana-atlas.md`. Package tests: `82 passed, 1 skipped`
(`python3 -X utf8 -m pytest -q tools/shared/tools/tests/`).

Re-run: `python3 -X utf8 tools/kanahunt.py` (no emulator, no build; `--only shot|rom`).

## 1. Screen half — `shot` mode, 601 hits over 31 images

| image | hits | triage |
|---|---|---|
| `boot_en.png` | 153 | **deliberate** — the JP credit line (集英社 / テレビ東京 / 電通 / スタジオぴえろ), rulings 19 and 11 of `docs/decisions.md`, AGENTS ruling 8. Read off the shot: real glyphs at 8 px-aligned rows. |
| `name_entry_en.png`, `name_entry_female_en.png` | 136, 136 | **collision false positive** — the panel's circle-chain chrome (x=232 column) and the Latin/symbol pills. With only the 257 SJIS-labelled templates: 14 + 13, still all chrome. Crop: `work/gfx/p86/crops_NE_hits.png`. |
| `confirm_dialog_en.png` | 94 | **collision** — capsule/dialog frame fragments. |
| `freeplay_options_en.png`, `survival_course_en.png` | 14, 14 | **collision** — board-size strip and option-frame fragments. The shipped `9/13/19路盤` kanji is a decision (`docs/decisions.md`, `glossary.md`), not a hit here: it was not matched as a kana template. |
| `collection_en.png`, `mgmt_en.png` | 10, 10 | **collision** — grid/label fragments. |
| `freeplay_quit_en.png`, `menu_en.png`, `menu_warp_en.png` | 7, 7, 7 | **collision** — button/capsule fragments; the warp-menu room names (see §3) are *not* on `menu_warp_en.png`. |
| `freeplay_en.png` | 5 | **collision** — header/capsule fragments; the rule/support banner words render EN in the current build. |
| `freeplay_counters_en.png` | 1 | **collision**. |
| all other battery shots (11 of 26) | 0 | clean. |
| `a_lot_of_japanese.ss0` | 5 | **stale-state evidence** — the freeplay rule/support JP banner labels; the current build repaints those plate records, and the battery shot of the same screens shows EN labels. Crop-verified fragments. |
| `more_jap.ss0`, `more_jap2.ss0` | 1, 1 | **stale-state evidence**, same cause. |
| `freeplay.ss0`, `Hikaru_no_Go_2_(English)F000100.png` | 0, 0 | clean. |

Screen totals: 153 deliberate, 441 collisions (26 current-build shots), 7 stale-build evidence,
0 current-build screen defects.

## 2. ROM half — `rom` mode (`--rom-classes 3`, whole-ROM pass)

| target | kana-shaped 8×8 tiles |
|---|---|
| `rom/Hikaru no Go 2 (Japan).gba` | 523 |
| `build/Hikaru no Go 2 (English).gba` | 507 — the patch removed 21 tiles, added 5 |

Per-record re-scan of the 22 hg04 payloads the EN build repaints (`EN_REPAINT`):

| record | kana-shaped tiles surviving in the EN build | triage |
|---|---|---|
| `0x813AF0` (bpp8, 124 tiles; name-entry blob; JP has 96) | **75** | **not reachable from the proven route set** — these are the keyboard panel's kana/katakana rows. The EN name-entry battery shots (`name_entry_en`, `name_entry_female_en`) contain no kana glyph cells at the panel's cell positions, and rulings 13 and 23 keep the kana panel undrawn. Ruling needed if a future pass wants the kana keyboard. |
| `0xEC6FD0` | 1 | fragment/edge tile of a repainted plate; no shot shows it (collision-prone match, see limit below). |
| `0xEDE0E8` | 2 | same. |
| the other 19 repainted records | 0 | fully cleared of kana-shaped tiles. |

Outside the repainted set: 427 (JP) / 429 (EN) hits — fragment collisions in unrelated pools,
**not defects** (documented limit).

## 3. Text half — post-overlay bytes that still decode as Japanese

No new text tool: the decode model is `tools/textex.py`'s (4-byte slots → NUL-terminated SJIS over
`docs/re/text-tables.tsv` plus the `rec`/`inline` passes, cp932 through `tools/shared/tools/enc.py`).
`textex.py coverage` is a pad-accounting gate, **not** a leftover report, and no committed command
prints leftovers, so the leftover filter (drop rows whose decode contains kana after the
`text/EN/slots.tsv` overlay is in the ROM) was applied to that model in-session against the shipped
EN build — the shipped build *is* the post-overlay artifact, so no scratch insert was needed
(`build.py` was not run).

32 rows, 12 distinct JP strings:

| triage | rows | strings (target address) |
|---|---|---|
| **deliberate** (nakaguro / layout separator; the `text/EN/slots.tsv` rows keep them, tracked in `docs/re/jp-backlog.tsv`) | 10 | `CHN・` `KOR・` `My%s・` at `0xFF31C8/D0/D8` and `0xFF321C/24/2C` (language menu), `　　・` `      ・` `W%4s・%-4s` `B%4s・%-4s` at `0x0813A4/C8`, `0xFF3298/A4` (scoreboard) |
| **not reachable / extraction artifact** | 1 | `0x688178` — the katakana code table read as a string: it *is* the name-entry panel's katakana SJIS table named in `docs/re/kana-atlas.md`, not text; the kana panel is undrawn (rulings 13, 23) |
| **defect (never overridden)** | 21 | see below |

Defect rows (slot → target → string; `↓` = the `0x81AB` line break):

- `0x6D7B50` → `0xFB8F50` `A plan with↓スヨン` — an EN override exists but kept the name (same name as the next row).
- `0x74924C` → `0xFD0868` `Let me introduce you.↓This is ホン・スヨン.↓A Korean insei, from↓their Ki-in.`
- `0x75C608/0C/10` → `0x75C220/2D/3C` `記者室へ行く`, `天元の間へ行く`, `大広間へ行く` — warp-menu room labels; not on `menu_warp_en.png` (that screen shows the EN set), so these slots are the un-translated copy the warp/lobby door path uses.
- `0x774DF8/50/9C/DC` → `0x774BCD/BFE/C09/C16` tsumego feedback: `あと一手で終局です。↓次の手はどこでしょう↓か？`, `正解です。`, `不正解です。`, `正しい手はここです。`
- `0x775A58/AC/F8/38` → `0x7758AD/DE/E9/F6` the same four strings, second tutorial stream.
- `0x775864` → `0x774B90` `２－２４↓終局までヨセ↓てください。↓(アゲハマ・↓コミなし)` — lesson header.
- `0x77602C` → `0x775870` `２－２５↓…` — lesson header.
- `0x7BEC74`, `0x7BF23C`, `0x7BF734`, `0x7BFD6C` → `0x7BDB00` `２－６↓死活↓取る技術↓ ↓Д石を打つ↓Е終了` (×4)
- `0x7C09FC`, `0x7C111C` → `0x7BDAD7` `２－６↓死活↓取る技術↓ ↓ ↓Д石を打つ` (×2)

Reachability of the defects: the lesson headers and the tsumego feedback sit in the same
campaign/tutorial streams whose 1-1/1-5/2-4 headers *are* translated and whose headers do render
(`work/qa/shots/campaign_tutorial_en.png` shows the `1-1 What is Go` header) — so 2-6/2-24/2-25 and
the feedback strings are reachable once the campaign advances: **defect**. The three room labels and
the two Suyong name strings have no screenshot proof either way: **defect, reachability unproven**
(no battery shot names those rooms or that character; the route set in `docs/decisions.md` does not
reach them in the shots taken).

**Closed by pass 88.** The 21 rows are not 21 misses: the complete set of slots left
pointing at Japanese is **72** (this hunt grouped by string, so it under-counted rows).
Root cause, from `tools/textex.py`: the table and `rec` passes claim each *string* once, so
a second slot that reaches the same JP string is skipped by `rec_pass` ("target is an
unclaimed string") and never becomes a row - the overlay repoints one slot, every other
slot still aims at the JP original. `tools/jptwin.py` enumerates both classes: model slots
with no `text/EN/slots.tsv` row (**0** - the model itself is complete) and ROM slots no
TSV owns (**72**). All 72 took the twin's bytes; the two Suyong rows took the glossary
spelling (`Suyong`, `Suyong Hong`). `tests/test_jptwin.py` pins the state: 0 repoints left,
5 sanctioned keeps (`LOW_KEEP` bullets + the two name-entry keyboard keys).

## 4. Totals

| class | count |
|---|---|
| defect — text rows | 21 rows / 12 strings (7 with proven reachability by stream, 5 unproven) |
| defect — reachable glyph bitmaps | 0 |
| deliberate | boot credit line (153 tile hits), 10 nakaguro/format rows, plus the ruled `9/13/19路盤` kanji and title logo (not matched as kana templates) |
| not reachable (cited route set) | 78 ROM tiles (`0x813AF0` ×75, `0xEC6FD0` ×1, `0xEDE0E8` ×2), 1 text row (the katakana table `0x688178`) |
| stale-state evidence (older build) | 7 hits on 3 user saves |
| collision false positives | 441 screen hits, 427 JP + 429 EN ROM tiles |

## 5. Limits (read before treating a hit as a bug)

- Templates are 8×8 *fragments* of ~12 px glyphs (the panel cell window snapped to the screen tile
  grid), and the shape key is palette-free but geometry-only: any Latin letter, capsule edge or
  grid corner with the same 4-class layout matches. That is why every screen hit above was read off
  the image, and why `--classes 4` is the shot default (with 3 the battery reports 738).
- Whole-glyph (16×16) templates need the carrier's row pitch decoded first; both `kana_ink.py` and
  `docs/re/kana-atlas.md` carry that as the `shortcut:` note.
- HG05 tab strips (`0x829D50`, `0x82ABB0`) are not addressable — that family does not parse here —
  so any JP baked into HG05 art is invisible to this hunt.

## 6. Re-run on the pass-88 build (`23eed3ac`, 2026-11-29)

`python3 -X utf8 tools/kanahunt.py` — 1,194 templates (257 SJIS-labelled).

**Shot mode**: 32 targets (26 battery `_en` shots + the `work/qa/ss0` state renders +
`build/*.ss0`) — 601 hits, 41 SJIS-class + 560 `*`-only (battery alone: 26 targets, 594).
All 41 SJIS-class hits sit in the name-entry keyboard columns (`x` = 152 / 184 / 232) and the boot
splash; the `confirm_dialog` row draws that same panel under its dialog, so its hits are the
`name_entry` hits. `work/qa/p88/cd_full.png` (the whole f1010 frame) reads
`Name: HIKARU-kun. Is that OK?` with no kana drawn — every one of the 41 is an alphanumeric
keycap whose 8×8 window has the same 4-class layout as a kana fragment (§5 limit 1). **0 kana.**

**Rom mode**: the same 3 `*` hits in repainted payloads as §4 — `0xEC7120` (record `0xEC6FD0`,
tile 5) and `0xEDED38` / `0xEDF3F8` (record `0xEDE0E8`, tiles 49 / 76). Byte-comparing JP vs EN
at the tile: `0xEC7120` and `0xEDED38` are **unchanged** JP tiles the English repaint left in
place, `0xEDF3F8` differs in 5 bytes = a shape collision on repainted art. The two survivors are
cells of the rank-records panel and the `0xEC6FD0` plate; no battery row draws them
(`rankrec`/`collection` shots read clean), so they stay as §4 says.

The 72-slot repoint moved no screen ink and no tile: both halves reproduce §4 exactly.
