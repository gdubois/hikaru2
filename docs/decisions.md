# Decisions

Options considered and why, so the next session never re-asks what is settled. Rulings carried from game 1
(`../hikaru/docs/decisions.md`) say so and may be re-confirmed here by the user without re-debating.

| # | Topic | Options considered | Ruling | Why |
|---|---|---|---|---|
| 1 | Scope | Full translation (text + graphics, phases 1-9) / graphics only / wait for someone else's patch | **Full translation** | No public English patch exists; the only game-2 work found is unreleased and text-only (`docs/re/upstream.md`) |
| 2 | Names and terms | Fresh romanization / follow game 1's v0.3 English names | **Follow game 1's names**, seeded into `glossary.md` | Same characters and setting; 31 of those terms decode in this dump already. Two patches disagreeing on a name is the mistake a player notices |
| 3 | Honorifics | Keep `-san`/`-sensei` / drop them | **Keep** | Carried from game 1 ruling 3 (user's pick) |
| 4 | Name order | Family-first / given-first | **As game 1's patch has them** | Carried from game 1 ruling 4; consistency with the existing English script |
| 5 | Graphics text | Redraw all / selective / none | **All of it redrawn** | Carried from game 1 ruling 5 (user's pick) |
| 6 | Approvals | Gate each phase / pre-approved run | **Pre-approved**; report at phase ends | Carried from game 1 ruling 6 (user's pick) |
| 7 | Git identity | - | `gdubois` <gdubois@localhost> | Same as game 1 (ruling 7 there); was already configured |
| 8 | Base revision | The one dump we have / hunt for a Rev 1 | **The pinned JP dump**, `c2ba3a59…22869908` | Only dump known; header `HIKARUNOGO2`/`AKEJ`, 16 MB; boots in mGBA and the harness. Re-pin if a second revision turns up |
| 9 | Repo structure and tool sharing | One repo for both games / separate repos with the tool layer copied / separate repos plus a shared submodule now | **Separate repos; tool layer copied; extract a shared package after Phase 1** | User ruling 2026-11-25. Measurements: 87 of 128 tool scripts bake game-1 facts, 41 generic; a game-1 tag can't pin game 2's behaviour, so the package split is after the first game-2 stage proves what is really shared (`../hikaru/docs/decisions.md` 29-30) |
| 10 | Game-1 tool scripts in this tree | Delete them / keep as worked examples | **Keep, gated by `tools/coupling.py`**, never run against this ROM | They carry the method the new stages follow (locate -> atlas run -> paint -> stage -> battery). They must never be read as game-2 facts: every address in them is game 1's |
| 11 | Art that stays Japanese | Redraw everything / keep title logo and brush-kanji name splashes | **Tentatively keep Japanese**: title logo, brush-kanji name splashes, background signage | Carried from game 1 ruling 8, **not re-confirmed for this game's title art** - ask before the first title pass |
| 12 | Shared tool package | extract after game 2's first stage / extract now, declared as a dependency | **Extract now**: `github.com/gdubois/gba-re-tools`, submodule at `tools/shared` in both game repos | User ruling 2026-11-25. Seam measured with `tools/coupling.py --tsv`: `hikaru` 129 tools / 41 generic / 13 of 34 tests assert shipped addresses; `hikaru2` 132 / 42 / 9 of 20; the generic sets are the same 41 files plus `vramsum.py`. The 42 are the candidates; `hg03.py`, `rankprobe.py` (game-shaped) and `check.py`, `textindex.py`, `splitstatus.py` (gate-shaped) need parameterizing or stay. Nothing has moved yet - both repos still carry their own `tools/` copy |
| 13 | Name-entry keyboard | keep 3 panels default kana / keep 3 default A-Z / **single latin panel, no switching** | **Single A-Z 0-9 panel** (user 2026-11-26) | Kana input is dead weight for an English release; one panel removes the mode-consistency class entirely. Default name コナミ stays kana until retyped. Supersedes the kana-kept-functional note in AGENTS.md for THIS screen. |
