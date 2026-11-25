# How to probe this ROM

Method docs are vendored with the skill: `.agents/skills/translate-retro-game/references/graphics.md`
(atlas records, lettering, sweep cost), `emulator-qa.md`, `platform-gba.md`, `pipeline.md`. `python3
tools/skill.py` prints the skill root.

Worked examples from game 1 - **methods, not numbers**, every address there is game 1's:
`../../../hikaru/docs/re/graphics.md` (atlas records, DMA-to-VRAM proof), `.../hikaru/docs/re/multiplayer.md`,
`.../hikaru/docs/re/link-records-64.md`.

**Proof standard for any address claim:** decode the candidate, DMA it in mGBA, match VRAM
(`tools/mgba_run.py ROM --frames N --route tools/routes/X.txt --probe F --dump vram:0:98304=v.bin` then
`tools/vramfind.py v.bin ROM`), never claim from a static scan alone. Sweep costs:
`tools/mgba_sweep.py` ~2 s per window at `--step 0x2000` (whole 16 MB cart in ~40 min), 4-8 s per window at
`--step 0x20`. `tools/sentinel.py` maps many windows per boot when you need exact screen boxes.

## Measured at seeding (`tools/romkin.py`, see `kinship-with-game1.md`)

- SJIS text: 13169 distinct runs of >= 4 multibyte characters, spanning `0x2050` - `0xfb3b6f`.
- Pointer candidates: 103184 aligned u32s; 11935 of them land on an SJIS lead byte.
- `HG` tile containers: `HG01` 276, `HG02` 1333, `HG03` 590, `HG04` 285, `HG05` 1333, `HG06` 941.
- Free space: 310136 B of `0x00` at the tail; 14 % of the cart is `0x00`/`0xFF`.

## Open Phase-1 questions

1. Do the `HG` containers use game 1's byte format - do `tools/shared/tools/atlas_codec.py` / `tools/hgmap.py` decode a
   record here unmodified?
2. Is any payload compressed (LZ-delta scan)? Game 1 had none; assume nothing until scanned.
3. Where are the text pointer tables, and do they use the 4-byte GBA-pointer form game 1 used?
4. Does game 1's 5-column text-table shape (id / encoding / jp / en / notes) hold here?
5. Font: does this dump use game 1's 5x7 bitmap cell, or its own? (Decides whether `tools/gfx_atlas_text.py`
   and the font tools carry over.)
6. What is reachable at all: `tools/routes/boot.txt` is game 1's keys and only clears the KONAMI splash.
   Derive routes for this title's title screen, main menu and a match before any battery or sweep work.
