## Pass 84 (2026-11-29): the name table character entries take rung 2 under the plate cap

Pass 83 left a queued risk: names over 10 characters silently blank their plate, and campaign /
survival plates were assumed to be fed from a "name pool" at `0x687404` holding
`Toshiro Tsubaki` (15) and `Suyong Hong` (11). The pointer sweep closes it and finds the risk was
understated: `0x687404` **is** the name table - the pass-83 table `0x6873E4` is a 19-entry array of
plain `0x08000000|offset` pointers, and `0x687404` is entry 8 of it. Nothing anywhere points into
that array's neighbourhood, so the table is the only plate-fed name source.

- Dumping the array in both carts (JP strings through the pointers, EN through the repoints
  `textins.py` writes at `0x08FB46B0`+) gives all 19 entries: 8 free-play opponents, then
  椿俊郎 / 洪秀英 / 藤原佐為 / BOY / GIRL / 4 staff credits / the `-kun` `-san` suffix rows. Three
  character entries were over the cap and blanked in English: `Toshiro Tsubaki` (15),
  `Suyong Hong` (11), `Fujiwara no Sai` (15). Sai's row also broke the dictionary - the glossary
  prints `Sai` and lists `Fujiwara` under **Avoid**.
- Fix, slots-only: rules-1 rung 2 in those three slots (`Sai`, `Toshiro`, `Suyong`) plus their
  glossary `max` column. The full forms stay in the glossary and in story dialogue, which has no
  plate cap.
- Left over deliberately: entries 13 and 16 (`Toshinori Honda` 15, `Mitsuru Makishiba` 17) stay
  full-length. Both are staff credits (glossary rows), romanised by the batch-3c ruling, and are
  drawn as text; `[…]` no plate index reaches them - the plate paths use the character entries.
- Gate: new `tests/test_slots.py::test_name_table_fits_the_plate_composer` - every slot of table
  `0x6873E4` except the two credit rows must be <= 10 characters. Overlay hash pin moves to
  `fea67abed354e1f2013238b35e36c6a75a88afd445ba786137d8e5759b533962`, row count stays 7310.
- Verification: build `f906c208d1bd5c481d3151518a309f5021e7329b`; the table dump above is taken from
  that image (every character entry <= 10); battery subset **7/7 rows match** `qa_baseline.tsv`
  (`rankrec`, `freeplay_badge/game/counters/menu/nigiri/resign`); `tools/smoke.py` ok. NOT proven
  on screen: the `Sai` / `Toshiro` / `Suyong` plates themselves - no proven route reaches a campaign
  match against those three (the campaign routes stop at the tutorial board, pass 14), so they rest
  on the shared composer and pass 83's on-screen pair.
