## Pass 158 (2026-12-17): the string-start rule now reads all three pool layouts and the corpus claims 13 more slots

## What happened
Round 9 carried two screens still showing untranslated Japanese: the Management /
Options / Rename confirmation (user save state `cramped_name.ss0`) and - found by
the same audit in the problem course - the correct-answer feedback 正解です。, while
its 不正解です。 twin had always displayed "Incorrect.". The user's order: "you need
to fix the tool, so it detects this string and see whether other strings have been
missed!" plus "add tests around the tool to prevent regression".

## Root cause - `textex.py`'s inline pass accepted only one string-start layout
The inline script-stream pass claimed a string start only when the byte before it
was NUL. This ROM's pools use three start layouts:
1. the plain NUL-terminated pool (the accepted case);
2. **pointer-then-string**: the string sits behind an embedded `0x08xxxxxx` word -
   the rename confirmation `0x6FDFB8` ("自分の名前を変更します↓よろしいですか？")
   sits behind the word `0x086FE060` at `0x6FDFB4`; its slot is `0x6FEA1C`
   (stream `6FE8A8`);
3. **opcode-tag words**: script-stream pools put string data right behind an opcode
   word `TAG000000` - 正解です。 (`0x6DE960`, slot `0x6DEBBC`, stream `6DEAA0`)
   follows the OP11 word `0x11000000`, while its 不正解です。 twin at `0x6DE96B`
   follows a NUL (the asymmetry is why only one of the pair leaked).

## The fix + the hunt it enabled
`tools/textex.py` `string_start` now accepts all three layouts (NUL byte, embedded
`0x08xxxxxx` pointer word, `TAG000000` tag word) and still rejects ordinary text
bytes and data words with low bits set. A fresh extract then claimed **13 more
slots** - 216/216 streams reassemble byte-exact (was 215), inline slots 5,944 ->
5,957, total slot rows 7,395, distinct string targets 6,954:
- **6 rank-record arrows** - `0x01BA70/0x01BA98/0x01BACC` (stream `01B9D8`) and
  `0x01CC34/0x01CC5C/0x01CC90` (the stream re-keyed `01CC38` -> `01CC34`, its
  three `%2d` slots unchanged, the arrows interleaved between them) - all target
  `0x080FDC`, the single-glyph `↓` (`0x81AB`); kept EN == JP;
- **the hiragana palette row** `0x036FB4` (stream `03681C`, string `0x6880B4`) -
  the name-entry keyboard's kana line, kept JP via a new `LOW_KEEP` entry
  (`tools/slots.py` 21 -> 22; rulings 13/23 keep the keyboard panel JP; the
  `tools/textgap.py` docstring count follows);
- **6 display strings translated** in `text/EN/slots.tsv`: `0x6C767C` "Connected
  as Player 1.", `0x6D32A8` "Save and pause?" (new stream file), `0x6DEBBC`
  "Correct.", `0x6F0894` the control hint "   Д: Play↓   Е: Undo↓  ЗИ: Quit" (the
  ROM's own Cyrillic button glyphs kept as-is), `0x6FA208` "↓Overwrite the save?"
  (new stream file, re-keyed from `6FA218`, its two old slots unchanged),
  `0x6FEA1C` "Change your name↓Is that OK?".

`textgap.py` reports 0 open (the 39 rows it lists are all the sanctioned `6D7774`
stubs). `text/CONTROL.md` regenerated: arrow count 3,779 -> 3,789 (+10: the 6 new
arrow slots, the control hint's 2, `0x6FA208` and `0x6FEA1C`'s 1 each), tilde
138 -> 139 (the kana row's －～).

## Regression tests around the tool
- `tests/test_textex.py::test_string_start_accepts_every_pool_layout` - the three
  acceptances (NUL, embedded `0x086FE060` pointer word, `0x11000000` tag word) and
  the rejects (text byte, data word `0x12345678`, offset 0).
- `tests/test_textex.py::test_fresh_extract_claims_the_pass_158_misses` - a fresh
  extract claims all 13: the six arrows byte-exact `0x81AB`, the kana row's あいう
  prefix, and the six display strings byte-exact cp932.
- Pins updated for the new corpus: fixture 100 inline streams / roundtrip 216
  (`test_textex.py`); overlay snapshot 7,396 rows + new sha256 and `LOW_KEEP` 22
  (`test_slots.py`); inline slots 5,957 (`test_textex.py`); `test_jptwin.py`
  SANCTIONED += `0x036FB4`.

## Verification
- Gate (WSL, `tools/check.py`): **555 passed / 12 skipped** (was 553/12 - the +2
  are the new tests; the 2 host-python mGBA failures remain the documented Linux
  `.so` shim, green under WSL).
- Build: `build/Hikaru no Go 2 (English).gba` sha1 `a449801b0092df1559d2d8d1bef3f4d68a952243`,
  38 gfx stages. The 8 repointed slots verified in the built ROM: `0x6FEA1C`,
  `0x6DEBBC`, `0x6C767C`, `0x6D32A8`, `0x6F0894`, `0x6FA208`, `0x01BA70`,
  `0x01CC34` all point into the EN overlay (`0x08FF26xx`); `0x036FB4` keeps its
  pool_remap'd code word `0x0868823C` (JP-keep, pinned by `test_code_kanaoff.py`).
- On-screen (the user-reported screen): new route `tools/routes/rename_confirm.txt`
  (empirical frame map in its header - options screen opens ~f1856, draws in until
  ~f2550 with RENAME the default cursor item, A on RENAME ~f2558) on the built ROM:
  shot f2750 shows the confirmation dialog **"Change your name / Is that OK?"**
  with the ↓ split working (message line + prompt + No/Yes buttons) - the JP
  自分の名前を変更します is gone (`work/qa/mgba/...f002750.png`).
- Battery: PENDING_PLACEHOLDER