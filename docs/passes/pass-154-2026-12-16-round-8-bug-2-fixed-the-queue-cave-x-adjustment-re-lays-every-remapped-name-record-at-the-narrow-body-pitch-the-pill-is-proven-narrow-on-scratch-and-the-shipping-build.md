## Pass 154 (2026-12-16): round-8 bug 2 fixed - the queue cave X-adjustment re-lays every remapped name record at the narrow body pitch; the pill is proven narrow on scratch and the shipping build

Fixes Round-8 bug 2 (user report: the name renders at "double the width of the rest of the
text"). Pass 153 pinned the root cause: the shipped queue-hook cave remaps the record's code16
to the narrow ASCII carrier but NEVER writes the X byte, so the producer's wide 14 px advance
survives the remap - narrow glyphs at double spacing. This pass lands the fix that pass 153
gated behind a scratch proof: an X-adjustment inside the queue cave that re-lays every remapped
record at the body's narrow pitch.

## The fix: X-adjustment inside the queue cave

`tools/queue_hook.py` `CAVE_CODE` - after the code16 walk remaps a record to its ASCII code, a
few instructions recompute that record's X byte and store it back:

```
lsrs r4, r5, #2    ; i = slot_offset / 4   (record index, stride 4)
lsls r1, r4, #3    ; i*8
subs r1, r1, r4    ; i*8 - i = i*7         (the body's narrow pitch)
adds r1, r1, r6    ; + base
strb r1, [r7, r5]  ; record i's X byte <- base + i*7
```

- `r6 = ldrb [r2+2]` is read once before the loop: record 0's producer X = the left anchor
  (pass-127: this run is left-anchored, no re-centering). `r7 = r2+2` = start of the X-byte
  span; each record's X byte lives at `[r7 + slot_offset]`.
- Table-gated: the `strb` sits inside the match branch, so only records the code walk actually
  remapped get re-laid. Body/keyboard text (a different queue) and non-remapped (kana) records
  keep the producer's X - zero effect outside the name. This gating is the pass-141 safety
  property by construction: a sentinel-only (no-op) table remaps nothing, so nothing is re-laid.
- Thumb-1 only, inside the existing `push {r4-r7,lr}` / `pop {r4-r7,pc}`; `verify_cave()`'s
  capstone guard still rejects v6T2/v7 forms. r4 is free once `strh` has consumed the ASCII
  code; r1 is unused by the walk.
- `patches/code_queuehook.tsv` regenerated from the new cave (the stage-row gate reads the built
  ROM; `build.py` was run from this tree before commit).

The two open legs that gated shipping in pass 153, both resolved by the proof:

1. READ-BACK - the measure (`0x40D00`) / render (`0x411E0`) passes CONSUME the record's X byte;
   they do not recompute x from the code's width. The cave rewrite lands: the queue's X stride
   goes 14 -> 7 px (measured below). Had measure been overwriting X after the producer, the
   rewrite would have been a no-op and the stride would have stayed 14.
2. CENTERING - the run is left-anchored (pass-127): base = record 0's producer X = 131 (0x83).
   Narrowing the advance to 7 px keeps rec0 pinned at 131; no re-centering term is needed. The
   fix dump's X values are 131/138/145/152/159/166 - rec0 unchanged, the rest pulled in.

## Proof (byte-level + on-screen)

Queue `0x0202FFB8` (records stride 4, X byte at +2), WRAM dumped at f1500 of `name_entry_type`
(the route types six `W`s, so all six code16 = `0x0057`, the narrow carrier - pass 150's remap):

- BASE (v0.8.1): X = 131/145/159/173/187/201 -> stride **14** (the producer's wide pitch).
  Narrow code, wide advance = bug 2, exactly as pinned.
- FIX (this build): X = 131/138/145/152/159/166 -> stride **7**, i.e. `X_i = 131 + i*7`.
  Dumps: `work/qa/namebug2/{base,fix}_wram1500.bin`; scratch ROM `work/gfx/p154/scratch.gba`.
- On-screen: the shipping build's `name_entry_type` f1500 pill renders the six glyphs fused at
  the narrow pitch - `work/qa/mgba/Hikaru_no_Go_2__English__gba_f001500.png` - against the
  v0.8.1 baseline's stretched `W W W W W W` (`work/qa/namebug2/Hikaru_no_Go_2__English__gba_f001500.png`);
  side-by-side `work/qa/namebug2/pill_compare.png`. Boot clean (`HIKARUNOGO2`).

The byte comparison is the tightest evidence: the code16 are IDENTICAL (`0x0057`) in base and
fix - pass 150 already fixed the ART - and only the X advance changed (14 -> 7). That isolates
this pass's change to the pitch writer and confirms nothing else in the record moved.

## Scope: composer queue (pill + cursor measure) - layout/dialog is a separate producer

The cave rides the composer object's queue (`0x0202FFB8` = printer `0x0202F030 + 0xF88`) at the
producer dispatcher `0x08043254` - the name-entry pill and the cursor-pitch measure window. The
layout/blit surface (dialog/bubble) is a DIFFERENT producer instance sharing the record shape
(pass 153 measured its records stepping 12 vs 6 px); its pitch writer stays unpinned (pass
128/129) and is not touched by this cave. This pass proves the composer queue (pill). A
non-composer surface that still shows the doubled advance needs its own pin + X-adjustment -
that is the next name-work item.

## State at end of pass

- `tools/queue_hook.py`: X-adjustment inside `CAVE_CODE` (+ docstring/register comments).
- `patches/code_queuehook.tsv`: regenerated from the new cave.
- Docs: this entry; `docs/status.md` Resume + Open bugs (bug 2 -> fixed on the composer queue);
  `docs/re/name-entry-doubling.md` §21 (fix landed, both legs resolved, byte-level proof).
- Round-8 bug 1 (pass 152, the entry bound guard) is unchanged. v0.8.1 release state is
  unchanged; the BPS + GitHub release await the user's go.
- Suite: `tools/check.py` green under WSL. NOTE: the two mGBA-subprocess tests
  (`test_mgba_state`, `test_mgba_vramdump`) are WSL-only - the `mgba` bindings under
  `tools/mgba-build/python/` are a Linux build - so a native-Windows `check.py` run misreports
  them as `FileNotFoundError` (the crashed `mgba_run.py` still exits 0). The pre-commit hook
  already resolves `wsl python3` for exactly this reason; run the gate under WSL.