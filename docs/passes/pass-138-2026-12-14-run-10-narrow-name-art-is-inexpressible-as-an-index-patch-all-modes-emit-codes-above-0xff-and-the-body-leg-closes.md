## Pass 138 (2026-12-14): run 10 - narrow name art is inexpressible as an index patch (all modes emit codes above 0xFF) and the body leg closes

User-funded continuation (run 10, after run 9 / pass 137). The assignment from
run 9's gate: leg A decides expressibility (what code class does name entry
produce per keyboard mode, and does the narrow render carrier - codes <= 0xFF -
cover any of it), leg B locates the second 1-bit atlas / body consumer. This
entry is appended per verdict as the legs resolve (standing instruction:
document as you go). No ROM/text/stage change. Per the contract the §6 scratch
repaint proof is NOT attempted - leg A returns inexpressible-as-index-patch, so
the proof stays gated; pitch rows 7321028/225542 stay UNSHIPPED. Probes:
tools/composer_pools.py (leg A, static pool read), tools/dump_tones.py (leg B,
VRAM-dump tone-region characterization). Both legs are static reads (base ROM
pools; the gitignored work/run9/vram_pill.bin dump) - no new mGBA run.

### Leg A - expressibility: every mode emits codes > 0xFF (DECISIVE)

Method: read the three name-entry composer pools from the base ROM at the
pass-100 addresses (tools/composer_pools.py). Each pool is a big-endian u16
Shift-JIS table; the probe reads the gap-derived 98-entry span (0xC4 stride)
and filters to SJIS lead bytes 0x81-0x9F. The composer is a single function
that indexes the ACTIVE mode table (run 7: `code = col+(0x1E) + row+(0x1F)*15`;
run 7's name-buffer watchpoint 0x0202A9AE:8,2 confirmed the stored code IS the
pool code), so the pools are the exhaustive set of codes name entry can store.

| mode | pool @ | read | SJIS | code range | codes <= 0xFF | glyph sample |
|------|--------|------|------|-----------|---------------|--------------|
| 0 hiragana | 0x086880B4 | 98 | 97 | 0x8140..0x82F1 | **0** | あ い う え お は ひ ふ へ ほ |
| 1 katakana | 0x08688178 | 98 | 97 | 0x8140..0x8393 | **0** | ア イ ウ エ オ ハ ヒ フ ヘ ホ |
| 2 alnum | 0x0868823C | 98 | 97 | 0x8140..0x8443 | **0** | Ａ Ｂ Ｃ Ｄ Ｅ ｊ ｋ ｌ ｍ ｎ |

(0x8140 is the leading filler/punctuation entry present in every pool; the
alnum sample is full-width latin Ａ-Ｅ + ｊ-ｎ + full-width punctuation - the
pool is in grid order, not alphabetical.)

**Verdict (leg A): every keyboard mode emits only codes > 0xFF; the narrow
render carrier (codes <= 0xFF, w=6 path, A094(5) base + 36*code) holds NO
name-glyph slices.** Combined with pin 5's render rule (run 9: `code > 0xFF`
-> w=h=12 wide path via A094(2) base + 72*bsearch(code); `code <= 0xFF` ->
w=6 narrow path), a name code can NEVER take the narrow path: "narrow body
art inside the player-name pill" is INEXPRESSIBLE as an index/advance patch on
the pinned rules. The latin/digits dynamic watchpoint the assignment sketched
is subsumed by this static read - the composer's only code source is the mode
pool, run 7 proved the stored=pool mechanism on the hiragana mode, and the
alnum pool contains no code <= 0xFF, so no mode can store a narrow-covered
code; a fresh mode-switch watchpoint route would confirm but not change it.

### Patch-line options (leg A consequence)

The user's goal (narrow body-text art inside the pill) is not reachable by an
index/advance patch. The options, with feasibility:

(a) **Code remap at render** - rewrite the render pass (0x080411E0-0x080412B2)
    to map name codes > 0xFF onto narrow slices. FEASIBILITY: blocked on art -
    there are no narrow slices for those shapes anywhere in the atlas scheme
    (leg B found none; the narrow carrier is empty for names), so a remap would
    have to point at art that does not exist. Not a patch-line option on its
    own.
