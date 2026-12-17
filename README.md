# Hikaru no Go 2 (GBA) - English translation

A fan translation of **Hikaru no Go 2** (Game Boy Advance, Konami/KCEJ, 2002; JP-only; header
`HIKARUNOGO2`, game code `AKEJ`, 16 MB). Japanese ROM required and **not included** - no ROM or
savestate may be committed here (`.gitignore` and the pre-commit hook both enforce it).

Unlike [the first game](https://github.com/gdubois/hikaru), this one has **no upstream translation**
to build on: the text was extracted from the cart, translated, and re-inserted here, and every piece of
in-game text drawn as graphics is redrawn here too. The result is a **single standalone patch** - no
other patch needed.

**v0.7** (2026-12-13): the game is playable start to finish in English. Every menu, story, lesson,
result and name-entry string is translated, and every piece of in-game text drawn as graphics is
redrawn; player names take up to six full-width characters. Japanese remains only where it is
decorative or functional by design - see *Still Japanese, on purpose*.

**v0.7.1** (2026-12-14): text-flow rebalance - 846 multi-line slots repacked at word boundaries
inside proven surface budgets, so unnecessary line breaks are gone corpus-wide (a pytest
corpus-balance gate keeps them gone) - and the name-entry run plus caret start further left
inside the pill. Player names still render at the wide pill pitch; the narrow-art swap is
RE-blocked and under investigation.

**v0.8.1** (2026-12-16): player names render in the narrow body font on every surface -
pill, confirm dialog, story bubble - via a render-time code remap in the print queue, with
the remap cave's walk bugs fixed (one glyph per keypress; typed == pill == registered).
Known issues carried to the next patch: the entry panel accepts one more character than is
recorded, and the name still advances at double the body pitch.

**v0.8.2** (2026-12-17): both of v0.8.1's known issues are fixed. Name entry now records exactly
what it displays - the panel no longer accepts one more character than is recorded - and the player
name advances at the same narrow pitch as the rest of the text everywhere: pill, confirm dialog and
story bubble. The input buffer and save file still hold the full-width codes, so existing saves
render narrow through the same chain.

**Just want to play?** See [Install](#install). This repository holds no game data you can play.

**Found a bug?** [Open an issue](../../issues/new): name the screen, say what is still Japanese or
mis-translated, attach a savestate if you can.

## Install

1. Dump **Hikaru no Go 2 (Japan).gba** - 16 MiB, SHA-1
   `c2ba3a59aaa0a6f607d570500f4d085222869908`.
2. Apply **`Hikaru-no-Go-2-English-v0.8.2.bps`** from [Releases](../../releases). Any BPS patcher works
   (LunarIPS, [`fliip/beat`](https://github.com/fliip/beat)).

The current patch is 352,777 bytes, SHA-1 `4b24ed2cb21198a813ddf510178fe408698fdd76`; it expects the
   dump above and produces a ROM with SHA-1 `6311d96476a82d8706954e6f21cd50d5e473619c` (crc32 `EFA3606A`).
The patch is self-verifying, so a wrong base fails loudly instead of semi-working.

Japanese saves keep working: the save format is untouched by the patch.

## Translation status

| Part | Status |
|---|---|
| Dialogue, story text, menus, system messages | Translated - every pointer-referenced string in the cart is English; the overlay (`text/EN/slots.tsv`) carries 7,384 slot overrides over 103 pointer tables plus the record and inline streams |
| Text drawn as graphics (menu chrome, tabs, mode cards, panels, banners, marquee, story speaker cards) | Redrawn in English, 38 build stages |
| Name entry | Latin A-Z grid with a whole `OK`, up to six full-width characters; the kana-toggle pill is blanked (the keypad never switches to kana) |
| Match-record names | Western name order; honorifics dropped, so a character is `Hikaru`, never `Hikaru-kun` |
| Title logo, brush-kanji name splashes, decorative background kanji | Left in Japanese (deliberate) |

### Still Japanese, on purpose

- The **title logo** and the **decorative background kanji** (carried from the first game's ruling).
- The **copyright / legal blocks** on the splash and title screens.
- The ***unselected* gender pill** on the name-entry screen: that glyph shares its tile art with the
  surrounding panel, so redrawing it would smear unrelated panel pixels. The selected pill reads
  BOY / GIRL.

## Build your own patched ROM

Needs Python 3.12+, git submodules, and your own dump of the Japanese game.

```sh
git clone --recurse-submodules https://github.com/gdubois/hikaru2
cd hikaru2
# copy your dump to: rom/Hikaru no Go 2 (Japan).gba
#   (16 MiB, SHA-1 c2ba3a59aaa0a6f607d570500f4d085222869908; the build refuses any other dump)
python3 -X utf8 build.py        # -> "build/Hikaru no Go 2 (English).gba"
python3 -X utf8 tools/check.py  # pytest gate + text lints
```

To cut the release patch yourself:

```sh
python3 -X utf8 tools/shared/tools/bps.py make "rom/Hikaru no Go 2 (Japan).gba" \
  "build/Hikaru no Go 2 (English).gba" dist/Hikaru-no-Go-2-English.bps
```

## QA, so you know what was actually looked at

- `tools/qa_shots.py` runs a scripted tour of 26 screens (title, mode select, management, records,
  options, the whole free-play match chain, the survival ladder, campaign story dialogue) on a real
  mGBA run and diffs every shot against a measured baseline; all 26 are green on the released build.
- `tools/smoke.py` boots the build in Mesen and checks that frames come out non-black.
- Text round-trip is byte-exact: all 215 extracted text streams reassemble to the original bytes, so
  the patch cannot have shifted a table.

## Commands

| what | command |
|---|---|
| build | `python3 -X utf8 build.py` |
| check | `python3 -X utf8 tools/check.py` - also run by `tools/hooks/pre-commit` |
| smoke | `python3 -X utf8 tools/smoke.py "build/Hikaru no Go 2 (English).gba" --smoke` |
| screen battery | `python3 -X utf8 tools/qa_shots.py` (needs `rom/`) |
| reach one screen | `tools/mgba_run.py ROM --frames N --route tools/routes/<name>.txt --shot F` |

A fresh clone needs `git config core.hooksPath tools/hooks` once, or the commit gate is dead.

## Layout

- `text/` - the extracted corpus (one TSV per pointer table or stream) and the English overlay in
  `text/EN/slots.tsv`. Translation fixes go here.
- `patches/` - byte-level stages: graphics redraws, engine patches, the free-space text insertion.
- `tools/` - the build/QA tool layer; `tools/shared/` is a git submodule
  ([`gba-re-tools`](https://github.com/gdubois/gba-re-tools)) shared with the first game.
- `docs/` - `status.md` (standing state + pass log), `decisions.md` (rulings with their reasons),
  `re/` (reverse-engineering notes), `fonts.md` (the fonts used in the redrawn art and their licences).
- `glossary.md` - binding names and terms, seeded from game 1.
- `AGENTS.md` - instructions for coding agents (`CLAUDE.md` points at it).

## Licence

Tools and English translation: MIT. The original Japanese text and art belong to Konami and are
included only so the translation can be checked against them. Hikaru no Go is (c) Konami; this project
is not affiliated with them. Do not share patched ROMs.

The translation was made with extensive AI assistance (Qwen-3.8-Flash-Next). Corrections are very
welcome.
