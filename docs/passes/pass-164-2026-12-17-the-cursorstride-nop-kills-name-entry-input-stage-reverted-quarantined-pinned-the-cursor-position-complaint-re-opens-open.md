## Pass 164 (2026-12-17): the cursorstride NOP kills name-entry input - stage reverted, quarantined, pinned; the cursor-position complaint re-opens OPEN

## What happened
Round 8's bug 1 ("the yellow flashing cursor is not at the place the next character
appears") was patched as "pass 163" with `patches/code_cursorstride.tsv`: a 2-byte NOP
of `lsls r1, r1, #1` at 0x37106 (the `<<1` in the cursor-x writer at 0x370FC), turning
the circle's x stride from 130+14n into 130+7n so the circle tracks the narrow glyph
slots (pass 155's 7 px pitch). No pass doc was ever written for that patch; its record
lives in the TSV header and this entry.

This session proved the patch kills name-entry keyboard input outright on the proof
harness. Perfect correlation across 12+ runs:

| build | route | result |
|---|---|---|
| full (cursorstride in) | name_entry_type | count byte 0x0202A9C0 stays 0; row/col never move; no glyphs |
| full | up3 / up4 / up5 / a-only / delayed / late press variants | all dead |
| cs-removed (pair bisect: every other stage kept) | same routes | types: count 3 by f1300, glyphs in pill |
| base + stages minus cursorstride | name_entry_type_late | types (count 5 by f1350, row 4 col 4) |

The two builds differ by exactly 2 bytes (0x37106-0x37107: `49 00` vs `00 bf`). The
mechanism is still unexplained: the NOP is alignment-safe, sets no observable register
difference at n=0 (x=130 both ways), and `bl 0x310`-tail flags analysis found no
consumer of the lsls flags. The press path (0x370FC group, called on press events) is
the only behavioral difference, so the kill is real and not a harness artifact - the
same code runs on hardware. Shipping it would ship a dead name-entry keyboard.

## What was done
1. `build.py`: stage removed from GFX_STAGES (list now ends at `patches/code_namepitch.tsv`).
2. `patches/code_cursorstride.tsv` -> `docs/re/rejected/code_cursorstride.tsv` with a
   REJECTED header (quarantine convention: rejected patches keep their bytes + the
   evidence; never re-added without a live-typing proof).
3. `tests/test_name_cursorstride.py` rewritten as the revert pin (4 tests): no active
   stage list entry, no active stage writes 0x37106, the staged ROM still carries the
   doubling, the rejected TSV exists marked. The old test pinned the patch itself.
4. Rebuild + proof on the reverted build: `tools/routes/name_entry_type_late.txt`
   (new route file; header documents the late keyboard-activation moment - presses
   before phase settle are ignored, measured ~f1200-1290 on this build) types 6 glyphs
   at narrow fused pitch, count 5 by f1350, ring on the keyboard moves (shots
   `work/qa/cursorstride/revert/...f001350.png`: six narrow glyph marks in the pill,
   green circle at the pill's right edge).
5. Suite: the 4 cursorstride tests + bounds + narrow-pitch + stage-shape = 14 passed.

## What stays OPEN (user complaint re-opened, with the measured facts)
The cursor-position complaint is real and now provable on a live-typing build:
- producer/circle x writer at 0x370FC: x = 130 + 14n (the `<<1` is wide-era pitch).
- glyph slots step +7 px (narrow pitch, pass 155; queue cave re-lays remapped records
  at base + i*7, pass 154).
- so from n=1 the circle sits 7n px right of the slot the next glyph appears in; at
  n=6 (f1350 shot) the circle is at the pill's right edge while the next slot is mid-pill.
- the ring/keyboard cursor is a separate producer and is not involved.

Candidate fix shapes (none attempted yet; each needs a live-typing proof):
a. consumer-side: the circle is drawn by the art object from the cursor record's x byte;
   patch the consumer (sub/add/shift trio) to draw at 130+7n - the pass-154-style cave,
   but for the circle record instead of the glyph queue. Needs the consumer pinned first.
b. producer-side at a site that does not touch the press path: 0x37106 itself is
   proven input-killing when NOPped; any rewrite of the lsls/subs/adds chain must keep
   the press-handler's flag/register expectations intact - unexplained kill means
   unknown expectations, so this side is high-risk without a mechanism.
c. accept 130+14n and re-center/re-stride the slots instead (moves every glyph; the
   pill width and the 6-cap both move - worse).

Preference: (a), gated on pinning the circle's consumer (record slot -> art script).

## Harness notes paid for this pass
- `tools/shared/tools/ramwp.py` write-watchpoints are corrupted in this environment:
  the dump prints only 0x69 (a constant) at the watched address while the byte moves.
  Read-side watchpoints still fire (pass 161 used them). Until fixed, count/row/col/
  name are read from `--ramdump` frames instead (byte offsets 0x2A9C0 / 0x2A9C6 /
  0x2A9C7 / 0x2A9AE.. in the wram dump).
- Keyboard activation on the English build is late (~f1200-1290); routes that type must
  schedule presses after it. `name_entry_type_late.txt` is the pinned recipe.