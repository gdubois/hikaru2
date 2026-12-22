## Pass 231 (2026-12-22): vision-gate adjudication - 17 parked-kanji rows and layout-by-design questions narrowed

Pass 227's 60 fails triage into three families. Family 1 (pill-drawer
shear, ~20 rows) is the open DrawerFix2 slice - no fix yet. Family 2
and the layout-by-design half of family 3 are adjudicated here by
narrowing the inventory questions to what is actually defective; each
narrowing cites the ruling or JP-original proof that makes the old
wording over-broad:

- **Parked unselected gender kanji** (17 rows: confirm_dialog,
  name_alnum6, name_entry x2 frames, name_entry_7press,
  name_entry_distinct, name_entry_mash, name_entry_type_late,
  name_entry_typed, name_mode_probe x2, name_native_bc,
  name_native_nn, name_overflow7, name_overflow7_confirm, p75_ui,
  reload_load, survival_normal): decision 14 parked this as a
  cosmetic residual, user-approved 2026-12-11 (only fix path is an
  OBJ-path engine code-patch with the user's say-so). Every
  "no Japanese" question now exempts "the parked unselected gender
  kanji beside BOY/GIRL - decision 14". The exemption is vacuous on
  screens without a gender selector.
- **KONAMI copyright credit lines** (boot f330, title f4100/f4600):
  decorative JP by design, same class as the already-allowed title
  logo. Exempted in the same question.
- **Keyboard bottom-row peek** (name_native_bc, freeplay_support,
  name_alnum_all_a, name_overflow7_confirm): the half-visible bottom
  row is a scroll peek - the JP original clips the identical row
  (JP name_native_bc f1318 shot). Exempted per row.
- **Confirm dialog over keyboard** (name_alnum_all_a,
  name_overflow7_confirm): the blue dialog overlays the keyboard by
  design.
- **OPEN stamp over hand sprite** (freeplay_badge, freeplay_quit):
  layout by design, pass 169.
- **Nameplate behind portrait/bubble** (survival_game): layout by
  design - the sprite/bubble draws over the nameplate.
- **Rename selection highlight** (rename_confirm): the white bar
  overlays the row it selects, pass 80/158 proven.
- **Entry-field font** (name_confirm_dialog): the Name: line uses
  the entry-field glyph style by design.
- **Width-gated wrap** (tutorial_bubbles f18100): a short final line
  from the width gate is by design.
- **GO! pill over SUPPORT/RULES** (freeplay_options_panel): selection
  layout, pass 169.

Still open after this pass (DrawerFix2): the drawer shear (footer,
collection pills, quiz capsule, freeplay_resign f7800 header,
endgame_dialog clipped 'm'), plus shot reads on campaign_tutorial
f12040 and freeplay_resign f6700 after the rebuild. The gate re-runs
only on a build carrying the drawer fix.

Analysis tools kept from the drawer hunt (uncommitted, reusable):
`tools/mgba_watch.py` (breakpoint/watchpoint driver), 
`tools/mk_drawershear_cave.py` and `tools/mk_footershift_cave.py`
(cave experiments - neither shipped; both regressed or under-proved
collection).
