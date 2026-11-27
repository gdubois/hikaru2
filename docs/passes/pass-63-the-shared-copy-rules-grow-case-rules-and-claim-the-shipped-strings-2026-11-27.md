## Pass 63 - the shared copy rules grow case rules and claim the shipped strings (2026-11-27)

## Rulings

- **Ruling 20/21 chain** (user): the translation copy rules live in
  `tools/shared/TRANSLATION-RULES.md` and apply **in full to both Hikaru games, shipped strings
  included**. Two rules added to the nine: **9 - sentences and dialogue are mixed case** ("I am
  telling you this", never the all-caps rendering; full caps only where the source shouts or
  emphasises; menu items, spell names and other non-sentences may be full caps), **10 -
  consistency**: one style per element class patch-wide (all menu items share one case style).
- Dictionary stays `glossary.md` here (the rules file names the role `DICTIONARY.md` for new repos).
- The name ladder resolved the standing rank-row debt: `0x6873EC` displays **`Sumikoro`**
  (rung 2), no `S. Shinichiro`.

## What landed

- Shared package `e498cdb`+: `TRANSLATION-RULES.md` (sections 1-11 + collision priority).
- `glossary.md`: name-order rows flipped to Western (`Hikaru Shindou`, `Yoshitaka Waya`,
  `Shinichiro Sumikoro`, `Asami Nase`, `Kosuke Ochi`, `Tatsuhiko Kadowaki`, `Toshiro Tsubaki`,
  credit names, `Kogyo Touya`, `Kimihiro Tsutsui`, `Yuuki Mitani`); rulings block rewired to the
  rules file; `Koyo/Kogyo Touya` inconsistency fixed on the way (rule 8).
- `docs/decisions.md` 20 + 21; `AGENTS.md` wired; `docs/status.md` Next/Open-bugs updated.
- Game 1 mirror (decisions 32/33): the same rules now bind its shipped v0.3 strings, so that repo
  owes a **bulk compliance pass** (name order + case audit), queued in its `docs/status.md`.

## Rule set finalised (same day, decisions 22)

- Stone-set names **stay romanised** (`GENBU/SEIRYU/SUZAKU/BYAKKO/KIRIN SET`): rule 5 fires only
  on source-quoted Western names / settled English entities.
- Menu/label class is **per rendering surface**: drawn art FULL CAPS (caps-only house fonts),
  engine menu rows Title Case.
- Typography section binding; three rules added (fixed EN register per character, dictionary-
  matched supplied pronouns, **never censor**). The set closes at **14 rules**.

## Gates

Docs-only across three repos; pre-commit ran both suites on the game-repo commits
(hikaru2 211 passed / 12 skipped; game 1 166 / 6).
