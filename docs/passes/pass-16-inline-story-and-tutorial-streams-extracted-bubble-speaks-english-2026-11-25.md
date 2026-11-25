## Pass 16 - inline story and tutorial streams extracted, bubble speaks English (2026-11-25)

### Scope

The text pass-14 called unextractable: the campaign story and tutorial dialogue (blue
speech bubble, purple commentary bubble, lesson label box) plus the two small pools it
named (`0x6F1600-0x6F1640`, `0x0816xx`). Prove where that text lives at disasm level,
extract it into `text/`, and decide the insertion strategy with a shot-proven prototype.

### Findings (disasm-level, `tools/ramwp.py` read watchpoints + `tools/disasm.py`)

- Pass-14's "no slot string in the ROM at all" is about the *record pass*, not the
  engine. The story text **is** pointed at by ordinary `0x08000000|offset` slots - they
  just live in **script streams** in `0x700000`-`0x7DFFFF`, outside every table hull, so
  neither record rule ever looked there.
- Stream grammar: a sequence of little-endian u32 words whose high byte is an opcode
  tag; `0x54` (say/plot text, 5,538 words) and `0x63` (menu/label line, 328 words) take
  the **next word** as a full string pointer. Proven by the read watchpoint on
  `0x08702B48` firing at `0x03B74C` (`ldr r1,[r1,#4]`) inside the record fetch at
  `0x03B700` (stream cursor in RAM at `0x02CB0C`, opcode split with
  `lsrs #0x14 / ands #0xF`).
- String rendering: read watchpoint on `0x0870241E` (the bubble's 「筒井さん！」) fires
  in the composer `0x0408F0`-`0x040B3C`: offset + `add r4, sb` (ROM base),
  `cmp r0,#0` = **NUL-terminated, no length prefix**, `0x81 0xAB` pair compares at
  `0x04097A`/`0x040980` = the line break, SJIS pair build at `0x040A8E`-`0x040A98`,
  per-glyph advance from a width table (`ldrsh` off `sl+0x11C`) accumulated and compared
  against the box width at `0x040940`-`0x040950` - the box **wraps by measured width**,
  and tiles go out as 4-byte map entries. Every story string has its own pointer (the
  理科室 pool `0x702250`-`0x7029D3`: 38 strings, 38 slots at `0x702B44`-`0x703194`).
- The lesson label box is a label table: `0x750B50`-`0x750B9C` -> pool
  `0x7509A5`-`0x750B00` (`1-1.囲碁とは`, `1-2.囲めば取れる`...); pass-14 misread the box text
  as 「関わりどまる」.
- `0x6F1600`-`0x6F1668`: all 7 real strings (`碁石ブラウザへ`, `エフェクトエディタへ`,
  `トレード画面へ`, `碁石メニュー`, `棋譜再生`, `成績管理`, `オプション`) are `0x63`
  operands; the remainder is single control bytes / binary fragments.
- `0x081600`-`0x0819E8`: 76 of 112 strings claimed - the FX stone-name tables at
  `0x687998`/`0x687A98`+ and Thumb `ldr rN,[pc,#imm]` code literals in `0x02E410`-`0x035D78`
  (`交換数`, `所持数`, `黒番`, `白%d目半勝ち`), including `0x00D3CC` -> `通信エラーが発生しました。`
  which `docs/re/text.md` had left as the open t04 example. The 36 left are sprintf stubs
  (`%s`, `%2d`, `No.`), the debug scene-name table (`0x0818F4`-`0x0819E8`: `Draw`,
  `Tutorial`, `Campaign`, `SramTest`...) and binary fragments - no shipped UI copy.

### What landed

- `tools/textex.py`: the `inline` pass - three format-derived acceptance rules (`op`:
  the slot follows an opcode word; `table`: >= 3 consecutive slots; `lit`: Thumb
  `ldr [pc,#imm]` code literal, from the new `code_literals()` scan) and one hard
  filter: the target must be a string START (previous byte NUL) that decodes fully as
  cp932 with a real SJIS pair. Inline hulls hug their records (`INLINE_GAP = 0x40`)
  because the streams' interludes are script binary, not text.
- `text/`: 99 new stream TSVs (213 total). Corpus now **7,380 slots** (1,104 `ptr` +
  332 `rec` + 5,944 `inline`) -> **6,945 distinct strings / 233,893 B** (incl. NUL), of
  which the inline pass contributes 5,557 strings / 200,781 B.
- `reassemble` byte-exact on **213/213 streams**; `coverage` still **0 unaccounted**
  (claims + pad == the pad universe - the inline rows add no net new pad-universe bytes).
- `tests/test_textex.py`: inline counts pinned, the five named rows (story slot
  `0x702F78`, lesson table, the 7 collection-pool strings, a code literal) pinned, plus
  a dropped-inline-row hole test; `tools/check.py` 77 passed / 12 skipped.
- Insertion decision: **repoint, no engine hook** - an inline slot is the same u32 as a
  table slot, so `tools/textins.py`'s existing overlay handles it unchanged. In-place
  growth measured to death: 4,987/5,557 inline strings (89.7 %) have zero headroom
  (packed against their neighbour), the story pool has 0 gap bytes across 38 strings,
  and only 79.1 % of the 1,427 English rows already written are <= their JP byte length
  (1,025 B overflow). Capacity: ~241 KB of English at +20 % against the 310,136 B
  `0xFB4488` tail that already carries 37,072 B of overlay - fits with ~10 % slack.
- Prototype shot-proven on the real engine: one override line (`0x702F78 -> TSUTSUI!`)
  on `work/inline/scratch.gba`, route `campaign_tutorial.txt`: JP f4835 「筒井さん！」 vs
  scratch f4835 **TSUTSUI!** in the same blue bubble, shipped font, no glitch, and the
  typewriter reveal works for ASCII (`TSUTS` at f4805). Bubble budget: 178 px text area,
  JP advance 11 px (~16 full-width cells), ASCII advance ~6.8 px (~26 half-width cells).

### Gotchas

- `tools/mgba_run.py` has **no** `--shot-every`; `--shot` takes a comma list of frames,
  and `--shot-out` must name an existing directory (silently nothing is written
  otherwise).
- The opcode-word scan finds coincidences: 73 of the 5,538 `0x54` words have a
  non-pointer operand (`00000000`, `57575757`). The NUL-preceded + full-cp932-decode
  filter is what keeps binary coincidences out of the corpus; dropping the requirement
  that the target be a string *start* pulls the tail of one string in as another.
- `reassemble`'s hole detection only fires for a dropped row whose pool neighbours do
  not bridge its gap; with `INLINE_GAP = 0x40` a short string in a packed pool is
  bridged, so the drop test must remove a row long enough to leave a gap (the
  `0x702F78` row is 10 bytes and the test uses it deliberately).
- `text/` counts are now dominated by the inline pass; the pad universe numbers
  (`coverage`) are unchanged, so don't read "144 KB of inline pad" as free space - it is
  script binary the corpus must carry byte-exactly.
