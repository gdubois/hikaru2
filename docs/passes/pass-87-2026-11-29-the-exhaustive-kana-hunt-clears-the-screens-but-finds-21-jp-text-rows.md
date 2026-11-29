## Pass 87 (2026-11-29): the exhaustive kana hunt clears the screens but finds 21 JP text rows

Closes the "exhaustive JP hunt" queue item. Tool, driver, geometry and report all shipped; **zero
reachable JP glyph bitmaps left on the current build**, but the hunt's real find is in the *text*:
**21 rows / 12 strings still decode as Japanese after the EN overlay** (queue: `## Next` 2).

## Tooling
- Shared package `tools/kana_ink.py` (pushed `82d08d4`, package tests **83 passed**): shape-match
  of 8x8 tiles by class-first-position key (palette-free). `rom` mode scans hex offsets with an
  explicit `fmt`/`stride`; `shot` mode scans emulator PNG crops. The caller owns the geometry - no
  game address in the package.
- Driver `tools/kanahunt.py` + geometry `docs/re/kana-atlas.md` + report `docs/re/kana-hunt.md`.
  Re-run: `python3 -X utf8 tools/kanahunt.py` (no emulator, no build; `--only shot|rom`).
- Game 2 has **no SJIS -> atlas-index font** (game 1 had one at `0x6D000`). The only SJIS-ordered
  glyph grid is the name-entry keyboard: u16 tables `0x6880B4` hiragana / `0x688178` katakana /
  `0x68823C` alnum, 97 byte-swapped SJIS codes each, row-major over a 15x7 cell grid (origin 8,42,
  pitch 16x14, `0x8140` blank, `0x0000` end) -> 257 labelled templates, 1,194 total.
- Fixing a driver bug on the way: `rom` mode was scanning the *template* ROM twice, which is what
  produced an earlier "JP == EN" claim; it now scans the TARGET ROMs, pinned by a package test.
- `tools/textex.py`: `cluster_recs` crashed on a patched ROM (`recs[0]` of an empty list - the gate
  accepts no rec slots once the strings are Latin). Fixed so textex's ptr/rec/inline decode model
  runs against the EN build, which is how the text half of this hunt is reproducible.

## Verdicts (report table in `docs/re/kana-hunt.md`)
- **Screens**: 601 hits over 31 images = 153 deliberate (the JP boot credit line, rulings 19/11),
  441 fragment collisions on the other 26 shots, 7 stale-state hits on the user's older save
  states. **0 current-build screen defects.**
- **ROM**: 523 kana-shaped 8x8 tiles in JP, 507 in EN (patch removed 21, added 5). Inside the 22
  HG04 payloads the EN build repaints, kana-shaped tiles survive only in `0x813AF0` (x75, the
  name-entry keyboard panel), `0xEC6FD0` (x1) and `0xEDE0E8` (x2) - all unreachable: the kana panel
  is undrawn in EN (rulings 13/23) and the EN name-entry shots confirm it. Outside the repainted
  set: 427/429 hits are fragment collisions.
- **Text** (post-overlay decode of the shipped EN build): 10 rows deliberate (`CHN・`, `KOR・`,
  the scoreboard separators - `docs/re/jp-backlog.tsv`), 1 extraction artifact (`0x688178` is the
  katakana code table, not text), **21 defect rows** listed in the report.
- **Limit**: templates are 8x8 fragments of ~12 px glyphs, so any Latin letter, capsule edge or
  grid corner with the same 4-class layout matches - every screen hit was read off the image.
  HG05 tab strips (`0x829D50`, `0x82ABB0`) are still unparsable here, so JP baked into HG05 art is
  invisible to this hunt.

## The 21 rows to translate
- `0x74924C` the Suyong introduction (`This is ホン・スヨン.↓A Korean insei, from↓their Ki-in.`)
  and `0x6D7B50` (`A plan with↓スヨン`): both EN overrides exist but kept the JP name - the glossary
  name is `Suyong Hong` (Western order, ruling 20).
- `0x75C608/0C/10` the three warp-room labels `記者室へ行く` / `天元の間へ行く` / `大広間へ行く`;
  the toured `menu_warp_en` shows a *different* (already EN) set, so these are the un-translated
  copy the same doors use elsewhere.
- `0x774DF8/50/9C/DC` and `0x775A58/AC/F8/38`: the four tsumego feedback strings, twice (two
  tutorial streams) - `正解です。`, `不正解です。`, `正しい手はここです。`, and the
  "one move left, where next?" prompt.
- `0x775864`, `0x77602C` lesson headers `２－２４`/`２－２５`; `0x7BEC74`, `0x7BF23C`, `0x7BF734`,
  `0x7BFD6C`, `0x7C09FC`, `0x7C111C` the `２－６` lesson-title rows.
- Reachability: the lesson/feedback rows sit in the same campaign streams whose `1-1`/`1-5`/`2-4`
  headers *are* translated and do render (`work/qa/shots/campaign_tutorial_en.png`), so they are
  reachable; the room labels and the two Suyong rows are defect-with-reachability-unproven.

## Gotcha banked
`textex.py coverage` is a **pad-accounting** gate, not a leftover report: 0 unaccounted pad bytes
says nothing about strings that were never overridden. Any leftover-JP check has to decode the
*post-overlay* ROM - the shipped `build/*.gba` already is that artifact, so no scratch insert is
needed.
