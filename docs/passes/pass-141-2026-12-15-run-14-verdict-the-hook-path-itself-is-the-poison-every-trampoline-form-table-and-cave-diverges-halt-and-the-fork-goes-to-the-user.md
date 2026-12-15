## Pass 141 (2026-12-15): run 14 verdict - the hook path itself is the poison - every trampoline form, table and cave diverges - halt - and the fork goes to the user

Run 14 executed the pass-140 bounded dispatch to its HALT condition. STEP 1
watchpoints ran (queue region, scene-record region, source buffer, glyph
band), STEP 2's cnt==0 guard fix (d00f0a3) was re-shot, and STEP 3's blank
bisect ran a four-variant trampoline-form ladder plus a cave-move
discriminator. Verdict: **PROOF NOT MET - the site is invalid on a fourth
ground: hook-path sensitivity.** The type-1 dispatch hook at 0x08043254
diverges from base for EVERY hooked variant regardless of trampoline form,
table contents, cave location or register transparency - including a fully
register-transparent tail-call trampoline and a zero-write no-op control.
The producer-queue remap site is dead; no scene-object RE was run (HALT
forbids it); the re-site / new narrow art / accept-wide fork goes to the
user. This entry + §9 addendum 13 + the status bullet land the findings;
the watchpoint logs and shots stay in work/nameremap/ (ignored tree) with
their load-bearing lines embedded below.

### STEP 1 watchpoint evidence (queue truth)

- **wpQ** (64 write watchpoints on the queue region 0x0202FA68, frames
  1016-1274, route `tools/routes/name_entry_type.txt`): base and full-remap
  show the IDENTICAL store-PC family - `0x00A4D4 stm r0!,{r1}` fill x64,
  `0x40696 strh r0,[r7,#4]` x30, `0x40A9E strh r1,[r6]` x21, `0x405F2
  strb r0,[r7,#8]` x5, `0x404F2 str r0,[r7]` x2, `0x404F4 strh r4,[r7,#4]`
  x2, `0x40B44` x1, `0x402CE str r0,[r7,#0xc]` x1, `0x4066E/0x40672` x1.
  The guarded remap walk neither adds nor removes store sites in the queue
  region: record+0 / +4 / +0xC and the queue entries (+4 stride) are
  written by the same producer-family sites in both runs. The divergence
  is UPSTREAM of queue content - pass-140 ground 3's offset mismatch is
  not the live failure mode, and the (c) count-semantics question
  (record+0 vs +4 vs +0xC) is moot for site validity because the walk is
  not the divergence source.
- **wpSRC** (32 wp on 0x0202A9F8, the name source buffer, from f1100):
  press-driven byte copies by 0x07E040 (`strb r0,[r4]`, SJIS lead bytes
  0x82...) x6 + 0x07E00E-0x07E01A `stm r4!` x8 - identical family base vs
  patched; the source side is not where the variants diverge.
- **wpBAND** (1 wp on the glyph band word 0x020329DC, frames 1016-1274):
  the per-press composite signature, base vs variants:

  ```
  base : 8 hits = 4 presses x [ stm-fill clear  pc=0x00A4D4 lr=0x042C87
                                 + art word 0x79000000  pc=0x042C0A lr=0x041CF3 ]
         (press frames f1167/1185/1203/1221; wide pill shows the typed kana)
  min2 : 2 hits = render-side copy family (ldm/stm via 0x00A49C,
         lr=0x041DBD/0x0420F7) at f1243/1254; presses 1-4 write NOTHING
  min3 : 0 hits - the composite stage never runs for ANY press
  min3@0xFC0000 : 0 hits - identical to min3 (cave move changes nothing)
  ```

  The per-press composite (stm fill + art word) never runs in any hooked
  variant: the stage-gate window desyncs from the press event once the
  dispatch path is hooked, for every variant form.

### STEP 2: the cnt==0 guard fix fails the gate

The guarded full-remap scratch (d00f0a3, walk guard `cmp r5,#0; beq`)
renders the BLANK pill at f1440 (work/nameremap/r14_scratch/
scratch_gba_f001440.png) - same state as the unguarded build. The guard is
correct as a walk-safety fix but irrelevant to the divergence: the walk is
not the poison.

### STEP 3: the no-op control fails the regression gate

