## Pass 36 - the story printer name-token expander now packs half-width pool text per byte (engine patch e04) (2026-11-26)

### Scope

Engine patch 3 (`patches/code_honorific.tsv`, e04 in `docs/re/engine-patches.md`): fix the
campaign/dialogue printer's `①`/`②` token expander so the English honorific pool strings
(`" kun"`/`" san"`, `text/EN/slots.tsv` rows 19-20 at `0x687428`/`0x68742C`) lay out per byte
instead of as one CJK-shaped cell. Pass 34 left this flagged as a slot-level defect; it is a code
defect. No ROM text, no graphics, no routes changed; proof on scratch ROMs (`work/honorific/`).

### The defect, decoded

The layout routine is `0x08040744`-`0x08040BA0` (r0 = printer object; records at `object+0x10` =
pass-30's buffer `0x0202FA78`). Found with a write-watchpoint on the broken record itself
(`tools/ramwp.py --addr 0x0202FB4C --from 4600 --frames 4900` on `campaign_story.txt`): the store is
`strh r1,[r6]` at `0x08040A9A`, reached from PC `0x08040A9E`.

Per record the loop classifies the glyph with `bl 0x08043280` (returns 1 iff the lead byte is SJIS:
`0x81`-`0x9F` or `0xE0`-`0xEF`), then takes the half-width path `0x08040ABC` (`strh` one byte,
`sb += 1`, x += width/2) or the wide path `0x08040A8E` (two `ldrb` combined as `(lead<<8)|trail`,
`sb += 2`, x += width). The circled-number token dispatch lives at `0x080409B4`: `cmp r0,#0x87`,
then the second byte `0x40`-`0x45` = `①`..`⑤`. Each handler repoints the loop's source pointer
(`[sp,#0x58]`) at the frame slot the expansion text was staged into (`① sp+0x00`, `② sp+0x0C`,
`③ 0x14`, `④ 0x1C`, `⑤ 0x24`), saves `sb+2` and sets the in-expansion flag - then:

- `③④⑤` branch back to the **loop head** `0x08040B28`, so the first expansion glyph is classified;
- `①` (`0x080409D4`) and `②` (`0x080409EE`) branch to the **wide writer** `0x08040A8E`, which
  consumes two expansion bytes into one record with no classification.

So every `①`/`②` expansion begins with a forced wide cell. CJK expansions survive by luck
(`くん` -> `82AD 82F1` is the real pair); half-width ones do not: `" kun"` -> `0x206B` (" k", 12-px
advance, no tile -> the "Ξ" of pass 34) then `u`, `n`, and the whole line shifts 6 px (that shift
also left the stray `w` at the end of the third bubble line at f4720). Pass 34's "`①` ABC is clean"
is corrected: an ASCII name breaks identically (`ABC` -> `0x4142` + `C`, `Konami` -> `0x4B6F` +
`nami`). The forced path also skips the wrap/advance accounting at `0x08040936`-`0x08040976`.

The menu printer is untouched by any of this: the name-confirm string is `%s%s` (`0x0803681C`) with
the name and the honorific already concatenated, so the token branch is never entered - which is
exactly why the same pool string looked fine there.

### The patch

Two length-preserving 2-byte branch retargets - `①` and `②` do what `③④⑤` already ship:

| file | old | new | effect |
|---|---|---|---|
| `0x409D4` | `5be0` `b #0x40a8e` | `a8e0` `b #0x40b28` | `①` expansion re-enters the loop head |
| `0x409EE` | `4ee0` `b #0x40a8e` | `9be0` `b #0x40b28` | `②` expansion re-enters the loop head |

Wired as the 15th stage row in `build.py GFX_STAGES` (drift-asserted, write-range audited);
catalogue row `e04` in `docs/text-index.tsv`. Known limit: an *empty* `①`/`②` expansion now ends
the line instead of emitting one garbage record - the behaviour `③④⑤` already ship, and no name or
honorific this game produces is empty.

### Side-effect scan

- Token dispatch is single-copy: `cmp r0,#0x87` occurs once in code (`0x0409B8`); every other hit of
  that byte pair is tile/palette data. No second copy of the expander to fix.
- The routine has one direct call site, `0x0804324C`, inside the printer dispatcher `0x08043234`
  (object kind 1/3 -> `0x08040744`, other kind -> `0x08040DF0`); that dispatcher has six call sites
  in two dialogue-object handler families: `0x3B756`, `0x3B766`, `0x3FE60`, `0x3FE72`, `0x3FEE8`,
  `0x3FF24`. No pointer literal names the routine (`0x08040744/45` appear nowhere), so that is the
  whole reach-set.
- The sibling layout routines (`0x0804071C`, `0x08040DF0`, `0x080432A4`, `0x08043380`) have no `0x87`
  dispatch at all - they never expand `①`..`⑤`, so they cannot change.
- Only strings carrying the tokens can differ: 32 of the 213 extracted text TSVs, 521 `①` + 109 `②`
  occurrences (story/inline streams + in-match dialogue blocks). No other printer is affected.

### Proof (record grammar, not pixels first)

`work/honorific/layrec.py` prints the layout buffer as records (glyph + layout word + x advance).
All runs cold `tools/routes/campaign_story.txt`, dump f4950, on `work/honorific/before.gba`
(the shipped chain) vs `work/honorific/after.gba` (+ e04):

| run | `①②` records | reading |
|---|---|---|
| EN before | `8352 8369 837E` **`206B`** `0075 006E` (+12,+12,+6) | `play コナミΞun.` |
| EN after | `8352 8369 837E` `0020 006B 0075 006E` (all +6) | `play コナミ kun.` |
| EN, `①` poked to `Konami` (`0x0201B750`/`0x02021154`/`0x0202A9C0`) | before **`4B6F`** + `nami` + **`206B`** ; after `004B 006F 006E 0061 006D 0069 0020 006B 0075 006E` | `Konami kun.` per byte |
| EN with the pool rows reverted to JP くん/さん (`work/honorific/jppool.py`) | `8352 8369 837E 82AD 82F1` before == after | CJK pair path intact |
| JP base ROM + e04 (`work/honorific/jp_after.gba`) | `0x200`-byte layout window byte-identical at f4835/f4950/f5000/f5100/f5200/f5300 and on the poked `0x702EF0` line (f5250) | JP untouched |

Shots (`mgba_run.py`, crops in `work/honorific/`): EN f4950 `コナミΞun.` -> `コナミ kun.`;
campaign_story f4720 `both Mitani-kun and コナミΞun / came to the club w` -> `both Mitani-kun and
コナミ kun / came to the club` (stray glyph gone).

### Battery (cold A/B of the two bytes, `tools/patchdiff.py --patch e04=@patches/code_honorific.tsv`)

| screen (frame) | changed px |
|---|---|
| campaign_story f4720 | 106, bbox (126,130)-(192,154) - the bubble's `②` run, expected |
| confirm_dialog f950 / f1010 | 0 / 0 (menu printer never hits the token) |
| survival_game f5450 / f6250 | 0 / 0 (ladder name panel is a different printer) |
| rankrec f2450 | 0 |
| freeplay f2200 | 0 |
| menu f2100 | 0 |

Rebuilt shipped image `build/Hikaru no Go 2 (English).gba` sha1 `ab25831c…` (16 stages): the layout
buffer at f4950 reads the per-byte records, and the f4720/f4950 bubbles match the scratch shots.
`tools/smoke.py --smoke` ok. Gate: `tools/check.py` - the text-index contract needs the `e04`
catalogue row; `--found e04` is refused while another agent's un-catalogued stage is in
`GFX_STAGES`, recorded as soon as that lands (see Pass-log/peer notes).

### Gotchas

- The watchpoint had to sit on the **broken record's own address** (`0x0202FB4C`), not the buffer
  base: the layout loop stores each record separately, so a base-address watchpoint is drowned by
  the preceding ASCII run. The hit PC (`0x08040A9E`) plus its two preceding `ldrb` is the whole bug.
- `tools/blsites.py` finds nothing for `0x40744`: the entry the engine calls is at `0x4324C` inside a
  small kind-dispatcher, and a hand-rolled Thumb `bl` decode without sign extension reports phantom
  call sites. Use capstone on each `0xF000`-prefixed halfword pair (or `blsites.py`) to walk callers.
- Record grammar gotcha for readers: a u16 glyph whose lead byte is `0x00` is half-width, but the
  *cell width* is in the layout word's low byte - the mispacked records show a half-width glyph with
  a +12 advance, which is the signature to look for (`work/honorific/layrec.py` prints the advance).
- `tools/textindex.py --found` refuses *any* catalogue write while the catalogue disagrees with the
  shipped stages anywhere - an unrelated in-flight stage in `GFX_STAGES` blocks recording your own
  row (the same trap the hikaru pass-64 note warns about, from the other side).

### Scratch

`work/honorific/`: `before.gba`/`after.gba`/`jp_after.gba`/`jppool_{before,after}.gba` (A/B
scratches), `layrec.py` (record-grammar reader), `stage.py` (apply stage TSVs to any ROM),
`jppool.py` (revert the EN honorific pool rows to JP on a scratch), `scan.py`/`bounds.py` (token
dispatch + routine bounds probes), `*_f*.bin` layout dumps, `batt/` (patchdiff battery rows and the
f4720 crops), `bubble_{before,after}_f4950.png` (the readable pair).
