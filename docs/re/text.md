# Text architecture (game 2)

Probe: `python3 -X utf8 tools/txtmap.py "rom/Hikaru no Go 2 (Japan).gba" --tsv work/g2recon/tables.tsv`
(2026-11-25 run). Full pointer-table inventory committed as `docs/re/text-tables.tsv` (101 rows).

## Encoding

Shift_JIS, NUL-terminated, same lead-byte classes as game 1 (`0x81-0x9F`, `0xE0-0xEB` lead; trail
`0x40-0x7E`, `0x80-0xFC`). 14,253 SJIS runs of >= 4 chars, spanning `0x002050`-`0xFB3B6F`.
Delimiting is packed-and-NUL: 6,555 consecutive run pairs have a 1-byte gap, 6,740 runs are followed
by `0x00` and 6,659 preceded by it. Strings are therefore pools of NUL-separated records, not a
length-prefixed table.

Control codes inside a string are SJIS pictographs, the same ones game 1 uses: `0x81AB` (↓) is the
line break - measured in the dialog at `0x6B51A0`:
`… 82 c4 81ab 82 ad …` decodes as `ちょっとウデ試しさせて↓くれないか？`, the arrow sitting where the
engine breaks the line. Punctuation stays as real SJIS (`8148` ！, `8149` ？, `8142` ー), so a
re-encode only has to keep `81AB`.

## Where the text lives

Busiest 64 KiB banks by SJIS bytes: `0x730000` (20.8 KB), `0x720000` (20.4), `0x740000` (20.3),
`0x750000` (16.5), `0x710000` (18.2), `0x700000` (18.1), `0xF00000` (18.7), `0x7A0000`-`0x7C0000`
(13-15 each), `0x6B0000` (13.3). Two clusters: **`0x700000`-`0x7D0000`** (the bulk, ~3,600 runs) and
**`0x6B0000`-`0x6DA000`**, plus a third at `0xF00000`-`0xFB4000`. Smaller islands at `0xCE0000`,
`0xCF0000`, `0xA40000`, `0x9D0000` (labels/names, few bytes each).

## Pointers

4-byte GBA-form slots (`0x08xxxxxx`) landing exactly on a run start: **6,882**. Only **1,104** of them
sit in runs of >= 4 consecutive slots - 101 such tables, 98 of which point into their own 1 MiB, so
tables and their text are stored together (the biggest are 16-28 slots: one conversation per table,
e.g. `0x6D7B28`+0x70 with 28 slots, `0x6B1440`+0x60 with 24).

The other ~5,800 slots are **not** script tables. Sampled neighbours (`work/g2recon/ptrdetail.py`) show
two shapes: pointers in code literal pools (neighbouring words are Thumb encodings - e.g. the slot at
`0x00D3CC` -> `0x0809A4` `通信エラーが発生しました。` sits between `f000200f` and `d1012e00`), and
pointers embedded in fixed-stride records (a repeated `…00 00 00 54 | ptr | 00 00 00 10…` shape in the
`0x71xxxx`/`0x73xxxx` banks, strides 8-0x58). Consequence for extraction: walk the 101 tables for the
conversations, and treat record-embedded pointers as a second, later pass - do not assume every string
is reachable from a contiguous table.

## Free space

`python3 -X utf8 tools/freespace.py "rom/Hikaru no Go 2 (Japan).gba"`:
no 0xFF cave >= 2 KiB anywhere (largest bank totals: `0xC50000` 10 K in sub-2 K runs).
0x00 caves: **`0xFB4488`+0x4BB78 - 310,136 bytes of tail** (data ends at `0xFB4487`, the ROM is 16 MB),
a family of identical `0x1E60` (7,776 B) runs from `0xE1A42C` onward, and per-bank zero totals of
40-47 K in `0xC10000`-`0xC40000`, 37-38 K in `0xB80000`/`0xBA0000`/`0xCA0000`/`0xD50000`.
So: append English strings to the tail and repoint, exactly as in game 1; in-place expansion inside a
bank is limited to those small zero runs.

