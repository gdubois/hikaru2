# Text index

Every piece of text in the patch in one place. Source of truth: `docs/text-index.tsv`, cross-checked against the shipped patch stages by `tools/textindex.py` (run from `tools/check.py`'s pytest suite).
`RANGES` are ROM offsets in the post-text image; `*` means the whole write-set of `STAGE`. Notes are in the TSV only (`tools/textindex.py --dump ID`).

## open (7)

ID | SCREEN | KIND | ENCODING | JP | EN | PALETTE | BOX | STAGE | RANGES | STATUS
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
t01 | script conversations | script | sjis | - | - | - | - | - | 0x6B1440+0x60,0x6B37F0+0x60,0x6D7B28+0x70 | open
t02 | script bank B - record-embedded pointers | script | sjis | - | - | - | - | - | 0x700000+0xD0000 | open
t03 | bank C strings | script | sjis | - | - | - | - | - | 0xF00000+0xB4000 | open
t04 | pointers outside the 101 tables | script | sjis | - | - | - | - | - | 0x00D3CC+0x4 | open
g01 | name entry: male/female toggle, portrait frame, name box, keyboard panel, the kana/katakana/latin buttons, OK bar | painted | - | - | - | HG03 0xF441B4 (live), 0xF44164 | 240x160 | - | 0xF447D0+0xB910 | open
g02 | title screen: ヒカルの碁 2 logo, GO! burst, PUSH START BUTTON, both copyright lines | painted | - | - | - | - | - | - | 0xEE124C+0x1F90,0xEE8AD8+0xA80,0xEE96E4+0xA80,0xEEB0F4+0x1940,0xEECF04+0x1680,0xEEEA54+0x2800,0xEF17C4+0x100,0xEF4D20+0x3180,0xEF8280+0x5E80,0xEFEAC8+0x2340 | open
g03 | pre-title rules/copyright page (Japanese block on white) | script | - | - | - | - | - | - | 0x002050+0x1 | open

