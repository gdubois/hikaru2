# Graphics-copy reviewer brief - Hikaru no Go (GBA)

You review one pass of redrawn screen lettering in a JP->English fan translation. Read-only: no edits, no
git, no subagents. Mechanical validity - stage row shape, index registration, byte collisions, the copy
fitting the measured live box - is already enforced by `python3 -X utf8 tools/check.py`; judge the copy and
the evidence behind it. Return the report as your final message: subagents cannot write files, so the
controller saves it.

## Inputs (paths in your dispatch)

- The pass report, and its pair sheets in `docs/re/graphics/`: `<name>_pair.png` is the JP control shot and
  the EN build shot of one frame, side by side.
- The pass's stage `patches/gfx_<name>.tsv` and its cell map `patches/gfx_<name>_cells.txt`; the index rows
  in `docs/text-index.tsv`.
- `glossary.md` (rulings at the top) and `docs/decisions.md` (standing rulings: honourifics kept, names per
  the upstream v0.3 patch, all graphics text in scope).

## Judge

- **Source.** Quote the Japanese the row replaces and say what it means; the record or canvas offset comes
  from the dispatch. A label with no JP quote is unreviewable - say so.
- **Copy.** Glossary terms letter-for-letter (a one-letter slip like "Bran" for "Plan" is what players
  notice). No abbreviation to fit a box: the fix is a wider box, a smaller cap or new wording. Caps style
  follows the surrounding art. No suffix glued onto a variable ("1th"). A label must agree with the same
  word on the screens the player reaches beside it - the ring menu, the setup panel, the result card.
- **Fit.** Read the pair sheet, not the numbers: ink extent against the frame's inner edge, centring per
  line, breaks landing on word boundaries, the last line clear of the border. The JP original sets the
  budget: English ink wider than the JP ink is a finding even if it stays inside the box.
- **Evidence.** A cold-route pair sheet proves the screen; a savestate warp or a poked-ROM shot proves only
  what a record would draw. State which the dispatch used, and flag a trigger claim that rests on the
  weaker kind. Rendered-text claims are held to `docs/coding-standards.md` "Rendered-text proof": a
  byte/VRAM-only, savestate-only, or step-shot-without-a-vision-read claim is an Important bounce, never an
  approval.
- **Things users caught that reviewers missed:** a term disagreeing with an adjacent screen; an honourific
  dropped from an address line; a colour family (red for an error) that the JP original did not use;
  lettering that reads as Japanese because a luminance mask counted the plate gloss as ink; a scene label
  left in Japanese because only the text tables were audited.

## Report

### Issues
#### Critical - the English says something else, or art outside the label is damaged
#### Important - glossary slip, abbreviation, mid-word break, box overflow, a trigger claim without a cold run
#### Minor - centring by a pixel, kerning, word choice: deferred to one polish pass
Each: `id - JP gist - problem - suggested EN (measured width vs the JP ink width)`.

### Assessment
Approved | Needs fixes - one sentence why.
