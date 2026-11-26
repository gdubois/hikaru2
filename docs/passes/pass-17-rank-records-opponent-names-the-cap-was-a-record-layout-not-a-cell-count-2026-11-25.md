## Pass 17 - rank-records opponent names: the cap was a record layout, not a cell count (2026-11-25)

**The open bug from pass 10 is closed at the engine.** The 成績管理 VS rows used to print
`Shindou Hikar`, `Waya Yoshitak`, `Sumikoro Shin` - each followed by a star-shaped junk glyph.
They now print 14 characters, `Shindou Hikaru` and `Waya Yoshitaka` whole, and the junk glyph is
gone. Stage: `patches/code_rankname.tsv` (five 2-byte Thumb edits), wired into `GFX_STAGES`;
write-up `docs/re/engine-patches.md`; catalogue row `e01`.

**There is no cell cap in the draw routine.** The HG05 label composer (`0x08007FC0`, glyph-run
DMA at `0x08041E40`) walks the string it is handed until the NUL. The 13-character limit is the
rank-records **row record**: `0x0802D780` fills a 24-byte record per opponent (array through the
pointer at `0x02028CD4`) as `name[13] @ +0x08`, `opponent id @ +0x15`, `W @ +0x16`,
`L @ +0x18`, `D @ +0x1A` (`+0x18`/`+0x1A` of one record are the next record's first four bytes).
`0x2D89A bl 0xa460` copies `strlen+1` bytes from the name-pointer table `0x086873E4` - the table
`text/EN/slots.tsv` `0x6873E4`-`0x687400` repoints - and the very next instruction,
`strb r7,[r0,#0x15]`, stamps the row index **over the 14th character**. That single byte is the
whole bug: it cuts the string at 13, and on rows whose index is not 0 the index byte itself
becomes a glyph of the label font (the star after `Waya Yoshitak`).

**Evidence.** `core.step()` tracing of EWRAM `0x0200D9C0` over the fill frame f1793 shows the
14 byte-stores from `0x0800A46C` (the memcpy loop at `0xa460`, `r2` counting down from 15 =
`strlen+1` of `Shindou Hikaru`) and then one more store at `0x0200D9CD` from `0x0802D8A6`, i.e.
the `strb` at `0x2D8A2`. Downstream copies (`0x0200DE28`, `0x0200E038`, `0x0202791C`,
`0x02027994`, `0x02028EE8`) all copy until NUL, so they inherit the record's truncation - the
display buffer `0x02028EE8` holds `Shindou Hikar` + `0x01` + the `%s` format's `0x81 0x40`
markers from `0x08081480`. The reusable probe for this class of question is already in the repo:
`tools/ramwp.py --range 0x0200D9C0:0x60` (my one-off stepped variants are in `work/engine/`).

**The patch** keeps the name where every reader already looks (`+0x08`) and moves the two
neighbours into the record's unused `+0x04..+0x07`:

    0x2D898  0132 adds r2,#1          -> 0e22 movs r2,#0xe   fixed 14-byte copy (also ends the old spill)
    0x2D8A2  4775 strb r7,[r0,#0x15] -> 0771 strb r7,[r0,#0x04]
    0x2D8B0  c882 strh r0,[r1,#0x16] -> c880 strh r0,[r1,#0x06]
    0x2DC44  1625 movs r5,#0x16      -> 0625 movs r5,#6     (count display reads W)
    0x2DC76  407d ldrb r0,[r0,#0x15] -> 0079 ldrb r0,[r0,#4] (portrait/id selector)

`0x2DBE4` is the row text builder: name through `"%s\x81@\x81@\x81@"` (`0x08081480`) at
`record+0x08`, counts through `"%3d勝 %3d敗 %3d分"` (`0x0808146C`) at `+0x16/+0x18/+0x1A`.
Scanning the module (the `0x02028CD4` literal appears at 16 sites, `0x2BB18`-`0x2E008`) for
`+0x14..+0x17` accesses leaves exactly the four sites in the table; the other hits
(`0x2DE3C`, `0x2DE8C`, `0x2DF32`, `0x2E104`, `0x2F046`) are different structs.

**Why 14 and not "the full name".** Measured off `work/qa/shots/rankrec_en.png`: the name starts
at x=48 - the JP 5-kanji name `進藤ヒカル` / `伊角慎一郎` inks x=48..117 - and the row portrait
object's black frame starts at x=120, so the drawable run is **72 px**. The proportional Latin
font runs 3-10 px per glyph (`Shindou Hikar` = 63 px, `Waya Yoshitak` = 91 px for 13 chars), so
14 characters is the most the row can hold. `Sumikoro Shinichiro` (19, ~92 px) therefore still
reads `Sumikoro Shini` - now a clean cut with no junk glyph, and the remaining decision is a
14-char display form (`S. Shinichiro`) in the text side's `text/EN/slots.tsv` row `0x6873EC`,
not more engine work.

**Proof.** Cold `tools/routes/rankrec.txt` at f2450 on `work/engine/rankname/scratch.gba`:
`Shindou Hikaru`, `Waya Yoshitaka`, `Sumikoro Shini`, `Fukui Yuta`, portraits and `W0 L0 D0`
intact - before/after sheet `work/engine/rankname/before_after14_x5.png`, RAM record dump in
`work/engine/rankname/ew_after14.bin` (id at `+0x04`, `Shindou Hikaru\0` at `+0x08..+0x16`).
Battery `python3 -X utf8 tools/qa_shots.py` (18 rows): every row keeps its previous SAME/DIFF
status; `rankrec` stays DIFF (4097 px vs JP before the patch, 4088 after - the EN screen itself
moved by 110 px, all in the four name fields; the JP-vs-EN count dips because the removed junk
glyphs used to differ from the JP kanji). `build` vs the pre-patch English build differs at
exactly the 8 patched bytes, so no other screen can have moved. Gate
`python3 -X utf8 tools/check.py`: 77 passed, 12 skipped.
