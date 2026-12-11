## Pass 112 (2026-12-11): Options header and SURVIVAL footer fixed; the gender toggle parks as a cosmetic residual

## Report

The v0.6 round closes the three blind-spot leftovers carried from the v0.5 playtest: the
options-screen header, the SURVIVAL-menu footer, and the name-entry gender toggle. The first two
are repainted / repointed and build-verified; the third is parked by coordinator ruling
(user-approved 2026-12-11) after its root cause was confirmed to be unreachable without risky
engine surgery. v0.5 stays the shipped release until this round is QA'd and cut.

## Fix 1 - options-screen header (オプション -> OPTIONS)

The options screen's top-left title still read オプション. It is the same 30x2 HG01 strip + HG04
atlas family as the campaign card and the corner tags. New stage `patches/gfx_options_header.tsv`
redraws cells 1-6 of both rows (the bottom row runs right-to-left; body 12 = the black strip,
ink 1 = white, the JP AA ramp 8-11 blanked), with the matching SPEC row `0xEDD190` in
`tools/gfx_hg04plate.py`, wired into `build.py` `GFX_STAGES` after `gfx_options_banner.tsv`.
Eye-verified on `work/qa/p113/opt.png`.

## Fix 2 - SURVIVAL-menu footer (始めからプレイ -> "New Game")

The SURVIVAL menu's footer buttons repoint in `text/EN/slots.tsv`: `0x6D3D80` -> "New Game",
`0x6D3D84` -> "Continue" (the mode records `0x6D3E6C`/`0x6D3F28` reach this table at +8, no u32
refs). Two new rows, so the `tests/test_slots.py` parse-snapshot pin moved 7382 -> 7384 with the
new blob hash `f9f00c2a...`. Eye-verified on `work/qa/p113/server.png`.

## The gender toggle - parked (coordinator ruling, user-approved 2026-12-11)

Root cause confirmed this pass. The pill **bodies** `0x823070`/`0x823130` **are** redrawn BOY/GIRL
by `patches/gfx_nameentry_gender.tsv` - the built ROM differs from the Japanese ROM at both offsets
and the TSV's drift-assert passes at build time. (An earlier "not redrawn" reading was a wrong-offset
bug in the probe: `0x23070` where the stage writes `0x823070`.) The **selected** pill therefore shows
the redrawn word correctly.

The **unselected** pill's kanji (男/女) draws from a different source: shared panel tile `0x8156C0`,
whose bytes re-blit ~17x across the panel (pass 50 / decision 14). Blanking or repainting them moves
254 px of unrelated panel art, so every tile-level route - tile-local repaint, local-bytes-only ink
mask, tilemap repoint - is blocked by that sharing. The mask-only attempt already failed its own rule
(readable kanji residue + rim notches, `work/gfx/p48/b4/gender_pair_f*.png`).

The only remaining option is an engine code-patch that draws the unselected pill through the OBJ
path: runtime-OAM surgery on name entry, the one screen a player cannot get past if it breaks. The
previous worker died mid-investigation at its budget wrap. Ruling: **keep it parked**. The selected
pill - the one that matters for choosing - reads BOY/GIRL; the unselected kanji is cosmetic. Do NOT
re-attempt without a dedicated, scratch-proven engine pass and the user's say-so. Decision 14
records the ruling.

## Tooling that landed with this round

- `tools/gfx_blobpaint.py`: route / shot-frame / frames are now arguments (was name-entry-baked).
- `tools/vramcells.py`: `--poke` (shared FRAME:ADDR:VAL grammar) so it can reach screens behind the
  name-entry warp (options, menu, ...).
- `tools/gfx_shotfind8.py` (new): the non-4bpp sibling of `gfx_shotfind` - finds the VRAM windows
  that paint a shot colour through the 8bpp/2bpp formats (pixel-exact through the flat palette).
- `tools/nameentry_tiles.txt`: 8157C0/815800 re-measured to ink (were 0). Test-neutral - the 8 gfx
  tests pass unchanged against the re-measured map.

## Proof

- `tests/test_slots.py`: **5 passed** with the new pin (len 7384, sha256 `f9f00c2a...`).
- Name-entry gfx: **8 passed** (`test_gfx_nameblob.py` + `test_gfx_namepill3.py`) against the
  re-measured `nameentry_tiles.txt`.
- Both fixes build-verified on-screen: `work/qa/p113/opt.png` (OPTIONS header),
  `work/qa/p113/server.png` (SURVIVAL footer "New Game" / "Continue").
- Full gate `tools/check.py` green before this round's commit.