## Phase-4 extraction (2026-11-25)

`python3 -X utf8 tools/textex.py extract` turns every row of `docs/re/text-tables.tsv` into
`text/<OFFSET>.tsv`: `kind entry offset hex jp` - one `ptr` row per pointer slot (slot address,
string address, string bytes WITHOUT the NUL in hex = canonical, cp932 decode for reading only),
plus `pad` rows: every unclaimed byte inside a table's hull (slot span + string spans, clusters
split at gaps > 0x10000). Nothing inside a hull is dropped. `text/CONTROL.md` is generated with
the control-byte census. `tools/textex.py reassemble` derives the hulls from the ptr rows alone
and proves byte-exactness against the ROM: **101/101 tables, every hull byte written exactly
once, 0 mismatches** - pinned by `tests/test_textex.py`.

Corpus: 1,104 slots / 1,092 distinct strings / 37,629 claimed B (4,416 slot + 33,213 string incl.
NUL) + 8,898 B pad (128 runs: 694 B all-zero alignment slack, 8,204 B unreferenced pool bytes -
mostly strings that only record-embedded pointers reach, e.g. 4,290 B at `0x7BDB2E` and 2,007 B at
`0x6D7351`). 46,527 B reconstructed byte-identical. Per-table hull sizes sum to 51,304 B with
multiplicity: 5 pool clusters host neighbouring tables whose hulls overlap (e.g.
`0x6D0470`/`0x6D049C`/`0x6D04E0`/`0x6D0524` interleave in one pool); each byte belongs to exactly
one file (first table wins).

Pointer facts learned: every slot is exactly `0x08000000 | string_offset` (no bank bits) - a
repoint is just a new offset; 12 slots re-point an earlier string of the same table (no cross-table
sharing); `0x6B1440` etc. sit 15-2,007 B before their pool, but the 4 label tables `0x035D6C`,
`0x682B28`, `0x6873E4`, `0x6875F8` point across the ROM into one low-ROM label pool
(`0x080EEC`-`0x081BED`), so their TSVs hold two clusters. None of the 101 tables is in the
`0xF00000`-`0xFB4000` cluster - and that cluster holds no text at all: a whole-ROM pointer scan
finds only 11 pointers into it, all landing on tile-art noise (probe 2026-11-25, docs/text-index.tsv
`t03=nothing`); `t02`/`t04` were closed by the record + inline passes.

Control bytes (full census in `text/CONTROL.md`): `0x81AB` line-break x819; `0x8740` ① x32 and
`0x8741` ② x2 decode ONLY under cp932 (plain `shift_jis` raises - a re-encoder must use cp932 or
a table); `0x8160` ～ x15, `0x81A2` △ x9, `0x81F4` ♪ x1; no C1/raw control bytes anywhere, and all
1,092 strings roundtrip through cp932 encode/decode. Insertion headroom in place is tiny (the 694 B
of zero pad); English goes to the `0xFB4488` tail with repointed slots, as planned.

## Phase-5 marker (2026-11-25)

`tools/textins.py ROM --en text/EN --out SCRATCH` closes the text->screen loop: each
`text/EN/*.tsv` line is `slot<TAB>english`; strings are cp932+NUL, placed together into the
largest 0x00 cave (`runs_of` from `tools/freespace.py` - the `0xFB4488` tail always wins), and the
slot u32 is rewritten to `0x08000000|new_offset`. JP bytes stay in place, so `textex reassemble`
stays byte-exact against the base ROM.

