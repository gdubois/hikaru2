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
