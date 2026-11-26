## Pass 30 - survival ladder cold route, the dialogue band confirmed, the arcs unrendered (2026-11-26)

### Scope

Cold route into SURVIVAL mode's ladder and the first eyeball of what it actually draws. No ROM
edits: proof ran against the shipped build (`build/Hikaru no Go 2 (English).gba`, sha1 `3ef61ca1…`)
plus one scratch marker ROM. New routes: `tools/routes/survival_course.txt`,
`survival_game.txt`, `survival_normal.txt` (each header carries its exact command and frame map).
New RE note: `docs/re/ramwp.md`.

### The ladder, cold

`server.txt` (misnamed, it is the SURVIVAL entry - pass 05) + A on ニューゲーム -> **STAGE 01 course
select**: `STAGE 01`, `VS <name>`, rank rows, 平均ポイント (still JP), the three course pills
EASY / NORMAL / HARD (pool labels, translated pass 21) and the engine line BEGINNER COURSE
(`0x6D1C30`, EN). The courses are **ranks of the same stage**, not three opponents: index 0 EASY is
vs Fukui Yuta / BEGINNER COURSE, index 1 NORMAL is vs Nase Asami, index 2 HARD is also vs Nase
Asami / ADVANCED COURSE; 平均ポイント rises with the course (86 EASY, 202 HARD, read off shots).
A pre-match bubble, nigiri, live goban, chatter
bubble, SELECT menu (`END GAME / RESIGN / PASS / SCORE / PAUSE / HINT / OPTIONS / SUPPORT`, pass-15
plates), 投了, GAME OVER plate (already EN art), the result screen (`SURVIVAL`, `Move`, `SCORE`, and
an EN `W +Res`), then the save prompt - and a **lost stage ends the run**: the ladder never continues,
so this flow can only reach STAGE 01. Still JP on these screens, for whoever owns them: the top-left
`サバイバル` tag on every survival screen, the `コースセレクト` banner here, and the `平均ポイント`
label (its digits are EN).

### Proof: what slot is on screen (two independent channels)

Channel 1 - the printer's layout buffer. The dialogue/menu printer lays its current string out as
4-byte records (`u16` cp932 glyph + layout word) at EWRAM `0x0202FA78`; reading it at the shot frame
names the line with no OCR (probe `work/surv/laytext.py`, addresses now in `docs/re/ramwp.md`).
Channel 2 - a marker build: `work/surv/mark.gba` = base ROM + `textins` over
`work/surv/mark_slots.tsv`, where 1,577 rows (the whole `0x6B26A0-0x6D1FFF` dialogue/menu band and
**all 964 translated rows of `72EA24` + `748CB8`**) print `M<slot>` instead of English. Same routes,
same frames.

| slot | EN line (`text/EN/slots.tsv`) | surface | EN build: layout buffer at | marker build prints |
|---|---|---|---|---|
| `0x6B2EB0` | Oo-kay! I won't lose! | pre-match story bubble, EASY/Fukui | f5450 (`survival_game.txt`) | f5450 `M6B2EB0` |
| `0x6BBD10` | Um...↓here we go! | mid-match chatter bubble | f6250 | f6100-f6600 `M6BBD10` |
| `0x6CF840` | Ask the rival to↓agree to END GAME. | action-menu description bubble | f8000 | f8000 `M6CF840` |
| `0x6CF848` | Resigns the game. | action-menu description bubble | f8150 | f8150 `M6CF848` |
| `0x6B2ED4` | Huh? What happened? | post-loss story bubble | f8650 | f8650/f8800 `M6B2ED4` |
| `0x6C4534` | A loss is never wasted. Every game you play grows you. | wide commentary box | f9250 | f9100/f9250 `M6C4534` |
| `0x6C4E70` | Record this game? | wide question box | f10000 | f10000 `M6C4E70` |
| `0x6C4550` / `0x6C4554` | Yes / No | the save prompt's buttons are **engine text**, unlike the name-entry dialog's | (2 glyphs, too short to scan) | f10000 `M6C4550` / `M6C4554` |
| `0x6B37F0` | I won't go easy on you. | pre-match story bubble, NORMAL/Nase (pink) | f5750 (`survival_normal.txt`) | f5750 `M6B37F0` |
| `0x6873F0`+ | Fukui Yuta / Nase Asami | STAGE 01 panel name (label pool; layout buffer `0x0202FFB8`) | f5450 / f5750 | shipped EN, visible |

Shot dirs: `work/surv/proof` (EN), `work/surv/mk1-mk7` (markers), `work/surv/enorm`, `work/surv/mnorm`.

