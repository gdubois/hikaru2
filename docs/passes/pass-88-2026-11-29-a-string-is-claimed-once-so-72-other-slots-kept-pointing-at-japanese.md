## Pass 88 (2026-11-29): a string is claimed once, so 72 other slots kept pointing at Japanese

## Question
Pass 87's hunt flagged 21 JP text rows that the overlay never touched, while
`tools/textex.py coverage` reports 0 unaccounted pad bytes. How can both be true?

## Finding
The pad accounting is complete and the *slot* model is not. `tools/textex.py` claims each
**string** once: `rec_pass` accepts an unclaimed slot only when its target is an unclaimed
string (its rule 1/2/3 docstring), so when several slots reach one JP string exactly one
becomes a row and the rest are invisible to the model. The overlay repoints the row it knows;
every other slot keeps pointing at the JP original. `coverage` counts pad bytes, so it never
sees them either.

New `tools/jptwin.py` enumerates both classes against the pinned base ROM:

- model slot (a row in `text/*.tsv`) with no `text/EN/slots.tsv` row: **0** - the model's own
  rows are all translated, pass 87's hunt did not find a missed table entry;
- aligned `0x08000000|offset` value whose target is an extracted JP string and that **no TSV
  owns**: **72** - pass 87 grouped by string (12 of them) and under-counted the rows.

The 72: `フリー対局` ×17 (mode-name copies sitting in mode/match tables), `ダメを詰めます` ×17
(the in-match analysis message list), `黒番`/`白番` ×6, `　　　　　%2d勝%2d敗%2d位` ×4 (the rank
record's name row), the `２－６` title rows ×6 plus `２－２４`/`２－２５` lesson headers, the four
tsumego feedback strings ×8 in two tutorial streams, the four lobby-door labels
(`記者室へ行く`, `天元の間へ行く`, `大広間へ行く`, `碁会所へ行く`), `プロ試験本戦`,
`死んだ石を↓取り上げます`, `＋逆コミ%s`, `%2s子置き`, `互角の情勢`, `和谷義高`, and the card-name
variants ` 秀策石` / ` 猪乃石` / ` 斬鉄石`.

## Change
72 rows appended to `text/EN/slots.tsv` (pass-88 block). Every value is the **twin row's bytes
verbatim** - trailing-space colour words (`B`/`W`), the `　` padding of the record row, the
leading space of ` Boar` / ` Cutter` - so a repointed slot renders exactly what its twin does.
Two rows had no twin because they are copy bugs, not pointer bugs: `0x6D7B50` and `0x74924C`
shipped English that kept the katakana name; they now read `Suyong` and `Suyong Hong` (glossary
洪秀英, VIZ spelling, Western order - rules 1/2). That removes the last kana inside shipped English
copy: what is left Japanese is the deliberate set only (the `・` separators, the name-entry
katakana table and its `百`/`千` keys).

Nothing was repointed blindly: each value's target is a *string head* the extraction owns, and a
`ldr rN, [pc]` literal that names a text head is a text reference - the same mechanism the whole
overlay uses. A gfx-data false positive would need a word of exactly `0x08|string-offset`; none of
the 72 look like that (they sit in labelled pointer lists, in runs of the same string).

## Gate
- `tools/jptwin.py` prints the report; `tests/test_jptwin.py` pins the state: `ready == []` and the
  no-twin MISS set is exactly the five sanctioned keeps (`LOW_KEEP`'s three bullets, `0x6875F0/F4`
  the name-entry keyboard keys).
- `tests/test_slots.py` overlay pin: 7,310 -> **7,382** rows, hash re-pinned.
- AGENTS.md: the text bullet now says `coverage` is pad accounting, not a leftover report.

## Verification
`build.py` green (31 gfx stages, `build sha1 23eed3ac4a29835e7052de3d37e3bbe39edadb47`);
`tools/check.py` **382 passed / 11 skipped**; the text gates (`test_slots`, `test_jptwin`,
`test_enwidth`, `test_textex`) 21 passed in 10.6 s.
Battery (26 rows) green on the final build after one re-pin: `campaign_story` moved
2290 -> 2293 px, bbox top 98 -> 93. The shot reads clean English
(`work/qa/shots/campaign_story_pair.png`) and `kana_ink shot` on it gives only `*` collision
hits, so no JP ink. `[INFERENCE]` the 3 px come from the typewriter's state at the pinned frame:
a repointed string earlier in the same scene has different byte length, so one more glyph is
typed at f4720. Deterministic across two runs, so it is pinned, not flaky.
Smoke ok (`tools/smoke.py --smoke`, final frame has content).
