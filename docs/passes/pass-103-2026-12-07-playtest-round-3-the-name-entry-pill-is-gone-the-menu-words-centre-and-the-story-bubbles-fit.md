## Pass 103 (2026-12-07): playtest round 3 - the name-entry pill is gone, the menu words centre, and the story bubbles fit

The user's third playtest round reported three bugs against the shipped v0.2 English build, all on
screens the battery already covers: a pill remained selectable at name entry (it should neither be
drawn as a mode label nor be reachable by the cursor), the main-menu words were not centred in their
pills, and story-bubble text broke onto a second line where the first line had room - the reported
instance was Tsutsui-san's line, whose first line "Sorry for the weak opponents." should fit alone.
All three are fixed here, the battery is re-pinned, and the release is cut as v0.3.

## What landed

### Bug 1 - the name-entry mode pill (ruling 23, completed)

Ruling 23 ripped kana entry out: the Latin grid is the only keypad mode, so a mode pill at name
entry names a mode that can never be selected. Pass 100 blanked the kana pills but left the A-Z pill
as a live, selectable cursor stop (its code path parked the right edge at col 14). The user saw
exactly that leftover. Two halves close it:

- **Art** - `tools/gfx_nameblob.py` blanks the remaining mode-pill label inside the capsule face span
  (the pill chrome around it stays byte-identical); the stage regenerates to
  `patches/gfx_nameentry_pills.tsv` and passes the strip check.
- **Code** - `patches/code_kanaoff.tsv` (`0x08036C04`, `movs r0,#0xb -> movs r0,#0`) makes the cursor
  wrap from col 6-9 back to col 0 instead of stepping onto col 14, so the A-Z capsule is no longer a
  stop and the cursor can never reach it. The now-unreachable left-from-14 and col 10-11
  fall-through stay as dead code, per the pass-100 precedent.

Proof: a cold `tools/routes/name_entry.txt` run shows the pill band all face-grey with zero ink at
f1015, and a `ramwp` watchpoint sweep shows the cursor cannot be steered onto the capsule - the
"not selectable" half is a memory-write fact, not a screenshot. Gotcha paid for here: this repo's
`tools/ramwp.py` is a shim that fails as `__main__`; the working tool is
`tools/shared/tools/ramwp.py` directly.

### Bug 2 - the main-menu words are not centred in their pills

The four main-menu / management words are HG05 label pairs painted by `tools/gfx_hg05plate.py`. Their
English ink sat right of the capsule centre (measured ink centres 170/179/177/170 against a pill
centre of 168). The fix is a per-pair `VALUE_DX` nudge in `gfx_hg05plate.py` - `0xF71B30:-2`,
`0xF717E0:-11`, `0xF71490:-9`, `0xF71140:-2` - applied where the plate centres the word
(`ox = plate_core.centre(...) + VALUE_DX.get(pair, 0)`), then `patches/gfx_menu_bars.tsv`
regenerates. This is a lettering nudge, not an OBJ move: the pill chrome is untouched.

Proof: `tools/routes/warp_menu.txt` + the screen-phase poke on the built ROM, shot f1100, puts all
four word ink bands at cx=168.0. The battery's `menu` / `menu_warp` / `freeplay_quit` / `mgmt` rows
carry the same footprint (the word bands slide left by the same nudge).

### Bug 3 - story-bubble text wraps where it should not

The engine wraps inline story bubbles at 30 narrow cells. The English strings carried premature `↓`
breaks written against the Japanese line geometry, so lines broke early and spilled to a second row
that had room. `tools/enwidth.py` now pins `INLINE_CELLS = 30` (the dead shadow row that disagreed
with it is removed), and a 913-slot Tier-A rewrap is applied to `text/EN/slots.tsv` (re-flowing each
string against the true budget). `tests/test_enwidth.py` pins the budget.

Proof (byte-level, see the caveat below): the rewrapped Tsutsui string at slot `0x702F10` now points
at ROM `0xFBE46C`, which decodes (cp932) to `Sorry for the weak opponents.↓Tsutsui-san's busy with
exams,↓too . . .` - the first line is the full sentence. The `enwidth --inline` audit reports zero
over-budget strings across `0x700000-0x7DFFFF`.

