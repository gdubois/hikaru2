# Status

## Resume here (2026-12-22: pass 233 - menu-button / NEW-badge ASCII advance-5 family pinned by exclusion: not 0x40DF0, not any div-by-2 site, not descriptor CE (whole-ROM census: 64 CC=10/CE=10 descriptors, 62 patched, 2 extras tested), not a width table, not the pill staging buffer; tilemap is DMA-written (PC 0x188) from an unidentified EWRAM staging buffer - next lever is DMA source capture. Counters fragment is format-independent (fixed-slot remnant, not %4d padding; the %d experiment was reverted). Pass 232 adjudications landed (dialog frames, judge retry-once, narrowed exemptions). Current build sha1 `09ad3fd2...`; vision drive re-running on it - gate green required before v0.8.4 BPS cuts. Pass 230 fixed the footer shear (pass-217 pill cave firing on footer draws). Pass 229 - name-pill W narrowed in cave, collection pill source traced to WRAM descriptors. Pass 228 - management submenu records bars go dark. Pass 227 - first full automated vision gate: 206 verdicts, 60 fails, one pill-drawer root family. Pass 226 - footer shear is in the drawer, not the layout. Pass 225 - survival_course panel fixed in EN format slots; vision gate green on all 13 then-inventory screens. Pass 224 - six stale EN screenkeys repinned; all 26 battery rows verified on the current build; check.py 639 passed.
- **Pass 220 (2026-12-21)**: gated circletrack cave (hook 0x0800BD26, cave 0x0816AD50) shifts only x = 0x82 + 14n sprites; ungated version had moved the title card. All 16 screenkey repins re-verified (11 by --winhash, 5 by qa_shots resolution); stale title hash restored to JP value. Entry: the pass-220 file.
- **Pass 217 (2026-12-20)**: drawer-hook synthesis cave - band words 8-55 written by the cave on row 0 for B==0x020329B8 only; 16-bit push/pop required (32-bit push.w breaks this core; 0x08FFxxxx caves do not execute; keystone `ands #0xF` dropped by this core, shift pairs used). STEP 3 proof gate PASSED on scratch (census 60/60, ILLEGAL_OP=0, vision f1220/1500/1700 clean, dialog + save byte-identical vs shipped). Entry: the pass-217 file.
- **Pass 219 (2026-12-20): terminal park - STEP 1 gate PASSED (passthrough at 0x08042B1E: census 720, shots byte-identical at f1220/1300/1500/1700); STEP 2 isolation fails - [sp+0x48] couples r12 destination and r6 source (band dump byte-identical in rows 0x20-0x6F, only a leading zero word added), C/D extension writes plausible rows but glyphs stay W-bars; combined AB census 480/480 with all tiles writing 8 consecutive words yet pill-rect diff only 51-111 px. Entry: the pass-219 file. A transparent passthrough at 0x08042B1E (mov r12, r0, bl to the same near cave 0x08098F4C) fires with correct LR, preserves census 720 and renders byte-identical shots. But STEP 2 isolation fails: decrementing [sp+0x48] moves r12 and r6 in lockstep (both initialize from the same load), and the band dump proves the source-row pairing was already correct in shipped - the A/B fix only adds a leading zero word; extending C/D fills words 29-31/37-39 with the same stripe-family data. The defect is not word coverage. No code/TSV change ships and the ship gate stays red. The dialog surface stays fixed (pass 197). Next move is the user's - the branch returns with the pass-219 evidence table.)
- **Pass 218 (2026-12-20)**: terminal park - STEP 1 gate PASSED (passthrough at 0x08042B42: cave-bp 60 hits, LR 0x042B47, census 720, shots byte-identical at f1220/1300/1500/1700); STEP 2 correction (r5 +/-4 for tags 16/17, [sp+0x64] *6 for tags >=18) preserves census 720 in both signs but vision reads of f1300/f1700 still show the white W-bars in both, so the render proof fails and the branch parks. Entry: the pass-218 file.
- **Pass 216 (2026-12-20)**: terminal park - k7 verified dead (census 720, cave-bp 0, bars unchanged); k8 probe proves a near T3 bl transfers (cave-bp hits, ring 1->2) and fixes two design defects (push-first replay corrupting sp-relative stores; wrong pass tag [sp+0x3c] vs measured [sp+0x2c]=16..20); k8 correction fires (cave-bp 18+26, [sp+0x44]=4, census 313 vs 720) yet renders an empty pill and reboots by f1300 while the shipped control stays on name entry. Proof gate not reached (render proof failed first). Entry: the pass-216 file.
- **Pass 212 (2026-12-20)**: mechanism named, no landing - legal 0x46C0 edits keep the 60/60 store
  census and ILLEGAL_OP=0 yet render the identical white-bar pill (the earlier claims re-derived and
  SUPPORTED); the consumed band (words 8-39 = pill tiles 1-4) is written by FOUR sheared families
  (A c=-8 rows 1-7, B c=-4 rows 1-7, C c=+16 rows 0-4, D c=+20 rows 0-4); every DMA3 field is
  row-granular (pitch falsified; a drawer destination shift relocates the whole span); the contract
  reported to Main: per-pass row-offset correction at 0x08042B42-0x08042B6A beyond byte-in-place.
  Entry: the pass-212 file.
- **Pass 211 (2026-12-20)**: decision 38 instrument repair landed and proven - glyphsrc samples
  only DEBUGGER_ENTER_WATCHPOINT entries and pins the post-increment pc with a `prev:` disasm (the
  shipped 60-store census reproduces: 312 hits, `rw pc 08042B4E x60` + `rw pc 08042C0A x60`; the
  edited build yields a sane hit table, not 317k bogus ROM-addr hits), and mgba_bp moves to
  BREAKPOINT_HARDWARE + mDebuggerRunFrame (SIGABRT RC=134 gone, the breakpoint fires). Decisive
  finding: the F2 edit's 0xBF00 Thumb nop is ILL in mGBA's decoder - the edited build faults ~317k
  ILLEGAL_OP events over 1200 frames and the composite stores collapse to 1 hit, killing the
  nop-edit hypothesis. The suppression trace for LEGAL in-place edits stays open (the repaired
  instruments now enable it); the contract-gated rewrite stays blocked. Entry: the pass-211 file.
- **Pass 210 (2026-12-20)**: the flag-dependence test - the coordinator-ruling-gated fourth
  bounded mechanism test - falsifies on two axes: tools/pill_flag_census.py proves every
  pack-region flag (0x42B98-0x42BB3) is overwritten by an intervening write before any of the 5
  branch consumers (0 live flags, DEAD), and the flag-preserving clean-pack edit still stages an
  empty pill (work/p198/flagpres, 4 identical frames). The in-place-edit collapse is therefore
  not flag-mediated. With the eight falsified levers and the three named probes, the bounded
  mechanism space is exhausted and the user branch is blocking. Entry: the pass-210 file.
- **Pass 209 (2026-12-20)**: the three named probes falsify the last landing space and close the
  parked bounded fix space: the pill row is a flat band DMA3 with no code->tile table (drawer
  pc 0x08007330, the pc=0x0000001C rows watchpoint artifacts), the queue 0x0202FFB8 is read only
  at stage time and never at draw time, and the 0x0816 handler is a stage-time record consumer
  called from the stager region (lr 0x08042CA5), not a draw-time band lever; with the eight
  falsified levers of passes 200-208, what remains is the coordinator-ruling-gated fourth test
  (flag dependence 0x42B98-0x42BB3) and then the user release decision. Entry: the pass-209 file.
- **Pass 208 (2026-12-20)**: the printer reroute falsifies AS SPECIFIED and parks: on the
  name-entry screen the pill name chain runs through the 0x0816 overlay window's handler (queue
  reads 0x0816ACA6/B2, dispatcher leg [sp+44]=0x08043259, entry table ROM 0x0C92AC) whose ROM image
  is not linear, and the seven printer-core callers sit in windows unmapped on this screen; the
  destination proof stands and HELPS the class - the clean dialog printer is VRAM-direct tilemap
  (entry 0x08008054 -> bl 0x08008088 -> blit 0x08008120 -> stores 0x08008192 at 0x0600C1A3+,
  tile-data runs 0xF300/0x17B0B dialog-time only) while the pill is the disjoint band-staged domain
  DMAd at 0x06000000+, with ZERO band writes on the commit route. 0x08040744 is a layout engine,
  not a (string,x,y) callable. Entry: the pass-208 file.
- **Pass 207 (2026-12-20)**: e15 dies on the running pill path on three probes (band byte-identical
  ref-vs-e15 at f1200/f1500; zero cave-pc hits on a 400-hit band watchpoint; the sole divergence is
  e15's band still holding bars at f1700 = the pass-181 late-stall signature), so the dialog matrix
  precondition was false and the matrix correctly skipped. Handed over: the drawer row loop
  0x080072E4-4A (one DMA3 per draw row), the wrapper->drawer call at 0x4918, the queue/producer
  family split, and the seven printer-core callers. tools/bars_metric.py + pill_narrow_probe.py
  sweep land. Entry: the pass-207 file.
- **Pass 206 (2026-12-20)**: the art-side inverse-encoding slot stops under the stop clause: the
  window law is measured deterministic (slope 3, per-pass c, work/p205/win_table.log); the inverse
  solve is proven algebraically unsolvable by the straddle coupling (tools/pill_inverse_proof.py);
  the cave-2 lever is disasm'd and ruled out (encoding-only, never fires on the already-narrow pill
  record); no data-side implementation attempted since no solve exists; the falsification is pinned
  in tests/test_pill_stager_geometry.py (7 passed). Entry: the pass-206 file.
