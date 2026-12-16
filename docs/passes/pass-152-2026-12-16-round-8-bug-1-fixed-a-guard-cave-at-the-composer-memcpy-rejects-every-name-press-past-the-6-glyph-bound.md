## Pass 152 (2026-12-16): round-8 bug 1 fixed - a guard cave at the composer memcpy rejects every name press past the 6-glyph bound

## What the user reported
Round-8 report, bug 1: the name-entry panel allows one more character to be entered than
actually gets recorded. Type six glyphs and the pill shows them, but a seventh press still
lands a glyph in the buffer while the recorded length stays six - so the typed run, the
pill and the registered name disagree. (The pass-124 residual "clipped 7th glyph flashes
press-7" is the same family: the write index is not clamped to the counter ceiling.)

## Root cause: the composer writes before it bounds-checks
The mode-2 (alnum) composer - the name-entry input mode locked in by
`code_kbddefault` / `code_kanaoff` - writes the pressed glyph FIRST, then increments,
bounds-checks and clamps (disasm `0x36FC0-0x37070`, the pass-121 pins):
- write: `bl memcpy` (`0xa460`) at `0x37004` copies the glyph to
  `dst = base + 6 + counter*2`, where `counter = scene+0x18` is the PRE-increment slot
  index (`base = 0x0202A9A8`);
- then `0x37008..0x3705a` increments the counter and clamps it to the bound (6, set by
  `code_namedouble`).

With bound 6, presses 1-6 fill slots 0-5 (`base+6..base+0x11`) and the counter ends at 6.
Press 7: the counter is still 6 at the write, so the glyph lands at
`base+6+12 = base+0x12` = the NUL slot, clobbering the terminator; only AFTER the write
does the clamp snap the counter back to 6. The NUL-driven display therefore reads the
seventh glyph (the pill shows it) while the recorded length stays 6.

## Fix: a guard cave intercepts the memcpy
`patches/code_nameguard.tsv` (build stage 37) intercepts the `0x37004` `bl memcpy` with a
guard cave at `0x0816AD40`:

```
ldrb r3, [r6, #0x18]   ; pre-increment counter
cmp    r3, #6          ; the bound - MUST stay equal to code_namedouble's bound
bge    skip            ; already full -> do not copy
push   {lr}
bl     0xa460          ; the original memcpy
pop    {pc}
skip:  bx lr
```

The increment+clamp path is untouched and still runs, so the counter still clamps to 6;
only the glyph copy is skipped, making presses 7+ no-ops. Register contract: `r0/r1/r2`
(dst/src/n) are set by the composer before `0x37004` and pass straight through; `r3` is
dead there (last used `0x36FFA`) and memcpy would clobber it anyway; `r6` (scene base) is
callee-saved and survives the memcpy, as the original `0x37008 ldrb r0,[r6,#0x18]` already
relies on. Stack stays balanced (`push {lr}`/`pop {pc}` around the call, bare `bx lr` on
the skip path). Cave placement: `0x16AD40` sits in the pass-145-verified 0-ref run
`0x16AC85..0x16AE12`, `0x70` B past the `code_queuehook` cave; the BL range from `0x37004`
is ~1.26 MB (< 2 MB). Every halfword was decoded with capstone and its old bytes matched
the base ROM.

## On-screen proof (built ROM, mgba_run)
`tools/routes/name_entry_7press.txt` types 8 composer presses against the bound-6 buffer
and dumps the name buffer + a shot at the settled frame (f1440):
- counter (`scene+0x18`) = 6;
- all 6 input slots (`base+6..base+0x11`) hold the typed glyph (the route presses the same
  capsule six times - the cursor never moves - so the run is one repeated glyph);
- the NUL terminator (`base+0x12`) is intact (`0x00`) - without the guard, press 7 would
  have written the glyph there;
- presses 7-8 are no-ops. Shot: the pill shows exactly the six typed glyphs. The guard
  bytes are present in the built ROM at `0x16AD40`.

## State at pass end
`patches/code_nameguard.tsv` added + wired into `build.py` `GFX_STAGES` (stage 37);
`tools/routes/name_entry_7press.txt` added; text-index `e12` row added + md view
regenerated. `tools/check.py` green (546 passed / 12 skipped). Round-8 bug 2 (the name
still renders at DOUBLE pitch - glyphs narrow (pass 150) but the advance is 14 px vs body
7; pitch writers unpinned, passes 126B/128/129) is STILL OPEN and is the next name-work
item. Not released: BPS + GitHub wait for the user's go.