Marker pair: the engine confirm dialog (コナミくん に決定します…, reached cold by
`tools/routes/confirm_dialog.txt`) draws its Yes/No from **record-embedded slots `0x6FB608`
(はい @ `0x6FB5FC`) and `0x6FB60C` (いいえ @ `0x6FB601`)** - no `text/` table owns them, grep the
101 TSVs for them and you find nothing. Finding them by table scan or disassembly failed (the
format call at `0x36813` is sprintf, the buttons come from a stride-record near `0x6FB5xx`); a
sweep-patch of all 8 candidate はい/いいえ pool pairs + one shot each found the pair in ~1 s per
candidate. The question string itself is `0x081C00` (`'%s%s　に決定します↓よろしいですか？'`,
sprintf'd from code at `0x3681C`), so question and buttons are fed from different sources.

Proof: `textins` scratch at `work/qa/marker/scratch.gba`, `mgba_run.py --route
confirm_dialog.txt --shot 1010` -> the two buttons read **YES / NO** (no glitch, cursor ♪ still
on the highlighted button). Pinned by `tests/test_textins.py`.

Batch gotchas: (1) many engine/menu strings are reached only by record-embedded pointers - a
slot-keyed overlay (this format) is the only one that covers both tables and records; (2) at
f1010 no button SJIS bytes exist anywhere in wram/iwram - the renderer reads ROM strings
directly, so RAM-dump hunting cannot find these strings, patch-sweep can; (3) several dialog
questions each ship their own はい/いいえ copy (8 pairs) - a batch must override every pair's
slots, not one global pair.

## Phase-4 extension: the record pass (2026-11-25)

The 101 tables left 8,204 B of pool text UNREFERENCED inside their hulls (pad
rows). Probing: every 4-aligned u32 in the ROM in `0x08000000..0x09000000`
whose target is an unclaimed NUL-terminated string shows the references come
in three shapes:

1. **Script opcode streams** (bank `0x7Bxxxx`, e.g. holder region
   `0x7BECC0`-`0x7C1520`): fixed-stride u32 words whose top byte tags the
   opcode (`00 00 00 54 | 2E DB 7B 08 | 01 00 00 55 | ...`) - opcodes `0x54`
   and friends take a full `0x08000000|offset` string-pointer operand. Dialog
   questions, comments and menu choices for the mid-game come from here;
   questions are sprintf'd (`%s%s　に決定します↓よろしいですか？`), and each dialog
   ships its own はい/いいえ copy (the pair at `0x6DFF94`/`0x6DFF99` is one of
   the Phase-5 sweep pairs).
2. **Contiguous pointer tables txtmap's run detector missed**, because their
   targets are not SJIS-run starts: the 106-slot u32 label array at
   `0x6F7320` (targets `No.01↓炎系ツギ`... at `0x6F6B18` - ASCII-leading names
   for the game's hand-labelled pattern problems (炎系/水系...)), and the
   control-code **stub tables** (`0x6D7774` 28 slots -> one-byte strings
   `0x00`-`0x16`; `0x6D79EC`/`0x6D7A90`
   single-char stubs interleaved with opcodes). Stub strings are engine
   control arguments, not translatable text.
3. **Isolated slots embedded in records** (stride 8-0x58 in `0x71xxxx`/
   `0x73xxxx`, small record tables in `0x035xxx` and the pools): menu choices
   `Ａ/Ｂ/Ｃ` + `ここは放っておく/ここはあきらめる/黒/白/同じ(持碁)` (array in the
   pool at `0x6DF4C0`), tutorial strings `I nigiri.`/`You'll take black...`
   (`0x6D0498`+), `かえしました`/label pointers at `0x035CCC`.

`tools/textex.py extract` now runs a **record pass** over those shapes: an
unclaimed 4-aligned slot is accepted when its target is an unclaimed
NUL-terminated string (<= 512 B) that decodes fully as cp932 with no C0/DEL
bytes and carries a real SJIS pair (`0x81-9F`/`0xE0-EB` leads) - or is pure
ASCII >= 4 chars *inside pad*; or the slot sits inside a pad run and names a
texty string in the record banks (`0x6B0000`-`0x7E0000`); or it is part of a
contiguous >= 4-slot run of pad slots naming pad strings (stub tables).
Accepted rows are `rec` rows (same schema as `ptr`: entry = the embedded
slot's address) in 13 new `text/<slot-base>.tsv` streams clustered at
REC_GAP = 0x800. Result: **332 rec slots / 296 strings** (256 real strings +
40 control stubs), 4,850 B inside the old pad and 1,994 B newly reached just
outside it (`0x6F6B18` label pool, `0x6DF440` menu strings). Stream hulls
carry their own pad rows for the opcode bytes between slots.

`tools/textex.py coverage` proves the decomposition of the 8,898 B pad
universe: **5,542 B claimed by rec rows + 2,127 B all-zero + 428 B
4-aligned u32 cross-pointer quads + 801 B other binary-record pad + 0
unaccounted**, and asserts claims + pad rows == universe. None of the pad
is text (verified byte-patterns; `work/recordtext/probe2.py` enumerates
every unclaimed pointer quad): they all name binary record interiors (u16
size header at `0x6D7770`, shared sub-records at `0x6D7A8C`, bank pointers
at `0x6DE354`+) or already-claimed table/rec strings - no unclaimed string
hides behind one. The rest: u32 record tables (`0x6D7368`-`0x6D7774`,
values like `00 00 04 00 70 04 00 00`), script opcode streams (`F5/E0/FB/
F7/10/11/16/18/54/55`-tagged words, `0x6D78xx`-`0x6D7Bxx`, `0x6DE339`+),
rejected control stubs a scattered slot names (`18 00`, `58 00` at
`0x75C4B0`), and u16 menu data (`0x75C41E`-`0x75C5FC`). `reassemble` stays
byte-exact across **114/114 streams** (101 tables + 13 record streams),
pinned in `tests/test_textex.py`.

Deliberately out of this pass (text-index t03/t04 stay open): code-literal-pool
pointers in low ROM (e.g. `0x00D3CC` -> `0x0809A4` 通信エラー...) and the
`0xF00000`-`0xFB4000` bank - their holders sit outside the pool, and folding
them in means auditing 6,500+ slots outside the pad universe for
coincidence-safe acceptance. Every slot the pass does accept was verified to
name real pool text (or a control stub).

## Phase-4 remainder: the inline stream pass (2026-11-25)

Pass 14's "the campaign story has **no slot string in the ROM at all**" was about the
*record pass*, not about the engine: the story text is pointed at by ordinary 4-byte
`0x08000000|offset` slots - the record pass simply never tested holders outside the
pad universe, because both its rules require the slot or the target to sit inside a
table hull. The text lives in **script streams**: banks `0x700000`-`0x7DFFFF` (story,
tutorial commentary, parlour/analysis lines) plus two label pools.

**Stream grammar, proven at disasm level** (`tools/ramwp.py --type read` on the live
addresses, `tools/disasm.py` at the reported PCs, route `campaign_tutorial.txt`):

- A read of `0x08702B48` fires at `0x03B74C` (`ldr r1,[r1,#4]`), inside the record
  fetch at `0x03B700`: `ldr r0,[r7]` loads the stream cursor from RAM (`0x02CB0C`
  holds `0x08702B44`), `ldr r2,[r0]` reads the record word `0x54000000`, its fields
  are split by `lsrs r1,r2,#0x14 / ands r1,#0xF` and `ands r2,#0x00FFFFFF`, and the
  operand is the **next word**: a full `0x08000000|offset` string pointer. So a
  stream is a sequence of little-endian u32 words whose high byte tags the opcode;
  `0x54` (say/plot text, 5,538 words) and `0x63` (menu/label line, 328 words) take a
  u32 string-pointer operand, `0x10`/`0x52`/`0xF5`/`0xFA` take data operands.
  5,465 of the `0x54` words carry a pointer operand, 5,460 of those name a texty
  string (the 73 others are data coincidences: `00000000`, `00001054`, `57575757`).
- A read of the string itself (`0x0870241E` = 「筒井さん！」, drawing at f4788) fires
  in the composer `0x0408F0`-`0x040B3C`: `ldr r0,[sp,#0x58]` (offset) + `add r4, sb`
  (ROM base) + `ldrb r0,[r4]`, `cmp r0,#0` ends the string - **NUL-terminated, no
  length prefix**; `cmp r0,#0x81` at `0x04097A` / `cmp r0,#0xAB` at `0x040980` is the
  `0x81AB` line break; `0x040A8E`-`0x040A98` (`ldrb [r0,#1]`, `ldrb [r0]`, `lsls #8`,
  `orrs`) builds the 2-byte SJIS code; the per-glyph advance comes from a width table
  (`ldrsh` off `sl+0x11C`), is accumulated and compared against the box width at
  `0x040940`-`0x040950` - **the composer wraps lines by measured width**, so an
  over-long English line wraps on its own; tile codes go out as 4-byte map entries
  (`strb [r6,#2]`, `strb [r6,#3]`).
- Every story string has its own pointer: the 葉瀬中 理科室 scene pool
  `0x702250`-`0x7029D3` holds 38 strings and all 38 are named by slots in
  `0x702B44`-`0x703194` - nothing consumes the pool sequentially, so each string is
  individually repointable.

**Extraction** (`tools/textex.py` inline pass, rows of kind `inline`; the pass sees
only slots/strings no table or `rec` row claims, and every accepted target must be a
string START - the byte before it is NUL - that decodes fully as cp932 with a real
SJIS pair, which is what keeps code/data coincidences out). Three format-derived
acceptances: `op` the slot follows an opcode word `TAG000000`, `TAG` in `OP_TAGS`
`{0x54, 0x63}`; `table` the slot is part of >= `TABLE_MIN` (3) consecutive such slots
- the short-label tables txtmap's >= 4-slot SJIS-run detector misses; `lit` the slot
is a Thumb `ldr rN,[pc,#imm]` code literal (`code_literals()` walks the code range,
i.e. `tools/disasm.py`'s pool annotation run over `0`-`CODE_MAX`). Result: **99
streams / 5,944 inline slots -> 5,557 distinct strings / 200,781 B** (incl. NUL), hull
351,242 B with 144,344 B pad (inline hulls hug their records, `INLINE_GAP = 0x40`:
the streams' interludes are script binary, not text the corpus must carry).
`reassemble` is byte-exact on **213/213 streams** (101 tables + 13 record + 99
inline) and `coverage` still reports 0 unaccounted with claims+pad == the pad
universe (the inline rows add no net new pad-universe bytes: 6,276 rec+inline slots
claim the same 5,542 B). Pinned by `tests/test_textex.py` (counts, the five named
rows below, and a dropped-row hole test).

**The pass-14 remainder is accounted for:**
- campaign story + tutorial commentary: `0x700000`-`0x7DFFFF` streams, e.g. slot
  `0x702F78` -> `0x70241E` 「筒井さん！」, `0x702B48` -> `0x702446`;
- the lesson label box: the title table `0x750B50`-`0x750B9C` -> pool
  `0x7509A5`-`0x750B00` (`1-1.囲碁とは`, `1-2.囲めば取れる`, `2-3.ウッテガエシ`...;
  pass 14 misread the box as 「関わりどまる」), accepted by the `table` rule;
- pool `0x6F1600`-`0x6F1668`: all 7 real strings (`碁石ブラウザへ`, `エフェクトエディタへ`,
  `トレード画面へ`, `碁石メニュー`, `棋譜再生`, `成績管理`, `オプション`) are `0x63`
  operands at `0x6F19C4`/`6F1AE8`/`6F1C08`/`6F1D24`/`6F1E08`/`6F1EE4`/`6F1EF4`/`6F1F04`;
  the rest of that window is single control bytes and binary fragments;
- pool `0x081600`-`0x0819E8` (the low-ROM engine labels): 76 of its 112 strings -
  the short-label tables `0x687998` (石取り/ツギ/最良/玄武/青竜/朱雀/白虎/麒麟/勝負手)
  and `0x687A98`+ (the FX stone names, 佐為石/ヒカル石/爆炎石...) plus the code
  literals in `0x02E410`-`0x035D78` (`交換数`, `所持数`, `黒番`, `白%d目半勝ち`, the
  result strings, `通信エラーが発生しました。` at `0x00D3CC` - text.md's old t04
  example, now landed). The 36 left are sprintf stubs (`%s`, `%2d`, `%2s`, `No.`,
  ` N`), the debug scene-name table (`0x0818F4`-`0x0819E8`: `Draw`, `BLose`,
  `Tutorial`, `Campaign`, `SramTest`...) and binary fragments: pure-ASCII, never
  shipped UI copy, and outside the acceptance rule by design.

**Insertion strategy: repoint, no engine hook.** An `inline` slot is the same u32 as
a table slot, so `tools/textins.py`'s existing overlay handles it - no opcode rewrite,
no in-place growth, no patch to the composer. Measured rejection of in-place: 4,987 of
5,557 inline strings (89.7 %) are packed against their neighbour (the byte after their
NUL is not a NUL, so headroom is 0 B), the story pool has **0 gap bytes across 38
strings**, and of the 1,427 English rows already written only 79.1 % are <= the JP
byte length (1,025 B total overflow) - the other 20.9 % have nowhere to go. Capacity
for the repoint plan: 200,781 B of JP -> ~241 KB of English at +20 %; the `0xFB4488`
tail cave is 310,136 B and already carries 37,072 B of `text/EN/slots.tsv`, so the
whole corpus fits with ~10 % slack - the per-bank zero runs and the `0x1E60` runs near
`0xE1A000` are the overflow plan if a batch exceeds the tail.

**Prototype, shot-proven**: `textins` with one override line `0x702F78 -> TSUTSUI!`
onto `work/inline/scratch.gba`, `campaign_tutorial.txt --shot 4835`: the JP bubble
reads 「筒井さん！」 and the scratch reads **TSUTSUI!** in the same blue bubble,
shipped font, no glitch. The reveal is a typewriter and it works for English too: JP
f4795 has one glyph (「筒」), f4835 the whole line; the scratch reads `TSUTS` at f4805
(`work/inline/typewriter*/`). Bubble box budget measured off those frames: text area
x ~= 24..205 (178 px), JP glyph advance 11 px (~16 full-width cells a line), ASCII
advance ~6.8 px (~26 half-width cells).

## Surface geometry and the wrap rule (pass 100)

Measured off a diagnostic build (`work/qa/p100/diag.gba`, three slots each set to ONE long line) and
the layout buffer. **Layout buffer `0x0202FA78`**: records are (glyph u16, layout u16 = (Y<<8)|X),
6 px/char advance, +13 px per rendered line; `work/surv/laytext.py` concatenates across the down-arrow
(a display artifact - exact lines need the (Y,X) records, grouped by Y).

The engine **WRAPS mid-word** at the measured widths - it does not drop at the lengths tested (37/41/35
cells), so the enwidth docstring's "silently drops an over-long string" applies only beyond a box's
max rendered lines (drop is presumably past that; menu box = 2 lines => >36 cells at risk):
- **speech bubble** 138x36 px: wraps at **18 chars/line** ("All right, I'll ta|k..."), keeps all text,
  drew a 3rd line (Y 0x3F->0x4C->0x59).
- **bottom dialogue box** 204x58 px: wraps at **30 chars/line**, 2nd line Y+13.
- **menu description box** 146x28 px: wraps at **18 chars/line**, all 35 cells laid out on 2 lines
  (confirms the pass-14 slots.tsv comment: 18 EN cells/line, 2 lines shown; JP itself relies on this
  wrap, JP 36 cols > 18).

Craft rule for EN copy: one line <= the JP proxy's columns (the enwidth gate) AND <= the measured box
width (screen truth). For the menu box the intersection - audit-clean AND never cutting a word - is
**one line <= 18 cells**; descriptions get terse, meaning preserved. The reasonless-break class (EN
breaking where JP broke, with room to spare) is fixed by rewrapping at spaces to these widths.
