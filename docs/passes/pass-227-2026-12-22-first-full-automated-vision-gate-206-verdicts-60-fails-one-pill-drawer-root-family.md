## Pass 227 (2026-12-22): first full automated vision gate - 206 verdicts, 60 fails, one pill-drawer root family

`python3 -X utf8 tools/vision_qa.py all` on build sha1
`09c34bac019a58d82d6b17000109321386165d8a` (61 screens / 129 questions,
`muse-glimmer-1.5` via `http://127.0.0.1:5555/v1`, provenance `http`):
**146 PASS, 60 FAIL.** Release v0.8.4 is BLOCKED on this gate (AGENTS
unbypassable rule); the `dist/notes-v0.8.4.md` draft stays untracked.

## Fail triage (by root cause, from `work/qa/vision/results.tsv` notes + shot reads)

1. **Pill-drawer advance family** - one drawer re-derives glyph x from a
   width table instead of trusting layout records, same signature as the
   pass-226 footer shear: footer on `champion`/`freeplay`/`server` (2
   questions each, incl. the new explicit footer question) + `p75_opt2`;
   `collection` f3450/f3600 - the small menu pills are sheared and the top
   pill still shows JP `茶石コレクション` (pill-drawn, not a BG plate, so
   `gfx_collection_banners.tsv` never covered it); `quiz_choices` f33150/33400
   bottom pill glyph spills below the pill edge; `name_entry_pill` f1300 +
   `v1100` - six `W`s fuse into a zigzag strip (the pillunshear cave's atlas
   mapping for the widest glyph); `freeplay_game` f2350 bottom-left garble.
2. **Parked unselected gender icon** - `女` in the gender toggle next to
   `BOY` on ~15 name-entry / `p75_ui` / `reload_load` / `survival_normal`
   rows. Pass 50 parked the unselected pill as blob art (decisions.md 14);
   the selected pill was redrawn pass 31. This is a known, decided-open
   item, not a regression - the inventory's absolute "no Japanese" wording
   catches it. Fix = the parked OBJ-path patch, or narrow the question with
   this history.
3. **Judge-strict / transitional frames** - `mgmt` f2100 (white-on-gray
   "faint"), `rename_confirm` f2750 (selection bar over Yes/No - the bar is
   the highlight, pass 80/158 proven), `title` f4100/f4600 + `boot` f330
   (KONAMI/title credit lines, decorative - JP by design), `tutorial_bubbles`
   f18100 (the `↓` width-gated wrap `next / topic.`), `freeplay_resign`
   f6700/f7800, `freeplay_badge`/`freeplay_quit` f7500 (OPEN stamp over hand
   sprite), `freeplay_game` f1900/f4700, `survival_game` f5450/6250/7200
   (nameplate under sprite/bubble), `freeplay_options_panel` f7900 (GO! pill
   over RULES - pass 169 layout), `freeplay_support` f3724, `campaign_tutorial`
   f12040, `endgame_dialog` f13800, `rankrec` f2450, `name_confirm_dialog`
   f1700 (pill font vs body font in the Name: line).
   Each needs a shot read before calling it a defect; several are the
   inventory frame landing mid-transition.

## Next
Pin the pill drawer (the pass-226 hunt: no CPU reads of the record arrays -
DMA/staging copy). One fix should clear family 1 (footer, collection, quiz
pill, name pill W). Then re-drive `--only` the failing screens, re-judge,
full gate, then release v0.8.4.
