## Pass 114 (2026-12-11): the trailing 0x844x codes are icon glyphs - a heart, not mojibake; bytes kept

## Report

The user has vision and asked to check that the shipped strings are readable and not mangled.
One line drew the eye: slot `0x75210C` (line 3829 of `text/EN/slots.tsv`) reads
`Don't forget your promise` plus a trailing glyph the cp932 TSV renders as a stray mark
(the 0x844x family - it reads like Cyrillic В / ©B in a TSV view).

On-screen proof on the built ROM: the `campaign_story` route's cursor-warp recipe pokes the
line and the in-window shot catches it - `work/glyph/en3/Hikaru_no_Go_2__English__gba_f005180.png`
(the close-record slot shows the poked line only ~f5090-5230; the route header's f5150+ shot
frames suit hold-record slots, not this one). At 4x (`work/glyph/en3_heart_zoom.png`,
sheet.py crop 8,116,224,40) the trailing glyph is a crisp pixel-art **heart** - a designed
icon of the game's font family, not a broken character. The JP original draws the same bytes
as the same icon (`work/glyph/jp3/...f005180.png`); the "Cyrillic" reading is a cp932 TSV
decoding artifact the player never sees. Decision: **keep the bytes** - the EN line reads
"Don't forget your promise" + heart, exactly as intended. No text, stage or ROM byte changed.

Bonus, both matching `docs/re/text.md`:
- The story layout buffer read straight off RAM confirms the documented format: records are
  `(glyph u16, layout u16 = (Y<<8)|X)`, +6 px per character, +13 px per rendered line. The
  f5250 buffer held the scene's own next line laid out mid-wrap ("...stuck w|ith exams,
  too.....") - the engine wraps mid-word as documented, and the poked line had already
  closed by then.
- Warp-recipe nuance worth keeping: for close-record slots (one A-hold closes the bubble),
  the shot must land inside the display window (~f5090-5230 here), not at the route's
  generic shot frames.

## Facts moved
- `work/glyph/en3/` + `work/glyph/jp3/` (f5100-5220 EN/JP pairs), `en3_heart_zoom.png` (4x
  crop), `analyze.py` (the layout-buffer dumper; kept per the analysis-code rule).
- Slot `0x75210C` untouched; `text/EN/slots.tsv` unchanged.