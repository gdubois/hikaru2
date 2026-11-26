## Pass 09 - phase 4 extension: the record pass (2026-11-25)

**The 8,204 B of unreferenced pool text are now accounted for to the byte.**
`tools/textex.py` grew a record pass + a `coverage` command: an unclaimed
4-aligned u32 slot anywhere in the ROM is folded in when it names an unclaimed
pool string (full cp932 decode, no C0 bytes, real SJIS pair - or pure ASCII in
pad; or the slot sits in a pad run and names text in the record banks; or it is
part of a contiguous >= 4-slot run of pad slots naming pad strings). Accepted
rows are `rec` rows (same `kind entry offset hex jp` schema as `ptr`, entry =
the embedded slot's address) in **13 new `text/<slot-base>.tsv` streams**:
**332 slots / 296 strings** (256 real strings + 40 one-byte control stubs),
4,850 B claimed inside the old pad + 1,994 B newly reached just outside it.

What the references turned out to be (full write-up `docs/re/text.md`,
"Phase-4 extension"): script opcode streams in the `0x7Bxxxx` banks
(`54/55/10/11`-tagged u32 words whose operands are `0x08000000|offset` string
pointers - the 4,290 B at `0x7BDB2E` are dialog text named from `0x7BECC0`-
`0x7C1520`); contiguous tables txtmap missed because their targets are not
SJIS-run starts (the 106-slot label array at `0x6F7320` naming `No.01↓炎系ツギ`
pattern-problem names at `0x6F6B18`, and the control-code stub tables at
`0x6D7774`/`0x6D79EC`/`0x6D7A90`); and isolated slots embedded in fixed-stride
records (menu choices `Ａ/Ｂ/Ｃ`, `ここは放っておく/あきらめる`, a new はい/いいえ
pair at `0x6DFF94` - one of the Phase-5 sweep pairs - tutorial strings at
`0x6D0498`, label pointers at `0x035CCC`).

Coverage: the 8,898 B pad universe decomposes as 5,542 B rec-claimed + 2,127 B
all-zero + 428 B 4-aligned u32 cross-pointer quads (proven by
`work/recordtext/probe2.py` to point at binary record interiors or
already-claimed strings, never at unreached text) + 801 B binary-record pad
(u32 record tables at `0x6D7368`, opcode streams at `0x6D78xx`, rejected
control stubs, u16 menu data at `0x75C41E`) + **0 unaccounted**; `coverage`
asserts claims + pad rows == universe. `reassemble` stays byte-exact across
**114/114 streams** (101 tables + 13 record streams; stream hulls carry pad
rows for the opcode bytes between their slots), pinned by
`tests/test_textex.py` (roundtrip, counts, coverage, dropped pad/rec rows,
corrupted hex). extract now also deletes stale generated TSVs before writing.

Deliberately open (text-index `t03`/`t04`): code-literal-pool pointers in low
ROM and the `0xF00000`-`0xFB4000` bank - holders sit outside the pool; their
~6,500 extra slots need a coincidence-safe audit, and no pad byte depends on
them. Mid-game insertion consequence: a slot-keyed overlay (Phase-5 format)
covers `rec` slots too - every `rec` entry is a repointable `0x08000000|off`
u32.
