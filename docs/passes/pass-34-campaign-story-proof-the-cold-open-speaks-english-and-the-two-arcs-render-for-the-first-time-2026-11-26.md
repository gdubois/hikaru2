## Pass 34 - campaign story proof: the cold open speaks English and the two arcs render for the first time (2026-11-26)

### Scope

Reach the campaign's first STORY scenes and prove the shipped English renders in the
story bubble, with pass-30's two channels: the printer's layout buffer `0x0202FA78`
as the live line reader, and a scratch marker ROM (`work/campaign/mark.gba`, `M<slot>`
rows for every slot `0x700000-0x760000`, 3,464 rows) as the attribution stamp. No ROM
edits; proof ran against the shipped build (`build/Hikaru no Go 2 (English).gba`,
sha1 `c2b613b3…`). New route: `tools/routes/campaign_story.txt` (header carries the
exact command). New RE: the story-printer cursor pair in `docs/re/ramwp.md`.

### Cold to the first campaign dialogue (no poke at all)

`campaign_tutorial.txt` (unchanged) is already a cold route INTO story: menu ->
キャンペーン -> New Game -> the 葉瀬中 science-room dialogue at f4720 - pure dialogue,
no match, no poke. Layout-buffer reads on the shipped build name the lines with no OCR:

| slot | EN line | stream | proof (EN build unless noted) |
|---|---|---|---|
| `0x702FAC` | Are you sure? Coming down↓to the Go club, I mean. | `702B48` | marker dump f4835 (`M702FAC`) |
| `0x702B48` | Yeah, my exams are almost↓done, so I can visit a bit↓again. Till I graduate. | `702B48` | marker dump f4950 (`M702B48`) |
| `0x702EF0` | With both of them gone,↓there's nobody left to↓play ①②. | `702B48` | buffer dumps f4835/f4950, shots en1 |
| `0x7039EC` | But say - why the sudden↓wish to become an insei? | `702B48` | buffer + shot f14900 (Hikaru's room, full route); marker `M7039EC` f7290 |

### The pro-exam block, Sai's farewell, and the arcs: stream-cursor warp

The campaign story printer walks its script through two ping-ponging RAM cursors,
`0x0202CBB8`/`0x0202CBD8` (pass-16's `0x0202CB0C` is a third, scene-control thread).
A say record is opcode `0x54000000` at `slot-4` + the string slot; poking BOTH cursors
to `0x08000000+slot-4` during the opening outer stall (f4950-5100 of
`campaign_story.txt`) arms that record and the f5084 A press prints it into the live
blue bubble. One line per run; after the record the stream's own `FA000108` call jumps
the printer to the scene's continuation, which is why one poke gives one line (plus,
for records chained before the call, the adjacent slots print too - also attributed).

Proven poked lines (layout-buffer text = the shipped EN row of that exact slot, marker
run prints `M<slot>` at the same frames; shots in `work/campaign/en6|mk5/<slot>/`):

| stream | slot(s) proven | EN line as rendered (frame) | marker |
|---|---|---|---|
| `712190` day 1 | `0x712190` | Well, here we go!↓We finally made it! (f5150 shot, f5250 buffer) | `M712190` |
| `712190` | `0x7122E4` | Th-the bearded guy is↓taking the pro exam↓too!? I mean, he's↓an old geezer! (4 rows, f5250) | `M7122E4` |
| `712190` | `0x7129B0` | That's right, he isn't↓insei either, so he↓started in the qualifier! (f5250) | `M7129B0` |
| `714128` day 2 | `0x7143CC` | The exam has only just↓begun. Let's do our↓best today too! Gwahahaha! (f5250) | `M7143CC` |
| `714128` | `0x714C5C` | That was too much to ask.↓I am sorry.↓Well then, ①. (f5250) | `M714C5C` |
| `715E10` day 3 | `0x716FD4` | I see. Do your best, ①.↓With the strength you↓have now, you'll do↓just fine. (f5250) | `M716FD4` |
| `715E10` | `0x716F0C` | So ① enters the finals↓at last, too. (f5250 buffer) | `M716F0C` |
| `7246A8` Sai's farewell | `0x724A68` | A thousand years, two↓thousand, pile up↓this way... (f5250 shot) | chain `M724A88` |
| `7246A8` | `0x724A88` | The long road leading↓to the Move of the↓Gods. (f5450) | `M724A88` |
| `7246A8` | `0x7246B8` | Hikaru!↓①② are here! (f5250) | `M7246B8` |
| `72EA24` **arc** | `0x73AB4C` | Here we go, ①. (f5250) | `M73AB4C` |
| `72EA24` **arc** | `0x732BF4` | ＜the last of the pass↓　 　slots are settled!＞ (caption bubble, centered, f5250) | `M732BF4` |
| `748CB8` **arc** | `0x74AC44` | What brings you on a↓day like this? The pro↓exam finals are on -↓you got this far? (f5250) | chain `M74AC64` |
| `748CB8` **arc** | `0x74AC64` | ...Hmph.↓I've been watching↓your record closely. (f5450) | `M74AC64` |
| `748CB8` **arc** | `0x753808` | Don't be scared - come↓here. (f5250) | `M753808` |
| `748CB8` **arc** | `0x753820` | I'll treat you to↓whatever you like. (f5450) | `M753820` |

That is 20 proven lines over 7 streams (`702B48`, `712190`, `714128`, `715E10`,
`7246A8`, `72EA24`, `748CB8`) - and pass-30's headline changes: `72EA24`/`748CB8` are
**no longer unrendered**; their shipped English renders cleanly in the story bubble.
(The rest of their 3,500+ rows still sit behind real campaign progression.)

### Wrap / box-fit verdict (measured off the shots, `work/campaign/measure2.py`)

The campaign story bubble is the blue 210-px body (x18-227, white border, tail up)
growing to 4 rows (body y~112-157); inner text area x27-222, ~195 px usable. White
text on blue (pass-30's measure.py assumes dark-on-light, hence the new probe).
ASCII advance **5.9 px/glyph** - same as the survival bubbles (a full-width glyph ~12.4 px,
so the ~33-cell real capacity comfortably clears the 26-cell English budget).

| line (longest rendered) | px | right margin to border |
|---|---|---|
| `0x716FD4` "I see. Do your best, ①." (21 ASCII + 3 CJK name cells) | 162 | 27 px |
| `0x714C5C` "That was too much to ask." | 144 | 45 px |
| `0x7143CC` "best today too! Gwahahaha!" segment | 137 | 54 px |
| `0x732BF4` caption "<the last of the pass" | 124 | centered, 60 px |

**Clip/overflow flag list: empty.** Every proven line renders inside the box with the
smallest measured right margin 27 px; wrapping is word-aware at the shipped `↓`
segments (e.g. `Th-the bearded guy is / taking the pro exam / tool!? I mean, he's /
an old geezer!` - no mid-word break); no mojibake, `!?` `?` `'` `＜＞` `...` all
render. `①②` are the engine's own name tokens (present in the JP script strings
themselves): `①` = the saved player name (correctly expanded by this pass - default
`コナミ`, `ABC` after a name-field poke), `②` = the gender honorific pool string
(`0x6880AC/0x6880B0/0x687428/0x68742C`); its EN `" kun"`/`" san"` renders as a broken
tile because the story printer's `②` expander mispacks half-width bytes - mechanism
and evidence in `docs/re/ramwp.md` (pass-34 follow-up), slot fix owned elsewhere.

### Attribution without plates (the campaign difference)

The campaign story bubble has **no speaker plate**: `0x0202FFB8` (the survival
STAGE-panel layout buffer) stays empty through every campaign dialogue dump
(f4950/f14900), and no shot shows a name box. Speaker identity = bubble color +
scene sprites; the stream's `(0x10, 0x0875Cxxx)` actor pairs in each say record
drive who is on screen. So attribution here is the two channels above (layout
buffer + `M<slot>` marker), exactly pass-30's pattern minus the plate.

### Progression, honestly

- First campaign STORY beat (science room): reached **pure cold, no poke, no match**.
- Everything deeper (pro-exam days, farewell, arcs) was rendered via the documented
  stream-cursor warp in the science-room scene context: it proves the TEXT surface of
  those streams, not that the campaign can reach them in one A-mash. Natural
  progression boundary is still pass-14's: the A-mash stops at the tutorial board
  (f25140) which wants real lesson moves; league/qualifier games would need HINT-driven
  play. No GO win/loss was needed for any proof in this pass.

### Gotchas

- Poke timing is everything: the cursor slots are re-read only at script-call stalls.
  A poke every ~25 frames *destroys* the opening stall (tried it - nothing lands);
  one poke in the f4950-5100 window lands on the f5084 press. The lesson Q&A engine
  (~f9050+ in poked runs) uses other cursors entirely - story pokes there are silent.
- The marker build types `M<slot>` much faster than English, so at the same frame the
  marker chain sits 1-2 records ahead of the EN chain; pair by slot/text, not frame.
- `mgba_run.py --shot` is ONE comma list - repeating the flag keeps only the last.
- Blue-bubble measurement needs white-on-dark ink detection (pass-30's `measure.py`
  reads the whole interior as ink on the blue bubbles).

### Scratch

`work/campaign/`: `layrun.py` (poke/dump/report harness), `measure2.py` (blue-bubble
fit), `mark_slots.tsv` + `mark.gba` (3,464 `M<slot>` rows), `en1`/`poke1-3` (early
window finds), `en4/en5` + `mk4` (paired channel dumps), `en6`/`mk5` (per-slot shots),
`ram_f4950.bin`/`ram_f14900.bin` (cold dumps).
