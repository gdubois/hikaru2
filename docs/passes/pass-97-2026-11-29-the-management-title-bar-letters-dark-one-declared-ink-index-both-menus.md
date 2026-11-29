## Pass 97 (2026-11-29): The MANAGEMENT title bar letters dark: one declared ink index, both menus

### Scope
The Open bug the pass-96 audit filed: the main-menu **MANAGEMENT** bar (HG02+HG05 label pair
`0xF71140`, drawn at the main menu *and* as the Management submenu's title) lettered white on its own
near-white face, where JP's katakana there read dark. Non-goals: every other pill/menu (rule 16
closed at pass 96), the `rr_labels` / Management-submenu measurement exceptions, `tools/shared`,
text-table strings.

### The measurement, before any edit
Which palette index does JP's katakana ink occupy in that pair's tile attrs, and what RGB does that
index hold at the main menu vs at the submenu?

JP's own plate bytes for `0xF71140` (HG05 runs, decoded 4bpp) — ink histogram:

    15: 141   4: 138   3: 131   13: 60   12: 56   8: 45   5: 33   14: 29   11: 26 ...

マネージメントモード's katakana are a **white body** (index 15) inside a **dark outline** (indices 4
and 3) with a mid-grey AA ramp. The bar families pick the modal (most common) ink index, and here the
body wins the count 141 to 138 — so the repaint lettered the whole word in 15, flat white. The three
sibling bars modal-picked dark (`0xF71B30` → 4, `0xF717E0` → 4, `0xF71490` → 3) and read; MANAGEMENT
was the family's one bad draw, not a per-screen palette problem.

The bank those nibbles resolve through is **OBJ palette 12**, measured per pixel off the frame dumps
(`work/gfx/p97/{menu,mgmt}/*/f002000_{vram,palette,oam}.bin`): bank 12 is the only OBJ bank whose
colours match the shot — index 3 = `292929`, index 4 = `393939`, index 15 = `FFFFFF`. Note for the
next reader: these OBJs' OAM `attr2` bits 10-11 (the 4bpp palette-bank field, which
`tools/pillboxes.py`'s `ink_index` reads) are **0**, while bits 12-15 read `0xC`. The attrs do not
name the effective bank, so `pillboxes.py`'s plate-ink guess misses on these pairs and it falls back
to the shot colour — which is why its `docs/qa/pillboxes.tsv` rows are shot-verified, and why the
fallback colour happened to be right here.

| screen | bar face | JP's ink (index → shot RGB, contrast vs the face) | EN before | EN after |
| --- | --- | --- | --- | --- |
| main menu (`menu.txt` f2000) | `E7E7E7` | 4 → `393939` **9.34:1**, 3 → `292929` 11.76:1, 15 → `FFFFFF` 1.24:1 | 15 → `FFFFFF` **1.24:1** | 4 → `393939` **9.34:1** |
| Management submenu (`mgmt.txt` f2000) | `E7E7E7` (byte-identical box) | same indices, same RGBs | 15 → `FFFFFF` **1.24:1** | 4 → `393939` **9.34:1** |

One index settles both screens: OBJ bank 12 is **byte-identical** in the menu and mgmt palette dumps
(the two screens share one OBJ palette — the pair is not reloaded per screen either: the same three
OAM entries, tiles `0x258/0x260/0x268`, and the f2000 VRAM plate bytes match the stage's bytes on both
routes). So this was a composer/stage ink-index change; no engine or palette work, no per-screen rows.

### Fix
One value: `INK[0xF71140] = 4` in `tools/gfx_hg05plate.py`, next to the `INK` table that declares
non-modal ink for the other families. Regenerated `patches/gfx_menu_bars.tsv` — the stage's
`0xF71140` row changed (439 bytes), the other three rows are byte-identical. `docs/qa/pillboxes.tsv`
rows `mm_Management` / `gt_Management` carry ink `393939` instead of `FFFFFF`; the letter-row-band
boxes stay (they were needed while the ink matched the bar highlight chrome; with dark ink the whole
16-px canvas is unambiguous, and the band still holds every glyph pixel).

### Proof
Scratch ROM `work/gfx/p97/scratch.gba` (`tools/gfx_scratch.py`), cold routes `menu.txt` / `mgmt.txt`,
shots at f2000, JP and EN side by side (`work/gfx/p97/{menu,mgmt}/{jp,en}/f002000.png`, pairs
`work/gfx/p97/{menu,mgmt}/pair_f2000.png`). The EN ink pixel count is 175 — exactly the plate's 175
ink pixels — at `393939`, the RGB JP's index-4 outline prints on the same face.

Rule 16 (`tools/shared/tools/pillalign.py` over `docs/qa/pillboxes.tsv`, tol 2) on the new shots,
exit 0: `mm_Campaign` Δ1, `mm_Freegame` Δ1, `mm_Survival` Δ1, `mm_Management` Δ1 (v-margins 1/1),
`gt_Management` Δ0. The JP shots for the two MANAGEMENT rows measure Δ17 / Δ18 — JP's own flush
layout on the mode bars, which pass 96 documents as an English gate by design.

New pin: `tests/test_gfx_hg05plate.py::test_menu_mode_bars_letter_dark_on_their_light_face` — all
four mode bars' painted ink indices must stay inside `{0, 3, 4}` (background + the two dark greys),
so the white body cannot win that modal count again.

### Commands
    python3 -X utf8 tools/gfx_hg05plate.py "rom/Hikaru no Go 2 (Japan).gba" \
        --pair 0xF71B30 --pair 0xF717E0 --pair 0xF71490 --pair 0xF71140 --tsv patches/gfx_menu_bars.tsv
    python3 -X utf8 tools/gfx_scratch.py work/gfx/p97/scratch.gba
    python3 -X utf8 tools/mgba_snap.py ROM --route tools/routes/menu.txt --frames 2000 --at 2000 \
        --regions vram,oam,palette --out work/gfx/p97/menu/en          # and menu/jp, mgmt/en, mgmt/jp
    python3 -X utf8 tools/pillboxes.py work/gfx/p97/scratch.gba --route menu --frames 2000 \
        --prefix work/gfx/p97 --only 0xF71140
    python3 -X utf8 tools/shared/tools/pillalign.py work/gfx/p97/menu/en/f002000.png \
        docs/qa/pillboxes.tsv --only mm_Campaign,mm_Freegame,mm_Survival,mm_Management
