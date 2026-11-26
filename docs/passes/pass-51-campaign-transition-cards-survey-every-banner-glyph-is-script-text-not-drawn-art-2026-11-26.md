## Pass 51 - campaign transition cards survey: every banner glyph is script text, not drawn art (2026-11-26)

> **Superseded by pass 52.** The "script text" verdict below is wrong: the named slots are dialogue
> bubbles and the cards are drawn BG-plate strip art. See `pass-52-…drawn-bg-plate-signage…`.
### Scope
Playtest bug 5, SURVEY ONLY (no paints, no stages). Walked the opening-chapter scene chain of
`tools/routes/campaign_tutorial.txt` on the shipped EN build (post e06 paging, sha `8278fdd3`),
shooting densely at scene changes (90 shots across f2600-f25300; frames where consecutive shots
differed by >10k px = the transition windows), and checked the pass-34 cursor-warp beats
(`docs/re/ramwp.md`, story cursors `0x0202CBB8`/`0x0202CBD8`). Shots: `work/gfx/p51/tr/`,
`tr2/`, `tr3/`; montages `m_campstart.png`, `m_trans2.png`, `m_dusk.png`, `m_tutorin.png`.

### The transition table
| beat | frame (shot) | what shows | gloss | carrier (evidence) | class |
|---|---|---|---|---|---|
| Campaign entry | f2920 `tr2/..._f002920.png` | キャンペーン (top-left over the blue grid card; New Game + HIKARU no GO 2 already EN) | CAMPAIGN | script text label, SJIS at `0x809EC` (menu label family) | functional - copy `CAMPAIGN` (text staging, not gfx) |
| scene card: science room | f3000-f3100 `tr2/..._f003000.png`, `m_campstart.png` | 葉瀬中 理科室 in the bottom banner strip | HAYASE JUNIOR HIGH SCIENCE ROOM | script strings: 葉瀬中 `0x73FAFC`, 理科室 `0x705D64`/`0x722D26` (inline story-stream slots, printed over the banner graphic) | functional - copy proposal `HAYASE JH - SCIENCE ROOM` |
| scene card: Hikaru's room | f13050 `tr2/..._f013050.png`, `m_trans2.png` | ヒカルの部屋 in the same banner strip | HIKARU'S ROOM | script slot `0x6D7217`/`0x724025` | functional - copy `HIKARU'S ROOM` |
| dusk beat | f8400 `m_dusk.png` | no card - the classmates walk into the same room, banner not re-shown | - | - | no work |
| Sai arrives | f13800-f13950 | fade, no banner | - | - | no work |
| tutorial board entry | f18450-f18750 `m_tutorin.png` | fade to the goban; NO location banner | - | - | no work |
| lesson label box | f20000+ `tr/..._f020000.png` | `1-1 / What is Go` - already EN | - | title table `0x750B50`->pool `0x7509A5` (pass-attributed, staged) | done |
| lesson Q&A / purple bubbles | f20200-f25300 | EN commentary, tails are mid-print (e06 pages, e.g. `Go rules, one by one.` completes at f21200) | - | same story streams | done |
| poked day/arc beats (pass 34) | `tools/routes/campaign_story.txt` pokes | printed inside the blue bubble - text slots, not cards | day 1/2/3, arcs | stream slots `0x712190`/`0x714128`/`0x715E10`/`0x72EA24`/`0x748CB8` | text staging, not gfx |

### Verdict
There is NO drawn-Japanese transition card in the atlas/plate/blob families - the banner glyphs
are the engine's own script printer pulling inline-stream slots (`docs/re/text.md` Phase-4
remainder), the same carrier as the story dialogue. What stays Japanese (キャンペーン, the two
location names, the day/arc stream lines) is a TEXT-staging gap, outside gfx's plate/blob tooling;
ruling 11 (keep decorative JP) never even applies because every survivor is a functional label.
If the coordinator stages them, expect the battery to move only on a NEW route (campaign entry
f2920 + the f3000/f13050 banner beats are not rows of `tools/qa_baseline.tsv` today); the banner
bbox is the bottom strip (~x[0,240) y[118,136]) - measure at stage time, and the slots sit in
near-zero-headroom pools (`docs/re/text.md`: story pool 0 gap bytes) so EN copies must fit the
JP slot lengths.

### Flagged for coordinator eyes
`work/gfx/p51/tr2/Hikaru_no_Go_2__English__gba_f002920.png` (campaign label), `..._f003000.png`
(science-room banner), `..._f013050.png` (Hikaru's-room banner), `work/gfx/p51/m_dusk.png`
(negative: dusk re-entry), `work/gfx/p51/tr/Hikaru_no_Go_2__English__gba_f020000.png`
(lesson box already EN).
