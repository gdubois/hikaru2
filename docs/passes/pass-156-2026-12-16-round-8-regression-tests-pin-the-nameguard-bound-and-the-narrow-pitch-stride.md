## Pass 156 (2026-12-16): round-8 regression tests pin the nameguard bound and the narrow pitch stride

## What happened
The user's standing instruction: "everytime you detect and fix a bug, create a test around it."
Round 8's two fixes - pass 152's nameguard bound and the pass 154/155 narrow pitch - shipped
without regression tests. This pass adds them: two files, seven tests, all reading the shipped
patch TSVs and disassembling the patched ROM with capstone (no emulator, no build, no scratch
ROM). The tests gate the byte-level invariants so a reverted TSV or a drifted cave fails loud.

## The two bugs and their tests
- Bug 1 (pass 152, `patches/code_nameguard.tsv`): the name-entry panel accepted one more glyph
  than it recorded. `tests/test_name_entry_bounds.py` (2 tests): the guard cave at 0x16AD40
  skips the composer memcpy once the pre-increment counter (scene+0x18) is at the bound, and
  the guard bound equals code_namedouble's recorded bound (both 6). The cave's bound immediate
  is decoded from the TSV's new bytes, not hardcoded, so a reverted TSV (bound back to 3) fails.
- Bug 2 (pass 154/155, `patches/code_namepitch.tsv` + `patches/code_queuehook.tsv`): the player
  name rendered at double the body's width. `tests/test_name_narrow_pitch.py` (5 tests): the
  queue cave relays remapped records at the narrow stride; the shipped queuehook TSV is what
  `tools/queue_hook.py` regenerates (skip-guarded on keystone/romkin); both pitch writers
  (0x4093A wrap-check, 0x40AA0 cursor advance) trampoline to the halving caves; the two caves
  are identical except the return pool word; and the cave halves only table-hit codes
  (`lsls #3` pitch load, `asrs #31` sign, `>>1` halving).

## Sensitivity proof (not vacuous)
An in-memory mutation probe - imported the real test helpers, flipped bytes in the patched ROM,
never touched disk - confirms the assertions catch regressions: guard bound 6->7 fails, recorded
bound 6->7 fails, the trampoline pool word 0x08FFFE01->0x08FFFE02 fails, the cave return word
0x08040945->0x08040946 fails. The stride/halving assertions are the same literal-compare
pattern against decoded capstone output.

## Gate
WSL canonical gate green: **553 passed / 12 skipped / 0 failed** (was 546/12 before the 7 new
tests). HOST-python caveat: the two mGBA-runtime tests (`test_mgba_state`, `test_mgba_vramdump`)
fail under the Windows host python because `tools/mgba-build/mgba-shim.so` is a Linux ELF object
the host interpreter cannot load; they pass under WSL and fail in isolation WITHOUT these test
files present - not a regression. Unreleased - rides the next patch with the pass-152/154/155
fixes; v0.8.1 (tag 8bb8a02) stays the published release.