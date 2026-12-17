## Pass 161 (2026-12-17): the 0x6DEBBC attribution hunt - the read-watchpoint branch is blind to cart reads, and the twin table's context is beyond the frontier

## What happened
The OPEN bug from pass 159 (the problem-course feedback pair's second family,
`0x6DEBBC` "Correct." / `0x6DEBC8` "Incorrect.", stream `0x6DEAA0`, draws in a context
no route reaches) stayed the only open bug. This pass ran the ruling's two closure
branches and documented why neither can close it today, plus three new facts that
narrow the hunt. No ROM/text/stage change; docs + probe logs only.

## Facts pinned this pass
1. **The quiz feedback frame map still holds on the current build.**
   `mgba_run.py` on `build/Hikaru no Go 2 (English).gba` at f33692 (route
   `tools/routes/quiz_feedback.txt`, `--poke 800:0x0202A9A8:6`) shows the purple
   feedback bubble reading "Correct." with the red X on the chosen point - the
   pass-159 identification of the drawn pair as `0x6DF5CC`/`0x6DF60C` stands on the
   post-pass-160 build. Shot: `work/qa/attr/Hikaru_no_Go_2__English__gba_f033692.png`
   (untracked scratch).
2. **mGBA read watchpoints do not trap cart data reads.** The ruling's first closure
   branch ("read-watchpoint the two slot words on the feedback frames") is unusable
   for ROM slots: `tools/shared/tools/ramwp.py --type read --addr 0x086DF5CC` (the
   PROVEN-live slot) over f33000-33900 prints `0 hits`, as does the same watch on
   `0x086DEBBC`. Controls: `--type write --addr 0x0202FA78` fires at f777 (scene-init
   zeroing, `stm r0!,{r1}` at pc 00A4D4) and `--addr 0x0202FFB8` fires 4x (f777 x2,
   f33401 x2 at pc 040FB8 / 16ACB2) - the watchpoint machinery works on RAM, and is
   blind on the cart bus. Recorded as a negative result in `docs/re/ramwp.md`.
   Consequence: absence of a slot read is NOT evidence; A's silence on the quiz
   frames proves nothing about A.
3. **No literal reference exists to either family, so reference scans are neutral.**
   Byte scans of the JP cart find zero absolute u32 and zero 3-byte-offset references
   to the slots `0x086DEBBC/0x086DEBC8/0x086DF5CC/0x086DF60C`, to the stream bases
   `0x086DEAA0/0x086DF5CC`, or to the string offsets `0x086DE960/0x086DE96B/
   0x086DEBF0/0x086DEBFB` (the string offsets appear ONLY as the slot words themselves
   at `0x6DEBBC/0x6DEBC8/0x6DF5CC/0x6DF60C`). Both families are reached by computed
   addresses, so "no reference" cannot separate live B from A.
4. **The two families' table entries differ in shape, and the 0x63-tagged shape is
   not unique to A.** A's entries read `[ptr u32][0x11000000][0x63000000]` (stride 12
   at `0x6DEBBC`, `0x6DEBC8`); B's are say-records `[0x54000000 at slot-4][ptr]`. The
   same `[ptr][0x11000000][0x63000000]` shape also wraps `0x086D7351`
   ("予定が入って↓いません", rec slot `0x6D7B08` of live table stream `6D7774`), so the
   shape is a table-entry variant, not a dead-script marker. The campaign printer's
   cursor-warp recipe (say-record `0x54000000` at slot-4, `docs/re/ramwp.md`) cannot
   arm A's entries - its slot-4 word is `0x63000000` - so the warp path to A's strings
   on-screen is closed.
5. **A's table neighbors are match banter, and the only reachable feedback surface is
   B's.** A's six other slots are pre/post-match lines ("Shall we play?", "Losing does
   not↓mean you fail.", "I only want to↓see your strength.", "Don't be so↓stiff, will
   you?", "Yes, that was↓well played.", "Let's call it here.") - opponent-conversation
   text, i.e. a match-context table; the league/qualifier match play that would walk
   it is exactly the frontier pass 34 left open (HINT-driven go play; the A-mash stops
   at the tutorial board f25140 wanting real lesson moves). B's table is the
   problem-course stream, proven drawn. A's wrong-side string "Incorrect." is unique in
   the EN corpus (only `0x6DEBC8`), so it is the on-screen signature to look for if
   the frontier ever opens.

## Disposition
The bug stays OPEN under "VRAM is not a test": neither closure branch is executable
today (watchpoints blind to cart reads; context beyond the frontier; warp grammar
mismatched). Mitigation recorded: both A strings are corpus members, so the pass-119
rewrap width gate already guarantees they fit their printer's line model if any future
context draws them; and A's JP text is a byte-duplicate of B's proven strings, so the
translation content is not novel. Next lever when the frontier opens: walk the league
match conversation (HINT-driven play) and vision-read the wrong side - "Incorrect."
vs "Wrong." is the discriminator.

## Checks
- Probe logs: `work/wp_a.log`, `work/wp_b.log`, `work/wp_ffb8.log` (untracked scratch).
- No build; no battery; no test change (docs-only pass).