(b) **Author new narrow art** - create narrow (w=6) atlas slices for the name
    code set and wire them in. FEASIBILITY: this is new graphics work (a new
    atlas + a code->slice table + render-path changes), not a translation
    patch; it is the only route that actually delivers narrow name art, and it
    is a much larger scope than an index patch.
(c) **Accept wide** - keep the pill's full-width rendering. FEASIBILITY: zero
    work; the name is legible at the wide pitch (the v0.7.1 release notes carry
    this as a known cosmetic). Recommended default absent a user decision to
    fund (b).

### Leg B - the 1-bit atlas / body consumer: stripe fills, not a glyph atlas (CLOSED)

Run 9 flagged a 1-bit-tone {0,7}-nibble region at 0xE000-0xE060 / 0xE480 /
0xE4A0 in the f1400 dump (work/run9/vram_pill.bin) that is neither verbatim ROM
nor a +R remap of the 4-tone pill source - a candidate "second 1-bit atlas on
an unlocated path". {0,7} nibbles are bytes 0x00/0x70.

Method: tools/dump_tones.py finds every maximal 2-value-byte run and
classifies it (periodic stripe / sparse background / structured). Run on the
run-9 dump filtered to the candidate byte pair:

```
$ python3 -X utf8 tools/dump_tones.py work/run9/vram_pill.bin --tones 0,70
  0x0E000 len 0x80    bytes {00,70} hi-density  46.9% -> stripe/fill (period 2, 60 of 128 bytes)
        first 16: 70 00 70 00 70 00 70 00 70 00 70 00 70 00 70 00
  0x0E47C len 0x44    bytes {00,70} hi-density  44.1% -> stripe/fill (period 2, 60 of 68 bytes)
        first 16: 00 00 00 00 70 00 70 00 70 00 70 00 70 00 70 00
  0x157E1 len 0x20    bytes {00,70} hi-density   3.1% -> sparse (background/dither-like)
        first 16: 00 00 70 00 00 00 00 00 00 00 00 00 00 00 00 00
```

**Verdict (leg B): the flagged {0,7} regions are period-2 stripe/dither FILLS
(a vertical stripe every 4 px in 4bpp), not glyph atlases - they hold no
name-glyph slices. The surrounding 0xC1D1-0xE000 span is background dither (a
single 0x08 byte in 0x00; run 9's "large 2-tone region" was this background +
the stripe sharing byte values, 0.76% hi density). NO 1-bit glyph atlas is
resident in the dump.** The "second atlas / body consumer" hypothesis is not
supported by the dump; the source of the stripe fills remains unidentified (a
tighter blocker, but orthogonal - see below).

This is ORTHOGONAL to the name verdict and closes the body leg regardless: pin
5 proved the render pass has NO surface-class term (same code -> identical src
+ dims on any printer-fed surface), and leg A proved every name code > 0xFF
takes the wide path. So even a located 1-bit atlas could not render a name code
narrow through the pinned render pass - the body leg is CLOSED, not merely
blocked. Run 9's map-write watchpoint / decoded-map-base route was NOT needed:
the dump already refutes the atlas hypothesis at the byte level.

### Gate consequence

Leg A: inexpressible-as-index-patch -> the §6 scratch repaint proof is NOT
attempted (contract gate); the user's narrow-name goal needs a decision among
the leg-A patch-line options (a/b/c above), not more RE. Leg B: body leg CLOSED
(no second-atlas path; the render pass is surface-blind and name codes are
wide-only). Pitch rows 7321028/225542 stay UNSHIPPED. What remains is a USER
decision (fund option (b) author-narrow-art, or accept wide), not further
tracing: the narrow-name question is fully characterized by pins 1-5 + legs
A/B. Evidence: both legs are static reads (base ROM pools via
tools/composer_pools.py; the gitignored work/run9/vram_pill.bin dump via
tools/dump_tones.py) - no new mGBA run, no ROM/text/stage change.