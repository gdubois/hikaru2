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
`0xF00000`-`0xFB4000` cluster - that bank's text is reachable only through record-embedded/code
pointers (rows `t02`/`t03`/`t04` of the text index stay open).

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
