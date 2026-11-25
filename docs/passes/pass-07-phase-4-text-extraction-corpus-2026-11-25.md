## Pass 07 - phase 4 text extraction corpus (2026-11-25)

**`text/` is the editable, re-insertable corpus for the 101 conversation tables**, and
`tools/textex.py extract|reassemble` proves it lossless: every byte of every table's hull is
rebuilt from the TSVs and compared to the ROM - **101/101 tables byte-identical, 0 write
problems, 0 hull holes** (`tests/test_textex.py` pins the full-corpus check, plus deliberate
pad-drop and hex-corruption cases that must be caught).

Format: `text/<OFFSET>.tsv` per table, columns `kind entry offset hex jp`. `ptr` rows are one
per pointer slot in conversation order (slot address, string address, raw SJIS hex without the
NUL = canonical, cp932 decode for reading). `pad` rows carry every unclaimed byte inside a
hull (slot span + string spans; clusters split at gaps > 0x10000) so nothing is silently
dropped: 128 runs / 8,898 B - 694 B zero alignment slack and 8,204 B unreferenced pool text
(4,290 B at `0x7BDB2E`, 2,007 B at `0x6D7351`, ...) that only the record-embedded-pointer pass
will ever reference. `text/CONTROL.md`: control-byte census (`0x81AB` x819 line break, cp932-only
`0x8740`/`0x8741`, `0x8160`, `0x81A2`, `0x81F4`; no C1 bytes).

Numbers: 1,104 slots, 1,092 distinct strings, 37,629 claimed B, 46,527 B reconstructed exactly.
Every slot is `0x08000000 | string_offset` (repoint = edit the offset), 12 slots repeat a string
within their own table, zero cross-table sharing. The 4 label tables (`0x035D6C`, `0x682B28`,
`0x6873E4`, `0x6875F8`) point into a shared low-ROM label pool (`0x080EEC`-`0x081BED`) - two
clusters in their TSVs. Five pool clusters host interleaving neighbouring tables; byte ownership
is first-table-wins so each byte lives in exactly one file.

Findings written up in `docs/re/text.md` (Phase-4 extraction). Not covered by this pass: text
reachable only through record-embedded pointers and the `0xF00000`-`0xFB4000` bank (no table
there) - text-index rows `t02`/`t03`/`t04` stay open. In-place headroom is the 694 B of zero
pad; English insertion goes to the `0xFB4488` tail and repoints.
