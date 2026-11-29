# Hikaru no Go 2 (AKEJ) — kinship to game 1, measured before deciding repo structure

Probe: `python3 -X utf8 tools/romkin.py "rom/Hikaru no Go (Japan).gba" "rom/Hikaru no Go 2 (Japan).gba"`
(the numbers below are that tool's output plus a shared-string scan).

## The dumps

| | game 1 | game 2 |
|---|---|---|
| file | `rom/Hikaru no Go (Japan).gba` | `rom/Hikaru no Go 2 (Japan).gba` |
| sha1 | `a96299f5…3e65af` (pinned) | `c2ba3a59aaa0a6f607d570500f4d085222869908` (pinned in `rom.sha1` since step 0) |
| title / code | `HIKARUNOGO` / `AHKJ` | `HIKARUNOGO2` / `AKEJ` |
| maker | `A4` (Konami/KCEJ) | `A4` |
| size | 8 MiB | 16 MiB (`0x1000000`) |
| free tail | ~14 KB from `0x7FC748` | **310136 B** of `0x00` at the tail; 14 % of the cart is `0x00`/`0xFF` |

## How much is the same game

* **Byte level: nothing.** 4 KiB block sets intersect in **1 block of 2038 (game 1) / 4003 (game 2)**.
  Game 2 is a rebuilt product on the same engine conventions, not a revision of game 1 - so no offset,
  atlas run, record header, route or stage row from this repo transfers.
* **Format conventions: yes, all of them.** The `HG` container families are present with a comparable
  spread (game 1 `HG01` 227, `HG02` 405, `HG03` 273, `HG04` 236, `HG05` 405, `HG06` 604;
  game 2 276 / 1333 / 590 / 285 / 1333 / 941). Text is uncompressed SJIS in both
  (distinct runs of >= 4 multibyte chars: 18693 vs 13169, spanning `0x1dcf-0x7ef048` vs
  `0x2050-0xfb3b6f`). 4-byte GBA pointers of the same shape: aligned u32s in range 33708 vs 103184,
  of which 4617 vs 11935 land on SJIS lead bytes - i.e. pointer tables into text, as here.
* **Text content: new.** Only 0.9 % of game 2's runs match game 1's exactly, and those are font-table
  sequences (half-width kana runs, box-drawing, repeated glyphs), not prose.
* **Names/terms: shared.** 31 of the 78 JP terms in `glossary.md` occur in game 2's text -
  進藤ヒカル, 塔矢アキラ, 海王中, 名人, 置き石, 待った, パス, 通信設定, あかり - so the glossary and the
  honorific ruling carry over directly.
* **The emulator harness drives it:** `tools/mgba_run.py "rom/Hikaru no Go 2 (Japan).gba" --frames 900
  --route tools/routes/boot.txt` boots headless and shoots frames (f300 is the KONAMI/copyright splash,
  same flow shape as game 1's `boot.txt`). Mesen smoke would need only the new ROM path.

## Not checked (Phase 1 of that project, not this one)

Whether game 2's `HG` records use the same byte format as game 1's (i.e. whether `atlas_codec.py` /
`hgmap.py` decode them unmodified), whether any payload is compressed, where the pointer tables are,
whether the `HG04` dialog-record + `HG01` BG-map composition pattern of the link dialog family holds.
Prove it the way game 1's `../../../hikaru/docs/re/graphics.md` documents: decode one candidate record, DMA
it in mGBA, match VRAM.

## Upstream state (why game 2 is a bigger job than game 1's remaining scope)

No public patch exists for game 2. The only known work is an **unreleased ~80 % text-only patch** by a
Reddit user (r/trimui thread, 2026-04, distributed by Google-Drive request access, 2026-08) - not open
source, no licence, nothing to build on. Game 1's remaining scope was graphics *only* because the open
source hikago v0.3 patch supplies the text; game 2 would be extraction + translation + graphics,
phases 1-9.

## Name plates: the 10-character cap does not carry over (2026-11-29, after pass 84)

Game 2's name plates resolve their box through a 10-row, right-anchored plate-spec table at
`0x086C2F00` indexed `2*(cells-1)+plate`; past cells 5 (`>10` bytes) the index walks off the end into a
`cells = 0` block and **nothing is drawn** (`docs/passes/pass-83-*.md`, `pass-84-*.md`).

Game 1's Name/Rank row behaves differently: it is **left-anchored** at a fixed x193 whatever the length
(`../../../hikaru/docs/re/text.md`, `../../../hikaru/docs/re/freeplay-panel.md`), and past 5 cells the
content **clips** rather than vanishing - byte probes in `../../../hikaru/docs/passes/pass-36-*.md`
(`/ RankX` and `  Rank` truncate after cell 5, `/Rank` draws whole). No plate-spec table has ever been
located in game 1, and its engine's index arithmetic for that row is not the game-2 site.

Live re-check on game 1's current build (`crt_record.txt` f13000, shot in
`../../../hikaru/work/qa/g1name/`): the card reads `Name A A /Rank` - the `A A` is the code-generated
default name, so that card never draws a roster name on a fresh save. Game 1's three long English
names exist only in its **pending** queue (`../../../hikaru/text/untranslated.tsv:18-20`:
`Akira Touya` 11 B, `Akari Fujisaki` 14 B, `Hikaru Shindou` 14 B for slots `0x67CA8/0x67CD8/0x67CE4`,
pointer literals `0x08144B1C/0x08144B0C/0x08144B08`); `text/script.tsv` has no row for those slots, so
no applied stage writes them and **the shipped patch shows no blank or clipped name plate**. If those
queue rows ever ship, run them through rules-1 rung 2 first: the expected symptom in game 1 is
clipping, not blanking, and the kifu-gallery screen that would display them needs the save-present
route variant pass 50 says is missing.
