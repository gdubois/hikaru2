# Skill gotchas hit in this repo

- platform-gba / emulator-qa: `fetch_emu.py mesen` on Linux installs a framework-dependent .NET 10 single-file AppImage — no runtime bundled. Fix: `fetch`/extract dotnet-runtime-10.0.15-linux-x64.tar.gz into `tools/dotnet/`, `--appimage-extract` the AppImage, symlink `tools/mesen/Mesen.exe -> squashfs-root/AppRun` (emu.py only globs `Mesen.exe` on any OS), and set `DOTNET_ROOT=$PWD/tools/dotnet` for every emu.py run (the apphost copies into the run dir find the runtime only via env).
- emulator-qa: `bps.py apply` argument order is `ORIG PATCH OUT` (not PATCH ORIG OUT); passing them swapped gives a confusing "not a BPS patch" error.
- jp_left.py exits 1 when it finds Japanese (it is the "is this an issue?" signal, not an error); don't gate on rc when feeding its output to other tools.
- jp_left `+1` secondary pointers point mid-record: the 4-6B runs there (ペ機, ヂ喫, 麹高メ) are junk, not text — extract must skip records that fail SJIS decode, and truly-missed records like 投了しますか (0x67104, record contains SJIS-invalid bytes) get a manual TSV row.
- SJIS score templates store sample scores as full-width digit bytes (黒の地２４目): keep the full-width digit bytes at the same byte offsets when translating, since the engine patches those bytes at runtime.
- Upstream asset tables (hikago.xml) record offsets but **no tile codec**, and the
  codec is per asset. Settle it by byte-exact tile search from a known render
  (`tools/p9_codecfind.py`), not by decoding until it "looks right".
- Tile extraction from a flat pixel list must respect the image stride: `idx[o:o+64]`
  is only a tile when the image is 8 px wide. Slicing 64 flat px of a 64-wide render
  silently gave 2/54 matches for a block that is 49/49.
- platform-gba: OBJ art is DMA'd **whole cells**, so a tool that matches one 8x8 tile at a time over
  a limited ROM range reports "no ROM match" for art that is verbatim in the ROM. Match the cell
  (tile k at src+k*0x20) and pool the whole ROM — that is what turned "runtime text, not tile art"
  into named offsets for a setup-menu's titles (`tools/objmap.py --runs`).
- platform-gba: 4 bpp OBJ pixels address the palette bank's **upper half** (nibble n -> entry 16+n).
  Rendering a canvas that uses nibbles 8-15 as if it used 1-7 colours the art wrong; colour from the
  same frame's palette dump, and state which nibble range the family uses.
- platform-gba / emulator-qa: when a cell's DMA is verbatim, a whole-cell ROM match against the
  **patched** ROM in the same frame dump is the paint proof - the visible pixels are the ROM bytes;
  a screenshot only shows layout/palette regressions (`objmap.py --runs`, `gfx_blocksheet.py --pal --bank`).
