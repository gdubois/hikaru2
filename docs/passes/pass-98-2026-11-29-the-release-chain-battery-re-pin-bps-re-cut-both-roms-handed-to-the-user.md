## Pass 98 (2026-11-29): The release chain - battery re-pin, BPS re-cut, both ROMs handed to the user

Coordinator pass. No stage bytes changed; this is the verification and packaging of passes 93-97.

- Build `build/Hikaru no Go 2 (English).gba` sha1 `697c8d7da0ce6cda3929c920b562221784dd2a36`,
  31 gfx stages. `tools/smoke.py --smoke` on that exact image: `smoke ok: final frame has content`.
- Full tour over the build with `tools/qa_shots.py --update-baseline`: **26 rows written**, and the
  delta against the old baseline is exactly the five rows that had to move -
  `menu`/`menu_warp`/`freeplay_quit` 2908 -> 2918 px and `mgmt` 3157 -> 3191 (pass 97 dark title-bar
  ink, pass 96 right-aligned submenu column), `freeplay_menu` 5202 -> 5155 (pass 96's ten words
  re-centred on the engine capsule). Every bounding box byte-identical; the other 21 rows byte-SAME.
  `tools/qa_kana.tsv` unchanged (32 shots pinned) - lettering shapes did not change, only ink colour.
  Committed `32ac81b`, pre-commit gate **412 passed / 11 skipped**.
- `dist/Hikaru-no-Go-2-English.bps` re-cut: 356,271 bytes, self-verifying
  (`base crc32 04129A22 -> result crc32 12477BBA`). `dist/README.md` result SHA-1 repointed at the
  build above; release notes drafted as `dist/notes-v0.2-alpha.md` (next release, over
  `v0.1-alpha`). Nothing published - AGENTS ruling, the user says so.
- Both patched ROMs handed to the user for playtest with their sha1s (game 1
  `81812180016a38ab8eebeb133ba489b90cf5880b`, game 2 `697c8d7da0ce6cda3929c920b562221784dd2a36`).

**Paid gotcha (mine, during pass 97):** I read a byte-identical build sha1 as evidence that a worker's
regenerated stage row had not reached the payload. It had - its TSV regen finished *before* my earlier
build, so the same sha1 already carried the new ink index, and its scratch ROM was byte-identical to
the build. A same-sha1 build proves the stage bytes did not change between two builds; it says nothing
about whether a row is in either of them. Check the payload (plate histogram at the plate address), not
the image hash.
