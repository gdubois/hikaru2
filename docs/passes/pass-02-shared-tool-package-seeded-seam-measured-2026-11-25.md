## Pass 02 - shared tool package seeded, seam measured (2026-11-25)

User ruling: no translation work yet — make the shared tool dependency real and document the seam before any
stage is drawn. Recorded as `docs/decisions.md` 12 (supersedes 9's "after Phase 1").

**New repo `github.com/gdubois/gba-re-tools`** (private, pushed `4c874d7`): README states the contract (ROM
is always an argument, game tables come from the caller, the CLI shape `tools/<name>.py ROM …` becomes
`tools/shared/<name>.py ROM …`, tests that assert a shipped address stay with the game), what always stays in
a game repo (`rom.sha1`, `build.py`, `patches/`, `tools/routes/`, `qa_tour.SCREENS`, `text-index.tsv`,
`glossary.md`, `status.md` + `docs/passes/`, single-dump probes), and the bugs the measurement found. It
carries `tools/coupling.py` (now with `--tsv`) and both inventories.

**Submodule wired in**: `tools/shared` here (and in `../hikaru`), `!tools/shared/` added to `.gitignore` —
without that line `tools/*/` silently hides the submodule, the trap `AGENTS.md` already warns about for
`tools/lua/`. **Nothing is imported from it yet**: both game repos still run their own `tools/` copy, so the
extraction pass is one clean move with every caller updated, not a half-migration.

**Seam, measured 2026-11-25** (`python3 -X utf8 tools/shared/tools/coupling.py --tsv`, rows kept as
`tools/shared/seam-hikaru*.tsv`):

| repo | tools | generic | game-bound | tests | tests asserting shipped addresses | files juggling `sys.path` |
|---|---|---|---|---|---|---|
| `hikaru` | 129 | 41 | 88 | 34 | 13 | 84 of 163 |
| `hikaru2` | 132 | 42 | 90 | 20 | 9 | 69 of 152 |

The two generic sets are the same 41 files plus `vramsum.py`. Triage before moving: `hg03.py`, `hg04` helpers
and `rankprobe.py` bake no address yet are shaped around one game; `check.py`, `textindex.py`, `splitstatus.py`
are shaped around a game repo's gate. The `sys.path` seam (84/163 and 69/152 files) is the work the move
actually costs.

**Harness bug fixed here** (`tools/mgba_run.py`): the shim's `memory.<region>.u8[0:]` stops one byte short of
`region.size`, so `--dump palette:0:1024` wrote 1023 bytes and `hg04_sheet.py --pal` died on a non-even
buffer. Slice `u8[0:region.size]`; verified by re-dumping at f4400 (1024 bytes, atlas sheet rendered). Game 1
has the same bug — port-back owed, and the shared package should own the fix.

**Title route corrected** (`tools/routes/title.txt`): the f540-f760 frames pass 01 called "the title screen"
are an attract sequence (yellow goban, anime stills with dropping stones, the Latin wordmark flying through at
~f700). The real card — box logo, `PUSH START BUTTON`, © lines, bottom Japanese band — is up by **f4100** and
holds to f4650; the ©/rules page is f300-f360. Dumped at f4400: 2,095 of 2,191 non-blank VRAM blocks match
ROM verbatim (2,050 at one address), same `0xF441F4`-`0xF55B50` bank as name entry, and
`hg04_sheet.py --from 0xF447E0 --to 0xF500E0` renders those 740 tiles as the **sky backdrop** — so `0xF447D0`
is the title background, and the logo/text source is still unmapped (nine HG04 records in
`0xEE124C`-`0xF00E18` are the candidates). Inside the atlas span sit count-matched **HG02/HG05 pairs**
(`0xF500E0`/`0xF50188`, `0xF54AF0`/`0xF54B20`, `0xF54E90`/`0xF54EC0`) — the strongest candidate yet for
game 2's record -> map/palette pairing table. Catalogue row `g02` updated with those ranges.