Zero-table no-op trampoline (writes nothing to the queue) f1440:
BLANK pill (work/nameremap/r14_scratch_noop/scratch_noop_gba_f001440.png)
vs base wide ぬぬぬぬ pill (r14_base/..._f001440.png). The regression gate
("no-op must return to the unpatched state") FAILS: the hook's PRESENCE
alone - with a trampoline that writes nothing - perturbs the scene state
(run 11bis's third state, re-confirmed on the guarded build).

### STEP 3 bisect: the trampoline-form ladder (all diverge)

| variant | trampoline form | band hits | f1440 pill |
|---|---|---|---|
| base | none (bl 0x40df0 inline) | 8 | wide ぬぬぬぬ |
| full (guarded) | push/pop walk + remap writes | - | blank |
| no-op | walk skipped / zero table | - | blank |
| min | min tail | - | blank |
| min2 | `bl producer; b.w 0x43258` (lr clobbered) | 2 (wrong family) | blank |
| min3 | `b producer` TAIL (fully register-transparent) | 0 | blank |
| min3 @ 0xFC0000 | min3 tail, hook re-pointed to a second dead region | 0 | blank |

- **lr eliminated**: min3 is the only register-transparent form - the hook
  bl leaves lr = 0x08043259|1 (exactly the base value), the tail `b`
  writes no register, and the producer's own epilogue (`pop {r1}; bx r1`)
  returns to 0x08043258 with base-identical lr, registers, stack and
  memory. If lr were the mechanism min3 would match base. It does not
  (0 hits vs 8).
- **cave bytes / cave location eliminated**: 0x08FF26C8 is dead zero in
  JP (the zero run 0xFB4488..ROM-end spans 310136 bytes; find_cave's
  all-zero scan is sound), and no LE/BE word in the ROM references
  0x08FF26C8. The cave-move discriminator (same min3 tail + `--rehook`
  to 0x08FC0000, also dead zero) diverges identically (0 hits, blank
  pill) - the poison is not what lives in the cave.
- **hook bytes as data eliminated**: no LE/BE reference to
  0x08043253-0x08043258 anywhere in the ROM - nothing reads the patched
  dispatch bytes as a pointer.
- **remaining difference = the fetch path / cycle count at the dispatch**:
  every hooked variant inserts an extra bl-to-cave + branch fetch stream
  per type-1 dispatch (4-6 extra halfwords + 1 extra taken branch). With
  registers, memory, queue stores and source copies proven identical,
  that path perturbation is the ONLY remaining axis, and it is sufficient:
  the composite stage's gate window desyncs from the press event and the
  per-press art write never runs. The site is path-sensitive; no in-place
  hook at 0x43254 can be made side-effect-free.

### Verdict + fork (user decision pending)

HALT per pass-140's hard condition: after the watchpoint evidence the site
cannot be made side-effect-free and correct. The producer-queue remap site
(type-1 dispatch 0x43254) is invalid on FOUR grounds: pass-140's three
(generic-not-name-scoped; read-only perturbation; queue-offset mismatch)
plus hook-path sensitivity. The pass-139/140 patch rows are RETIRED - the
0x43254 hook must not ship. Fork options for the user:

- **(A) re-site the remap** away from this dispatch - e.g. at the queue
  the render actually reads (record+0xC consumer side) or the scene-object
  copy site; needs a new RE budget (scene-object RE was HALT-forbidden
  this run).
- **(B) new narrow-art leg** - body narrow-carrier Latin art is confirmed
  present (pass-139: A094(5) base 0x0880C57C, slot 0x41 glyph nibbles);
  the blank localizes to the narrow render/stage/pitch path, a separate
  leg from the remap site.
- **(C) accept-wide residual** - keep the wide pill; the pinned remap
  table (pass-139, 78 codes) stays dormant for a future site.

### Patch rows

NONE shipped: the site is dead (pass-139/140 rows retired, the 0x43254
hook must not ship). No patches/ or stage TSV written; build.py / build/ /
tools/qa_shots.py never run.

### Probes + artifacts (committed)

- tools/tramp_probe_build.py - min2/min3 trampoline-probe builder;
  `--mode {min2,min3}`, `--cave`, `--rehook` (cave-move discriminator:
  re-points the 0x43254 hook bl at the new cave), `--verify` (capstone
  re-decode). min3 = tail-call form (4 B `b producer`), the only
  register-transparent trampoline in legal Thumb (no 16-bit instruction
  writes lr).
- Logs/shots (work/nameremap/, ignored tree, key lines embedded above):
  wpQ_base.log / wpQ_full.log (queue region), wpSRC.log (source buffer),
  wpA_base.log (scene-record region 0x0201C7A0), wpBAND_base.log /
  wpBAND_min2.log / wpBAND_min3.log (glyph band), r14_{base,scratch,
  scratch_noop,min,min2,min3,min3_mv}/ f1440 shots.