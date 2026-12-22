## Pass 228 (2026-12-22): management submenu Records / Games bars go dark

The Records and Games bars in the management submenu rendered flat white —
invisible against the light-gray pills — while Collection and Options modal
dark and read. Root cause is the same as the main-menu bar fixed in pass 97:
the HG05 plate builder picks the modal ink index by pixel count, and these
two bars' white fill wins the count outright (187/208 px white against 144/168
px outline), so both painted white.

Fix: declare the dark index explicitly in `tools/gfx_hg05plate.py`
(`INK[0xF71E80] = 4` for Records, `INK[0xF720C0] = 4` for Games, same OBJ
palette 12 as the main-menu bar), then regenerate `patches/gfx_mgmt_bars.tsv`
from the builder. One declared index settles both screens; no per-screen
palette work.

Proof: cold-boot `mgmt` route on the full build — all five pills
(MANAGEMENT / COLLECTION / RECORDS / GAMES / OPTIONS) dark and legible.
`check.py` 640 passed.