- **Pass 200 (2026-12-20)**: defect 2 pill fix slot stops under the stop clause with the writer
  fully attributed and the fix space proven unreachable: the clean narrow pack computes the right
  word at runtime (r2 = 0x00230023 on scratch_bis_B) yet any in-place code edit in the
  store-pair/leg region collapses the composite stores to zero (B/A+B/A+B+C/A+B+C+D bisect, plus
  the continuation's F4 leg-gate nop), the collapsed composite lands nowhere in EWRAM, and the
  instruments that could explain the suppression are broken on this build (mgba_bp RC=134;
  glyphsrc 317k bogus ROM-addr hits on edited builds). Caller + store contract decoded and
  pinned (tests/test_pill_stager_geometry.py). Entry: the pass-200 file.
- **Pass 194 (2026-12-19)**: defect 2 stops a fifth time with the census corrected and the hook
  falsified as shipped. 36 composite stores at pc=08042C0A (not 27: the sim regex dropped 9;
  a 12-store re-staging pass in frame f=1167 conflates pass 193's two residual families);
  mid-run the chain replayed all 36 JP stores bit-exact with the converged rule but the
  first-fire/re-fire split was never re-derived. The bl hook over the inner-loop pair kills
  the stager on EN scratch (x21 -> x1 stores, band window zero, pills empty; tail-only stubs
  harmless, different stub target identical break) so no cave on it can be proven on-screen.
  Coordinator ruling: the draft cave stage (TSV + build row + test) left in the worktree is
  quarantined to work/p194/drafts/ and out of GFX_STAGES; the reusable halves land (sim_chain,
  tasm, mk_namerow_cave, glyphsrc --pc-show + tests). Next gates: corrected census + family
  re-split, then the hooked-build stager entry trace; cave only on convergence AND a working
  hook. Entry: the pass-194 file.
- **Pass 192 (2026-12-19)**: the vision gate gains its video channel and the whole inventory is
  re-adjudicated on the current build. `tools/vclip.py` clips a route frame range to mp4 (ffmpeg
  bundle in `work/venv`, imageio-ffmpeg) and decimates it to a frame sequence (`seq_cmd`, ffmpeg 9
  `-fps_mode passthrough`); inventory rows take an optional 7th column `F0-F1[@step]`; `drive`
  records clip + sequence onto the manifest row, `judge` reads the sequence as multiple images in
  order (the temporal proof stills cannot give), `gate` requires the `v<f0>` verdicts like the
  stills. `name_entry_pill` declares `1100-1300@25`: the sequence proves the pass-165 cursor-stride
  fix holds temporally - the circle steps ~7 px per glyph (narrow pitch) and sits immediately after
  the last typed glyph, i.e. at the slot where the next character appears. All 12 inventory rows
  re-driven cold on the current build; 33 session-judge verdicts bridged through
  `record --answers` (provenance `omp-judge`). Gate is green except the four glyph-source FAILs
  (`name_entry_pill` f1220/f1300/v1100, `name_confirm_dialog` f1700) - defect 2 open per pass 193;
  the ship gate stays red until that fix lands and the verdicts are re-run. Entry: the pass-192
  file.
- **Pass 193 (2026-12-19)**: defect 2 stops a fourth time, under the stop clause Main attached to
  the free-tail-cave slot. Step 1 landed `tools/glyphsrc.py --r3dump LEN` (hexdump of r3 at every
  hit; argparse + live-line tests in tests/test_wp_harness.py) and re-ran the JP name_commit route
  over the band window: 27 detailed stager stores (work/p192/jp2_glyphsrc.log). Step 2: the r3
  window at store hits is pointer garbage / zero runs - r3 is a scratch register by 0x08042C0A, so
  the read source is only reachable through the probe's rec/P window (rec = 0x03007DAC, P =
  u32[rec+8] = 0x087F7B24 glyph 0 / 0x087F91EC glyph 1). The chain simulator
  (work/p192/sim_chain.py) replays pack (s60 shift path) -> maskA[s44] & maskB[sl] -> per-nibble
  tone add v = 3*i16[rec+0x12]+6 (= 6 on JP) at idx s44+i -> additive store old+w: 15/27 exact
  (every first-write art row of glyph 0 included). Residual 12: mask-edge family (offs 28/64/68/
  96/100/104/108: observed col-0/col-7 keep-drop pattern matches neither maskB[sl] nor
  maskB[sl-1]) and additive-fire family (offs 36/44/60/80: masked pack has ink but observed word
  carries no tone add). Hypothesis matrix 15/6/15/6 - no closure; stop clause fired; cave, TSV,
  build and proof not attempted. Next: any retarget starts from sim_chain.py + the p192 dumps.
  Entry: the pass-193 file.
- **Pass 190 (2026-12-19)**: defect 2 stops a third time under the strict stop clause (design-decision
  slot: pixel-identical to keyboard narrow rendering; no code, no build, no emulator run beyond the
  assigned probe). Step 1 refuted the pin's premise: the keyboard labels (work/p186/allA shots) are
  a baked 8x7 embossed font - white (255) core, 1 px black (0) shadow on panel (148) - on 16 px
  cells (grid at x15/31), not the 6x12 atlas at narrow pitch; the atlas slices decode to a
  different topology (11 ink rows vs 7), so same-raster is impossible. Keyboard glyph bytes are not
  found in the full 96 KB dump work/p186/allA/vram1490.bin (dump sound: flat run 9472 B) under 4bpp
  contiguous/phase-split, 8bpp and 1bpp packings with all index assignments (2bpp excluded by
  palette depth) -> the label pixels are not a plain BG region; its path is a separate scene-init
  surface, not the stager's band (band trace shows the stager writes only pill rows). Step 2
  (assigned single-keypress probe, work/p190/wp_band_firstpress.log; scratch.gba, name_alnum_all_a,
  armed f1494, wp 0x020329D8:0x80:4): 24 stores, pc=0x08042C0A, lr=0x08042A45, 4 B per pixel row;
  per glyph 4 tile slots at 0x020329D8/F8/0x2A18/0x2A38 (0x20 pitch); art stream (r3=0x08047D30)
  12 rows clamped 7+5 (slot 0 rows 1-7, slot 2 rows 0-4), pad stream (r3=0x08047D14) same clamp
  (slot 1 rows 1-7 zero, slot 3 rows 0-4 shadow words); top-tile row 0 and bottom-tile rows 5-7
  left unwritten (zero-fill) -> rowclamp is per tile-row chunk (7 into an 8-row tile with a 1-row
  lead gap), not a per-glyph constant. Strict stop clause fired (condition 1: keyboard path
  unreachable + premise contradiction); steps 3-4 (dialog gate, cave) not attempted at stop time;
  addendum (same slot) ran the dialog gate as a baseline (name_commit renders clean unhooked,
  work/p190/gate/) and recorded a derivation negative: the probed band row words match no clean
  atlas placement under 4 orderings x offsets 0-9 x all tone-map permutations, so row-word
  synthesis itself must be rewritten on any retarget. Next: retarget decision for Main; the pinned
  band layout above is the starting point for any candidate. Entry: the pass-190 file.
- **Pass 189 (2026-12-19)**: defect 2 stops a second time (relaxed cave constraint slot; no
  code, no build, no emulator run - static RE of the cache builder + analysis of work/p189/'s
  clean JP full-name band dump). Probe A: the cache builder at 0x08042CB4 is a "find free run of
  N bits" tile allocator over the bitset at base+8 (called r1=1); the cached u16 is a per-8x8-cell
  tile index in first-free-bit order, and the *2 in idx=(xtile%32)*2+(ytile%32)*64 is a u16 byte
  stride (32x32 grid at base+0xF88), NOT "2 tiles per glyph" - the 32-vs-64 B region question is
  ill-posed (tiles are per-cell). Probe B: f1400 is a clean JP full-name (ぬねの); base=0x02031240
  confirmed (cache 0x020321C8, tile rows 0x020329D8); 14 cells at xtile 2..8/ytile 3..4 -> tiles
  1..14; each fullwidth glyph = 4 consecutive tiles (2 xtile x 2 ytile = 128 B, 16 px pitch),
  strokes scattered across tiles by per-cell row offsets (band_tiles_strip). The band is a dynamic
  tilemap, not a fixed-stride layout. Main's relaxation clears pass-188's cursor/dst blocker, but
  the EN wide-vs-narrow cell design is UNRESOLVED (pass 154/155's 7 px queue pitch vs the DMA3
  16 px wide geometry), rowclamp is position-dependent, and dialog safety is unverified, so no
  cave is authored. Next: decide the EN cell design, single-keypress ramwp probe at 0x020329D8 to
  pin narrow rowclamp, extract the keyboard narrow row layout, verify the confirm dialog. Entry:
  the pass-189 file.
- **Pass 188 (2026-12-19)**: defect 2 stopped with measurements (no code, no build, no emulator
  run - static RE of work/p185/stager-disasm.txt + stager-decode.txt and a decode of the existing
  f1299 band dump work/p185/run2_fullband.txt). Confirmed: the stager is the function
  0x0804293C-0x08042C18 (sole CPU writer of the name tile rows, store 0x08042C06; the input-path
  0x0800A4D0 is the zero-clear fill, NOT glyph data; pass-174's 0x405C2 does not stage the pill),
  and the inner-loop store is ADDITIVE (*ip = dst_old + src, ink-cap via masks 0x08689D68/D88/DA8)
  so the bars are cumulative sums across presses (f1299 re-writes land 00000007 then 79797907 at
  the same addr 0x020329FC). The f1299 band decode (6 tiles at 32 B pitch + re-staging passes +
  x-tile value shifts, 48 writes) is ambiguous between 32 B and 64 B per glyph (2D bitset
  allocation makes dst non-linear), so rowclamp/tiles-per-glyph are NOT statically resolvable; the
  wide target cell layout is NOT derived (body-font extraction NOT started) and the stager's
  dialog safety is UNVERIFIED, so no cave is authored (scope/risk vs the pass-174/181/182/183
  revert history). Next: runtime probe (ramwp.py --addr 0x020329D8 on name_alnum_all_a.txt) to pin
  rows/tiles + dump the JP/keyboard wide layout + verify the confirm dialog, then adapt the
  pass-185 decode's design (8 absolute rows x 4 B, absolute stores at store 0x42C06; dst/cursor/
  fill/Loop A untouched). Entry: the pass-188 file.
- **Pass 187 (2026-12-19)**: bug (2) defect 1 lands as a gfx stage. The narrow atlas (base
  0x0880C57C, P=base+36*code, 6x12 2bpp low-nibble-left) decodes clean for all ASCII except W
  (0x57 = barcode at 0x0880D1B8). Repaint = patches/gfx_nameatlas_w.tsv (one 36 B row, old =
  barcode, new = hand-authored 6x12 W in the font's 2 px stroke convention; the 6 px cell can't
  hold the 9 px proportional body W so this is the nearest legible variant, delta documented),
  registered in build.py GFX_STAGES + docs/text-index.tsv row g28 (0x80D1B8+0x24) + md regen;
  regression tests/test_gfx_nameatlas_w.py pins the barcode defect + the legible-W fix. Defect 2
  measured on settled frames: JP clean path stages 8 B/pixel-row, EN narrow path stages one
  4-byte word/pixel-row (store 0x08042C06 cursor +4/word) and the DMA3 blit copies the band flat
  in wide geometry, so narrow rows mis-stride -> bars on every even glyph; not bounded to one
  constant (needs re-staging 6 px art into the wide cell across the row loop), drawer-side is
  off-limits (reverted x2), so reported + stopped per clause 3. Scratch all-A f1600/f1800: bars
  persist (defect 2 open), keyboard clean, non-W glyphs untouched by the stage. WSL pytest 599
  passed / 12 skipped. No build.py run, no build/ write, no push. Entry: the pass-187 file.
- **Pass 186 (2026-12-19)**: the patch-design slot pass 185 deferred. Direct ROM decode of the narrow carrier (base 0x0880C57C, P=base+36*code, 6x12 2bpp low-nibble-left) shows a clean correct body font for all ASCII 0x20..0x7E EXCEPT W (0x57 = vertical barcode at 0x0880D1B8, unpatched original data); vision crops show the pill bars even the clean glyphs (all-A = compressed bars-with-hats, all-W = bars + magenta cap) while the keyboard renders the same font clean. Bug (2) splits: defect 1 = corrupt W slice data, defect 2 = narrow band packing/blit geometry distorting every glyph (pass 173's EN 3 B/row striped vs JP 8 B/row clean). Option A unavailable (P engine-computed in IWRAM; atlas already body font); option B not cleanly scoped (band format unpinned; pass 174/178/183 drawer-side attempts reverted). Reported per clause 3; leads: repaint the W slice + dump the all-A band to pin the narrow geometry. All-A leg route (tools/routes/name_alnum_all_a.txt) lands with frame map. Docs + route only; no TSV/build/push. Entry: the pass-186 file.
- **Pass 185 (2026-12-19)**: WP harness root-caused and revived: every p184 "0 hits" reading
  was a never-armed watchpoint (--frames is the TOTAL run length; --from >= --frames or past
  plan end f1388 ended the loop before arming). mgba_env.check_arm_window now fails loudly in
  ramwp/glyphsrc/blitwp; tests/test_wp_harness.py gates the trap + a live sanity WP on queue
  0x0202FFB8 (2 passed). Band writer re-derived on the build state (all-W leg): fill
  0x0800A4D0 clears 0x020329D8, composer store 0x08042C06 (str r0,[r2], cursor +4/word) writes
  tone-remapped (shape+6) 2bpp rows from per-code art slice P=u32[rec+8] (W: 0x0880D1B8 vs
  base hira: 0x087F7B24, bytes verified on disk); per-code input proven by base-vs-build
  contrast (same site, different words); band is DMA source only. p184's identical a/w dumps
  void the all-A-vs-all-W comparison; A=alnum[0] needs a new route (flagged). Writer is engine
  code with no data window: reported and stopped per clause. Entry: the pass-185 file.
- **Pass 184 (2026-12-19)**: the 0x6DEBBC attribution closes under the "VRAM is not a test"
  attribution clause: the reachable campaign-tutorial quiz draws the B family (0x6DF5CC/0x6DF60C,
  wrong side "Wrong.") and the freeplay match draws start-banter ("All right! Win again to..."),
  neither the A family; the A family is attributed to the problem-course tutor feedback
  (stream 0x6DEAA0), a scene no current route reaches. Docs-only; entry: the pass-184 file.
- **Pass 183 (2026-12-19)**: the printer hooks are reverted: patches/code_pillnarrow.tsv rows 1-2
  archived to docs/re/rejected/ (dialog regression per the pass 181 config matrix + pass 182 NOP
  matrix), tests/test_name_pillnarrow.py deleted with them, rebuild byte-identical to sha1
  6d9868ce (v0.8.3 code state); built-ROM proof: confirm dialog renders + commits (f1700/f2000).
  splitstatus gate repaired (pass-180/182 headings). Name-family defect (2) is now art/remap-level
  only: slice NameWindowArt dispatched. Unreleased - rides the user's go.
  Entry: the pass-183 file in docs/passes/.
- **Pass 182 (2026-12-19)**: NOP-matrix slot on config B (0x399A8/0x39AA4/0x39FC2 zeroed one at a time): no site NOP moves any observed pixel at f1260/f1301/f1320/f1500/f1700/f2000 - no site-to-surface map, slot stops per protocol; two matrix cells do not reproduce: config-B alnum is BAR (not narrow; the coordinator's own scratch_revert f1500 full frame shows the stripe) and composer-narrow appears with row 1 reverted (late f1301 narrow W + ink cap in all four variants), so the row-1-is-the-composer-fix attribution is unsupported; TSV untouched; docs-only commit.
  Entry: the pass-182 file in docs/passes/.
- **Pass 180 (2026-12-19)**: predicate-capture slot: self-loop discriminator (E000 at 0x405C2) proves the hook site live on late typing (39s spin, blank f1301 pill), yet the hook-bl + trampoline leg renders identical to baseline in 1.5s - mGBA never ran the trampoline body, so the unverified bl encoding 7df1cdfa (imm11 0x2CD) silently does not branch where capstone@VA says bl 0x1BDB60; keystone literal-pool offsets also misread their own pool; marker window 0x0201C100 dead at every dump frame on all three legs; predicate stays unpinned; TSV stays pass-178; docs-only commit.
  Entry: the pass-180 file in docs/passes/.
- **Pass 179 (2026-12-19)**: timeboxed record-gated-hook slot stopped at the predicate evidence: alnum BAR proven pre-existing (nohook A/B identical bars f1500/f1700) [RETRACTED pass 181: that A/B reverted BOTH TSV rows, so the nohook bars were cave2-absent bars]; ramwp watchpoint pin incoherent (3.2M ROM-space hits in cave1 loop); caller scan vs capstone disagree on the fn call sites; no variant built on a guessed predicate; TSV stays pass-178; docs-only commit.
  Entry: the pass-179 file in docs/passes/.
- **Pass 178 (2026-12-19)**: DemoPillNarrow slot: wide-branch hook at 0x405A2 -> cave2 at 0x1BDA04 scans a code->ASCII map and restages fullwidth Latin (idle demo 0x8276 x8) through the pass-174 narrow recipe; idle-demo bars closed on scratch (f1200-f1320 typewriter walks 2-8 narrow glyphs, vision-read) and on the built ROM (sha f4f286e); dialog stall and alnum bar stay open (coordinator f1700/f1900/f2000 evidence), ink cap open.
  Entry: the pass-178 file in docs/passes/.
- **Pass 177 (2026-12-19)**: timeboxed slot: stager-replay stub and callee-saved register preservation both disproven (dialog empty at every shot); WRAM diff puts the corruption upstream of the dialog consumer in the alnum record path; no static external caller (pointer-table dispatch); TSV reverted to pass-174; docs-only commit.
  Entry: the pass-177 file in docs/passes/.
- **Pass 176 (2026-12-19)**: DemoPillNarrow slot: three cave variants (slot gate, zero-store removal, tail replay) disproven by rendered-text shots; dialog stall attributed to register clobber across the hook (model, open); demo bars and ink cap stay open with forensics; TSV reverted to the pass-174 shape; docs-only commit.
  Entry: the pass-176 file in docs/passes/.
- **Pass 175 (2026-12-19)**: coordinator forensics on the hooked build (sha de89a3f7):
  alnum-mode typing and the idle demo string still render bars (the hook at 0x405C2
  intercepts only the composer queue; count byte 0x2A9C0 = 6 by f1500 yet pill = bars);
  clean glyphs carry a magenta top-row ink artifact (carrier index-3 nibbles on a magenta
  palette entry); and the hook REGRESSES the confirm dialog - nohook f1700 shows dialog
  text and f2000 commits to the menu, the build freezes an empty dialog f1700-f3100.
  Slice widened to five vision surfaces and re-dispatched (DemoPillNarrow). Inventory row
  name_confirm_dialog (docs/re/vision-screens.tsv, frame 1700) is stale until re-rooted to
  the settled-text frame after the fix. Pass-174 commits pushed (661625c..83adc08).
  Entry: the pass-175 file in docs/passes/.
- **Pass 173 (2026-12-18)**: bug 2 diagnosis closed (docs only + dispatch). Corrects two
  pass-172 claims: the carrier is NOT JP-era placeholder art (offline decode of 0x41/0x42/
  0x6F/0x57 at 6x12 2bpp low-nibble-first yields readable letters) and the "staged band is
  zero" reads were 0-byte dump files (`--ramdump` rejects `:start:len`; gotcha logged).
  Chain pinned: consumer 0x405C2 -> 0x41C60 param-3 -> 0x41CC2 -> stager 0x422C4 -> band
  0x020329B8; pill blit = DMA3 row copy SAD=band+row<<12 / DAD=0x60000000+...<<6+row<<12
  (read-WP pc 0x7330 lr 0x728D = busy-poll during the DMA controller's band read). JP band
  at the same address = 8 B rows + cleanぬぬぬぬ pill; EN band = 3 B/row + striped bars.
  Fix dispatched to subagent PillNarrowBlit (drawer-side narrow blit at 6 px pitch,
  scratch proof + regression test); record in docs/re/name-entry-doubling.md §11.
- **Pass 172 (2026-12-18)**: narrow-carrier forensics addendum (docs only, superseded in
  part by 173): 36 B slice geometry, decode-not-raw-blit, body cell is 8-class.
- **Pass 171 (2026-12-18, closed)**: dialogcode trampoline REVERTED (TSV to
  `docs/re/rejected/code_dialogcode.tsv` with REJECTED header; build.py at HEAD - the
  row was uncommitted debris; rebuild byte-identical to nopatch sha1 6d9868ce...).
  Proof: name_entry_type_late f1500/f1660/f1700 - pill six narrow marks + caret, confirm
  box full (label + name + typewriter); trampoline var2 had rendered the box empty and
  var2 == build pixel-identical => mechanism poison (pass 141/164 class). Bug 2 forensics:
  caller 0x080048E4 clean (record = table 0x0201C7A0 + 28*code; fields 0x16/0x18/0x1A/
  0x1E; printer 0x0800726C); printer frame [sp+0x84]=rec1E, [sp+0x88]=code; set path
  0x08007358 copies 63 B/row from `code + 64*row` into stack then descriptors src =
  sp+4096*row (stride disagreement); wide path row src = code+4096*row - code used as
  base pointer in BOTH paths; recipe (a) invalid (no bl into 0x0800728C, garbage decode);
  A094 chain live-resolved: base_narrow = 0x0880C57C confirmed; uniform paint of the 'W'
  slice gives thin bars + wide diff => blit not a uniform cell blit; record table live
  ALL ZEROS at f1500 => pill bytes not staged through the record table. The two
  mid-pass agents (NametailRE/PokeBox) died without results; slices re-queued below.
- **Pass 170 (2026-12-18)**: vision-inventory row repair + re-drive + judge bridge.
  Four rows shot frames that no longer show their surface on the current build:
  campaign_story f5150-5450 is the name composer now (stale map) -> story row re-rooted
  to campaign_tutorial 4835/4900; tutorial 17760 mid-typewriter -> 18100; the quiz row
  mixed bubble and pill (bubble->pill swap ~f32500) -> split into quiz_question
  31600/32400, quiz_choices 32600/33096, quiz_feedback 33692; endgame 13050/13500
  mid-typewriter and 14000 is the scoreboard -> one settled frame 13800. Drive 12 rows /
  17 shots green; session judge (LM Studio serves no models, bridge is the path) read
  all shots + zoomed pill crops: 41 verdicts, 38 true, 3 false = bug 2 only. RAM truth
  for the ghost question: count byte 0x2A9C0 = 3/6 at f1220/f1300, pill draws 3/6 marks,
  cursor in the next slot. `write_results` int-vs-str frame sort fixed + test extended;
  stale shots deleted, results.tsv rebuilt. Entry: the pass-170 file in docs/passes/.
- **Pass 166 (2026-12-18)**: open bug (2) forensics only, no ROM/text/stage change. A one-press vramfull diff (f1403 -> f1422) catches only cursor staging: a 36-byte window at 0x0600C024-0x0600C06F that decodes to cursor-like fragments under both candidate geometries (4-byte-stride 8 px rows and 3-byte-stride 6x12 rows), plus four odd-nibble FB singleton bytes; the glyph fill itself is not CPU-watchable (write WP silent on the window and on the DMA3 SRC register 0x040000D4; read WPs blind to cart reads per pass 161) and the 0x0600C400 band receives only per-press zero-clears (pass 134's 0x0600C427 unconfirmed as fill dst); four static mappings of the narrow carrier base 0x0880C57C all decode garbage and the carrier table holds deltas, not bases; the pass-139 "slot 0x41 = 25 nonzero nibble bytes" art claim was count-only and is withdrawn. Next-run recipe: (a) disassemble past the literal pool (0x080072C6-0x080072D2) from a caller boundary, (b) corrected per-press VRAM diff windows (press -> press+30, cursor subtracted via post-fill windows; a window decoding to neither glyph nor cursor is misaligned), (c) geometry decides build-time repaint vs stage-pointer repoint. Entry: docs/passes/pass-166-*.md.
- **Pass 165 (2026-12-18)**: round-8 bug 1 FIXED - the circle cursor tracks the narrow pitch. Root cause: the cursor-x writer at 0x370FC computes x = 0x82 + 14n (wide-era pitch) while the glyph slots step +7 px (narrow pitch, pass 155), so the circle drifts 7 px right per character. Pass 163's producer-side NOP (0x37106) broke keyboard input (pass 164 reverted). Fix: hook the consumer's draw call at 0x0800BD26 to a cave at 0x0816AD50 that transforms x' = (x >> 1) + 65 before the call. Transform identity: 130 + 14n -> 130 + 7n for n in 0..6. No stack drift (push/pop {lr}/{pc}), no T2 instructions. Proof: arithmetic identity + on-screen shots f1170-f1205 (circle advances +7 px/char, aligned with glyph slots). Files: patches/code_circletrack.tsv (2 rows), tools/circle_track.py (generator), tests/test_circle_track.py (11 assertions), docs/text-index.tsv e14. Suite green 576 passed / 12 skipped. Unreleased - rides the next patch. Entry: the pass-165 file in docs/passes/.
- **Pass 164 (2026-12-17)**: cursorstride revert. `patches/code_cursorstride.tsv` (NOP of
  the `lsls r1,r1,#1` at 0x37106, circle stride 130+14n -> 130+7n) killed name-entry
  keyboard input on the proof harness: count byte 0x0202A9C0 stays 0 and row/col never
  move on every route and press variant, while the same build minus the stage types
  (perfect correlation, 12+ runs; mechanism still unexplained - the press path is the
  only 2-byte difference). Stage removed from build.py, TSV moved to
  `docs/re/rejected/code_cursorstride.tsv` with a REJECTED header, the test rewritten as
  a revert pin (4 tests: no stage lists/writes 0x37106, doubling survives staging,
  quarantine marked), rebuild + proof on `tools/routes/name_entry_type_late.txt` (new
  route: keyboard activation on this build lands ~f1200-1290, presses before it are
  ignored): six narrow fused glyphs in the pill, count 5 by f1350, keyboard ring moves.
  Cursor-position complaint re-opens OPEN (Open bugs). ramwp write-watchpoints are
  corrupted in this environment (dump prints constant 0x69) - `--ramdump` byte reads at
  0x2A9C0/0x2A9C6/0x2A9C7/0x2A9AE substitute. Name-test suite 14 passed. Unreleased -
  rides the next patch. Entry: the pass-164 file in docs/passes/.
- **Pass 162 (2026-12-17)**: v0.8.3 published on the user's go (push + release + continue):
  tag `v0.8.3` at `3c76e6d`; body `dist/notes-v0.8.3.md`; asset
  `Hikaru-no-Go-2-English-v0.8.3.bps` 353,006 B sha1 `7c3b7e60...` sha256 `dc29cf07...`,
  self-verifying (base crc32 `04129A22`, result `4C162ADE`); clean rebuild reproduces the
  pass-158 image `a449801b...` byte for byte; `tools/check.py` 561 passed / 12 skipped;
  battery GREEN 26/26 + kana 53 and the f2750/f33692 vision proofs ran on this same
  image. Entry: the pass-162 file in docs/passes/.
- **Pass 161 (2026-12-17)**: the 0x6DEBBC attribution hunt - read watchpoints blind to
  cart reads (proven-live `0x086DF5CC` control silent on the feedback frames; RAM-write
  controls fire), no literal references to either family, A's `[ptr][0x11000000]
  [0x63000000]` table shape also wraps live rec slot `0x6D7B08`, warp grammar mismatched,
  A's neighbors are match banter -> context beyond pass 34's HINT-driven frontier. Bug
  stays OPEN with refined evidence + the pass-119 rewrap width gate as mitigation.
  Negative result in `docs/re/ramwp.md`. Entry: the pass-161 file in docs/passes/.
- **Pass 160 (2026-12-17)**: name-keyed battery - mgba_run scans frames until the screen's
  screenkey holds and shoots there; qa_shots shoots by screen name; the baseline frame column
  is the resolved frame. Window = whole VRAM minus the 0x400 palette + OAM (maps are
  JP/EN-identical by construction - the engine uploads glyph tiles to the same indices on
  both ROMs). tools/screenwin.py declares + repins; collision report clean. Bugs fixed on
  the way: resolver hexdigest comparison, ROM-tagged shot names, bind/reset order, repin
  idle span. tests/test_resolver.py + tests/test_screenkeys.py pin it. On-screen proof:
  options f2279 + title f4108, both vision-confirmed. Update run exit 0; compare re-run
  GREEN 26/26 rows + kana 53 (exit 0, 15:35). Bug-state vision sweep 15:17: typed pill +
  cursor (name_entry_type f1171/f1203), confirm-dialog name line (name_commit f1380),
  rename confirm (rename_confirm f2750), science-room banner (campaign_tutorial f3060),
  story/tutorial bubble fit - all LLM-vision-verified on this build. Entry: the pass-160
  file in docs/passes/.
- **Pass 159 (2026-12-17)**: the "VRAM is not a test" ruling lands (AGENTS.md Rulings +
  coding-standards "Rendered-text proof" with the reviewer bounce clause + reviewer-brief
  cross-ref); the problem-course quiz feedback pair proven on-screen = 0x6DF5CC/0x6DF60C via
  the new cold route tools/routes/quiz_feedback.txt; 0x6DEBBC/0x6DEBC8 attribution stays
  OPEN per the rule. Entry: the pass-159 file in docs/passes/.
- **Pass 158 (2026-12-17)**: round 9's two JP screens - the Management / Options / Rename
  confirmation (`cramped_name.ss0`) and the problem course's 正解です。 - trace to one tool gap:
  `textex.py`'s inline pass claimed a string start only after a NUL byte, but this ROM's pools
  also start strings behind embedded `0x08xxxxxx` pointer words (rename confirm `0x6FDFB8`, slot
  `0x6FEA1C`) and behind `TAG000000` opcode words (正解です。 `0x6DE960`, slot `0x6DEBBC`; its
  不正解です。 twin follows a NUL, which is why only one of the pair leaked). `string_start` now
  accepts all three layouts and rejects text/data words; a fresh extract claims 13 more slots
  (216/216 streams byte-exact, inline 5,944 -> 5,957, rows 7,395, targets 6,954): 6 rank-record
  arrows (streams `01B9D8` + the re-keyed `01CC34`, all `0x080FDC` `↓`, EN == JP), the hiragana
  palette row `0x036FB4` (JP-keep via `LOW_KEEP` 22), and 6 translated display strings
  (`0x6C767C` / `0x6D32A8` / `0x6DEBBC` / `0x6F0894` (Cyrillic button glyphs kept) / `0x6FA208`
  / `0x6FEA1C`). Two regression tests pin the rule and the 13 claims; pins updated (jptwin
  SANCTIONED += `0x036FB4`, overlay 7,396 rows). Gate WSL **555 passed / 12 skipped** (+2).
  Build `a449801b...` (38 stages); the 8 repointed slots verified in the built ROM; rename
  confirm on-screen English via the new route `tools/routes/rename_confirm.txt` (f2750).
  Battery: PENDING. Unreleased - rides the next patch. Entry: the pass-158 file in
  docs/passes/.
- **Pass 157 (2026-12-17)**: v0.8.2 cut - the user ordered push + a patch release. Both known
  v0.8.1 bugs (entry bound, pass 152; name pitch, pass 154/155) are fixed and pinned by pass 156's
  7 capstone tests, so the current build (6311d964..., crc32 `EFA3606A`, 38 stages) ships as v0.8.2.
  Tag `3133059` (build commit); release-docs commit follows (pass 151's placement). BPS
  self-verifying (base crc32 `04129A22`, result `EFA3606A`), 352,777 B sha1 `4b24ed2c...`; GitHub
  release via the REST API (gh absent; token from `git credential fill`, mirrors passes 125/133/151);
  README refreshed to v0.8.2 (it lagged at v0.8.1). Clean rebuild reproduces sha1 `6311d964...`;
  suite green 553/12; on-screen + battery verified in the round-8 closure against this
  byte-identical build. Entry: the pass-157 file in docs/passes/.
- **Pass 156 (2026-12-16)**: round-8 regression tests land - the user's "create a test around
  every bug fix" instruction. `tests/test_name_entry_bounds.py` (2: the guard cave skips the copy
  once the counter is at the bound; guard bound == recorded bound == 6) +
  `tests/test_name_narrow_pitch.py` (5: queue cave relays at the narrow stride; shipped queuehook
  TSV == generator output; both pitch writers trampoline to the halving caves; the two caves differ
  only in the return pool word; halving touches table-hit codes only). Capstone disassembly of the
  patched ROM - no emulator, no build. Mutation-probe-verified sensitive (bound 6->7, pool word,
  return word mutations all fail the assertion). WSL gate green **553 passed / 12 skipped** (was
  546/12); the 2 host-python mGBA failures are the Linux `.so` shim the Windows interpreter cannot
  load - they pass under WSL. Unreleased - rides the next patch. Entry: the pass-156 file in
  docs/passes/.
- **Pass 155 (2026-12-16)**: round-8 bug 2, dialogue half FIXED - the confirm dialog's name line
  now lays out at the body's narrow pitch (stride 6, matching the ASCII body line). Root cause:
  the layout producer's full-width path writes the record X from its own pitch load at 0x40AA0
  (the 0x4093A wrap-check writer, pinned first, only feeds the x+advance-vs-limit compare -
  measured inert for layout). Fix: second trampoline at 0x40AA0 -> cave 0x08FFFE38, a
  byte-identical copy of the 0x08FFFE00 table-scan cave (only the return pool word changes,
  0x08040AA9) - table-hit name chars advance (pitch+sign)>>1 like the half-width path. Proof:
  dialog queue 0x0202FA90 stride 12 -> 6 (X=44..80, f1660/f1722, work/qa/namepitch2); pill
  queue byte-identical (stride 7 - pass 154's X adjustment owns it). Suite green (546/12,
  text-index.md regenerated for e13); battery 26/26 rows + kana 49 counts, zero drift.
  Unreleased - rides the next patch. Entry: the pass-155 file in docs/passes/.
- **Pass 154 (2026-12-16)**: round-8 bug 2 FIXED - the queue cave's X-adjustment re-lays every
  remapped record at the body's narrow pitch (X_i = base + i*7). Pass 153 pinned that the
  shipped cave remaps the code16 but never writes the X byte, so the pass-150 narrow glyphs
  keep the producer's wide 14 px advance. Fix: a few Thumb-1 instructions in
  tools/queue_hook.py CAVE_CODE recompute each remapped record's X as base + i*7 (base =
  record 0's producer X = 131, read once before the loop; i = slot_offset/4); the strb sits
  inside the match branch, so only remapped (name) records are re-laid - body/keyboard/kana
  keep the producer's X. patches/code_queuehook.tsv regenerated, build.py run from this tree.
  Proof (byte + pixel): queue 0x0202FFB8 WRAM at f1500 - base X stride 14
  (131/145/159/173/187/201), fix stride 7 (131/138/145/152/159/166), code16 identical 0x0057
  both sides (pass 150 already fixed the art; this fixes the advance); on-screen the shipping
  f1500 pill fuses the six glyphs narrow vs v0.8.1 stretched (work/qa/namebug2/pill_compare.png).
  Both pass-153 gating legs resolved: read-back (measure 0x40D00/render 0x411E0 consume the X
  byte, the rewrite lands) + centering (left-anchored, rec0 stays 131, no re-centering term).
  Scope = composer queue (pill + cursor measure); layout/dialog is a separate producer instance
  (records step 12 vs 6, pass 153) whose pitch writer stays unpinned (pass 128/129) - a
  non-composer surface still showing doubled advance needs its own pin + X-adjustment (next
  name-work item). Suite green under WSL. Entry: the pass-154 file in docs/passes/.
- **Pass 153 (2026-12-16)**: round-8 bug 2 ROOT CAUSE PINNED (docs only) - the shipped
  queue-hook cave remaps the code16 at record+0 but NEVER writes the X byte at record+2;
  the producer's record builder sets X at the wide 14 px pitch (x = 0x83 + 0xE*i,
  `strb [r2,#2]` = printer[0xC4]+offset), so the pass-150 narrow glyphs keep a doubled
  advance. Fix shape (cave X-adjust `X_i = base + i*7`) + the two gating open legs
  (read-back: does measure/render consume the queue X byte or recompute it; centering:
  narrowing may shift the name left unless base re-centres) in
  docs/re/name-entry-doubling.md §20; scratch-proof gated, fix NOT yet attempted.
  Entry: the pass-153 file in docs/passes/.
- **Pass 152 (2026-12-16)**: round-8 bug 1 - the name-entry panel allowed one more char than
  it recorded. Root cause: the mode-2 composer writes the glyph at base+6+counter*2 (bl
  memcpy, 0x37004) BEFORE the increment+clamp, so with bound 6 press 7 lands the glyph in
  the NUL slot (base+0x12) while the recorded length stays 6 - typed/pill/registered
  disagree. Fix: a guard cave at 0x16AD40 (patches/code_nameguard.tsv, build stage 37)
  intercepts the memcpy and skips the copy when the pre-increment counter (scene+0x18) is
  already >= 6; the increment+clamp path is untouched, so the counter still clamps to 6.
  The cave bound 6 must equal code_namedouble's bound. On-screen proof (built ROM,
  mgba_run, tools/routes/name_entry_7press.txt): 6 glyph slots + NUL intact, recorded 6,
  presses 7-8 no-ops, pill shows exactly six glyphs. Suite green (546 passed / 12 skipped).
  Entry: the pass-152 file in docs/passes/.
- **Pass 151 (2026-12-16)**: v0.8.1 cut - BPS self-verifying (base crc32 `04129A22`,
  result `C799032E`), REST-API release (gh absent; token from `git credential fill`,
  mirroring passes 125/133), README refreshed to v0.8.1 (it lagged at v0.7.1 - the v0.8
  cut never updated it). The round-8 bugs above are recorded in the notes' Known Issues.
  Entry: `docs/passes/pass-151-...-the-round-8-report-carries-two-open-bugs.md`.
- **Pass 150 (2026-12-15)**: playtest round 7's three savestates (3-glyph first keypress,
  typed-vs-pill-vs-registered discrepancy, wide name) all trace to the pass-148 cave walk:
  it read the next pair's wide key instead of the ascii halfword and stepped 2 over the
  4-byte queue records (x,y halfwords as codes, bound #12 = first two records only), so
  records 3-5 plus the producer's trailing-space pushes stayed wide = the phantoms.
  Fixed ([r3,#2], step 4, bound #24), TSV regenerated. Proof: scratch `work/p150/proof.gba`
  - pill one narrow glyph per press; `name_commit` f1400 dialog narrow AND its layout dump
  shows WIDE 0x8276 records rendering narrow (the layout/blit path draws them body art
  post-e04); poked ① line 0x7246A8 with name copies poked at f900 shows the expanded name
  narrow in the blue bubble (f5215). The queue path (pill) and the layout-buffer path
  (dialog/bubble) render wide codes differently - the hook is needed only on the queue.
  Entry: `docs/passes/pass-150-...-every-name-surface-proves-narrow.md`.
- **Queue hook ships as build stage 36 (pass 148, 2026-12-15)**: `patches/code_queuehook.tsv`
  (generated, header comment says so) appended last to build.py GFX_STAGES: site
  0x08043254 BL swap, cave 0x0816AC88 (T1-only remap walk), table 0x08E2246C = 78
  (wide16,ascii16) pairs + sentinel; buffer/save stay WIDE, old saves render narrow
  through the same chain. GOTCHA: apply_tsv parses off with int() = decimal - the first
  %X emission drifted the site to 0xa8f6 and the drift assert caught it. Build sha1
  `9be01992...`; hook bytes verified in the build; smoke ok; battery: drift = the two
  name-rendering rows only, re-pinned; kana 46 match; text-index e11. NOT released:
  BPS + GitHub wait for the user's go. Entry: `docs/passes/pass-148-...-off-field-is-decimal.md`.
- **Narrow-name remap run 20 verdict (pass-147 + §9 addendum 19)**: file-select/LOAD
  list name line NARROW on both ROMs (case i): patched vs unpoked pixel-identical at
  f2400/f2600 (reload_load map pinned with a recorded save: FILE SELECT f2400) and at
  the interrupt-slot screen f7500 (diff = (195,113,214,132) badge region only); the
  name row = 8 narrow W cells (8 px cell vs the 16 px wide-W reference); rank-record
  leg VOID (the RECORDS screen carries no player-name field; f2800 shot with a save
  present); save-protocol gotcha: --sav writes the SRAM back at exit (copy saves
  between legs) and scratch_en19.gba is the plain copy (real = scratch_en19_real);
  feature proven end-to-end; not shipped.
- **Narrow-name remap run 19 verdict (pass-146 + §9 addendum 18)**: doubling-patched
  English-scratch proof green - six narrow glyphs on the entry pill with cursor, the
  confirm dialog's name line already NARROW on the English ROM and pixel-identical
  base-vs-patched (the dialog is not a queue consumer at draw time; run-18's "dialog
  stays WIDE by design" is VOID, banner in pass-145 + addendum 17), no-op gate green
  on the English ROM, kana wide, overflow guard identical, save side untouched (wide
  codes; r15.sav boots clean). Residual: file-select + rank-record name fields
  unobserved (route/sav navigation misfires; named risk: a wide-printer file-select
  would show pill-narrow + file-select-wide). Not shipped.
- **v0.7.1 published (pass 133, 2026-12-14)**: release "Hikaru no Go 2 (GBA) English -
  v0.7.1 (2026-12-14)", Latest; body `dist/notes-v0.7.1.md`; asset
  `Hikaru-no-Go-2-English-v0.7.1.bps` 352,112 B (sha1 `356120e8...`, sha256 `c0b945f5...`).
  Scope since v0.7: pass 126 rebalance (846 slots) + pass 127 field-left + the
  corpus-balance gate (4 tests; check 540/12). Known issue carried in the notes: names
  still render at the wide pill pitch; the narrow-art swap is RE-blocked (pass-129
  addenda 1-4) and run 6 resumes on the user's go.
- **Narrow-art run 6 verdicts (pass 134, entry addendum 5)**: pill caller
  pinned - glyph rows feed blit 0x726C from the fn at 0x48E4 (`bl 0x726C` at
  0x4918); 0x49C4 is the plate-stripe uploader (32 uniform tiles EWRAM
  0x020319A8+i*64 -> VRAM 0x0600F000+i*64), not the caller. SRCBUF = EWRAM
  0x020329B8, row stride 0x1000, 2 rows; glyph band staged at row+0x27 by the
  input-path word store pc 0x00A4D4 (x1/press) + printer store 0x42C0A
  (x1/press); single staging copy (the +0x427 band is zero at f1169).
  [blit_sp+0x84] base measured 0 on all 17 pill CLEAR hits (flag bit7=0 ->
  0x72AE; the SET-path byte+base remap at 0x7358 never runs on the pill).
  On-screen glyph pixels = 4bpp BG tiles at VRAM 0x0600C427.. (row spans
  C000/D000), byte-identical to SRCBUF+0x27 at f1169/f1180. BLOCKERS: pin 2
  code->slice index rule (positional-vs-code not separable on
  name_entry_type - all six presses land 0x82CA; next probe = distinct-code
  route + source load of the 0xA4D4 helper chain 0xA460/0xA490/0xA4CC and
  0x42C0A) and pin 5 composer narrow index (candidate 0x40EA6-0x40EB4
  unverified; next probe = printer control fields +0xC8/+0xCC/+0xCE
  body-vs-pill write-watchpoints, then the fetch-burst atlas index). Pin 4's
  write channel (src+0x27 -> dst+0x427) is a sub-blocker, not a repaint
  blocker. Pitch rows 7321028/225542 stay UNSHIPPED. Tooling: blitwp.py,
  vramdiff.py; mGBA WRITE watchpoints fire on VRAM (ramwp's are reads-only) -
  that unlocked pins 3/4.
- **Narrow-art run 7 verdicts (pass 135, entry addendum 6)**: pin 2's
  positional-vs-code tie broken by the distinct-code route (slot 3 takes two
  codes at the same position: press 4 わ 0x82ED idx 65, press 5 っ 0x82C1 idx
  90): the slot-3 cell region 0x02032AFC..0x02032B94 fills with わ art and
  blanks with っ (26 addresses differ, position constant) => CODE drives the
  art; but the band is COMPUTED (function 1 packs/masks/accumulates the
  record field [r3]), not a verbatim ROM-slice copy, so the exact
  code->art-cell formula stays open at function 1's [r3] source. Staging
  corrected vs addendum 5: 0x42C0A = art writer (str r0,[r2] x1/press),
  0xA4D4 = CLEAR fill helper (clear-then-write). Pin 5: of six printer
  fields watched (+0xC4..+0xCE from 0x0201C8A8) only +0xC8 is written during
  typing (336 hits, all pc 0x008EE8, constant 0x0C per-frame refresh) =>
  control fields cannot carry a per-glyph atlas index; the 0x40EA6-0x40EB4
  candidate neither verified nor refuted; fetch-burst tile index (0x40EBC
  family) untraced, needs a read-side harness. Repaint proof correctly not
  attempted. Tools: glyphsrc.py, routes/name_entry_distinct.txt. Evidence
  logs in gitignored work/run7/. Pitch rows still UNSHIPPED.
- **Narrow-art run 8 verdicts (pass 136, entry addendum 7)**: pin 2's
  code->atlas idx is TABLE-driven - bsearch caller 0x080435CC is the sole
  reader of table 0x08688A44 (1224 (code,idx) u16 pairs: 0x82CA->214,
  0x82CB->215, 0x82CC->216, 0x82ED->249, 0x82C1->205); idx->cell is
  positional; staging is clear-then-write per press (0x0800A4D4 zeroes the
  band, composite writer 0x42BE0-0x42C06 under mask table 0x08689DA8,
  str at 0x42C06 = run 7's pc 0x42C0A); the blank pair reproduced on the
  run's own watch (f1275 わ fills slot-3 cell 0x02032AFC.. with 7 art words,
  f1311 っ writes zeros - tsu's idx 205 is allocated between consecutive
  neighbors, so the blank is an EMPTY wide-atlas slice for small kana).
  DEATH PROVEN: the staged words are not a verbatim transform of any ROM
  data - 12-permutation search (le/rev/nibswap/nibstream/colmajor/planar
  msb+lsb x fwd+rev) NONE in the 16 MB cart on both frames, absent from
  clear-stage EWRAM+IWRAM+VRAM dumps (tools/bandbytes.py). OPEN leg: the
  art-source read - compressed atlas / staging-time palette-domain remap /
  transient decoded copy each need an art-writer-hit mem dump or a codec
  trace; A094 (0x0800A094) is NOT live on this path (runtime 0x0201D9B4 =
  0x00007D20 invalid base - live bankbase catch needed); 0x42CB4 =
  occupancy-gap walk, never touches pixels. Pin 5: producer fill pinned
  (x8 = printer[0xC4]+x, y8 = printer[0xC6]+y, r5 = (r5&0xFFFF0000)|code16;
  cap 0x2f at 0x40EC2; 0x43280 = glyph-class predicate feeding the
  half-width bit1 gate); 0x40EA6-0x40EB4 REFUTED as atlas index (it is the
  coordinate-rounding path, round(i16/2) - corrects addendum 6); consumer
  tile index OPEN and no body-text-surface comparison cut yet. Commits
  470c48155e (interim) + 39bfafd660 (final) - document-as-you-go ruling in
  action. Pitch rows still UNSHIPPED.
- **Narrow-art run 9 verdicts (pass 137, entry + §9 addendum 8-9)**: pin 2
  RESOLVED - writer-pc-gated SRC capture (156 hits) proves the source is a
  verbatim ROM nibble window `P + 6*row + col - 4` (6 = round(w/2) 4bpp row
  stride), 5-byte window, nibbles lo->hi, hi(b0) discarded; staged nibble =
  `(src != 0 ? src + R : 0)` with `R = (rec[0x12]*3+6)&0xF` applied by the
  composite writer at staging time (numeric check HITs 49-64). Run 8's
  compressed-atlas and transient-copy hypotheses DEAD, staging-time
  palette-domain remap CONFIRMED; explains bandbytes.py 12-perm NONE.
  Bankbase catch CLOSED: slot live (21 read hits, all via the A094 helper
  0x0800A094/0x0800A0A4), live value 0x087D6C20 = valid ROM 9-word offset
  table, installed by a DMA/BIOS path invisible to CPU watchpoints; run-8's
  "invalid base" was a corrupt-hexdump-row misread (glyphsrc.py harness bug
  found+fixed). Pin 5 consumer rule RESOLVED: bsearch 0x080435CC has exactly
  5 callers, the printer family holds the only queue readers (measure pass
  0x08040D00-0x08040D90, render pass 0x080411E0-0x080412B2); render rule
  `code > 0xFF` -> w=h=12, src = A094(2) base + 72*bsearch(code); `code
  <= 0xFF` -> w=6,h=12, src = A094(5) base + 36*code; NO surface-class
  term -> same code on any printer-fed surface gets identical src+dims, so
  the pill-vs-body tile-index divergence is a PROVEN NEGATIVE at code level
  (visible divergence lives in producer advance/pitch + source tone
  domain). Body leg OPEN: the f1400 dump shows pill band chunks at
  0xC020/0xC060 (staged SRCBUF verbatim, tones {0,7,8,9}) plus a 1-bit-tone
  {0,7} region at 0xE000-0xE060/0xE480/0xE4A0 that is neither verbatim ROM
  nor a +R remap of a 4-tone source -> a second 1-bit atlas on an unlocated
  path; map-grid identification inconclusive (no clean pill run in 16 map
  candidates). REPAINT GATE NOT MET: the narrow carrier covers only codes
  <= 0xFF - full-width name codes have no narrow slice in this atlas
  scheme, so "narrow body art in the pill" is not expressible as an
  index/advance patch without locating the 1-bit atlas first. Commits
  cc84638 (interim) + 6b72e04 (final); probes tools/t_binding_run9.py +
  tools/t_u8cons_run9.py. Pitch rows still UNSHIPPED.
- **Narrow-art run 10 verdicts (pass 138, entry + §9 addendum 10)**: leg A -
  expressibility INEXPRESSIBLE as an index/advance patch: static read of the
  three composer pools (tools/composer_pools.py, pass-100 addresses) shows
  hiragana 0x086880B4 / katakana 0x08688178 / alnum 0x0868823C each emit
  only SJIS 0x8140..0x8443-class codes (97 each, ZERO <= 0xFF); the composer
  is a single function indexing the active mode table, so no mode can store
  a narrow-covered code and with pin 5's render rule the narrow carrier
  never engages for a name. Leg B - body leg CLOSED: run 9's {0,7}-nibble
  regions (0xE000 len 0x80, 0xE47C len 0x44, 0x157E1 sparse) are period-2
  stripe/dither fills (bytes 0x00/0x70), not glyph atlases; NO 1-bit atlas
  is resident; the map-write route was not needed (pin 5 surface-blind
  render + leg A all-wide codes close the body leg orthogonally). Evidence
  is static (base ROM pools + gitignored work/run9/vram_pill.bin); probes
  tools/composer_pools.py + tools/dump_tones.py committed. Remains a user
  decision: (a) render-time code remap (latin/digit names only), (b) author
  new narrow art for the pool codes (the only route that delivers every
  name), (c) accept wide (zero work). Commits 858ce6637c / be56e79295 /
  bac7501a70. §6 proof not attempted (gated); pitch rows UNSHIPPED.
- **Narrow-name remap run 11 (pass 139, entry + §9 addendum 11)**: user
  decision (a) = render-time remap. STEP 1: tools/remap_table.py derives the
  table from the three pools (hiragana 12 / katakana 12 / alnum 87 map;
  78 unique codes: digits 0x824F-0x8258, A-Z 0x8260-0x8279, a-z 0x8281-0x829A,
  space 0x8140->0x20, + symbol set); kana and the alnum pool's 10 stay-wide
  codes (brackets/circle/square/diamond/arrow + Cyrillic A/B/G/V) get no entry.
  STEP 2: remap site = the producer queue-fill at 0x40DF0, so the measure
  pass (0x40D0E read / 0x40D1A code<=0xFF branch) and the render pass
  (0x41212/0x41236) read the SAME remapped code from the {code16,x8,y8}
  queue at printer+4 -> consistent pitch AND glyph; the queue is render-side
  scratch, the save keeps full-width codes. Guards: the producer is
  dispatched only for type==1 (0x43234) and the remap is value-conditional
  on the 78 codes whose sole source is the name composer (mode byte
  scene+0x22), so dialogue/bubble icon+kana stubs are untouched. Narrow
  carrier holds ASCII incl. space (both passes special-case 0x20 beside
  0x8140). Tooling: tools/callerscan.py corrects blsites.py's
  lo&0xF000==0xF000 pre-filter (forces J1=1, misses ~half of BL sites ->
  unsafe "0 callers"); sanity-checked 0x4918->0x726C. Commits d63bcc7 /
  84f7ea2 / 47fe29c / 91158d3. STEP 3 (scratch proof) ATTEMPTED:
  tools/name_remap_patch.py builds trampoline 0x08FF26C8 + 772-entry table
  0x08FF27C8 + hook 0x08043254 (type==1 producer dispatch) and applies to a
  scratch ROM, but the patched pill renders BLANK (baseline shows the 6 wide
  glyphs). Static+WRAM narrowing: narrow-carrier Latin art CONFIRMED present
  (A094(5) base 0x0880C57C, slot 0x41 glyph nibbles, space 0x20 blank),
  glyph-table set idx2 narrow fields SET (6x12/36/C5), trampoline table-index
  verified - so the blank is in the narrow render/stage/pitch path, not
  missing art/fields/index. Proof NOT met; next run watchpoints composite
  0x41C60 + art-writer 0x42C0A narrow branch + advance gate 0x43280. Patch
  rows in work/nameremap/patch_rows.txt (unshipped); §6 proof gates ship.
  Run-11bis bisect (2026-12-15): a no-op control (hook+trampoline kept, table
  zeroed, work/nameremap/scratch_noop.gba) shows a THIRD name-entry state - no
  committed Name bar + empty top pill - vs unpatched (wide+bar) and full-remap
  (blank+bar), frame-stable at f1274/1440/1640. So the producer-queue trampoline
  perturbs the scene independent of the remap value (two defects: site fragility +
  blank narrow stage). Re-site the remap (measure read 0x40D0E / render read
  0x4121A, queues record+4 vs record+0xC) or de-side-effect the trampoline; then
  watchpoint composite 0x41C60 / art-writer 0x42C0A / advance 0x43280. Proof NOT
  met; pitch rows UNSHIPPED.
- **Narrow-name remap run 13 verdict (pass 140, entry + §9 addendum 12)**:
  the producer-queue remap site is INVALID on three grounds - (1) the type==1
  dispatch (0x43254 -> producer 0x40DF0) is generic per-object-type, not
  name-scoped (gates [r4+8] bit0 / [record+0xF4] bit0; the pill caller 0x48E4
  is a static blit wrapper via 0x79618 -> 0x726C, not the text path, so no
  name-specific caller-side copy exists to hook without scene-object RE);
  (2) even the zeroed-table no-op trampoline flips the name-entry UI to a
  third state (no Name bar + empty pill) - site fragility, prime suspect the
  [record+0] count walk; (3) queue-offset mismatch - the producer epilogue
  0x40FFE stores the glyph count u32 at [record+0] (+ bit2 dirty) and fills
  the queue via a moving r10 (+4/glyph), while measure reads record+4 and
  render reads record+0xC (driver 0x42E60; render 0x41100 jump-tables on
  [r6+0] modes 0-4). Candidate fix landed with pass-140: cnt==0 guard
  (cmp/beq) in the trampoline walk - the do-while underflows when the
  producer fills no entries and still returns 1 - UNVERIFIED. Run 14
  BOUNDED: STEP 1 WRITE-watchpoint evidence (queue truth / no-op root cause
  / count semantics), STEP 2 fix + no-op regression gate, STEP 3 the blank
  (0x41C60 / 0x42C0A / 0x43280), STEP 4 full proof set; HALT if the site
  cannot be made side-effect-free + correct (fork to the user). Proof NOT
  met; pitch rows UNSHIPPED.
- **Narrow-name run 17 verdict (pass 144, entry + §9 addendum 16)**: the
  in-place edit forms are ruled out and run 16's one-glyph+cursor is
  root-caused. Bl-caller scan: the shared byte-copy helper 0x0800A460 has
  >=4 BL callers (0x080002F2 / 0x08003000 / 0x08018F32 / 0x0801D9BA+, scan
  truncated) -> helper edit dead; the composer-caller tail 0x36FD4-0x37008 is
  densely packed (~0x34 B across three mode tails) -> in-place edit dead; and
  conditional-length alone is INSUFFICIENT: the DST stride is hardcoded
  cursor*2 (lsls #1 in all three mode blocks), so a 1-byte write leaves a 0x00
  odd-offset byte that the producer's NUL-terminated byte-string parse
  (0x40E90-0x40FB8, predicate 0x43280) reads as terminator -> one glyph +
  cursor. Viable forms left: (i) variable-stride free-space hook at the
  composer caller 0x36F80 (byte-offset counter, +1 mapped / +2 kana) - scene
  code, not the run-14 poison printer dispatch; (ii) queue-level code16
  remap, re-evaluated now the measure window is confirmed on-path
  (0x40D12/0x40D32) - would leave buffer/save wide (old-save compat moot) -
  but the idx-cache fill link (printer+0xF88, fn1's input) is still unwatched.
  Run 18 dispatched: close that link on evidence, choose the form, zeroed-table
  no-op regression gate before any proof.
- **Review round closed (2026-12-14)**: two-axis code review of
  `v0.7...20e2bf1` (fixed point the user supplied); fixes in `d7ba31863d`
  + `274c5a6057` (tool-map lines, superseded banners on the pass-128/129
  heads, `--find` single-source read, EOL normalize, patch-header
  attribution); the 4 record-cap-blocked + 234 left slots stand as documented
  leave-classes (merge exceeds the 64-record layout buffer / unmeasured
  surface; the 234 concentrate 228-deep in the 0x6xxxxx pointer-table band -
  e.g. table 0x6B1440's 24 character-comment slots - surfaces never measured
  on-screen, so measuring them is the follow-up round that would close the
  rule). Report chat-only; commits local, push pending the user.
- **vramfull dump fix (pass 130, 2026-12-14)**: `region_bytes("vramfull")` read
  mGBA's render-side native image (stale mid-run, synced at run end only); it now
  returns the CPU-side 0x18000 region zero-padded to 0x20000 (byte-equal to the
  native head, live at every frame), and `--find` scans the same live region.
  Regression test `tests/test_mgba_vramdump.py` straddles the typing window
  (1300-1400 is static VRAM and would pass on a broken reader). Pass-129 entry and
  §9 addendum carry CORRECTED notes. Entry:
  `docs/passes/pass-130-...-now-cpu-side-and-live.md`. No ROM/text/stage change.
- **Name run left-anchored (pass 127, 2026-12-13)**: the user's "the beginning of the
entry field, with the cursor has to be moved left within the pill" - template x
origin + caret base shifted one pitch left (0x6FB5BC / 0x37108); stage line
patches/code_namefield.tsv + build.py stage 35. Gates 317/10 green at commit
2e7b96e; build sha1 ae5a86f... 35 gfx stages; smoke ok; integration battery 26/26
rows + kana 46 match the same bytes. Entry:
`docs/passes/pass-127-...-and-the-caret-base.md`.
- **Text-flow rebalance (pass 126, 2026-12-13)**: playtest rounds on v0.7 kept reporting
JP-broken English lines (classroom dialogue, tutorial bubbles). `tools/rebalance.py` repacks
every multi-line slot under measured per-surface budgets (story 30 / lesson 22 / label 10;
problem region and low-band fields keep their line count; inline band caps at the string's
proven native width; no-budget surfaces untouched) - greedy max-fill word wrap, minimum line
count, one-column orphan pull-down. 846 slots repacked, 4 record-cap-blocked left; overlay pin
`6a742586...`. Battery drift reviewed by eye (24/26 rows = reflow footprint, no clipping on
the eight adjudicated pairs; empty EN name pill = ruling 24 trademark), baselines re-pinned
(kana 46 - kanahunt scans `build/*.ss0`, the user's `line feed 4.ss0` post-dated the old pin).
Smoke ok. One-off pass-122 fixers moved to `tools/oneoff/`. Entry:
`docs/passes/pass-126-...-inside-proven-surface-budgets.md`.
- **Name doubling shipped (pass 124, in v0.7)**: 6 full-width chars, six-step on-screen proof
  green; F1 halfword `0c22` @ `0x36F2A` keeps an overflow press-7 pair out of the live
  id-pair byte at SRAM 10525. Gate-breach recorded (v0.6.1 shipped the patch pre-gate while
  the TSV stayed untracked). Residual cosmetic: a clipped 7th glyph flashes press-7..reset,
  self-heals. Entry: `docs/passes/pass-124-...-live-id-pair-byte.md`; RE record §7.
- **State**: v0.7 published 2026-12-13 on the user's go (pass 125): release "Hikaru no Go 2
  (GBA) English - v0.7 (2026-12-13)" (id 480700122), tag `v0.7` at commit `b03868c` (the tree
  the shipped ROM built from), not a prerelease, holds Latest; body = `dist/notes-v0.7.md`,
  asset `Hikaru-no-Go-2-English-v0.7.bps` 352,160 B (sha256 `5b3dddea...`, API digest
  matches). Previous: v0.6.1 published 2026-12-13 (pass 122 segment), v0.6 2026-12-11 (pass 113).
  Entry: `docs/passes/pass-125-...-bps-and-the-notes.md`.
- **Science-card fix (pass 123, 2026-12-13)**: playtest on the user's savestate
  `build/science room.ss0`: the 葉瀬中 理科室 transition banner read "HAZE JH - SCIENCE ROOM"
  in FONT3 3x6 - "too small and unreadable". Root cause: the pass-58 one-off typeset the
  22-char one-line string at house GLYPHS (131 px > the 96 px band) and fell back to FONT3.
  Moved to `gfx_hg05plate.BANDS` as 0x991D28, the two-line Ki-in recipe: HAZE JUNIOR HIGH
  rows 0-6 / SCIENCE ROOM rows 8-14, 5x7 caps white 15 on the shared HG03 plate, full name
  (glossary approves no short form for 葉瀬中). 48 rows + the header line left
  `patches/gfx_campaign_titles.tsv`; `patches/gfx_campaign_cards.tsv` regenerated over 15
  pairs (additive diff, existing rows byte-identical); the cards test PAIRS + 0x991D28.
  Gates: build sha1 `2ee6523d...` 34 stages; check 535 passed / 12 skipped; on-screen f3000
  banner legible at 1x (JP/EN side-by-side `work/qa/science_card_jpen.png`); story bubbles in
  the same scene complete inside the bubble (the "Hikaru lef" frame is the typewriter);
  battery 26 diff rows unchanged (no row shoots the banner frame ~f2950-3200), kana gate
  pinned the user's savestate as a new shot (count 0 - static file, old card is Latin).
  Entry: `docs/passes/pass-123-...-font3-fallback-was-unreadable.md`.
- **Text flow fix (pass 122, 2026-12-13)**: User requested multiple times: "review all the text
  flow and make sure no overflow and no going to the next line if unnecessary, not even if the
  japanese did". Root cause: enwidth audit checked if English lines fit within corresponding
  Japanese line widths, which was too conservative. Fixed: (1) updated enwidth.py to check against
  surface budgets (measured on screen) instead of JP line widths; (2) removed 792 unnecessary line
  breaks via `fix_unnecessary_breaks.py`; (3) fixed all 131 overflow violations by adding line breaks
  (114 automated + 17 manual); (4) re-enabled all test assertions. Gates: 316 tests pass (all
  assertions active), enwidth audit 0 violations, ROM rebuilt (sha1 `f1385db7...`), smoke ok, QA
  battery 26 rows green. All text now fits within surface budgets with no overflow. v0.7 still
  UNPUBLISHED pending the user's go.
- **Overflow round (pass 118, 2026-12-12)**: playtest round 6 reported clipped and
  mis-wrapped strings ("Now it is White's t", the illegal-point overflow, "The game is
  over. Which / side is winning?") plus the systematic JP-line-count mirroring. Fixed:
  517 problem-region reflows + 26 rephrasings + popup-clip shortening + 7C3384 lesson reflow
  + 5 CLIP line-count fixes (581 slots.tsv lines; pin `d2d597ce...`, 7384 rows, grammar
  unchanged). New tools `tools/rewrap.py` (fix) + `tools/textfit.py` (audit); `tools/enwidth.py`
  region corrected (problem bubble 22 hw x 3 lines hard-wrap; narration popup 19 hw hard
  clip; story 30 hw paginates). Gates: pytest 528/12, rewrap report 754/754 ok, textfit
  CLIP=0 (329 parity hits triaged), battery kana 43/43 + baseline 25/25, smoke ok - all on
  the local build (ROM sha1 `37c19498...`, newer than the final slots.tsv). **v0.7 not cut** -
  the release waits for the user's go (notes-v0.7.md + bps per pipeline).
- **Review + dialogue audit (pass 119, 2026-12-12)**: full review of the overflow round -
  dead rewrap branch removed, textfit `hw()` unified to the cp932-byte width model,
  `tests/test_rewrap.py` added (dp_wrap invariants + the problem-bubble corpus fit gate,
  so a future slots.tsv overflow fails pytest), README text-corpus section for the seven
  corpus tools, pass-118 parity wording corrected (`0x6DFE0C` JP 18 < EN 22 fits the
  26-cell briefing bubble). Dialogue-flow audit: `enwidth.py` default + `--inline` both
  report **0 over-budget slots corpus-wide**; rewrap 754/754 ok; textfit CLIP=0. No text
  changed, so the pass-118 build (sha1 `37c19498...`) and its battery/smoke results stand.
- **Next**: round 8 is CLOSED - both bugs fixed (pass 152 entry bound; passes 154/155 the
  doubled name pitch, pill + dialogue halves), committed + pushed (e289a91), UNRELEASED
  (the pass-152/154/155 fixes ride the next patch on the user's go). The narrow-name
  pitch-writer follow-up is DONE - pass 155 pinned the layout producer's full-width cursor
  advance at 0x40AA0 and trampolined it to cave 0x08FFFE38. Remaining work is all
  user-gated: the next patch release, the 8-char name extension (Queued slices below), and
  the small-glyph pick - pass 115: no smaller glyph set exists, the printer is at the CJK
  floor; A status quo (recommended) / B targeted per-surface / C full redesign. Gender
  toggle stays PARKED: the unselected pill kanji draws from shared tile `0x8156C0` (~17x
  re-blit, 254 px collateral); the only route left is a risky engine code-patch - do NOT
  re-attempt without a dedicated scratch-proven pass and the user's say-so (decision 14).
- **Vision is wired and verified**: `~/.omp/agent/models.yml` registers `spark/qwen4-35b-a3b-ud-q4_k_xl`
  (Qwen4, `input: [text, image]`) as `modelRoles.vision`. Do NOT re-edit models.yml/config.yml.
- **Standing constraints**: text in `text/EN/slots.tsv` is FINAL - do not rewrite strings,
  EXCEPT a user-ordered proven defect fix (the 2026-12-12 overflow round, pass 118, is the
  standing example: reflows/rephrasings inside the slot; the pin moves with the accepted
  change); the row-count/blob pins in `tests/test_slots.py` move with any accepted change.
  Full gate `python3 -X utf8 tools/check.py`. Trap paid 2026-12-11: a full `/tmp` tmpfs fails the
  pytest ROM fixtures ENOSPC - 230 "failures" that are disk exhaustion, not tree rot; clear
  `/tmp/pytest-of-*` before blaming the code.

- **Host model (paid for in pass 100; corrected 2026-12-11)**: this host is WSL2 - everything runs
  under WSL `python3` (3.14, bindings `lib.linux-x86_64-cpython-314`): repo tools, the mGBA paths
  (`tools/mgba_run.py`, `ramwp.py`, the `tools/qa_shots.py` battery (LD_PRELOAD shim + subprocess
  mgba_run), `test_mgba_state.py`), the full `tools/check.py` gate, and `tools/smoke.py` (the Mesen
  AppImage + vendored `tools/dotnet`; proven green 2026-12-11). The Windows-side half is history:
  Windows `python3` is the Store alias (fails) - repo tools and non-mgba tests ran under Windows
  `python` (3.12), and Windows `CreateProcess` on the Linux-only Mesen AppImage fails `WinError 216`.
  `-X utf8` for Japanese output. Visual proof: the vision model is wired (see the bullet above); the
  battery's numeric gates (pixel diffs, color counts, bboxes) stay the byte-level check.
- **Fresh-session gotchas** (paid by passes 74 and 83): HG02 label-record items are
  `[u16 y_attr][u16 x_attr][u16 tile][u16 0]` - x_attr is the SECOND u16 and the 0x8000
  shape bit can ride either word. Measure screen truth from decoded plate + attrs, not
  from screenshot pixel scans (pill borders and highlight inks wreck naive scans). And a
  **blank** plate is as much a failure as JP ink: the name composer indexes a 10-row
  spec table with `cells = ceil(bytes/2)`, so an over-long name draws nothing at all,
  silently - the JP cart never shows the symptom.
- **`build/*.ss0` are the user's mGBA 0.11 GUI save states** (a screenshot PNG with the state
  glued in a `gbAs` chunk), not plain screenshots and not the raw stream `mgba_run --state` wants:
  unwrap with `tools/shared/tools/ss_png2raw.py IN.ss0 -o OUT.raw.ss0`, then
  `mgba_run ROM --state OUT.raw.ss0`. `tools/qa_tour.py` has no state branch, so no tour row comes
  from these; the screens are covered by the `freeplay_game` / `freeplay_nigiri` rows. State shots
  freeze VRAM, never treat one as build proof.
- **Docs discipline**: pass recaps lived in this block until it hit 300 lines; pass 68 trims it to
  standing state - every trimmed recap ends in its `docs/passes/` entry. Keep this block short;
  rewrite it at every session end.
- **Settled, don't re-derive**: dump kinship `docs/re/kinship-with-game1.md`; text pools/tables/free
  space (pass 01, `docs/re/text.md`); dialogue width budgets (passes 11/18/118: problem
  bubble 22 hw x 3 lines no pagination, narration popup 19 hw hard clip, story 30 hw
  paginates); the proven route set
  (AGENTS.md + every `tools/routes/` header); the small-font rule: a derived glyph table gets a
  hand-drawn override when a letter *reads* wrong at a small size (`gfx_font` docstring + `HAND3` /
  the pass-68 `FONT4["W"]`), distinct-bitmap tests are not enough.
  The `0x6D3D80` mode-choice table (始めから/続きからプレイ): the 2026-12-10 "dead duplicate, do not
  chase" verdict was WRONG - corrected 2026-12-11 by on-screen proof. Its records (`0x6D3E6C`/
  `0x6D3F28`) do carry 0 u32 pointer refs, but the SURVIVAL menu still reads the table by a path the
  ref scan missed: repointing slots `0x6D3D80`/`0x6D3D84` to New Game / Continue changed the
  SURVIVAL footer 始めからプレイ -> "New Game" on the built ROM (`work/qa/p113/server.png/...f002200.png`).
  Lesson recorded for future settles: a 0-ref scan proves nothing about aliveness - only an on-screen
  delta does. The campaign-entry screen reading the translated copies at `0x6D7C5C`/`0x6D7C6B` was
  never in question; the SURVIVAL footer was a second, live consumer of the "dead" table.
  CORRECTED 2026-12-11: the options-screen (f2550) upper-left header IS a real defect - it renders
  JP オプション (white katakana on the black title strip, above the English "OPTIONS" banner),
  confirmed by eye on `work/qa/shots/options_en.png`. The earlier "not a defect" verdict was wrong:
  the byte scan + 0-kana pin only cover text slots and detectable font shapes, and the header draws
  from tile graphics they cannot see. (The two text strings the scan did find are fine: the translated
  `対局オプション設定を変更します。` at `0x6CF7FD`, and the orphaned ` オプション` at `0x6F165A` whose
  slot `0x6F1D24` was repointed to the overlay " Options".) FIXED 2026-12-11: tile redraw (SPEC row
  `0xEDD190` + `patches/gfx_options_header.tsv`), built-ROM shot eye-verified - see the Next bullet.

## Done
- **The problem-course quiz joins the battery; the bubble geometry gets one source -
  2026-12-12** - entry:
  docs/passes/pass-120-2026-12-12-the-problem-course-quiz-joins-the-battery-and-the-bubble-geometry-gets-one-source.md.
  The user's overflow report ("Where may Black not play ... A, B or C?") is now proven
  on-screen by the `campaign_quiz` battery row; full `--update-baseline` is green (26
  rows, kana 44 pinned, no drift on the existing 25); `enwidth.py` owns PROBLEM_LO/HI/
  WRAP/LINES and `rewrap.py` imports them - one geometry, one source.
- **The overflow round - the English line count is English's own, not the Japanese one -
  517 reflows, 26 rephrasings, popup-clip shortening, lesson cascade, 2026-12-12** - entry:
  `docs/passes/pass-118-2026-12-12-overflow-round-the-english-line-count-is-english-s-own-not-the-japanese-one.md`.
  The user's round-6 report: three clipped/mis-wrapped strings + "you keep the same number of
  lines in English as in Japanese". Root cause: EN mirrored JP's v breaks 1:1 into boxes that
  differ per surface (problem bubble 22 hw x 3 hard-wrap; narration popup 19 hw hard clip;
  story 30 hw paginates - pass 20's 26/4 budget for the problem stream was refuted by the
  screenshots). New `tools/rewrap.py` (word-boundary re-flow; never guesses a meaning-changing
  cut) + `tools/textfit.py` (corpus audit); `tools/enwidth.py` region corrected. 581
  slots.tsv lines; pin `d2d597ce...` moves with the change. Gates green: pytest 528/12,
  rewrap 754/754 ok, textfit CLIP=0 (329 parity hits), battery kana 43/43 + baseline 25/25,
  smoke ok. The heart-icon "Д" in 0x7A8FB4 is faithful cp932 (0x8444 round-trips), NOT
  mojibake - do not "fix" it.
- **The name doubling is feasible but not a blind patch - the save field and the plate already fit
  six; the constraint is the 4-slot input buffer, 2026-12-11** - entry:
  `docs/passes/pass-116-2026-12-11-the-name-doubling-is-feasible-but-not-a-blind-patch.md`.
  The user's overnight "twice as many characters" ask ("find a way"). Width = fullwidth (the root
  constraint). Cap = 3 via the clamp `cmp #3` @ 0x08037012, mechanism mapped by disassembly of
  0x08036F7E-0x3707A. The save field (13 B = 6 fullwidth + NUL) and the plate (10-char cap)
  already fit 6 - no save-format change, no old-save breakage. The only hard constraint is the
  4-slot input buffer + the clamp (~8 bytes short for 6+6); no clean in-place increment (any cap
  raise past 3 clobbers the terminator on the overflow press). Plans (a)/(b)/(c) documented in
  docs/re/name-entry.md. No code patch shipped - a blind engine patch would risk the published
  v0.6. Decision handed to the user.
- **The small-glyph look-into answered - no smaller font exists; the printer is already at the
  CJK floor, 2026-12-11** - entry:
  `docs/passes/pass-115-2026-12-11-all-text-small-glyphs-looked-into-no-smaller-font-exists-and-the-printer-is-already-at-the-cjk-floor.md`.
  The user's look-into (message cut off at "...use small glyph"): investigation only, report
  sent with options A status quo (recommended) / B targeted per-surface reduction / C full
  redesign. Engine facts: one printer family (composer `0x08040744`, object base `0x0202FA68`,
  metrics `+0x11C`/`+0x11E`, max 64 records/string), JP advance ~11 px = the CJK bitmap floor;
  no per-glyph SJIS->atlas table, no scalable font, the knobs resize lines not glyphs. New
  ramwp.md row pins the printer object base. No ROM/text/stage change; battery/smoke not
  re-run (nothing rendered changed).
- **The trailing 0x844x codes are icon glyphs - a heart, not mojibake - bytes kept, 2026-12-11** -
  entry: `docs/passes/pass-114-2026-12-11-the-trailing-0x844x-codes-are-icon-glyphs-a-heart-not-mojibake-bytes-kept.md`.
  The user's vision check: slot `0x75210C` "Don't forget your promise" + a trailing glyph that
  reads like Cyrillic in the cp932 TSV; the campaign_story in-window shot (f5180) + 4x zoom
  prove it is a crisp pixel-art heart - the game font's designed icon family, the same bytes
  JP draws. Keep the bytes; no ROM/text change. Bonus: the layout buffer confirmed on-dump
  ((glyph, (Y<<8)|X) records, +6px/char, +13px/line, mid-word wrap) and the close-record warp
  nuance (shot inside ~f5090-5230, not the route's generic frames).
- **v0.5 published - the GitHub release carries the BPS and the notes, 2026-12-10** - entry:
  `docs/passes/pass-110-2026-12-10-v0-5-published-the-github-release-carries-the-bps-and-the-notes.md`.
  The user's go executed the standing release order: the tracked root README.md was refreshed to the
  v0.5 facts + pushed (`818a40f`) before the release, then GitHub release `v0.5` (id 476332242) was
  cut with `gh release create --target 6688dec...` - normal/Latest, body = notes-v0.5.md verbatim
  (byte-identical), single asset BPS 354,191 B (sha256 `d558d31b...`, API digest matches), tag `v0.5`
  at the pass-109 build commit. Gate 512/12 re-run green on the README commit. Mirrors pass 106.
- **Name-entry OK-pill clipping fixed, 2026-12-09** - entry:
  `docs/passes/pass-109-2026-12-09-the-name-entry-ok-pill-was-clipped-by-a-grey-box-two-rows-too-tall.md`.
  Playtest round 4, user: the 'OK' pill "not fully rendered unless selected ... gray box slightly too
  big." The mode-pill grey box (`REMOVE`, tools/gfx_nameblob.py) had y1=128 (exclusive) and
  overpainted the OK button's top outline (screen y126-127, base blob art) two rows past the capsule
  row (y112-125). y1 -> 126: the 208 stage rows painting y126-127 grey drop (moved bytes 1527 ->
  1319), the OK top is byte-identical to base again (regression guard in test_gfx_nameblob.py).
  Battery re-pinned: name_entry 5334 -> 5126, name_entry_female 5336 -> 5128 (-208 = dropped rows),
  other 24 of 26 rows unchanged. Gate 512 passed / 12 skipped. NOT published - audit + v0.5 pending.
- **go-colour W reads White, honorifics drop, story rows re-pin, 2026-12-09** - entry:
  `docs/passes/pass-108-2026-12-09-go-colour-w-reads-white-honorifics-drop-story-rows-re-pin.md`.
  Playtest-feedback text pass: rule 22 (decision 35) expands 614 slots W/B -> White/Black (50
  problem-course slots revert to short B/W per decision 36; quantity forms + `0x7A7430` are deliberate
  deviations); decision 34 drops honorifics from 215 slots (rule 7 inverted, `san-san` the 3-3 point
  kept); KONAMI blanked (decision 29). Battery re-pinned (campaign story drift + 4 bug-evidence .ss0 at
  0 kana). Gate 512 passed / 12 skipped. NOT published - release intent awaits the user.
- **jp_backlog detection fixed - it was always reporting zero, now scans every kind and reads raw
  Unicode, 2026-12-08** - entry:
  `docs/passes/pass-107-2026-12-08-jp-backlog-detection-was-always-zero-it-now-scans-every-kind-and-reads-raw-unicode.md`.
  The inventory tool had printed 0 slots twice over - a `ptr`/`rec` kind filter dropped all 5,944
  `inline` slots, and a `unicode_escape` round-trip mangled raw Japanese below U+3000. The fix scans
  every kind (pad rows self-exclude) and tests the raw Unicode column directly: the true backlog is
  41 slots, every one already ACCEPTED in `docs/re/jp-backlog.tsv`. Gate 512 passed / 12 skipped.
- **v0.4 published - the release carries the BPS and the notes, 2026-12-08** - entry:
  `docs/passes/pass-106-2026-12-08-v0-4-published-the-github-release-carries-the-bps-and-the-notes.md`.
  The v0.4 ship ran clean (rebuild idempotent `662414d8…`, battery 25/25 + kana gate green over 39
  shots, Mesen smoke boots clean, gate 511/12) and GitHub release `v0.4` (id 473456733) is Latest:
  body = `dist/notes-v0.4.md` verbatim, single asset `Hikaru-no-Go-2-English.bps` (353,704 B,
  sha256 `14efe0d1…`), tag `v0.4` at the pass-105 build commit `8a3a977…`.
- **Round 4 applied the name rules - the player is you, third parties take given names, and the
  bare family names triage, 2026-12-08** - entry:
  `docs/passes/pass-105-2026-12-08-playtest-round-4-the-player-is-you-third-parties-take-given-names-and-the-bare-family-names-triage.md`.
  Rule 18: 71 CONVERT + 28 KEEP of 99. Rule 19: 65 main + 13 rec converted, 2 Iijima kept. Bare
  family names: KEEP 17 / CONVERT 109 + 13 overflow re-fixes. slots.tsv final (7382 entries,
  326,301 B, blob `8b9f9f00…`). Width gate corrected to `NAME_TOKEN_COLS=8` (ruling 33). Gate:
  511 passed / 12 skipped.
- **v0.3 published - the GitHub release carries the BPS and the notes, 2026-12-07** - entry:
  `docs/passes/pass-104-2026-12-07-v0-3-published-the-github-release-carries-the-bps-and-the-notes.md`.
  User said publish. Normal release (Latest) mirroring v0.2: tag `v0.3` auto-created at the
  pass-103 build commit `5382c8b…`, body = `dist/notes-v0.3.md`, asset BPS 357,887 B (sha256
  `7e857cbc…`, API-verified), no ROM image. `dist/` now carries the published v0.3 set.
- **Three playtest bugs closed - the name-entry pill, the menu centring and the story wrap,
  2026-12-07** - entry:
  `docs/passes/pass-103-2026-12-07-playtest-round-3-the-name-entry-pill-is-gone-the-menu-words-centre-and-the-story-bubbles-fit.md`.
  Bug 1: the selectable name-entry mode pill is removed and made unreachable (`patches/code_kanaoff.tsv`
  `0x08036C04` + `tools/gfx_nameblob.py`, stage `gfx_nameentry_pills.tsv` regenerated) - ruling 23
  completed. Bug 2: the four menu words centre on the engine capsule (`gfx_hg05plate.py` `VALUE_DX`,
  `gfx_menu_bars.tsv` regenerated; ink centroids cx=168.0). Bug 3: story bubbles rewrap to the true
  30-cell budget (`tools/enwidth.py` `INLINE_CELLS=30`, 913-slot Tier-A rewrap in `text/EN/slots.tsv`;
  Tsutsui's line reads `Sorry for the weak opponents.` on line 1, byte-proven). Three name-order
  compliance flips. Build `9fddd0d6…`; battery re-pinned 25/25 + kana 34; full gate 430 passed /
  12 skipped; v0.3 cut.
- **gfx_canvas - the font/text/line authoring + verification primitives, 2026-12-06** - entry:
  `docs/passes/pass-102-2026-12-06-gfx-canvas-font-specimen-text-placer-and-line-rasterizer-to-preview-a-repaint-before-any-byte-moves.md`.
  `tools/shared/tools/gfx_canvas.py` in the shared package (submodule `76bb919`, pushed): `Canvas`,
  Bresenham `line`/`draw_line`, `place_text` (uniform scale over `plate_core.grid`) and `font_sheet`
  preview + ink-count a repaint as an image before any byte moves; 10 tests, shared suite 120 green.
  Build unchanged `29358577…` (tooling only).
- **The default player name ships blank in both slots; ruling 29 reverses ruling 24, 2026-12-06** -
  entry: `docs/passes/pass-101-2026-12-06-the-default-player-name-is-blank-in-both-slots-ruling-29-reverses-ruling-24.md`.
  Both name slots (`0x0245CC` name-entry strip, `0x0254E8` saved-card CPU row) keep empty-value rows
  (first empty-value precedent; trailing tab mandatory), row-count pin stays 7382 / only sha256 moves
  (`3747b262…`). Build `29358577…`, battery re-pinned 25/25 + kana green; confirm_dialog row deleted
  (blank name fails z4 @ `0x08036ED2`), survival_game -> f7200 goban, campaign_tutorial -> f4000.
- **The default name reads `KONAMI`; rulings 24-26 close three open calls, 2026-11-29** - entry:
  `docs/passes/pass-89-2026-11-29-the-saved-card-cpu-row-and-the-name-strip-now-read-konami-rulings-24-26.md`.
  Build `41914e06…`, the 10 name-plate battery rows re-pinned, 26/26 green, smoke ok, kana hunt
  re-run clean here and in game 1 (0 fix candidates).
- **A string is claimed once, so 72 other slots kept pointing at Japanese, 2026-11-29** - entry:
  `docs/passes/pass-88-2026-11-29-a-string-is-claimed-once-so-72-other-slots-kept-pointing-at-japanese.md`.
  The last JP text rows are gone: `tools/jptwin.py` + `tests/test_jptwin.py` now pin it.
- **The user's four `.ss0` states unwrap and the newest is one pill behind; game 1's plates clip rather
  than blank, 2026-11-29** - entry:
  `docs/passes/pass-85-2026-11-29-the-user-states-unwrap-the-newest-is-one-pill-behind-and-game-1-s-plates-clip-instead-of-blanking.md`.

- **The name table's character entries fit the plate cap, 2026-11-29** - entry:
  `docs/passes/pass-84-2026-11-29-the-name-table-character-entries-take-rung-2-under-the-plate-cap.md`.
  The "pool at `0x687404`" of pass-83 memory is the name table itself: `0x6873E4` is a 19-entry
  pointer array and `0x687404` is entry 8. Three character entries were over the 10-character plate
  cap and blanked in EN - `Toshiro Tsubaki`, `Suyong Hong`, `Fujiwara no Sai` (the last also against
  the glossary, which prints `Sai` and bans `Fujiwara`) - now `Toshiro`, `Suyong`, `Sai`. The two
  staff-credit entries stay full (text, never plate-fed). New gate
  `test_name_table_fits_the_plate_composer`; overlay hash `fea67abe…`.
- **Name plates stop going blank, 2026-11-29** - entry:
  `docs/passes/pass-83-2026-11-29-a-name-past-10-characters-blanks-the-plate-the-roster-names-take-rung-2.md`.
  The one composer behind the HUD, options panel, result panel and saved-card name rows indexes a
  10-row plate-spec table (`row = 2*(cells-1)+plate`, `cells = ceil(bytes/2)`, `0x086C2F00`): past **10
  characters** it resolves to a neighbouring block with `cells = 0` and the plate draws nothing. Four
  shipped roster names (table 6873E4) were over it, so the human name was blank on every match screen
  and clipped on the card; `text/EN/slots.tsv` now carries ladder rung 2 (`Hikaru`, `Yoshitaka`,
  `Kosuke`, `Akira`), the rung the glossary already recorded for `Sumikoro`. Slots-only, hash pin in
  `tests/test_slots.py` moved. Proof pairs `work/gfx/p83/hudname/` (f5000/f6200/f7500 EN vs JP).
- **The VS counters ship W / D, and the nigiri pill ships ODD, 2026-11-29** - entries:
  `docs/passes/pass-81-2026-11-29-the-vs-board-counters-ship-w-d-the-letter-box-is-14-px.md`,
  `docs/passes/pass-82-2026-11-29-the-nigiri-pill-ships-odd-and-the-cart-holds-no-even-variant.md`.
  Counters: HG02+HG05 pairs `0x841148`/`0x841A58`/`0x842368` -> `patches/gfx_vscounters.tsv`
  (5 rows) via `gfx_hg05plate`, whose `repaint_band` now applies per band (that is what keeps
  the shipped `0xEDAFC8` File-select stage byte-identical); `W`/`D` is the user ruling
  (`docs/decisions.md` 16 - the 14 px band takes no full word, `WIN` clips its outline). Pill:
  8 raw 4bpp OBJ tiles (`0xB6D29C-0xB6D4BC`, OBJ palette 14) with
  frame + 奇数 baked together -> `patches/gfx_matchpill.tsv` (8 rows, interior x12-35 y141-151
  only); the cart holds **no** 偶数 variant (whole-ROM look-alike search + three timing shifts
  all byte-identical), so ODD closes the screen. Tests `test_gfx_vscounters.py`,
  `test_gfx_matchpill.py`; new battery row `freeplay_nigiri` (f3550).
- **The in-match options panel opens, and the saved card names its players again, 2026-11-29** -
  entry: `docs/passes/pass-80-2026-11-29-the-in-match-options-panel-opens-and-the-saved-card-names-its-players-again.md`.
  Route `tools/routes/freeplay_options.txt` (SELECT -> down x4 -> A f7402, settled f7650/f7900); the
  only unpainted word was the title plate HG01 map `0x826468` + HG04 atlas `0x8264FC` -> **GAME
  OPTIONS** (`gfx_hg04plate` SPEC in `gfx_freeplay_bars.tsv`, gold fill 11 + black outline 3 declared
  from the decoded tiles, JP shading ramps blanked). Catalogue g18's leftover 4th strip copy
  (`0xCA99B4` item 17) is a 512-byte all-zero blanker - no stage row. The blank card names: the card
  composer `0x080358A4` still indexed the record's pre-pass-32 name slots in the layout-free block
  copy at `0x0202A064` -> 4 two-byte rows `patches/code_cardname.tsv`, proof
  `work/gfx/p80/final/name_pair_jp_en.png`, pinned by `tests/test_code_cardname.py`. Battery row
  `freeplay_options` f7900.
- **Card numerals are engine text, the 中断 badge ships OPEN, the numeral composer is found, 2026-11-29** -
  entries: `docs/passes/pass-76-2026-11-29-the-card-board-size-numerals-are-engine-text-the-interrupt-badge-is-art.md`,
  `docs/passes/pass-77-2026-11-29-the-numeral-composer-lives-at-0x34374-the-card-s-name-rows-are-blank.md`.
  Badge: HG02 carrier `0xEDC5A8` (HG05 header `0xEDC5C0`, run `0xEDC5D8`, one 32x16 item) ->
  **OPEN**, faces declared from the decoded tiles (body 0 transparency, fill 3 red, edge 1 black -
  the pass-60 modal rule flips ink/outline), pinned by `tests/test_gfx_fileselect_badge.py`; the
  name-entry third mode pill is blanked (ruling 23's residual, proven on the built ROM). Composer:
  numeric composer `0x34374` (Thumb, 22 `bl` sites), mode 0 = `０-９`, mode 1 = kanji - the card's
  `九路盤`/`５目半`/`データN` labels are its output (marker proof f7500), while `1手` rides the
  sprintf path (`0x080CD8`, code `0x16F40-0x16FAF`); 14 `docs/re/jp-backlog.tsv` rows re-verdicted
  with the consumer named; `tools/ptrscan.py` + `tools/blscan.py` promoted. Build `ccd0ad30…`,
  battery 23/23, smoke ok.
- **The engine-text backlog closes at one real row, 2026-11-29** - entry:
  `docs/passes/pass-75-2026-11-28-the-default-name-ships-as-hikaru-short-form-slot-addresses-bite.md`
  (§ "Same pass: the engine-text backlog slice"). `docs/re/jp-backlog.tsv` (117 rows): only
  `0x687408 洪秀英` needed copy -> **Suyong Hong** (VIZ's own spelling, matches the ROM
  furigana `ホン・スヨン`; glossary row added, pass 21's keep-JP reversed). 12 rows already
  shipped under legacy short-form addresses; the rest are format-only or documented
  leave-classes. New route `tools/routes/freeplay_endgame.txt` (the END-GAME family; the
  `End game? Yes/No` pair is link/2P-only, so `0x011D1C/0x011D20` stay unproven by design).
- **The card board-size numerals are engine text, 2026-11-29** - entry:
  `docs/passes/pass-76-2026-11-29-the-card-board-size-numerals-are-engine-text-the-interrupt-badge-is-art.md`.
  `%s路盤` (`0x02E0A8`) takes `%s` from the kanji-numeral pointer block `0x6875C0-0x6875EC`
  -> 11 text rows (`9`/`13`/`19`, t05 in `docs/text-index.tsv`); A/B proves 54 px on the
  card glyph box and 0 px on campaign frames. The red 「中断」 card badge **is** drawn art
  (HG02 pair `0xEDC5C0`, tile run `0xEDC5D8`, ink 190/190 px reproduced) - copy ruled
  **OPEN**, stage not painted yet. New: `tools/gfx_scratch.py` (scratch replay of
  build.py's pipeline), `gfx_pixeltile.py`/`gfx_shotfind.py`/`gfx_tilefind.py`.
- **Default player name ships as HIKARU; the counter inventory trap, 2026-11-28** - entry:
  `docs/passes/pass-75-2026-11-28-the-default-name-ships-as-hikaru-short-form-slot-addresses-bite.md`.
  Two missed code-pool tables (`0x0245CC`/`0x0254E8` -> `コナミ` at `0x08128C`) extracted, EN =
  HIKARU, rankrec scratch-ROM shot proves it; 103 tables / 215 streams still byte-exact, corpus
  pins 1106/1094/37644, overlay pin 7298 rows. `tools/jp_backlog.py` (new) is the inventory tool -
  it compares slot addresses as ints because `text/EN/slots.tsv` carries short-form addresses.
- **SELECT-menu pills centred via HG02 x_attr shifts, 2026-11-28** - entry:
  `docs/passes/pass-74-2026-11-28-the-select-menu-pills-centred-the-words-slide-on-their-x-attrs.md`.
  `ATTR_DX` in `gfx_hg05plate` slides each word's x_attr u16s (+1..+4 px) onto the JP pill centres
  (ink decode within 2 px, new test); 18 attribute bytes ride `gfx_matchbars.tsv`; x_attr = the
  2nd u16 of each HG02 item record. text-index g04 widened to `0xB736CC+0xA0`.
- **12 campaign scene cards shipped blind, 2 held for a live frame, 2026-11-28** - entry:
  `docs/passes/pass-71-2026-11-28-the-story-s-speaker-cards-ship-12-place-cards-blind-a-live-frame-is-unknowable.md`.
  Family = 16 standalone HG02+HG05 pairs, one strip (`0x380-0x3BF`); sweep pinned all 25 story
  streams - no cold route crosses a scene boundary, the `0x20000000` warp half-loads. `gfx_cardview
  .py` (new) decodes the cards; `tests/test_gfx_campaign_cards.py` pins writes/fit/ink. Build
  `dc72c4de…`, battery 22/22, smoke ok.
- **VS counters fully mapped, in-place repaint ruled out, 2026-11-28** - entry:
  `docs/passes/pass-70-2026-11-28-the-vs-counters-live-in-shared-chrome-an-in-place-repaint-cannot-close-them.md`.
  Fill-attribution (`tools/gfx_windowattrib.py`, new): the counter glyphs are BG chrome tiles
  `0x841xxx`/`0x842xxx` shared with the boxes/pill plus OBJ overlays; a byte swap cannot close
  it - only the tile-clone engine route. rankrec rows need nothing (engine text).
- **Campaign-card ticket disproven, pools pinned clean, 2026-11-28** - entry:
  `docs/passes/pass-69-2026-11-28-the-campaign-card-ticket-dies-the-card-already-ships-campaign-the-pools-carry-no-lettering.md`.
  The f2920 story card IS the pass-67 mode-card map `0x99F8C8` (own atlas, already EN); the
  pass-55 shared-pool smear story is dead (0 px elsewhere); clone/repoint machinery NOT built
  (no consumer). `SHARED_POOLS` test pin + shortlist pruned.
- **Name-entry pill highlight capsules painted out + FONT4's W hand-fixed in the shared package,
  2026-11-28** - entry:
  `docs/passes/pass-68-2026-11-28-the-pill-highlight-capsules-paint-out-and-the-four-px-w-gets-a-hand-drawn-glyph.md`.
  Ruling 23 residual: three highlight-capsule pairs blank the baked JP word (`gfx_nameentry_pillwalk
  .tsv`, row g22, kanji-free at f1850). And the SELECT-menu bar had read `REVIEN` since pass 15:
  `gfx_font.FONT4` is derived and at 4 columns W collapses onto N's diagonal - hand-drawn
  `FONT4["W"]` (package `1af42c2`, pushed), two stages restaged (`gfx_matchbars` REVIEW row,
  `gfx_rules_values` WHITE row), baseline re-measured, build `1006ca73…`, battery + smoke + green.
- **Rank-records name field widened (first engine patch), 2026-11-25** - entry:
  `docs/passes/pass-17-rank-records-opponent-names-the-cap-was-a-record-layout-not-a-cell-count-2026-11-25.md`.
  The 13-character limit on the 成績管理 VS rows was the 24-byte row record's layout (name at
  `+0x08`, opponent id byte at `+0x15`), not a composer cell cap: `patches/code_rankname.tsv`
  bounds the copy to 14 bytes, moves the id to `+0x04` and the win count to `+0x06`, and fixes the
  two readers (`0x2DC44`, `0x2DC76`). Names now render to the row's 72-px field; `docs/re/engine-patches.md`
  is the new engine-patch write-up, catalogue row `e01`.
- **Inline story / label streams extracted + the bubble speaks English, 2026-11-25** - entry:
  `docs/passes/pass-16-inline-story-and-tutorial-streams-extracted-bubble-speaks-english-2026-11-25.md`.
  `tools/textex.py` inline pass (opcode-operand / short-table / code-literal acceptance rules),
  99 stream TSVs, 213/213 byte-exact, coverage 0 unaccounted, `tools/ramwp.py` read-watchpoint
  proof of the stream fetch (`0x03B700`) and the glyph composer (`0x0408F0`).
- **Coordinator: build wired for gfx stages, 2026-11-25** (no pass file; part of pass 15 landing).
  `build.py` now applies `GFX_STAGES` (drift + write-range asserts, ported from `../hikaru/build.py`);
  stage 1 = `patches/gfx_matchbars.tsv` (pass 15 bars). Build == pass-15 scratch byte-identical; battery
  16 rows: only `freeplay_menu` DIFF (3594 px, the bars), rest SAME; smoke `ok: final frame has content`.
- **Phase 0 (scaffold), 2026-11-25** - entry: `docs/passes/pass-00-seeded-from-game-1-2026-11-25.md`.
  Dump pinned in `rom.sha1`; identity `build.py`; pytest gate `tools/check.py` wired to
  `tools/hooks/pre-commit`; skill vendored under `.agents/skills/`; tool layer, process docs and glossary
  copied from `../hikaru`; `docs/text-index.tsv` seeded with its header and 0 rows; `patches/README.md`
  documents what lands there.

- **Shared tool extraction (ruling 12), 2026-11-25** - entry:
  `docs/passes/pass-03-shared-tool-extraction-landed-2026-11-25.md`. 25 tools moved into
  `tools/shared/tools/`, every caller here updated, `tools/check.py` green after the cut.
- **Phase 1 survey + pairing rule + menu route, 2026-11-25** - entry:
  `docs/passes/pass-04-pairing-rule-graphics-survey-menu-route-2026-11-25.md`. `tools/hgptrscan.py`,
  `tools/hgbank.py`, `tests/test_hgbank.py`, `tools/routes/menu.txt`.

- **QA tour retargeted to game 2, 2026-11-25** - entry:
  `docs/passes/pass-06-qa-tour-retargeted-to-game-2-2026-11-25.md`. `tools/qa_tour.py` `SCREENS`
  rewritten to 12 game-2 screens (all sheet-proven cold in `work/qa/tour_jp/`), new
  `tools/routes/confirm_dialog.txt`, per-screen `--poke` specs (`menu_warp`) and shot-past-route
  idling in the runner; `qa_shots.py` unpacks the 4-tuple and forwards pokes.

- **Phase 4 text corpus (101 conversation tables), 2026-11-25** - entry:
  `docs/passes/pass-07-phase-4-text-extraction-corpus-2026-11-25.md`. `tools/textex.py
  extract|reassemble` + `text/` (101 TSVs, `CONTROL.md`): 1,104 slots / 1,092 strings, round-trip
  byte-exact on **101/101** tables, pinned by `tests/test_textex.py`.

- **Phase 5 marker - the text->screen loop is closed, 2026-11-25** - entry:
  `docs/passes/pass-08-phase-5-marker-insertion-the-text-to-screen-loop-2026-11-25.md`.
  `tools/textins.py` + `text/EN/slots.tsv`: the confirm dialog's record-embedded slots
  `0x6FB608`/`0x6FB60C` repoint to YES/NO cp932 strings placed in the `0xFB4488` tail; the
  `confirm_dialog.txt` shot at f1010 on the scratch visibly reads YES / NO; pinned by
  `tests/test_textins.py`.

- **Phase 4 extension - record pass, 2026-11-25** - entry:
  `docs/passes/pass-09-phase-4-extension-the-record-pass-2026-11-25.md`.
  `tools/textex.py` record pass + `coverage`: the 8,898 B pad universe decomposes
  to 5,542 B rec-claimed + 2,127 B zero + 428 B record cross-pointers +
  801 B binary pad + **0 unaccounted**; 13 new `text/` streams, 332 `rec`
  slots / 296 strings;
  reassemble byte-exact **114/114** streams (`tests/test_textex.py`).

- **English batch 2a - opponent-dialogue block, 2026-11-25** - entry:
  `docs/passes/pass-12-english-batch-2a-the-opponent-dialogue-block-2026-11-25.md`.
  All 527 translatable slots in `0x6B26A0-0x6DE454` (33 tables + the record streams
  inside the block) appended to `text/EN/slots.tsv`; new column-budget gate
  `tools/enwidth.py` + `tests/test_enwidth.py` (0 over-budget lines in the block);
  game-1 alignment per controller ruling (10 shared sentences, 8 adopted verbatim,
  1 budget exception `0x6C1CD4`); scratch overlay cp932-clean, reassemble 114/114.
- **English batch 2b - the tutorial / analysis block, 2026-11-25** - entry:
  `docs/passes/pass-13-english-batch-2b-the-tutorial-analysis-block-2026-11-25.md`.
  557 lines appended (49 named tutorial tables + `7BEC10`/`7BECC4`/`6F74C4` + the pass-12
  leftovers); new pytest gate `test_tutorial_block_within_budget` (0 over-budget, every block
  slot overlaid); game-1 wording reused (`正解です。` -> `Correct.`), one budget exception
  (`0x7C09D0`); remainder enumerated exactly (149 rows, 4 tables); overlay cp932-clean,
  reassemble 114/114.

- **In-match routes + dialogue box widths, 2026-11-25** - entry:
  `docs/passes/pass-11-in-match-routes-and-dialogue-box-widths-2026-11-25.md`. Four routes
  (`freeplay_game.txt` / `freeplay_menu.txt` / `freeplay_resign.txt` / `freeplay_quit.txt`) prove the
  フリー対局 match end to end, cold and with fresh SRAM: setup screens, the live goban, the start
  dialogue, the SELECT action menu (ten tile-art buttons; its description box is table `0x6CF840`),
  resign -> result screen, 中断 -> auto-save -> ファイルセレクト -> main menu. Box widths measured off
  the shots (bottom dialogue 26 columns / 18 full-width cells a line, speech bubble 17.25 x 4.5 tiles);
  `tools/qa_tour.py` `SCREENS` is 16 rows and the full `work/qa/tour_jp` run is green.

## In progress
- **Closed 2026-12-10 (pre-release audit `0741c4b`): all 43 JP-backlog rows carry a committed verdict -
  0 bare `copy` remain.** Source of truth: `docs/re/jp-backlog.tsv` (`work/jpcheck.tsv` is the identical
  scratch copy; re-running `tools/jp_backlog.py` is idempotent - verdicts preserved, no `copy` revived).
  Histogram: 36 `leave`, 3 `noop-format`, 4 `blank`. The 4 `blank` are the 2 `コナミ` slots (`0x0245CC`
  name-entry strip, `0x0254E8` saved-card CPU row - ruling 29) and the 2 honorifics (`0x687428` `くん`,
  `0x68742C` `さん` - ruling 34); each keeps an empty-value EN row that textins repoints to a 1-byte NUL,
  proven to render blank in pass 80. jp_backlog still lists those 4 because it counts an empty EN value as
  "still JP" - the intended false positive, not open work. The other 3 of the original 7 (`0x031BE8` /
  `0x0357E0` / `0x03733C`, full-width-space only) are `leave`.

- **Closed 2026-11-29**: the campaign scene cards (pass 94 `0x9908B8`, pass 95 `0x990138` re-wrapped to
  `GAME`/`ROOM`, decisions.md 27) - no JP campaign card is left unlettered.
- **Extraction pass complete** (both repos + submodule, gates green: hikaru 118/5, hikaru2 57/12).
  25 tools at `tools/shared/tools/<name>.py` (runtime re-proved here: `hg03.py list`, and `mgba_run.py`
  + `--dump palette` writing a full 1024 B with the shim resolved from cwd). Seam re-measured:
  hikaru2 109 tools / 17 generic stayed; AGENTS.md command paths already name them; the moved/stayed
  inventory is in `tools/shared/README.md`. (The "nothing pushed" state ended 2026-11-29: submodule
  pushes + the v0.2 release; see Resume here.)
- Proven cold routes now: `title.txt`, `name_entry.txt`, `menu.txt` (main menu),
  `confirm_dialog.txt` (name-entry confirm dialog), `mgmt.txt` (Management submenu),
  `rankrec.txt` (成績管理), `options.txt` (オプション, incl. the KEY CONFIG screen),
  `champion.txt` (キャンペーン entry), `freeplay.txt` (フリー対局 entry), `server.txt`
  (サーバイバル entry), `warp_menu.txt` (main menu via `--poke 800:0x0202A9A8:6`, skips the
  name-entry dance), and the in-match set `freeplay_game.txt` (setup -> live goban + start dialogue),
  `freeplay_menu.txt` (SELECT action menu), `freeplay_resign.txt` (投了 -> result screen),
  `freeplay_quit.txt` (中断 -> save -> ファイルセレクト -> main menu), and
  `rename_confirm.txt` (Management -> Options -> RENAME confirmation dialog, pass 158).

## Next
The standing plan (rewritten 2026-11-28, pass 69) is **closed** - every item below landed or was
ruled out; the remaining loop is user playtest corrections (v0.6 published 2026-12-11, pass 113):
1. **VS-counter labels** - **closed** by pass 81 + ruling 16: the 14 px band ships `W`/`D`
   (`patches/gfx_vscounters.tsv` via `gfx_hg05plate`'s per-band repaint). The pass-70 tile-CLONE
   engine slice is moot unless the user later wants full words there.
2. **Two-line scene cards** - **closed** (passes 94-95, 2026-11-29): `0x9908B8` letters through `BANDS`
   (one box per item-line), `0x990138` after `GAME ROOM` missed its 48 px line-2 band by 5 px and was
   re-wrapped to `GAME`/`ROOM` (decisions.md 27). Both screen-proved by `tools/force_scene_card.py`
   (`--row 15 --card 6` / `--card 5`) at f3050-3100 on `campaign_tutorial.txt`; mechanism in
   `docs/re/cards-990138.md`.
3. Small debts: the 13-byte save-format name clip (Open bugs). Closed by pass 86: the stray JP px
   on the campaign card - **5 px in the pad tiles of two card-label records** (HG04 `0x99F950` tile 15,
   HG04 `0x99FBE8` tile 12), cleared by SPEC's wider BLANK box plus one hand row in
   `patches/gfx_mode_cards.tsv`; pass 69's "needs pad-tile clone + engine DMA wiring" estimate was
   wrong, no engine work was needed.
   (`smoke.py` first-flag-is-ROM-path: **paid** 2026-11-28, game 1 `a102447`.)
4. **21 leftover JP text rows** (pass 87 hunt; addresses in `docs/re/kana-hunt.md` §3) - **closed**
   by pass 88: the claim-once rule had left 72 slots pointing at Japanese (a superset of the 21);
   `tools/jptwin.py` + `tests/test_jptwin.py` fixed and pin every slot, and pass 89's hunt re-run
   found 0 fix candidates here and in game 1. Pinned inside the green 420-test gate.
5. **Rule-16 pill/menu audit** (game 2) - **closed** (pass 96, 2026-11-29): `tools/pillboxes.py`
   derives every rect from the plate pair's HG02 item runs -> VRAM slots -> that frame's OAM
   (byte-verified); `tools/shared/tools/pillcapsules.py` measures the pause panel's engine capsules (interiors
   x6..74 / x82..150, centres 40 / 116); `docs/qa/pillboxes.tsv` is green on every English shot
   (24 live rows, |dL-dR| <= 2) with three families kept as commented exceptions carrying their
   JP/EN numbers. `ATTR_DX[0xB736CC]` -3 per word puts the ten rules pills back on their capsules,
   the Management submenu shares JP's **right** edge (`Collection +9`, `Games +6`), and
   `test_select_menu_words_centred_on_their_pills` now counts visible ink - pass 74's ✓ was an
   over-counting artifact. The main-menu MANAGEMENT bar's white-on-light lettering it filed below
   is closed at pass 97 - one declared ink index, not palette plumbing.
Closed since pass 62: campaign label pools (**disproven** - pass 69), 4bpp adjudication (done,
passes 63-64: `work/hgscan2/VERDICTS.md` + shortlist/crops), the text translation queue (7,296
EN rows shipped in batches 1-4, `text/EN/slots.tsv`; the remainder is the documented KEEP-JP set
`LOW_KEEP` in `tests/test_enwidth.py` - the queue's remaining loop is user playtest corrections).

Releases are cut on the user's say-so and tracked in Resume here + Done: v0.8.2 is published
(2026-12-17, pass 157), shipping the round-8 fixes (pass 152 bound + passes 154/155 pitch);
it supersedes v0.8.1 (2026-12-16, pass 151). The 8-char extension's width gate (narrow latin
advance) shipped at v0.8.2 (passes 154/155), so that slice waits only on the user's go.
**The current loop is the Resume-here task list** (the user's go ->
playtest round 9, the 8-char extension, the small-glyph pick), not generic playtest corrections.

**Queued slices (dispatch as slots free, in order):**
1. **8-char name extension** (user decision 2026-12-14, "queue it for later"): starts only
   after the narrow remap (run 11) ships and the user's go. Scope: save-format migration -
   the fixed-13-byte `name[13]` field (6 full-width + NUL, fixed-length write at accept) must
   grow to 17 B for 8 full-width, touching every save reader/writer and breaking old saves;
   the name box/pill geometry for 8 glyphs (the width case improves once narrow latin ships
   at w=6 advance, but the box cap and the 13 B relocation window `base+0x38..0x44` remain);
   the f1 overflow guard must be re-derived for the new field. RE pins in
   `docs/re/name-entry-doubling.md`; do not start before the gate above.

## Open bugs
- REOPENED (2026-12-17, user playtest of v0.8.3; reproduced on the shipping build same day):
  two name bugs the round-8 passes 154/155 claimed closed are still visible. Repro = cold-boot
  key route + per-step frames + vision (the "VRAM is not a test" ruling):
  (1) **Composer cursor stride**: **FIXED by pass 165** (2026-12-18). The cursor-x writer at
  0x370FC computes x = 0x82 + 14n (wide pitch) while glyph slots step +7 px (narrow pitch).
  Fix: hook the draw call at 0x0800BD26 to a cave at 0x0816AD50 that transforms
  x' = (x >> 1) + 65 = 130 + 7n before the call. Proof: on-screen shots f1170/f1200/f1230
  show cursor tracking with text progression. Files: patches/code_circletrack.tsv,
  tools/circle_track.py, tests/test_circle_track.py (11 assertions). Suite green 576/12.
  Entry: docs/passes/pass-165-*.md.
  (2) **Name glyph source**: the name record renders from a compressed glyph set on every
  surface - the entry pill shows ~3 px slashes, the confirm dialog body line (`Name: ...`)
  shows squashed slanted blobs (`work/qa/name_reopen_confirm_zoom.png`, f1440) - while the
  body font next to them (`Name:`, the menu rows) is the upright half-width set. Same
  record, two wrong renderings; neither matches the body tiles. The pitch fix shipped; the
  tile source never moved. Pass 166 (2026-12-18) forensics: a one-press VRAM diff
  catches only cursor staging (a 36-byte window at 0x0600C024-0x0600C06F decoding to
  cursor-like fragments under both candidate geometries, plus four FB singleton bytes);
  the glyph fill is not CPU-watchable (WP silent on the window and on the DMA3 SRC
  register 0x040000D4; read WPs blind to cart reads per pass 161) and the 0x0600C400
  band gets only per-press zero-clears (pass 134's 0x0600C427 unconfirmed); four static
  mappings of the narrow carrier base 0x0880C57C all decode garbage - the pass-139
  "art present" claim was count-only and is withdrawn. Next-run recipe in
  docs/passes/pass-166-*.md: (a) caller-boundary disasm past the literal pool, (b)
  corrected per-press VRAM diff windows as analysis (never closure), (c) geometry
  decides repaint-vs-repoint. Pass 171 (PokeBox, black-box, 14 runs): the input is the
  source stack EWRAM 0x0202A9AE+2n (wide-code u16 pairs; W = 82 76); the queue
  0x0202FFB8 and the staged band 0x020329D8+ are derived from ONE sample at settle
  ~f1492-94 (post-settle pokes invisible). Art follows the source code per slot
  (stack pokes to A-F render legible on pill AND dialog). Trigger map: {W x6} garbles
  every surface; {A x6}, {A,B,C,D,E,W}, {A,W,W,W,W,W}, {W,A,A,A,A,W}, {A,A,A,W,W,A}
  all legible - six-of-a-kind killed, the trigger is W-specific. Bad band rows carry
  triple-repeat nibbles (90 97 97 00 / 07 79 79 79 / 08 89 89 89), good rows vary per
  pixel. Per-glyph W lookup proven functional (mixed runs legible) - the broken path is
  a W-indexed/W-value-dependent fetch taken only on the all-W settled name. Work product:
  work/bug2b/pokebox/findings.md. NametailRE (static tail) running on the same facts.
  Pass 175 (2026-12-19) on the pass-174 hooked build (sha de89a3f7): the hook at 0x405C2
  covers only the composer queue - alnum-mode typing and the idle demo string still show
  bars; clean glyphs carry a magenta top-row ink artifact; and the hook REGRESSES the
  confirm dialog (nohook A/B: nohook f1700 dialog text + f2000 commit vs build frozen
  empty f1700-f3100). Slice widened to five vision surfaces (DemoPillNarrow).
  Pass 176 (2026-12-19): three cave variants (slot<8 gate, zero-store removal, literal-branch
  tail replay of 0x405C6-0x405EA) built and vision-read on the scratch: composer clean in all,
  dialog empty in all - the stall is modeled as register clobber (the hook's bl + cave clobber
  r0-r7/r12 across a prologue that originally clobbers only r0); nohook keeps registers and
  renders. Register-preserving cave is the next attempt (timeboxed, two variants). Demo bars
  confirmed NOT the queue consumer (band fills only while typing; init-time charbase/tile path,
  forensics pinned); ink cap: palette block 0x50000C0 index-3 remap staged with zero visual
  change (block not attr-selectable), cap source unresolved, row reverted as visually inert.
  No ROM change landed; patches/code_pillnarrow.tsv back to the exact pass-174 shape.
  Pass 177 (2026-12-19): two more variants timeboxed and disproven (stager-replay stub;
  + callee-saved preservation) - composer clean in both, dialog empty in both. Whole-WRAM
  f1800 diff pins the corruption UPSTREAM of the dialog consumer: the hooked build's
  namelist window 0x201B71A-0x201B7EC carries a repeating 0x37-row pattern + "DATA" where
  nohook carries the preset names; the hook path corrupts a namelist record when it runs for
  a non-pill caller (variant A replayed the narrow-body continuation instead of the bl the
  hook overwrote, 7df145f9). Next: record-pointer-gated hook + correct original replay.
  Pass 178 (2026-12-19): idle demo CLOSED - the demo string is u16 code units (EN 0x8276 fullwidth
  W x8) and codes > 0xFF take the wide branch at 0x405A2, whose resolver has no wide carrier for
  fullwidth Latin; cave2 (0x1BDA04, 342 B) restages the narrow carrier on a code->ASCII map hit
  and replays the wide prologue on miss. Proof: demo leg f1200-f1320 walks 2->8 narrow glyphs,
  coordinator built-ROM read f2600 clean. Dialog stall + alnum BAR remain OPEN on the pass-178
  build (f1700 bubble empty, BAR f1700-f2000, accept frozen; nohook commits ~f1790) - record-gated
  hook is the next slice.   Pass 179 (2026-12-19): timebox stop-and-report. The alnum BAR is
  PRE-EXISTING (identical 7-bar stripe hooked vs nohook at f1500/f1700) - not hook-caused, reclassified
  to its own slice (staging-path pin); the r6 gate can never close it. Pass 181 (2026-12-19)
  RETRACTS the pre-existing claim: the nohook A/B reverted BOTH TSV rows (config C), so its
  bars were cave2-absent bars. Corrected per-row map (coordinator config matrix, vision-read):
  row1 fixes composer-narrow but stalls the dialog and turns alnum to BAR; row2 fixes demo+alnum
  codes but drops the dialog name text and stalls commit; the dialog renders wide+commits only
  with both rows off. Dialog-safe narrow configuration is the open slice. The gate predicate stayed
  unpinable (ramwp watchpoint incoherent: cave-loop pc, ROM-space addr, r6=0x007DAC; thumb-bl caller
  scan disagrees with capstone at 0x399A8/0x39AA4/0x39FC2), so no variant was built on a guessed
  predicate; TSV stays pass-178 shape. Next slice: marker-store trampoline for r6/lr per surface,
  hand-decode the caller sites, bubble-rect crop for the dialog A/B, then variant 1 only if the
  predicate lands. Pass 179 addendum (Evidence D): trampoline-marker capture also failed - no
  marker store ever observed (the trampoline's own bl encoding is suspect), ramwp range filter
  cannot adjudicate, and the bl-encoding triangle (shipped 7df145f9 vs ARM-rule split vs keystone)
  left no agreed decoder. Next slice: arbitrate encoders against RENDERED-TEXT ground truth
  (pass-178 0x405A2/7df12ffa -> 0x1BDA04 proven on-screen; pass-174 cave1 row), then re-capture
  the predicate with a verified trampoline. Pass 181 (2026-12-19): the revert experiment supersedes
  the predicate thread - byte-reverting the two code rows on scratch ROMs gives the per-row damage
  map: row 1 fixes composer-narrow but stalls the dialog and turns alnum to BAR; row 2 fixes
  demo+alnum codes but drops the dialog name and stalls commit; the dialog renders its name ONLY
  with both rows off (wide, v0.8.3). Pass 179's "alnum bar pre-existing" is overturned (its nohook
  removed cave2 as well). Next: NOP-matrix site-to-surface map, then a dialog-safe gate. Entries:
  the pass-175/176/177/178/179/180/181 files in docs/passes/.
  Pass 182-185 (2026-12-19): NOP-matrix, predicate-capture, record-gated-hook, revert
  damage-map, printer-hook revert (183), and the WP-harness revive (185) all stopped without a
  fix; 185 re-derived the band writer (composer store 0x08042C06, per-code slices P=u32[rec+8],
  shape+6 tone) and stopped per clause. Pass 186 (2026-12-19) splits bug (2) into two defects by
  direct ROM decode + vision: the narrow atlas (0x0880C57C + 36*code, 6x12 2bpp low-nibble-left)
  is a clean body font for all ASCII except W (0x57 = vertical barcode at 0x0880D1B8, unpatched
  original data), yet the pill bars even the clean glyphs (all-A = compressed bars-with-hats;
  all-W = bars + magenta cap) while the keyboard renders the same font clean. Defect 1 = corrupt
  W slice; defect 2 = narrow band packing/blit geometry (pass 173's EN 3 B/row striped vs JP
  8 B/row clean). Option A unavailable (P engine-computed in IWRAM; atlas already body font);
  option B not cleanly scoped (band format unpinned; pass 174/178/183 drawer-side attempts
  reverted). Reported per clause 3. Leads: repaint the W slice; dump the all-A band (new route
  tools/routes/name_alnum_all_a.txt) to pin the narrow geometry. Entry: the pass-186 file.
  Pass 187 (2026-12-19) landed defect 1 (the W slice 0x0880D1B8 repainted to a legible 6x12 W,
  patches/gfx_nameatlas_w.tsv). Pass 188 (2026-12-19) stopped defect 2 with measurements (no
  code): the stager is confirmed as the function 0x0804293C / store 0x08042C06 (the input-path
  0x0800A4D0 is the zero-clear fill, NOT glyph data; pass-174's 0x405C2 does not stage the pill),
  and the inner-loop store is ADDITIVE (*ip = dst_old + src, ink-cap masks 0x08689D68/D88/DA8) so
  the bars are cumulative sums across presses (f1299 re-writes: 00000007 then 79797907 at the same
  addr). The f1299 band decode (6 tiles at 32 B pitch + re-staging + x-tile value shifts, 48
  writes) is ambiguous between 32 B and 64 B per glyph (the 2D bitset allocation makes dst
  non-linear), so rowclamp/tiles-per-glyph are NOT statically resolvable; the wide target layout
  is NOT derived (body-font extraction NOT started) and the stager's dialog safety is unverified,
  so no cave is authored. Next: runtime probe (ramwp.py --addr 0x020329D8 on name_alnum_all_a.txt)
  to pin rows/tiles + dump the JP/keyboard wide layout + verify the confirm dialog, then adapt the
  pass-185 decode's design (8 absolute rows x 4 B at store 0x42C06; dst/cursor/fill/Loop A
  untouched). Entry: the pass-188 file.
  Pass 189 (2026-12-19) stopped defect 2 a second time under Main's relaxed cave constraint (the
  cave may own the per-row write loop). Probe A: the cache builder at 0x08042CB4 is a per-8x8-cell
  tile allocator (finds a free run of N bits over the bitset at base+8; the cached u16 is a tile
  index in first-free-bit order, the *2 in cache-idx is a u16 byte stride, NOT 2 tiles/glyph, so
  the 32-vs-64 B region question is ill-posed). Probe B: work/p189/ f1400 is a clean JP full-name
  (ぬねの) at base=0x02031240 (cache 0x020321C8, tile rows 0x020329D8); allocation is glyph-
  structured (4 consecutive tiles/glyph = 128 B, 16 px pitch) but scattered by per-cell row
  offsets, so the band is a dynamic tilemap, not a fixed stride. The EN wide-vs-narrow cell design
  is UNRESOLVED, rowclamp is position-dependent, and dialog safety is unverified, so no cave is
  authored. Next: decide the EN cell design + single-keypress ramwp probe at 0x020329D8 + extract
  the keyboard narrow row layout + verify the confirm dialog. Entry: the pass-189 file.
  (1) closed by pass 165; (2) stays open until fixed and re-proven per the ruling
  (route + step shots + vision read). Closure bar for (2), user-confirmed 2026-12-18:
  LLM vision on emulator-rendered frames is the ONLY closer - VRAM/EWRAM dumps and
  byte decodes are triage and forensics only, never closure, and code tests complement
  but never replace the vision read. Post-fix proof = cold boot + key route +
  per-step frames + an LLM vision read of every step shot on every surface that shows
  the name (typing pill, confirm dialog, story-bubble expansion, file select, rank
  record), then the gate green on the bug-2 rows on a current-build verdict.
  Pass 164 (2026-12-17): the pass-163 cursorstride NOP shipped against (1) is REVERTED -
  it kills name-entry keyboard input (pass-164 entry, bisect evidence); (1) stays open,
  now with the producer measured (circle x writer 0x370FC: 130+14n; glyph slots step 7n)
  and a preferred consumer-side cave fix (draw the circle at 130+7n) gated on pinning
  the circle's consumer. The revert build types via `tools/routes/name_entry_type_late.txt`
  (activation ~f1200-1290 on this build; pre-activation presses are ignored).
- RESOLVED (2026-12-19, pass 184, attribution): the problem-course feedback pair's second family - `0x6DEBBC`
  "Correct." / `0x6DEBC8` "Incorrect." (stream `0x6DEAA0`) - draws in a context no route
  reaches yet. Pass 158 closed the round-9 JP feedback sighting on a byte repoint alone, and
  the quiz's rendered pair is proven on-screen to be `0x6DF5CC`/`0x6DF60C` (route
  `tools/routes/quiz_feedback.txt`, shots f33692 both sides; "Wrong." pins the wrong side by
  unique string), so the `0x6DEBBC` repoint's drawing context is unattributed. Under the
  "VRAM is not a test" ruling this stays open until rendered-text proof: read-watchpoint the
  two slot words on the feedback frames (`docs/re/ramwp.md` recipe) or reach the context.
  The marker-scratch attempt diverged (textins-only ROM shifts the frame map - trap recorded
  in the route header). Pass 161 refined the hunt and why both branches stall today: read
  watchpoints are blind to cart reads (control: proven-live `0x086DF5CC` silent on the
  feedback frames; RAM-write controls on `0x0202FA78`/`0x0202FFB8` fire), no literal u32 or
  3-byte reference exists to either family (computed addresses - neutral evidence), A's
  entries carry the `[ptr][0x11000000][0x63000000]` table shape (the same shape wraps live
  rec slot `0x6D7B08`, so not a dead-script marker) which the campaign say-record warp
  cannot arm, and A's six neighbors are match banter - the league-match conversation
  frontier pass 34 left open (HINT-driven go play). Mitigation recorded: both A strings are
  corpus members behind the pass-119 rewrap width gate, and A's JP is a byte-duplicate of
  B's proven strings. Next lever: HINT-driven league play, vision-read the wrong side -
  "Incorrect." vs "Wrong." is the discriminator. Entry: the pass-161 file. **Pass 184
  (2026-12-19) closed it by attribution**: the reachable campaign-tutorial quiz draws the B
  family (wrong side "Wrong.") and the freeplay match draws start-banter, so the A family's
  problem-course-tutor context (stream 0x6DEAA0) is the un-reached one. Entry: the pass-184 file.
- RESOLVED (2026-12-17, pass 158): the Management / Options / Rename confirmation and the
  problem course's correct-answer feedback (正解です。) rendered Japanese in the English build
  (round 9, `cramped_name.ss0`). The gap was in the extraction tool, not the translation:
  `textex.py`'s inline pass claimed only strings starting after a NUL byte; these two start
  behind an embedded pointer word (`0x086FE060`) and an opcode-tag word (`0x11000000`)
  respectively, so they never entered the corpus. The rule now accepts all three pool layouts
  (+ 2 regression tests); the hunt it enabled claimed 13 slots, 6 translated. Rename confirm
  on-screen English (route `tools/routes/rename_confirm.txt`, f2750). Full slot list: the
  pass-158 entry.
- RESOLVED (2026-12-16, pass 154, round-8 bug 2): the player name rendered narrow glyphs at
  DOUBLE horizontal pitch on the composer queue (pill). Root cause (pass 153): the shipped
  queue-hook cave (patches/code_queuehook.tsv) remaps the code16 at record+0 but never writes
  the X byte at record+2, so the pass-150 narrow glyphs keep the producer's wide 14 px advance.
  Fix (pass 154): a cave X-adjustment in `tools/queue_hook.py` CAVE_CODE re-lays every remapped
  record at `X_i = base + i*7` (base = record 0's producer X = 131, left-anchored, read once;
  the `strb` sits inside the match branch so only remapped name records are re-laid);
  `patches/code_queuehook.tsv` regenerated, build.py run from this tree. Proven at the byte
  level (queue `0x0202FFB8` X stride 14 -> 7: base 131/145/159/173/187/201, fix
  131/138/145/152/159/166, code16 identical `0x0057` both sides) and on-screen (fused pill vs
  v0.8.1 stretched, `work/qa/namebug2/pill_compare.png`). Both pass-153 gating legs resolved:
  read-back (measure 0x40D00/render 0x411E0 consume the X byte, the rewrite lands) + centering
  (rec0 stays 131, no re-centering term). SCOPE: composer queue (pill + cursor measure) only -
  the layout/dialog surface is a separate producer instance (records step 12 vs 6, pass 153)
  whose pitch writer stays unpinned (pass 128/129); a dialogue/bubble still showing the doubled
  name advance needs its own pin + X-adjustment (next name-work item). The pitch fix shipped at
  v0.8.2 (2026-12-17, pass 157). (Round-8 bug 1, the entry bound mismatch, was fixed in pass 152.)
- RE-VERIFIED on-screen (2026-12-16, fresh vision pass on the current 38-stage build): the
  round-7/8 name fixes hold under direct look - first press lands exactly 1 narrow glyph (no
  3-glyph phantom), presses past the bound are no-ops (6 glyphs hold at presses 7/8/end, no
  clip flash), and both the pill and the confirm-dialog name ("Name: WWWWWW") render at the
  narrow body pitch, matching the surrounding text. Shots `work/qa/mgba/...f001175/1212`
  (press 1/3), `f001360/1440/1476/1590` (bound + guard), `f001500/1660/1700` (alnum pill +
   confirm dialog); before/after `work/qa/namebug2/pill_compare.png`.
- RE-PROVEN on-screen 2026-12-17 (fresh vision reads on the current build, post-pass-159):
  the yellow cursor sits exactly at the slot the next glyph will land (`name_entry_type.txt`:
  f1171 one narrow glyph + cursor slot 2, f1203 three glyphs + cursor slot 4, `work/qa/cursorproof`);
  the science-room transition banner reads as two legible house-caps lines ("HAZE JUNIOR HIGH /
  SCIENCE ROOM") at f3060 on `campaign_tutorial.txt` + the `800:0x0202A9A8:6` warp
  (`work/qa/roomproof6`), and the scene bubbles' two lines complete inside the bubble (f3700-f4880;
  the f4760 clipped look is the typewriter mid-reveal, complete at f4820). The route headers'
  pre-pass-123 frame maps drift on the 38-stage build - the banner window is ~f2950-3200.
- RESOLVED (2026-11-29, pass 97): the MANAGEMENT title bar (pair `0xF71140`, drawn at the main menu
  and as the Management submenu's title) lettered **white** `FFFFFF` on that bar's own `E7E7E7` face
  (1.24:1) because its JP katakana are a white body (index 15, 141 px) inside a dark outline (4 and
  3, 269 px) and the modal-ink rule picked the body. The ink is now **declared**: OBJ index 4 =
  `393939` - the index JP's outline prints, 9.34:1 on the same face - and bank 12 is byte-identical
  at both screens with the pair loaded once, so no per-screen colour plumbing was needed. Shots
  `work/gfx/p97/{menu,mgmt}/{en,jp}/f002000.png`, pairs `pair_f2000.png`.
- RESOLVED (2026-11-29, pass 80): the file-select card drew no names in English. The card composer
  `0x080358A4` fills its fields from the layout-free whole-block copy of the match record kept at
  `0x0202A064`, and still indexed the pre-pass-32 name slots (`sb+0x74`/`sb+0x80` = record
  `+0x24`/`+0x30`) that hop 3 had emptied; `patches/code_cardname.tsv` re-points the two `adds`
  immediates to `r8+0xA0`/`r8+0xB0`. JP `進藤ヒカル / コナミ` -> EN `HIkaru / HIKARU`
  (`work/gfx/p80/final/name_pair_jp_en.png`). The CPU-row wording and the ~6-glyph pixel fit are copy
  calls, not bugs.
- RESOLVED (2026-11-27, TRANSLATION-RULES 1+2 applied): the name slots in `text/EN/slots.tsv`
  (table 6873E4) are Western order - `Hikaru Shindou`, `Yoshitaka Waya`, `Yuta Fukui`, `Asami Nase`,
  `Kosuke Ochi`, `Akira Touya` (all <=14 glyphs) - and the two that cannot fit take ladder rung 2:
  `Sumikoro` and `Tatsuhiko`. Proven on the RECORDS screen, `rankrec.txt` f2550
  (`work/qa/p63/rankrec_en.png`); smoke ok on the rebuild. The engine fix (pass 17
  `patches/code_rankname.tsv`) stands. Measurements: `docs/re/engine-patches.md`.
- Match-result name rows: fixed at the engine in pass 32 (`patches/code_namechain.tsv`) - the panel prints
  `Shindou Hikaru` and `コナミ` whole. Hop 2 was the *match struct* `0x020200A0` (name pair `+0x50`/`+0x5C`),
  not the `0x02020884` snapshot pass 29 named: name1 grew in place, name2 moved to the dead gap at `+0x40`
  and the three chained pointer computes followed; hop 3 (the record `0x020280D4`, `+0x24`/`+0x30`) took the
  four `adds` immediates into `+0xA0`/`+0xB0`. The in-match plate at f6200 also lost its junk glyph
  (row 394 -> 341, now byte-equal to JP there). Hop 1 - the `0x0201B708` freeplay list - is deliberately
  not patched: `u32 rating + name[13] + 3 id bytes` equals the `0x14` stride exactly and the block is the
  EWRAM image of a SRAM save block, and no proven screen draws those names. Decode: pass 32.
- Freeplay-list names (hop 1, pass 32): the 13-byte field stays clipped in save data. If a screen ever
  draws it, the fix is a save-format change (`0x14` -> `0x18` stride, block 516 -> 612 bytes, existing
  saves need migration), not a stage patch.

## Pass log
One file per entry, listed below; `grep -rn "pass 49" docs/passes/` finds one by number. A new entry is a new file (heading slugged, lowercase) plus its line here - `python3 tools/splitstatus.py --check` fails on a file that is missing from the list or missing from disk.

- docs/passes/pass-00-seeded-from-game-1-2026-11-25.md
- docs/passes/pass-01-phase-1-recon-text-atlases-routes-2026-11-25.md
- docs/passes/pass-02-shared-tool-package-seeded-seam-measured-2026-11-25.md
- docs/passes/pass-03-shared-tool-extraction-landed-2026-11-25.md
- docs/passes/pass-04-pairing-rule-graphics-survey-menu-route-2026-11-25.md
- docs/passes/pass-05-modes-routes-and-menu-warp-2026-11-25.md
- docs/passes/pass-06-qa-tour-retargeted-to-game-2-2026-11-25.md
- docs/passes/pass-07-phase-4-text-extraction-corpus-2026-11-25.md
- docs/passes/pass-08-phase-5-marker-insertion-the-text-to-screen-loop-2026-11-25.md
- docs/passes/pass-09-phase-4-extension-the-record-pass-2026-11-25.md
- docs/passes/pass-10-english-batch-1-slot-overlay-2026-11-25.md
- docs/passes/pass-11-in-match-routes-and-dialogue-box-widths-2026-11-25.md
- docs/passes/pass-12-english-batch-2a-the-opponent-dialogue-block-2026-11-25.md
- docs/passes/pass-13-english-batch-2b-the-tutorial-analysis-block-2026-11-25.md
- docs/passes/pass-14-campaign-tutorial-and-fx-collection-routes-proven-2026-11-25.md
- docs/passes/pass-15-in-match-menu-bars-the-hg05-plate-redraw-pipeline-2026-11-25.md
- docs/passes/pass-16-inline-story-and-tutorial-streams-extracted-bubble-speaks-english-2026-11-25.md
- docs/passes/pass-17-rank-records-opponent-names-the-cap-was-a-record-layout-not-a-cell-count-2026-11-25.md
- docs/passes/pass-18-english-batch-3a-the-campaign-story-block-speaks-english-2026-11-25.md
- docs/passes/pass-19-menu-mode-entry-management-options-bars-the-hg05-plate-family-widens-2026-11-25.md
- docs/passes/pass-20-english-batch-3b-the-7808e0-problem-course-stream-speaks-english-2026-11-25.md
- docs/passes/pass-21-english-batch-3c-the-server-mode-story-arcs-and-the-label-pool-speak-english-2026-11-25.md
- docs/passes/pass-22-english-batch-3d-the-go-festival-the-outings-and-the-pro-exam-finals-speak-english-2026-11-25.md
- docs/passes/pass-23-title-banners-options-banner-panel-words-the-hg01-hg04-plates-2026-11-26.md
- docs/passes/pass-24-english-batch-3e-the-study-group-audition-and-the-lesson-screens-speak-english-2026-11-25.md
- docs/passes/pass-25-english-batch-3f-the-lesson-band-and-the-go-lecture-block-speak-english-2026-11-26.md
- docs/passes/pass-26-name-entry-mode-buttons-the-mode-2-bitmap-blob-2026-11-26.md
- docs/passes/pass-27-english-batch-3g-the-pro-exam-story-block-the-last-two-lessons-and-the-menu-mid-band-speak-english-2026-11-26.md
- docs/passes/pass-28-english-batch-4-the-match-result-screen-and-the-whole-low-band-speak-english-2026-11-26.md
- docs/passes/pass-29-result-panel-name-rows-the-record-chain-caps-every-name-at-12-characters-2026-11-26.md
- docs/passes/pass-30-survival-ladder-cold-route-the-dialogue-band-confirmed-the-arcs-unrendered-2026-11-26.md
- docs/passes/pass-31-name-entry-gender-toggle-boy-girl-the-selected-pill-is-the-live-obj-2026-11-26.md
- docs/passes/pass-32-result-panel-names-fixed-at-hops-2-and-3-the-hop-1-list-record-is-a-save-format-2026-11-26.md
- docs/passes/pass-33-collection-screen-and-the-survival-leftovers-the-strip-tags-are-block-budgeted-2026-11-26.md
- docs/passes/pass-34-campaign-story-proof-the-cold-open-speaks-english-and-the-two-arcs-render-for-the-first-time-2026-11-26.md
- docs/passes/pass-37-the-plate-repaint-cluster-deepens-one-plate-core-three-thin-carrier-adapters-2026-11-26.md
- docs/passes/pass-36-the-story-printer-name-token-expander-now-packs-half-width-pool-text-per-byte-engine-patch-e04-2026-11-26.md
- docs/passes/pass-35-stone-browser-tabs-and-set-titles-for-play-equip-genbu-set-the-bands-per-item-path-2026-11-26.md
- docs/passes/pass-38-the-screen-battery-gets-a-machine-baseline-qa-baseline-tsv-compared-on-every-run-2026-11-26.md
- docs/passes/pass-39-the-en-overlay-grammar-moves-into-one-module-read-slots-and-the-sanctioned-sets-2026-11-26.md
- docs/passes/pass-40-the-emulator-boot-dance-and-the-poke-grammar-fold-into-one-seam-mgba-boot-2026-11-26.md
- docs/passes/pass-41-dead-game-1-drawing-machinery-quarantined-to-worked-examples-2026-11-26.md
- docs/passes/pass-42-the-live-generic-tool-layer-moves-into-the-shared-package-2026-11-26.md
- docs/passes/pass-43-the-boot-seam-and-the-poke-grammar-move-into-the-shared-package-mgba-boot-is-gone-2026-11-26.md
- docs/passes/pass-44-the-shared-package-doc-pass-every-tool-docstring-becomes-its-interface-2026-11-26.md
- docs/passes/pass-45-one-hg-header-predicate-measured-on-both-dumps-the-untested-tools-get-package-tests-2026-11-26.md
- docs/passes/pass-46-the-seam-inventories-and-stay-verdicts-move-to-the-repo-they-measure-2026-11-26.md
- docs/passes/pass-49-the-story-printer-pages-its-bubble-instead-of-eating-the-tail-engine-patch-e06-2026-11-26.md
- docs/passes/pass-50-the-name-entry-mode-pills-were-painted-on-the-wrong-face-index-the-face-is-6-not-5-2026-11-26.md
- docs/passes/pass-47-name-entry-boots-on-the-a-z-panel-the-typed-char-table-and-the-art-object-both-default-to-alphanumeric-engine-patch-e05-2026-11-26.md
- docs/passes/pass-51-campaign-transition-cards-survey-every-banner-glyph-is-script-text-not-drawn-art-2026-11-26.md
- docs/passes/pass-52-the-campaign-transition-banners-are-drawn-bg-plate-signage-not-inline-script-text-2026-11-26.md
- docs/passes/pass-53-campaign-card-redraw-the-cards-are-self-contained-hg01-hg04-strip-plates-on-a-high-vram-tile-base-2026-11-26.md
- docs/passes/pass-54-the-remaining-jp-sweep-every-setup-screen-word-is-drawn-plate-art-not-slot-text-2026-11-26.md
- docs/passes/pass-55-the-campaign-card-glyph-pool-is-one-tile-pool-shared-by-34-bg-maps-so-in-place-plate-paint-smears-2026-11-26.md
- docs/passes/pass-56-the-campaign-strip-own-adjacent-8bpp-atlas-read-as-4bpp-is-its-glyph-set-and-loads-at-free-tiles-960-2026-11-26.md
- docs/passes/pass-57-the-campaign-scene-transition-title-is-hg05-obj-sprite-art-per-scene-not-a-bg-pool-carrier-pinned-at-f13050-2026-11-26.md
- docs/passes/pass-58-campaign-scene-transition-cards-hikaru-s-room-and-haze-jh-science-room-ship-as-hg05-obj-paint-2026-11-26.md
- docs/passes/pass-59-the-free-play-setup-bars-and-corner-tag-are-hg01-hg04-plate-carriers-not-the-hg05-label-pair-family-2026-11-26.md
- docs/passes/pass-60-hgscan-vision-audit-the-title-card-still-speaks-japanese-and-4bpp-art-does-not-render-2026-11-27.md
- docs/passes/pass-61-the-shared-layer-gains-screenprobe-tileocr-and-atlas-clone-mgba-run-warps-through-raw-save-states-2026-11-27.md
- docs/passes/pass-62-ruling-19-keeps-the-legal-blocks-japanese-and-the-new-tools-get-their-pins-2026-11-27.md
- docs/passes/pass-63-the-shared-copy-rules-grow-case-rules-and-claim-the-shipped-strings-2026-11-27.md
- docs/passes/pass-64-2026-11-28-the-t01-tail-closes-the-text-corpus-one-line-was-the-last-open-row.md
- docs/passes/pass-65-2026-11-28-the-rules-setup-value-pills-84-hg02-hg05-pairs-paint-english.md
- docs/passes/pass-66-2026-11-28-the-collection-tab-labels-ship-three-katakana-sprites-paint-outlined-latin.md
- docs/passes/pass-67-2026-11-28-the-campaign-card-prints-campaign-one-tile-base-line-was-wrong-pass-55-misdiagnosed.md
- docs/passes/pass-68-2026-11-28-the-pill-highlight-capsules-paint-out-and-the-four-px-w-gets-a-hand-drawn-glyph.md
- docs/passes/pass-69-2026-11-28-the-campaign-card-ticket-dies-the-card-already-ships-campaign-the-pools-carry-no-lettering.md
- docs/passes/pass-70-2026-11-28-the-vs-counters-live-in-shared-chrome-an-in-place-repaint-cannot-close-them.md
- docs/passes/pass-71-2026-11-28-the-story-s-speaker-cards-ship-12-place-cards-blind-a-live-frame-is-unknowable.md
- docs/passes/pass-72-2026-11-28-shared-bump-the-art-pass-boot-probes-arrive-atlasmap-becomes-a-shim.md
- docs/passes/pass-73-2026-11-28-rules-value-pills-centred-shipped-copy-compliance-sweep.md
- docs/passes/pass-74-2026-11-28-the-select-menu-pills-centred-the-words-slide-on-their-x-attrs.md
- docs/passes/pass-75-2026-11-28-the-default-name-ships-as-hikaru-short-form-slot-addresses-bite.md
- docs/passes/pass-76-2026-11-29-the-card-board-size-numerals-are-engine-text-the-interrupt-badge-is-art.md
- docs/passes/pass-77-2026-11-29-the-numeral-composer-lives-at-0x34374-the-card-s-name-rows-are-blank.md
- docs/passes/pass-80-2026-11-29-the-in-match-options-panel-opens-and-the-saved-card-names-its-players-again.md
- docs/passes/pass-81-2026-11-29-the-vs-board-counters-ship-w-d-the-letter-box-is-14-px.md
- docs/passes/pass-82-2026-11-29-the-nigiri-pill-ships-odd-and-the-cart-holds-no-even-variant.md
- docs/passes/pass-83-2026-11-29-a-name-past-10-characters-blanks-the-plate-the-roster-names-take-rung-2.md
- docs/passes/pass-84-2026-11-29-the-name-table-character-entries-take-rung-2-under-the-plate-cap.md
- docs/passes/pass-85-2026-11-29-the-user-states-unwrap-the-newest-is-one-pill-behind-and-game-1-s-plates-clip-instead-of-blanking.md
- docs/passes/pass-86-2026-11-29-the-jp-glyph-tails-in-the-campaign-pad-tiles-are-blanked-five-pixels-two-tiles.md
- docs/passes/pass-87-2026-11-29-the-exhaustive-kana-hunt-clears-the-screens-but-finds-21-jp-text-rows.md
- docs/passes/pass-88-2026-11-29-a-string-is-claimed-once-so-72-other-slots-kept-pointing-at-japanese.md
- docs/passes/pass-89-2026-11-29-the-saved-card-cpu-row-and-the-name-strip-now-read-konami-rulings-24-26.md
- docs/passes/pass-90-2026-11-29-the-kana-ink-gate-is-pinned-counts-not-zero-because-the-en-keyboard-collides.md
- docs/passes/pass-91-2026-11-29-the-savestate-lookers-move-into-the-package-and-the-seam-inventory-is-refreshed.md
- docs/passes/pass-93-2026-11-29-the-scene-card-table-at-0x7d6a88-is-the-selector-so-the-two-line-ki-in-card-is-on-screen.md
- docs/passes/pass-94-2026-11-29-the-band-path-letters-the-two-line-ki-in-card-and-5-px-holds-the-other.md
- docs/passes/pass-95-2026-11-29-the-last-japanese-scene-card-letters-itself-game-room-re-wraps-to-two-lines.md
- docs/passes/pass-96-2026-11-29-the-rules-menu-words-centre-on-the-engine-capsule-not-the-lettering-canvas.md
- docs/passes/pass-97-2026-11-29-the-management-title-bar-letters-dark-one-declared-ink-index-both-menus.md
- docs/passes/pass-98-2026-11-29-the-release-chain-battery-re-pin-bps-re-cut-both-roms-handed-to-the-user.md
- docs/passes/pass-99-2026-11-29-the-shipped-shape-is-a-real-release-not-a-pre-release.md
- docs/passes/pass-100-2026-12-05-playtest-round-2-name-entry-pills-and-dialogue-wrap.md
- docs/passes/pass-101-2026-12-06-the-default-player-name-is-blank-in-both-slots-ruling-29-reverses-ruling-24.md
- docs/passes/pass-102-2026-12-06-gfx-canvas-font-specimen-text-placer-and-line-rasterizer-to-preview-a-repaint-before-any-byte-moves.md
- docs/passes/pass-103-2026-12-07-playtest-round-3-the-name-entry-pill-is-gone-the-menu-words-centre-and-the-story-bubbles-fit.md
- docs/passes/pass-104-2026-12-07-v0-3-published-the-github-release-carries-the-bps-and-the-notes.md
- docs/passes/pass-105-2026-12-08-playtest-round-4-the-player-is-you-third-parties-take-given-names-and-the-bare-family-names-triage.md
- docs/passes/pass-106-2026-12-08-v0-4-published-the-github-release-carries-the-bps-and-the-notes.md
- docs/passes/pass-107-2026-12-08-jp-backlog-detection-was-always-zero-it-now-scans-every-kind-and-reads-raw-unicode.md
- docs/passes/pass-108-2026-12-09-go-colour-w-reads-white-honorifics-drop-story-rows-re-pin.md
- docs/passes/pass-109-2026-12-09-the-name-entry-ok-pill-was-clipped-by-a-grey-box-two-rows-too-tall.md
- docs/passes/pass-110-2026-12-10-v0-5-published-the-github-release-carries-the-bps-and-the-notes.md
- docs/passes/pass-111-2026-12-10-the-last-untriaged-generic-tool-pillcapsules-moves-to-the-shared-package.md
- docs/passes/pass-112-2026-12-11-options-header-and-survival-footer-fixed-the-gender-toggle-parks-as-a-cosmetic-residual.md
- docs/passes/pass-113-2026-12-11-v0-6-published-the-github-release-carries-the-bps-and-the-notes.md
- docs/passes/pass-114-2026-12-11-the-trailing-0x844x-codes-are-icon-glyphs-a-heart-not-mojibake-bytes-kept.md
- docs/passes/pass-115-2026-12-11-all-text-small-glyphs-looked-into-no-smaller-font-exists-and-the-printer-is-already-at-the-cjk-floor.md
- docs/passes/pass-116-2026-12-11-the-name-doubling-is-feasible-but-not-a-blind-patch.md
- docs/passes/pass-117-2026-12-12-name-doubling-re-record-corrected-the-save-read-is-literal-pool-and-the-memcpy-directions-were-reversed.md
- docs/passes/pass-118-2026-12-12-overflow-round-the-english-line-count-is-english-s-own-not-the-japanese-one.md
- docs/passes/pass-119-2026-12-12-the-rewrap-gate-joins-pytest-the-width-model-is-cp932-bytes-and-enwidth-is-the-authoritative-fit-check.md
- docs/passes/pass-120-2026-12-12-the-problem-course-quiz-joins-the-battery-and-the-bubble-geometry-gets-one-source.md
- docs/passes/pass-122-2026-12-13-text-flow-fix-removed-792-unnecessary-line-breaks-updated-enwidth-audit-to-check-surface-budgets.md
- docs/passes/pass-123-2026-12-13-the-science-room-card-ships-as-two-lines-of-house-caps-the-pass-58-font3-fallback-was-unreadable.md
- docs/passes/pass-124-2026-12-13-the-name-doubling-is-proven-on-screen-and-ships-the-f1-halfword-keeps-an-overflow-save-out-of-the-live-id-pair-byte.md
- docs/passes/pass-125-2026-12-13-v0-7-published-the-github-release-carries-the-bps-and-the-notes.md
- docs/passes/pass-126-2026-12-13-the-corpus-rebalance-repacks-846-multi-line-slots-at-word-boundaries-inside-proven-surface-budgets.md
- docs/passes/pass-127-2026-12-13-the-name-run-is-left-anchored-at-the-template-x-origin-so-the-shift-patches-the-template-byte-and-the-caret-base.md
- docs/passes/pass-128-2026-12-13-the-wide-name-art-premise-is-void-the-name-renders-body-art-at-a-14-px-pitch-the-blit-fn-and-caret-are-pinned-and-the-pitch-writer-stays-unpinned.md
- docs/passes/pass-129-2026-12-13-the-narrow-art-swap-is-blocked-the-pill-blit-reads-a-code-indexed-64b-slice-and-the-vram-dump-is-a-static-snapshot.md
- docs/passes/pass-130-2026-12-14-the-vramfull-dump-read-mgba-s-render-side-buffer-stale-mid-run-now-cpu-side-and-live.md
- docs/passes/pass-133-2026-12-14-v0-7-1-cut-the-text-flow-rebalance-and-the-name-field-left-shift-ship-as-a-patch-release.md
- docs/passes/pass-134-2026-12-14-run-6-pins-the-pill-caller-at-0x48e4-and-the-glyph-dst-band-at-0x0600c427-code-to-slice-and-the-narrow-index-stay-blocked.md
- docs/passes/pass-135-2026-12-14-run-7-resolves-the-pill-band-art-as-code-driven-not-positional-the-exact-slice-formula-and-the-narrow-index-stay-open.md
- docs/passes/pass-136-2026-12-14-run-8-reproduces-the-blank-pair-rules-out-verbatim-rom-slices-and-pins-the-producer-fill-and-the-composite-writer.md
- docs/passes/pass-137-2026-12-14-run-9-pins-the-art-source-read-as-verbatim-rom-nibble-windows-under-a-staging-time-palette-remap.md
- docs/passes/pass-138-2026-12-14-run-10-narrow-name-art-is-inexpressible-as-an-index-patch-all-modes-emit-codes-above-0xff-and-the-body-leg-closes.md
- docs/passes/pass-139-2026-12-14-run-11-remap-table-78-codes-pinned-and-producer-queue-site-selected-scratch-proof-pending.md
- docs/passes/pass-140-2026-12-15-run-13-verdict-the-producer-queue-remap-site-is-invalid-on-three-grounds-run-14-dispatched-bounded.md
- docs/passes/pass-141-2026-12-15-run-14-verdict-the-hook-path-itself-is-the-poison-every-trampoline-form-table-and-cave-diverges-halt-and-the-fork-goes-to-the-user.md
- docs/passes/pass-142-2026-12-15-run-15-interim-in-place-printer-window-remap-is-a-pill-no-op-two-encoder-bugs-fixed-and-the-queue-proves-unread-while-the-pill-shows.md
- docs/passes/pass-143-2026-12-15-run-16-consumer-chain-pinned-fill-to-producer-to-queue-to-measure-pool-data-resite-is-name-scoped-but-structurally-blocked-by-the-verbatim-2-byte-copy.md
- docs/passes/pass-144-2026-12-15-run-17-verdict-the-shared-helper-and-the-packed-caller-tail-rule-the-in-place-edits-and-a-1-byte-write-under-stride-2-truncates-the-name-variable-stride-hook-or-queue-level-remap-remain.md
- docs/passes/pass-145-2026-12-15-run-18-verdict-the-idx-cache-is-the-producer-queue-and-the-queue-level-code16-remap-renders-narrow-on-the-pill-with-the-no-op-gate-green.md
- docs/passes/pass-146-2026-12-15-run-19-verdict-doubling-patched-english-scratch-proof-six-narrow-glyphs-dialog-name-line-already-narrow-file-select-and-rank-record-residual.md
- docs/passes/pass-147-2026-12-15-run-20-verdict-file-select-name-line-narrow-on-both-roms-case-i-closes-the-residual-rank-record-has-no-player-name-field-save-protocol-and-write-back-gotcha.md
- docs/passes/pass-148-2026-12-15-the-queue-hook-ships-as-build-stage-36-and-the-stage-tsv-off-field-is-decimal.md
- docs/passes/pass-150-2026-12-15-the-cave-remap-had-two-bugs-the-ascii-halfword-offset-and-the-walk-step-and-every-name-surface-proves-narrow.md
- docs/passes/pass-151-2026-12-16-v0-8-1-cut-the-cave-fixed-build-ships-as-a-patch-release-and-the-round-8-report-carries-two-open-bugs.md
- docs/passes/pass-152-2026-12-16-round-8-bug-1-fixed-a-guard-cave-at-the-composer-memcpy-rejects-every-name-press-past-the-6-glyph-bound.md
- docs/passes/pass-153-2026-12-16-round-8-bug-2-root-cause-the-queue-cave-remaps-the-code16-but-never-the-x-byte-so-the-narrow-glyphs-keep-the-producer-wide-pitch.md
- docs/passes/pass-154-2026-12-16-round-8-bug-2-fixed-the-queue-cave-x-adjustment-re-lays-every-remapped-name-record-at-the-narrow-body-pitch-the-pill-is-proven-narrow-on-scratch-and-the-shipping-build.md
- docs/passes/pass-155-2026-12-16-round-8-bug-2-dialogue-half-fixed-the-full-width-cursor-advance-at-0x40aa0-steps-the-dialog-name-records-6-not-12-and-the-pill-is-byte-identical.md
- docs/passes/pass-156-2026-12-16-round-8-regression-tests-pin-the-nameguard-bound-and-the-narrow-pitch-stride.md
- docs/passes/pass-157-2026-12-17-v0-8-2-cut-both-known-name-bugs-fixed-pinned-by-tests-and-shipped-as-a-patch-release.md
- docs/passes/pass-158-2026-12-17-the-string-start-rule-now-reads-all-three-pool-layouts-and-the-corpus-claims-13-more-slots.md
- docs/passes/pass-159-2026-12-17-the-vram-is-not-a-test-rule-lands-the-quiz-feedback-pair-is-re-identified-on-screen.md
- docs/passes/pass-160-2026-12-17-the-battery-shoots-by-screen-name-and-the-screenkey-window-is-whole-vram-minus-the-palette.md
- docs/passes/pass-161-2026-12-17-the-0x6debbc-attribution-hunt-the-read-watchpoint-branch-is-blind-to-cart-reads-and-the-twin-table-s-context-is-beyond-the-frontier.md
- docs/passes/pass-162-2026-12-17-v0-8-3-cut-the-string-start-rule-fix-and-the-feedback-twins-ride-the-next-patch.md
- docs/passes/pass-164-2026-12-17-the-cursorstride-nop-kills-name-entry-input-stage-reverted-quarantined-pinned-the-cursor-position-complaint-re-opens-open.md
- docs/passes/pass-165-2026-12-18-the-circle-cursor-tracks-the-narrow-pitch-round-8-bug-1-fixed-consumer-side.md
- docs/passes/pass-166-2026-12-18-the-name-glyph-source-hunt-exhausts-static-carrier-mapping-withdraws-the-pass-139-art-claim-and-corrects-the-fill-dst-recipe.md
- docs/passes/pass-169-2026-12-18-the-unbypassable-vision-gate-lands-as-tooling-and-the-inventory-loses-its-mid-animation-frames.md
- docs/passes/pass-170-2026-12-18-the-vision-inventory-loses-its-stale-frame-maps-one-surface-per-row-and-the-gate-re-drives-red-only-on-bug-2.md
- docs/passes/pass-171-2026-12-18-the-dialogcode-trampoline-is-reverted-and-the-name-glyph-set-path-uses-the-code-as-its-row-base.md
- docs/passes/pass-174-2026-12-18-the-name-pill-restages-narrow-ascii-at-six-p-pitch.md
- docs/passes/pass-175-2026-12-19-the-narrow-hook-covers-one-queue-only-alnum-demo-and-dialog-stall-join-the-slice.md
- docs/passes/pass-176-2026-12-19-the-narrow-hook-cave-cannot-cross-the-prologue-register-contract-dialog-stall-demo-bars-and-the-ink-cap-stay-open.md
- docs/passes/pass-177-2026-12-19-two-cave-variants-for-the-dialog-stall-disproven-the-hook-corrupts-the-alnum-record-path-upstream-of-the-consumer.md
- docs/passes/pass-178-2026-12-19-the-wide-branch-fullwidth-codes-restage-through-cave2-closing-the-idle-demo.md
- docs/passes/pass-182-2026-12-19-the-nop-matrix-on-config-b-yields-no-site-to-surface-map-and-two-matrix-cells-do-not-reproduce.md
- docs/passes/pass-180-2026-12-19-the-self-loop-discriminator-proves-the-hook-site-live-on-late-typing-but-the-hook-bl-version-never-runs-the-trampoline.md
- docs/passes/pass-179-2026-12-19-record-gated-hook-timebox-stalled-alnum-bars-are-pre-existing-on-nohook.md
- docs/passes/pass-181-2026-12-19-the-revert-experiment-per-row-damage-map-dialog-works-only-with-both-code-rows-off.md
- docs/passes/pass-183-2026-12-19-the-printer-hooks-are-reverted-to-rejected-the-dialog-returns-and-the-name-art-slice-takes-over.md
- docs/passes/pass-184-2026-12-19-the-0x6debbc-reachability-verdict-the-reachable-quiz-draws-the-b-family-and-the-match-draws-start-banter-while-the-problem-course-tutor-feedback-stays-beyond-the-frontier.md
- docs/passes/pass-185-2026-12-19-the-zero-hits-were-never-armed-not-a-dead-harness-the-band-writer-re-derived-as-the-composer-store-0x08042c06-reading-per-code-rom-art-slices.md
- docs/passes/pass-186-2026-12-19-the-atlas-decodes-as-the-clean-body-font-except-a-barcode-w-but-the-pill-bars-even-clean-glyphs-bug-2-splits-into-a-data-defect-and-a-band-geometry-defect-both-options-unclean-reported-per-clause.md
- docs/passes/pass-187-2026-12-19-the-atlas-w-slice-repaints-as-a-legible-6x12-w-and-the-narrow-band-geometry-is-reported-as-unbounded.md
- docs/passes/pass-188-2026-12-19-defect-2-stops-with-measurements-the-stager-site-and-additive-bar-source-are-confirmed-the-wide-layout-and-rowclamp-need-a-runtime-probe.md
- docs/passes/pass-189-2026-12-19-defect-2-second-stop-the-cache-builder-allocates-tiles-per-cell-and-the-en-wide-vs-narrow-cell-design-is-unresolved.md
- docs/passes/pass-190-2026-12-19-the-keyboard-labels-are-a-baked-8x7-embossed-font-on-16-px-cells-not-the-6x12-atlas-and-the-single-keypress-band-probe-pins-the-narrow-rowclamp-and-the-4-slot-glyph-footprint-so-the-strict-stop-clause-fires.md
- docs/passes/pass-191-2026-12-19-the-name-raster-advances-exactly-7px-across-an-8px-tile-grid-so-no-clean-cell-pitch-expresses-it-and-the-final-slot-reports-with-the-option-set.md
- docs/passes/pass-192-2026-12-19-the-vision-gate-gains-a-video-channel-sequences-decimated-to-multi-image-reads-and-the-cursor-question-becomes-temporal.md
- docs/passes/pass-193-2026-12-19-the-additive-tone-rule-converges-on-15-of-27-jp-band-stores-and-the-ewram-r3-dump-shows-the-read-pointer-is-a-scratch-register-so-the-new-stop-clause-fires.md
- docs/passes/pass-194-2026-12-19-the-jp-band-census-is-36-stores-not-27-the-re-staging-pass-conflates-the-residual-families-and-the-bl-hook-at-c06-drops-the-stager-to-one-entry-per-window-so-the-stop-clause-fires.md
- docs/passes/pass-195-2026-12-19-the-corrected-census-converges-all-36-stores-on-the-sl-mask-index-rule-the-c06-bl-hook-reaches-its-cave-yet-even-a-transparent-passthrough-collapses-the-stager-and-the-clean-carrier-rules-out-a-data-defect.md
- docs/passes/pass-196-2026-12-19-the-dialog-name-shares-the-clean-label-printer-queue-yet-the-wide-w-art-is-byte-identical-to-jp-and-only-the-en-pitch-cave-squashes-it-so-cave-encoding-conversion-outranks-a-data-repaint.md
- docs/passes/pass-197-2026-12-19-the-cave-2-encoding-conversion-renders-the-dialog-name-as-clean-half-width-ws-at-the-6-px-pitch-on-scratch-while-the-pill-bars-stay-with-banddatapatch-and-the-save-stays-full-width.md
- docs/passes/pass-198-2026-12-19-the-pill-bars-are-the-08042c06-stager-narrow-window-and-shift-pack-dropping-px5-rec-8-is-a-valid-w-cell-and-the-fix-is-a-narrow-branch-instruction-rewrite-not-a-constant-patch.md
- docs/passes/pass-199-2026-12-19-the-landing-confirms-the-clean-pack-target-and-the-maska-maskb-tone-coupling-but-the-toned-narrow-branch-probe-renders-an-empty-pill-because-the-s44-sl-r8-indices-and-the-row-window-offset-are-unco-adjusted-defect-geometry-state.md
- docs/passes/pass-200-2026-12-20-the-clean-narrow-pack-computes-the-right-word-at-runtime-yet-every-in-place-rewrite-of-the-store-pair-region-collapses-the-composite-stores-extending-gate-2-so-the-fix-stays-blocked-under-the-stop-clause.md
- docs/passes/pass-206-2026-12-20-the-measured-window-law-is-deterministic-at-slope-3-yet-the-art-side-inverse-encoding-is-algebraically-unsolvable-under-the-straddle-coupling-and-the-cave-2-lever-is-ruled-out-on-the-pill-record-so-the-stop-clause-fires.md
- docs/passes/pass-207-2026-12-20-the-pill-bars-writer-is-attributed-and-e15-is-ruled-out-of-the-running-path-with-three-fresh-probes-yet-every-fix-lever-stays-blocked-and-the-printer-reroute-head-start-map-is-handed-on.md
- docs/passes/pass-208-2026-12-20-the-pill-handler-is-not-among-the-seven-printer-callers-bank-mapping-falsifies-the-pin-yet-the-clean-printer-is-vram-direct-tilemap-and-its-callable-signature-stays-undrivable-so-the-reroute-parks.md
- docs/passes/pass-209-2026-12-20-the-three-named-probes-falsify-the-last-landing-space-flat-band-dma3-no-code-to-tile-table-queue-stage-time-only-0x0816-stage-time-consumer-so-the-parked-landing-space-is-closed.md
- docs/passes/pass-210-2026-12-20-the-flag-dependence-census-falsifies-the-fourth-bounded-mechanism-test-pack-region-flags-are-dead-the-flag-preserving-edit-still-stages-an-empty-pill-and-the-collapse-is-not-flag-mediated-so-the-user-branch-is-blocking.md
- docs/passes/pass-211-2026-12-20-the-instruments-are-repaired-and-proven-the-60-store-census-reproduces-and-the-edited-build-yields-a-sane-hit-table-0xbf00-is-ill-in-mgba-killing-the-f2-nop-edit-and-the-bounded-fix-space-stays-exhausted.md
- docs/passes/pass-212-2026-12-20-the-pill-bar-mechanism-is-named-geometry-not-counts-four-sheared-families-write-the-consumed-band-and-the-byte-in-place-levers-exhaust.md
- docs/passes/pass-216-2026-12-20-pill-bar-writer-site-correction-terminal-park-near-bl-fires-but-geometry-correction-empties-pill-and-reboots.md
- docs/passes/pass-217-2026-12-20-pill-unshear-synthesis-cave-at-the-drawer-store-band-words-8-55-synthesized-from-the-live-name-string-white-bars-gone-step-3-proof-gate-pending.md
- docs/passes/pass-218-2026-12-20-near-chain-hook-fires-and-preserves-census-but-per-pass-correction-still-renders-bars-terminal-park.md
- docs/passes/pass-219-2026-12-20-r12-hook-fires-but-r6-and-r12-are-coupled-through-sp48-terminal-park.md
- docs/passes/pass-220-2026-12-21-gated-circletrack-cave-committed-pass-217-pill-cave-adjudicated-on-the-shipped-build.md
- docs/passes/pass-221-2026-12-21-pill-cave-writes-both-tile-rows-of-each-glyph-pair.md
- docs/passes/pass-222-2026-12-21-pill-unshear-stager-cracked-rewrite-lands-options-footer-unclipped-rename-typed-name-rows-join-the-battery.md
- docs/passes/pass-223-2026-12-21-footer-advance-fixed-at-the-true-field-obj-0xce-descriptor-0xa-10-16.md
- docs/passes/pass-224-2026-12-21-six-stale-en-screenkeys-repinned-baseline-re-measured-row-by-row.md
- docs/passes/pass-225-2026-12-21-survival-course-panel-fixed-in-the-en-format-slots-vision-gate-green-on-all-13-screens.md
- docs/passes/pass-226-2026-12-21-footer-shear-is-in-the-drawer-not-the-layout.md
- docs/passes/pass-227-2026-12-22-first-full-automated-vision-gate-206-verdicts-60-fails-one-pill-drawer-root-family.md
- docs/passes/pass-228-2026-12-22-management-submenu-records-games-bars-go-dark.md
- docs/passes/pass-229-2026-12-22-name-pill-w-narrowed-in-the-cave-collection-pill-source-traced-to-wram-descriptors.md
- docs/passes/pass-230-2026-12-22-pass-2-footer-writer-pinned-the-pass-217-pill-cave-was-firing-on-footer-draws.md
- docs/passes/pass-231-2026-12-22-vision-gate-adjudication-17-parked-kanji-rows-and-layout-by-design-questions-narrowed.md
- docs/passes/pass-232-2026-12-22-full-vision-gate-18-fails-triaged-vs-record-composer-pinned-dialog-frames-reprobed-judge-retry-once.md
- docs/passes/pass-233-2026-12-22-menu-button-ascii-advance-5-printer-pinned-by-exclusion-counters-fragment-is-a-fixed-slot-remnant.md
