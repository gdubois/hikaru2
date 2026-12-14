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