## The decision worth pinning: the rewrap surfaced three latent name-order errors

The `↓` re-flow is what exposed them. Three strings held Japanese family-given order
(`Touya Akira`, `Shindou Hikaru`, `Nase Asami`); the old premature breaks had hidden the adjacency
from the compliance gate, which only catches contiguous `\bFam Given\b` pairs. Ruling 20 and the
glossary both direct Western order, and `glossary.md` says shipped strings flip on next touch - the
rewrap is that touch. The three slots (`0x70694C`, `0x7496EC`, `0x73F5E8`) flip to
`Akira Touya` / `Hikaru Shindou` / `Asami Nase`; same character count, so width-neutral.
`tools/compliance.py` now reports zero violations. Pre-existing `↓`-split names stay out of scope -
the gate cannot see across a break.

## Caveat: no on-screen capture of the story dialogue this pass

The campaign story-printer cursor-warp QA path stopped rendering on this build, so bug 3 could not be
photographed on-screen. That is a pre-existing tooling limitation, not a regression: a clean `469f80b`
control build (sha1 `29358577…`) reproduces the identical anomaly - the exact warp never leaves the
opening "Hello there." line in any of the four ramdump frames - proving the story-printer warp path,
not the rewrap, is what stopped rendering. Bug 3's proof is therefore the ROM bytes plus the
`enwidth` audit plus the pytest gate. The warp-tooling break is recorded here so the next pass does
not re-chase it.

## Tier B deferred

712 further slots (`0x765DF0`-`0x7D60C0`, the 22-cell lesson surfaces) break mid-word under the same
disease. No route reaches the affected course, and the worst case degrades to the pass-100 look (no
data loss), so they are deferred rather than rewrapped blind. The manifest is
`work/qa/scout_wrap/wrap_fix_proposed.tsv` (Tier A applied, Tier B listed).

## Tests

`tests/test_enwidth.py` (budget pin), `tests/test_slots.py` (overlay snapshot recomputed to
`109984b1…`, row count stays 7382), `tests/test_compliance.py` (zero violations), plus the gfx stage
tests for the regenerated name-entry and menu stages. Targeted run 17 passed; full gate
`wsl python3 -X utf8 tools/check.py` **430 passed, 12 skipped**.

## Commit chain

Build `build/Hikaru no Go 2 (English).gba` sha1
`9fddd0d6c0b5f879b8d3790dfb907e14c5c7bfd9` (32 gfx stages). Battery re-pinned: baseline **25/25** and
kana gate **34 shots**. The re-pin moved exactly eight screens - `name_entry` / `name_entry_female`
+426 (bug 1), `menu` / `menu_warp` / `freeplay_quit` -48 and `mgmt` -20 (bug 2), `campaign_story`
-109 and `campaign_tutorial` bbox x1 164->191 (bug 3) - and the kana gate gained the two new user
states `build/line issue.ss0` and `build/main menu.ss0` at count 0. `build/` is gitignored, so those
pins ride the tracked `tools/qa_kana.tsv` the way the four earlier `.ss0` pins have since pass 100;
the fresh-clone fragility is pre-existing and unobservable (the battery needs the gitignored mGBA
runtime regardless). A plain re-run after the re-pin reports 25/25 + kana match, exit 0. Committed and
pushed to `origin/master`; release cut as v0.3.

## Log

- 2026-12-07: bug 1 art + code, bug 2 `VALUE_DX`, bug 3 `INLINE_CELLS` + Tier-A rewrap landed;
  compliance name flips; targeted tests + full gate green.
- 2026-12-07: first battery run exited 1 on the kana gate alone (the two new `.ss0` states were not
  yet pinned; the screen comparison never ran); `--update-baseline` re-pinned both TSVs, green re-run
  followed. Warp proof abandoned as pre-existing (clean-build control).
- 2026-12-07: docs (this entry, `docs/status.md` Resume + Done + pass log, `docs/decisions.md`
  ruling 23 note); commit + push; v0.3 BPS cut.