- tooling: a catalogue tool that refuses a write while *any* row disagrees with the shipped stages
  deadlocks mid-slice - installing stage rows for new offsets and flipping the index rows that cover
  them have to land together (write both rows through the tool's own load/save, then check).
- platform-gba: OBJ attr0 shape bits and attr1 size bits select a **pair** (GBATEK `sprites.md`);
  decoding them as separate height/width logs every square cell too short - 16x16 read as 16x8 - and a
  paint row sized that way leaves kanji ink in the cell's lower half. objmap now carries the SIZES
  table, and `--runs` only matches when the whole WxH tile window is contiguous: that is the check.
- platform-gba: a multi-cell OBJ run that is stored right-to-left indexes blocks by **tiles**, so a
  4x2-tile cell takes tiles 0-7 and the next block must start at 8, not at the 2x2 pattern's 4. Two
  blocks sharing tile indices collide in the tile->canvas map silently - the paint lands scrambled with
  JP ink left in one cell, while whole-cell pixel extents still look plausible. The check is decoding
  the composited OBJ VRAM and comparing tiles 1:1 with the patched strip (here: VRAM 0x11D00 ==
  `0x4EB8D4`, 16/16 tiles by ink count).
- platform-gba: `mgba_run.py --dump palette:0:1024` used to write **1023** bytes - the shim's
  `memory.<region>.u8[0:]` stops one byte short of `region.size`. Fed to a `--pal` sheet tool, a 4bpp sheet
  reads one entry short and every colour shifts: the sheet still proves shape and blanking, but its hues are
  meaningless (game 1's pass 48 paid this and blamed the cart). Fixed in both repos 2026-11-25 -
  `region_bytes` slices `u8[0:region.size]` (proven here at f4400: 1024 bytes). Do not pad palette dumps.
- emulator-qa: mGBA >= 0.11 quick saves (`.ss0`) are **PNG files**: a screenshot plus the state zlib-compressed in a custom `gbAs` chunk (SRAM in `gbAx`). `core.load_raw_state` rejects them with "is not an mGBA state for this ROM". Inflating `gbAs` gives exactly the 397312-byte v7 raw stream mgba 0.10 writes, so unwrap and hand it to `mgba_warp.py` (`tools/shared/tools/ss_png2raw.py`, `tools/shared/tools/tests/test_ss_png2raw.py`).
- emulator-qa: a **scratch** ROM carries one painter stage, so Japanese art from *another* stage
  inside that pass's shot is no evidence about the built image. Pass 49 chased "the ring centre is
  still Japanese" through two wrong hypotheses before comparing the built ROM (`build/…gba`) against
  a JP run of the **same route at the same frame numbers** - `objmap.py --runs` then named the live
  runs in one line, and both hypotheses died.
- tooling: a "the painter touched only its own bytes" check must compare changed runs against the
  **merged** union of declared stage spans: two records of one family can sit adjacent in the ROM
  (`0x4EB854+0x80` then `0x4EB8D4+0x200`), so a single changed run (`0x4EB8C8+0x12`) legitimately
  straddles their seam and a per-row containment test reports a false positive
  (`tools/gfx_stagescan.py diff`).
- emulator-qa: **a savestate warp cannot prove where ROM art comes from.** Loading a state restores
  VRAM/OAM/SRAM as they were - the DMA already ran. `0xff`-filling the two candidate source windows for the
  free-play side panel and warping the panel's state moved **0 pixels** (`work/qa/p52sent/`), while
  `ss_obj.py` happily listed ROM runs for the same tiles: it matches the state's tile bytes against the ROM
  you pass, which is a byte match, not causality. Prove a ROM source with a cold boot plus
  `mgba_sweep.py` zero-window bbox diffs; use states only as lookers for what is on screen.
- emulator-qa: mGBA watchpoint ranges are **24-bit**, so IWRAM `0x03007C2C` must be watched as
  `007C2C` - `7C2C` silently matches nothing (pass 54 lost a round of "no hits" to this before reading the
  masked GPRs the probe prints).
- graphics: **a bright-pixel mask counts plate gloss as kana.** The link dialog plate carries a white
  sheen band at screen rows 48-56 (grey, R~G~B), so a luminance test (`lum > 700`) pulls a JP line's
  x-extent about 17 px left and every centred line comes out off-centre. Measure kana with `B-R > 40`
  and painted English ink with `B > 200 and B-R > 15` - `tools/shared/tools/gfx_inklines.py` does both (pass 63b).
- tooling: **quote catalogue notes single-quoted.** `tools/textindex.py --found ID --notes "..."` inside double quotes lets the
  shell command-substitute backticks in the note text; the row is recorded (exit 0) with the substituted
  words silently deleted, so the TSV loses the fact you were writing (pass 64 lost "dead" from a row note).
- tooling / emulator-qa: **`sheet.py --out NAME` is a literal path.** Multi-page output writes `NAME_2`,
  `NAME_3`... while page 1 keeps the bare `NAME` (no `.png`), so a follow-up read of `NAME.png` misses it;
  pass `--out NAME.png` and expect `NAME.png_2` for page 2 (hikaru2 pass 04).
- tooling: **`re.finditer(pat, rom[lo:hi])` yields slice-relative offsets.** A probe walking a ROM range must
  use `re.compile(pat).finditer(rom, lo, hi)`; the slice form makes every later full-image index off by `lo`
  and silently mislabels headers (cost two debug rounds in `tools/hgbank.py`).
- emulator (mGBA python): **stepped byte-window tracing attributes a store to the loop body, and a
  later store in the same frame can be the real culprit.** Diffing a RAM window after every
  `core.step()` shows the memcpy bytes *and* the one-byte `strb` that clobbers the last character -
  read the writer list, not just the first hit. RAM is `getattr(core.memory,"wram").u8[addr]` (there
  is no `core.memory.windows`), and `core.cpu.pc` after a step is the *next* instruction (hikaru2 pass 17).
- tooling: **scan `bl` with `(h & 0xF800) == 0xF000` for the first halfword** and
  `(h2 & 0xF800) == 0xF800` for the second; testing the halves the other way round (0xF800-0xFFFF
  first) decodes nothing and reports "no callers" (hikaru2 pass 17).
- emulator-qa: **mGBA Python watchpoints never fire for `ldm/stm` bulk copies** - a byte-wise
  memset/byte memcpy hits, the word `ldm/stm` memcpy, halfword copier and word-wise strcpy loops
  do not, so a record that clearly changes between frame dumps yields 0 write hits and reads
  like hardware DMA. Confirm by scanning `bl` targets for the copier routines instead of
  chasing DMA registers (hikaru2 pass 29).
- platform-gba: `vramtilewatch.py --poke-each` used to mask offsets (`& 0x1FFFF`) instead of subtracting
  the segment base, so any EWRAM poke at `>= 0x02020000` (the warp's `0x0202A9A8` included) wrote the
  wrong byte - EWRAM is 0x40000, not 0x20000. Fixed by the pass-40 poke seam, now `mgba_env.poke` in the
  shared package (pass 43).
- platform-gba: this vendored libmgba SIGABRTs **silently** (no stderr even unsilenced, faulthandler
  included) the moment `dbg.platform.setBreakpoint` runs on a bare `DEBUGGER_CUSTOM` debugger:
  `tools/mgba_bp.py` aborts on game-2 ROMs (identical on the pre-pass-40 file); `ramwp.py` watchpoints
  are unaffected (pass 40 probe runs).
- platform-gba: derived (column-dropped) narrow font tables can make a letter read as another at
  small sizes while staying bitmap-distinct - 4 px W collapsed onto N's diagonal and the battery
  shipped "REVIEN" for weeks; the "no two chars share a bitmap" test passed throughout. Only
  reading the rendered screen catches it; hand-override the letter in the table (`HAND3` pattern).
- (emulator-qa) A wrapper that rewrites `sys.argv` and then imports an mgba_env tool re-execs
  with the REWRITTEN argv (ensure_env replays sys.argv) - the tool re-runs the wrapper with the
  callee-style arguments and dies in argparse. Pass argv to the callee instead (`main(argv=None)`
  -> `parse_args(argv[1:])`; parse_args does not skip a prog name) (game-1 pass 73).
- platform-gba: `tools/mgba_run.py --sav` loads the SRAM before the run and WRITES IT BACK
  AT EXIT - the file you pass is overwritten in place. A save-creation protocol that shares
  one file across legs silently cross-contaminates the later legs (run 20, work/nameremap/
  r20: three legs wrote back over one file mid-protocol); copy the save to a kept name
  before each leg that must read it.
- platform-gba: scratch ROM copies under `work/nameremap/` carry the patch in the FILENAME
  SUFFIX (`_noop` / `_real`; the unsuffixed `scratch_en19.gba` is PLAIN) - verify the remap
  table bytes (file offset 0xE2246C: zero vs `40812000...`) before trusting a "patched"
  shot; run 20's first sweep ran the plain file and read its base-identical frames as
  evidence of "no effect" (hikaru2 pass 147).
- platform-gba: `tools/mgba_run.py --ramdump` accepts a BARE region name only
  (`FRAME:wram=out.bin`); a `:start:len` suffix reaches `region_bytes()` and raises AFTER
  the 0-byte output file is opened - the run dies mid-ramdump and every later spec in the
  same call never runs. The surviving 0-byte file reads as "all-zero memory" and has
  already produced wrong RE conclusions once (hikaru2 pass 173: "the staged band is zero
  at every frame"). `--dump REGION:start:len` writes at RUN END, not frame-synced. For a
  frame-synced sub-range: whole-region `--ramdump F:wram=out.bin` + slice offline, and
  `ls -la` the dump before concluding anything is zero.
- hikaru2 pass 184 claim RETRACTED by pass 185: the "watchpoint harness dead on v0.8.3"
  verdict was wrong - every 0-hit run was a NEVER-ARMED watchpoint. The trap: ramwp/glyphsrc
  `--frames` is the TOTAL run length, so `--from 1200 --frames 300` ends the frame loop at
  f300 before arming and prints "0 hits" that reads as dead attach (a sanity WP on a
  known-hot address still reads 0 - the arm never happened). mgba_env.check_arm_window now
  fails loudly on `--from >= --frames` and on an arm frame past the route-plan end, in all
  armed probes; tests/test_wp_harness.py gates both the trap and a live sanity WP.
- Narrow name atlas (hikaru2 bug 2): gfx stage TSV offsets are decimal FILE offsets, and the
  atlas's GBA base 0x0880C57C is file offset 0x80C57C (subtract 0x08000000), so the W slice
  (code 0x57, P = base + 36*code) is file offset 0x80D1B8 - indexing the ROM with the GBA
  address reads the wrong bytes and "decodes" garbage. (pass 187)
- `tools/mgba_run.py` boots only under WSL: the python bindings are a linux-cpython-314 build
  (`tools/mgba-build/python/lib.linux-x86_64-cpython-314`) and the eReader shim preload lives in
  the `mgba_env` boot seam; Windows python dies on `mgba._pylib` / `EReaderScanLoadImageA`.
  Measure glyph pitch only on fresh 240x160 `--shot` frames - old pass crops (e.g.
  `work/p191/shots/pill_f1600.png`, 840x228) are not screen-sized and mis-scaled pitch reads. (pass 191)
- hikaru2: `tools/splitstatus.py --check` slugs the WHOLE heading line (lowercase, `[^a-z0-9]+`
  to dashes) and requires a `## ` first line, so a pass filename must be derived from the final
  heading text ("15 of 27" slugs to "15-of-27"); a paraphrased slug or a `# ` title fails the gate.
  (pass 193)
- Windows-native `git status`/`git diff` LIES on this repo: the pass-doc filenames exceed MAX_PATH,
  so git cannot stat them and reports a wall of phantom `M` entries (`fatal: ... Filename too long`
  on diff); and whole-file `M`s on `tools/shared/*` with identical line counts are EOL flips
  (CRLF vs LF), not content - `git diff --ignore-cr-at-eol` comes back empty. Run git under WSL
  (`wsl bash -c "cd /mnt/d/... && git ..."`) before believing any dirty-tree report here; restore
  EOL-only submodule dirt with `git checkout -- .` inside the submodule, never by committing it. (pass 210)
