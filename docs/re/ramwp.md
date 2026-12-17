# RAM notes (game 2) - poke/warp fields and the text printer's buffers

Everything here is measured cold in mGBA (`tools/mgba_run.py --poke / --ramdump`,
`tools/ramwp.py`, `tools/ramphasehunt.py`). Addresses are CPU addresses (EWRAM `0x02000000+`,
IWRAM `0x03000000+`). The pass reference says where each was proven.

| address | what | evidence |
|---|---|---|
| `0x0202A9A8` u16 | screen-phase counter: `0` title, `1` OK-lighting START hold, `2` name entry, `3-5` confirm-dialog steps, `6` main menu. Poke `6` after the name-entry scene init (which zeroes it at f776) and the menu runs immediately: `--poke 800:0x0202A9A8:6` | pass 05 (`tools/routes/warp_menu.txt`); the project's one warp |
| `0x0201C23E` u16 | scheduler's current-scene id (`1` name entry, `3` menu) - a result, not a request: poking it mid-name-entry does nothing | pass 05 |
| `0x0202C2C0` u16 | **SURVIVAL course index**: `0` EASY, `1` NORMAL, `2` HARD (a third `down` stays at 2). Follows the d-pad taps 1:1 when the taps are >= 140 frames apart; a 60-frame gap swallows the second tap | pass 30, `--ramdump` at f5600 of `tools/routes/survival_normal.txt` plus the 0/1/2/3-`down` variants |
| `0x02020BE0` +16 B | staged STAGE-panel opponent name, cp932 + NUL padding: `Fukui Yuta` (index 0), `Nase Asami` (indices 1 and 2) | pass 30 (two-dump diff) |
| `0x02020C10` +16 B | the same block's second staged string - the course/handicap words (`no komi` at index 1/2); the 平均ポイント figure stages around `0x02020C13` (`'  86'` EASY, `135` NORMAL, `202` HARD) | pass 30 |
| `0x0202CB40` (2 x u32) | per-course ROM data block pointer pair: `0x08811460`/`0x08811478` (EASY) vs `0x08811690`/`0x088116A8` (NORMAL) - the table the course index selects. Unexamined lead for the ladder/opponent table | pass 30 (two-dump diff) |
| `0x0202CBB8` / `0x0202CBD8` u32 | **the campaign story printer's script cursors**: ping-ponging ROM pointers into the current script stream; the say-record grammar is opcode word `0x54000000` at `slot-4` then the string slot, so poking both to `0x08000000+slot-4` arms that record and the next A press prints it. Only re-read at script-call stalls: during the opening outer stall (`f4950-5100` of `tools/routes/campaign_story.txt`, consumed by the `f5084` A press) a poke lands; mid-chain pokes are ignored, and a poke every ~25 frames destroys the stall entirely (never "improve" to a per-frame poke). Proven for streams `702B48/712190/714128/715E10/7246A8/72EA24/748CB8` on the EN and marker builds | pass 34 (`work/campaign/layrun.py`) |
| (not a field) | the campaign **story bubble has no speaker plate**: `0x0202FFB8` stays empty through the science-room and Hikaru-room dialogue (f4950, f14900 dumps) - speaker = bubble color + scene sprites; the name pool `0x6873F0` feeds the survival STAGE panel only (pass 30) | pass 34 |
| SJIS `0x8740`/`0x8741` (`①`/`②`) | **story-dialogue name tokens**, in the JP ROM's own script strings (engine-wide): `①` = saved player name (copies at `0x0201B750`/`0x02021154`/`0x0202A9C0`, SJIS byte strings - poking them renames the expansion); `②` = the gender honorific from label-pool pointer slots `0x6880AC`/`0x6880B0` + `0x687428`/`0x68742C` (JP 「くん」/「さん」, EN `" kun"`/`" san"`). The story printer's `①`/`②` expander used to pack the first TWO bytes of the expansion into a CJK-shaped u16 record (`0x206B` = " k", `0x4B6F` = "Ko", 12-px advance, bad tile) - so the EN romaji suffix rendered broken, and so did a half-width `①` name (`ABC` = `0x4142` + `C`, i.e. pass 34's "clean ABC" was not clean); the JP CJK suffix was fine by luck, and the menu printer (name-confirm `%s%s` at `0x3681C`) parses the same strings cleanly because it never sees the token - the defect was the expander's packing only. **Fixed by e04** (`patches/code_honorific.tsv`): the `①`/`②` branches `0x080409D4`/`0x080409EE` in the layout routine `0x08040744` now re-enter the loop head `0x08040B28` exactly like `③④⑤` do, so the first expansion glyph is classified (SJIS lead `0x81`-`0x9F`/`0xE0`-`0xEF`) | pass 34 follow-up (JP/EN layout-buffer dumps `work/campaign/jp_ram_f4950.bin`/`pokedname_ram_f4950.bin`, pixel zoom `tokenzoom2.png`); e04 decode + record-level proof `work/honorific/` (pass 36) |
| `0x0202FA68` | **the dialogue/menu printer object base**: the record buffer is `obj+0x10` (= `0x0202FA78` below; the buffer address never appears as a literal - consumers compute `obj+0x10`). Full-width advance i16 at `+0x11C` (the composer's width table), line height u16 at `+0x11E`; the half-width path advances width/2. The composer (`0x08040744`) wraps at measured widths, max 64 records per string (loop head `0x040B28`). The base's only literal references are the three pool slots `0x080400D4`/`0x08040168`/`0x080401DC`, all in the code block just before the composer | 2026-12-11 byte search + disasm (small-glyphs look-into) |
| `0x0202FA78` | **the dialogue/menu printer's layout buffer**: 4-byte records, `u16` cp932 glyph + `u16` layout word. It holds the whole string the printer is laying out - both pages of a `↓`-split line are present while only page 1 is drawn - so the line on screen can be read straight out of RAM at any frame. Verified on the shipped build at ladder f5450 / f6250 / f8000 / f8150 / f8650 / f9250 / f10000 and `survival_normal.txt` f5750; the **campaign story bubble goes through the same buffer** (science-room f4835/f4950, Hikaru-room f14900, and every poked story line - pass 34) | pass 30 (probe `work/surv/laytext.py` - promote it to `tools/` and it is the QA text reader: no OCR, no marker build); pass 34 |
| `0x0202FFB8` | a second layout buffer of the same record shape, holding the STAGE-panel words (`Fukui Yuta` and the panel pieces) | pass 30 |

## Negative results worth not repeating

- **mGBA read watchpoints do not trap cart data reads** (pass 161):
  `tools/shared/tools/ramwp.py --type read --addr 0x086DF5CC` - a ROM slot word PROVEN
  live on-screen the same day - prints `0 hits` over the quiz feedback frames, while
  `--type write` controls on RAM (`0x0202FA78`, `0x0202FFB8`) fire normally in the same
  runs. The watchpoint machinery covers the RAM bus, not the cart bus. Never read
  "watchpoint silent" on a ROM address as absence evidence; for ROM strings use
  on-screen vision (unique-string discrimination) or the layout buffer above.
- No poke enters a course directly: `--poke 4800:0x0202C2C0:1`, `4800:0x0202C2C4:4` and
  `4800:0x0202D004:4` all leave the ladder on EASY (the staged name at `0x02020BE0` stays
  `Fukui Yuta`). The course is committed by the A press itself, so the d-pad press stays in the
  route. Pass 30.
- The dialogue strings are **not** staged as RAM pointers: `tools/scenewalk.py`'s live-pointer scan
  names nothing during the ladder dialogue (only label/record tables). The printer reads its script
  in ROM and lays it out into `0x0202FA78` - use that buffer, not pointer hunting. Pass 30.
- `tools/scenewalk.py` hard-codes the tail window `0x08FB0000-0x08FC0000` (game 1's tail). This
  overlay's tail is `0xFB4488`-`0xFF1900`, so the tool names only the first ~30 KB of inserted
  strings - widen the constant instead of re-implementing the walker (`work/surv/livelog.py` is the
  full-window copy pass 30 used).
- The lesson-screen Q&A engine (after the campaign's lesson intro, ~f9050 in a poked
  run) runs its script through cursors other than `0x0202CBB8/CBD8` - story-cursor pokes
  there are silent no-ops. Pass 34.
- The story script is a call tree: word `FA000108` = subroutine call, `52000000` closes
  the bubble, `43000001/44000000` are segment ends. The printer reads ahead through a
  whole called segment without touching the cursor slots, which is why poke timing is
  everything. Pass 34 (`tools/disasm.py` + watchpoints after pass 16).
