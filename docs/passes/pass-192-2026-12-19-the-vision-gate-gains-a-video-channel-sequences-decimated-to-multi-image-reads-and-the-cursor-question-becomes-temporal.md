## Pass 192 (2026-12-19): the vision gate gains a video channel - sequences decimated to multi-image reads, and the cursor question becomes temporal

## What this pass was
The user ruling chain of 2026-12-18/19: code tests never replace the LLM-vision read on every
screen that ever had an issue flagged; the reads must be automated; and "the llm model can do
video now". Still-image verdicts cannot answer motion questions - the open defect on
name_entry_pill is exactly one: where the yellow cursor circle sits while the next character
is being typed. This pass adds the temporal channel to the gate without breaking the
still-image rule.

## What shipped
- `tools/vclip.py`: record an mp4 clip of a route frame range through mGBA + the vendored
  ffmpeg (`work/venv`, `imageio-ffmpeg` bundle), and - new - `seq_cmd`: decimate a clip to a
  frame sequence (`-vf select='not(mod(n\,STEP))'`, `-fps_mode passthrough`; ffmpeg 9 dropped
  `-vsync`, the replacement is the fps mode flag).
- `tools/vision_qa.py`: inventory rows take an optional 7th column, the video segment
  `F0-F1[@step]` (`-` = none). `drive` clips the segment and decimates it, storing
  `{clip, seq, f0, f1, step}` on the manifest row; a drive must not ship a hole - either
  half failing raises. `judge` attaches the sequence to each question as multiple images in
  chronological order (the portable temporal read: the session judge accepts images only, the
  mp4 stays on disk for backends that play video). Sequence verdicts key on `v<clip-start>`
  and `gate` requires them exactly like the stills.
- `docs/re/vision-screens.tsv`: header documents column 7; `name_entry_pill` declares
  `1100-1300@25` - the typing window, where the cursor-position question lives.
- Tests: `tests/test_vclip.py` (seq_cmd shape + step guard), `tests/test_vision_qa.py`
  (parse_video specs, 7-column load_inv, gate requires sequence verdicts, judge sequence
  call = text + N images in order). 22 green in the two files; full suite green after the
  pass-191 heading fix below.

## Proof
- Drive smoke on the built ROM: `vision_qa.py drive --only name_entry_pill` recorded
  `work/qa/vision/vclip/name_entry_pill/name_entry_pill.mp4` and a 9-frame sequence
  (f01..f09) from f1100-f1300 @25.
- Sequence verdicts themselves stay unrecorded until the build the gate reads is the one the
  defects are fixed in: a FAIL verdict on the known-defect build is honest but blocks the
  ship either way; the re-run lands with the fix.

## Also in this commit
- `docs/passes/pass-191-...md`: heading form corrected - the file started with `#` and its
  heading did not slug to its own filename, so `tools/splitstatus.py --check` (and its pytest
  twin) was red. One line, heading only; the body is untouched.