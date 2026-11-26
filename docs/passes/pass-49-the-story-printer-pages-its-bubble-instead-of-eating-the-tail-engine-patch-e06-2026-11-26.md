## Pass 49 - the story printer pages its bubble instead of eating the tail (engine patch e06) (2026-11-26)
### Scope
Engine patch 4 (`patches/code_storypaging.tsv`, e06 in `docs/re/engine-patches.md`): the campaign/dialogue
printer stops laying out at 64 glyph records and drops the source pointer, so every EN say record longer
than 64 records silently loses its tail (306 inline rows, 2,400 records; `work/trunc/findings.txt`).
Now the bubble turns a page and keeps going. No ROM text, graphics or route changed; proof on the shipped
build, artifacts in `work/paging/`.
### The defect, decoded (TruncDiag's diagnosis, this pass implements the fix)
`0x08040744`-`0x08040BA0` lays out one say record into the record buffer at `object+0x10`
(`0x0202FA78`): 4-byte records, u16 glyph (half-width = the byte, CJK = lead<<8|trail) + u16
(x low, line high). The loop counter stops at 64 (`cmp r0,#0x3f` at `0x08040B36`) and the epilogue at
`0x08040B3C` (`movs r0,#0; mov sl,r0; strh r2,[r4]; add sp,#0x78; pop {r3,r4,r5}; mov sb,r3; pop {r1};
bx r1`) returns with the source pointer (`[sp,#0x54]`, byte offset `[sp,#0x5C]`) discarded: records 65+
were never drawn. The A-press branch of the printer object's state machine (`0x0804050E`, inside the
0x404c0 handler) is what tells the story stream to advance: it sets bit 1 of `object+0x144`, and the
story stream (`0x080431c4/0x08043218`) reads that bit at its own wait loops, consumes it, re-arms the
typewriter through `0x0804071c(obj,1)` and dispatches the next record.
### The patch (two hooks + 144-byte cave)
- Hook 1, the layout epilogue `0x08040B3C`: `ldr r3,=SCRATCH; bx r3` -> the cave stores
  `SCRATCH = {u32 printer object, u32 resume pointer}` and replays the original three instructions,
  then returns to `0x08040B44`. Resume pointer = `[sp,#0x54] + [sp,#0x5C]` (the token-expansion cursor,
  so a string cut *inside* a ①② name token resumes at the token, not mid-token) when the loop hit the cap
  (`[sp,#0x60] == 0x40`), else 0 - a completed say record never arms a page.
- Hook 2, the A-press branch `0x0804050E`: `ldr r3,=SCRATCH; bx r3` -> if a page is pending *for this
  object*, clear it, call the layout on the resume pointer and put the object back in its typing state
  (`object+0 = 3`) instead of setting bit 1: the bubble types page 2, and only the press that finds no
  pending page advances the story. A no-progress guard (the layout left the same resume pointer) clears
  the state so a bad page can never wedge the story.
- Scratch `0x0203C000` (8 bytes, EWRAM; zero across the frame dumps the trace took, session state only -
  the save data lives in backup RAM, and the pending slot is cleared by the press that consumes it).
- Cave: `0x080FFF00` (144 B: 56 + 88) - the ROM's last 4 KB, zero after the EN text tail (`0xFF1862`);
  the stage row's old bytes assert, so a text pass that grows past it fails the build instead of
  overwriting strings.
- Far calls are local `bl` veneers + `bx r3`: `blx r3` (Thumb BLX-register) faults on this core - the
  first cave version took the undefined-instruction exception (pc 0x000008/0x000000, lr 0xFFF052) and
  wedged the game.
The engine's own "waiting bubble" tip arrow (`object+0x148` bit 4 path) already draws the more-affordance,
so a pending page shows it for free - visible in the proof shots.
### Gates (shots in `work/paging/gates/`, read this pass)
1. cold natural over-cap line, `campaign_story.txt`: f4550 typing, f4700 page 1 complete
   ("Come to think of it, both Mitani-kun and コナミ-kun / came to the club") + arrow, f4790/f4850 page 2
   "with him." - the line reads complete (`m_cold_rline.png`).
2. cold natural room stretch, `campaign_tutorial.txt` f14700-f15550: every over-cap line turns its page
   (`m_cold_room.png`; f14700 page 1 + arrow, f14950 page 2 typing).
3. record-level: the trace shows page 1 = 64 records, then a 9-record page 2 for the poked R1-class line
   (`work/paging/trace.py`: f4722 `n=64/64`, after the press f4725 `n=0/9`).
5. the resume pointer is the *source* byte (works through ①② token expansion): poked renders of ten
   over-cap rows read `SCRATCH.resume` from a wram dump and decode the source string there - the exact
   captured tails, `work/paging/gates.py`:
   `0x703BF4 self too.` | `0x7122E4  geezer!` | `0x7129B0 r!` | `0x7143CC ha!` | `0x716FD4 o\u2193just fine!`
   | `0x724E34 of the Gods.` | `0x72DA2C d!` | `0x72ED18 !` | `0x74AC44 u go to the other side.` |
   `0x75AF18 e...` - the five bands of `work/trunc/overflow.tsv` (702B48, 712190, 714128, 715E10, 7246A8,
   729BA0, 72EA24, 748CB8, 754EC4) all hand the tail to the next page.
4. battery, cold A/B (`tools/patchdiff.py work/paging/noe06.gba --patch e06=@patches/code_storypaging.tsv`):
   confirm_dialog f950/f1010, survival_game f5450/f6250, freeplay f2200, menu f2100, rankrec f2450 =
   **0 px**; campaign_story f4720 (before the first page) 0 px, f5250/f6000 differ (paging shift);
   campaign_tutorial f17800/f20300/f25140 differ (the route's A cadence now spends presses on pages).
### Residuals
- Poked diagnostic renders need a wider shot window than the old one-line habit: page 2 of a 65-90 record
  line types ~30 frames after the page press, so the route's next press (148 f later) is already the
  following beat. A poked run shot at f5300/f5700 shows page 1 and then the *next* line - both correct,
  the page turn happened in between (gate 3 above reads the captured tail straight from the scratch).
- A page break is the record cap only, so it can land mid-word ("all ar" / "hard s"); the row budget
  (4 rows in the blue bubble) never binds, since 64 records at >= 2 cells each cannot exceed 4 x 32
  cells. Awkward breaks are a text-pass concern, as ruled.
- `cmp r0,#0x3f` is shared by every surface of this routine (blue bubble + purple analysis box): the
  purple box pages at its own cap too, and a purple page break may fall across its taller row budget.