**Pass 12's table map is now proven on screen for the first time**: the EASY stage draws from the
福井 block (`0x6B2EB0`/`0x6B2ED4`), the NORMAL stage from the 奈瀬 block (`0x6B37F0`) - the opponent
of the stage selects the table, exactly as pass 12 read the 12-tables-per-voice structure.

### Wrap / box-fit verdict (measured off the shots, `work/surv/measure.py`)

ASCII advance in these engine bubbles is **~5.9 px/glyph**; the story-bubble family is 204 px wide
(x18-221) with the advance arrow at x208-216, so ~29-30 ASCII characters per line:

| surface | outer px | usable | capacity | longest proven line | headroom |
|---|---|---|---|---|---|
| story bubble (tan EASY / pink NORMAL, tail up, 3 rows) | 204 x 44 (x18-221, y114-157) | ~175 px | ~29 chars | `I won't go easy on you.` 24 chars = 170 px | ~30 px, one line, no wrap, no clip |
| same surface, post-loss | 204 x 44 | ~175 px | ~29 | `Huh? What happened?` 19 chars = 66 px | large |
| mid-match chatter bubble (tail right, **1 row per page**) | 134 x 20 (x26-159, y42-61) | ~128 px | ~21 | `here we go!` 11 chars | large |
| action-menu description bubble (tail right) | 135 x 16 (x18-152, y142-157) | ~129 px | ~21 | `agree to END GAME.` 18 chars = 106 px | fits |
| wide commentary / question box (3 rows, **word-aware soft wrap**) | 204 px | ~195 px | ~30/row | 55-char `0x6C4534` wraps after `Every` (29) onto row 2 | 2 of 3 rows |

- `↓` pages, it does not break the line in the small bubbles: at f6250 the chatter bubble shows only
  `Um...` while the layout buffer already holds `Um...here we go!`. Each `↓` **segment** of a chatter
  or menu string must therefore fit ~21 characters.
- No mojibake, no clipped glyph, no tile glitch anywhere in the flow; the apostrophe and `?` render.
- Consequence for the arc streams (pass 21 asserted "every English line here fits 26 cells"): true
  for the 204-px wide surfaces (3 rows x ~30 chars ~ the arcs' 88-col JP totals), but a 26-cell EN
  line would **overflow** the ~21-char chatter/menu bubbles by ~5 chars. Nothing in the reachable
  ladder puts an arc line there, so no live bug today - re-check when the arcs do render.

### `72EA24` / `748CB8`: not this flow

Every translated row of both streams (964) was marked `M<slot>` in the scratch ROM and **not one
rendered** anywhere in the survival flow - mode entry, course select for all three courses, stage 01
pre-match, nigiri, live match, action menu, resign, GAME OVER, result, save prompt - nor anywhere in
`tools/routes/campaign_tutorial.txt` (25,574 frames, its blue/yellow/purple bubbles read plain
English, e.g. `With both of them gone,` / `But say - why the sudden wish to become an insei?`).
Attribution: the survival ladder's on-screen copy comes from the **pointer-table band
`0x6B26A0`-`0x6D1FFF`** (batch 2a's opponent-dialogue tables + pass 28's menu/result band) plus the
label pool and `0x6D1C30`; the two arcs sit in the *campaign* story bank - their neighbours are the
pro-exam block pass 27 shipped (`712190 714128 715E10 717A7C 7193E8 71AC60 7234D4 7246A8 74775C`)
and the festival/outings block pass 22 shipped (`71C678 73C808 754EC4`), and their content is
campaign events (birthday branch, Nihon Ki-in tour, the ホン・スヨン match). The campaign tutorial
route stops long before that material, so the arcs' surface stays **unproven**, not disproven.

### Not reached (the honest boundary)

A lost stage ends a survival run and there is no continue, so STAGE 02+ - where a between-stage
interlude could exist - was never entered. To get there: win a stage (the action menu's HINT can play
the engine's move, so a HINT-driven route is the cheap automation; the cursor navigation is the work)
or hunt the stage counter (the per-course block pointer pair at `0x0202CB40` is the lead). For the
arcs themselves, a deeper campaign route is the better bet than the ladder.

### Gotchas

- Two A presses 60 frames apart on the course row register as one (the second tap is swallowed) -
  use >= 140. Found the hard way while selecting HARD (it silently ran NORMAL).
- `tools/scenewalk.py` names almost nothing on this ROM: its tail window is game 1's
  (`0x08FB0000-0x08FC0000`) while this overlay's tail is `0xFB4488`-`0xFF1900`. `work/surv/livelog.py`
  is the full-window copy; better still, read the `0x0202FA78` layout buffer.
- The ladder dialogue is read straight from ROM: no RAM pointer to the current string exists, so the
  marker build + layout buffer are the attribution tools, not pointer scans.
