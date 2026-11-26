## Pass 52 - the campaign transition banners are drawn BG-plate signage, not inline script text (2026-11-26)

### Scope
Playtest bug 5, follow-up to pass 51. The pass-51 survey concluded every campaign banner glyph
(キャンペーン at the mode-entry card, 葉瀬中 理科室 and ヒカルの部屋 in the scene cards) was the
story printer pulling inline say-stream slots, and named slots `0x73FAFC`/`0x705D64`/`0x722D26`
(science room), `0x6D7217`/`0x724025` (Hikaru's room) and the SJIS string `0x809EC` + label slot
`0x0E9D8` (campaign). This pass set out to stage drift-asserted EN copies into those slots and prove
them on a scratch ROM. The staging premise is false: none of those addresses carries a banner, and the
three banners are baked tile art. No banner text slots exist to fit, so no copy ships.

### What pass 51 actually named (every slot resolves to a dialogue bubble, never a banner)
| pass-51 "slot" | real owner (`textex` row / ROM string) | on screen |
|---|---|---|
| `0x73FAFC` (葉瀬中) | offset **inside** `0x73FAEE` `コイツはな！↓葉瀬中時代に、塔矢アキラに勝った…` (slot `0x73FF60`, Ochi-match dialogue) | a spoken line, not the scene card |
| `0x705D64`, `0x722D26` (理科室) | offsets **inside** `0x705D46` `…部室だって↓理科室だし。` and `0x722D08` `…学校の理科室で打ってた…` | spoken lines |
| `0x6D7217`, `0x724025` (ヒカルの部屋) | offsets **inside** `0x6D7217` `ヒカルの部屋へ↓行きます` (slot `0x6D7B5C`) and `0x724003` `…とりあえずヒカルの部屋へどうぞ。` | spoken lines |
| SJIS `0x809EC` キャンペーン (slot `0x0E9D8`) | the only キャンペーン string in the ROM, owned by `text/00E9D8.tsv` | a menu label; **not** the f2920 card |

The scene-card glyphs and these substrings merely *look* identical: the cards are drawn with the same
shipped font, so the survey matched the dialogue substrings by eye.

### Proof the banners are drawn, not text (scratch ROM, `campaign_tutorial.txt`, no build/ touched)
- **The kanji has no source.** A whole-ROM byte scan: cp932 `葉` (`0x9774`) appears **exactly once**,
  inside the `0x73FAEE` dialogue line; `理科` appears only inside the two dialogue lines above. A drawn
  glyph is the only way 葉瀬/理科 can paint a card with no second SJIS copy anywhere.
- **Repointing the named slots changes nothing on the card.** `tools/textins.py` repoint of the only
  キャンペーン slot `0x0E9D8` -> `CAMPAIGN` leaves the f2920 top-left card JP (`work/banners/cmp/`,
  f2920); repoint of `0x6D7B5C` -> `HIKARU ROOM TEST` leaves the f8800 ヒカルの部屋 card JP
  (`work/banners/pb3_montage.png`). (The repoints themselves land fine - `0x0E9D8 -> 0xFB4488`,
  `0x6D7B5C -> 0xFB4488` - they just drive a different surface, not the card.)
- **Cards never touch the story-printer path.** The bubble text is laid out in `0x0202FA78` (verified:
  `こんにちは` present at f4720), but at the card frames f2920/f3060 the whole WRAM has no `葉`/`理科`/
  `キャンペーン` bytes and `0x0202FA78` is all zero - the cards are not laid out by the printer.
- **PPU shape.** At f3060 `DISPCNT=0x1640` (BG2+BG3 enabled, a bottom-strip window at `0x50/0x52`);
  the card is BG tile graphics inside that window, the same family as the mode-entry title banners
  (graphics.md pass 23) - not the 4-byte layout records the story printer emits.

### Verdict / route
There is no inline-slot carrier to stage, hence no per-slot byte budget to compute - the survey's
"headroom ~0 B, EN must fit the JP slot length" concern never applies because the text never lives in a
slot. The three banners (f2920 キャンペーン card, f3000 葉瀬中 理科室, f13050 ヒカルの部屋) are drawn
white-on-black signage and must be English via the **gfx plate pipeline**, not text staging: `0x54`/`0x63`
stream repoints cannot touch them. Hand to the gfx redraw owner and treat as pass-23/33/35 title /
options / collection banners: pin the plates with `gfx_platemap.py --sweep` at f2920, f3060 and the
Hikaru-room entry (~f8800 on a no-save `campaign_tutorial.txt`; the cards are at the survey's f13050 on
a different route), then typeset CAMPAIGN / the school+room card and HIKARU'S ROOM into the plate bands.
Card bboxes from pass 51: the scene cards sit in the bottom strip (~x[0,240) y[118,136]); the campaign
label is top-left over the blue grid card.

### Copy note for the gfx pass (glossary-faithful, for when the plate is located)
- 葉瀬中 = **Haze** junior high (glossary.md Places: "Haze junior high"; game 1 v0.3 spells it Haze;
  *avoid* HAYASE / Haze Junior High capitalised mid-sentence). The pass-51 proposal `HAYASE JH` is
  not glossary-faithful.
- 理科室 = science room; ヒカルの部屋 = Hikaru's room (glossary.md: 進藤ヒカル = Shindou Hikaru, title
  character = Hikaru). Card copies (subject to the plate's pixel budget, which gfx will measure): the
  school card as a two-part line and HIKARU'S ROOM for the room card.

### Flagged for coordinator / gfx eyes
`work/banners/cmp/camp_gba_f002920.png` (repointed slot, card still JP),
`work/banners/pb3_montage.png` (f8800 ヒカルの部屋 card still JP with `0x6D7B5C` repointed),
and the JP source cards `work/gfx/p51/tr2/..._f003000.png`, `..._f013050.png`.
