## Pass 73 (2026-11-28): rules-value pills centred + shipped-copy compliance sweep

(Corrected record - the entry was skipped when the pass shipped; text from commit b60147d.)

### Scope
Copy rule 16 on the free-play rules/support value pills, plus the bulk compliance pass for
the FINAL 14-rule copy set (decisions 32/33/34) over the shipped English overlay.

### What was done
- `tools/gfx_hg05plate.py`: `VALUE_DX` recenters 9X9/5.5 in the left column; the
  right-column words stay at the JP placement (their runs have no left headroom -
  measured clips). `patches/gfx_rules_values.tsv` regenerated.
- `text/EN/slots.tsv`: ArtHunt sweep fixes - Western order (Akira Touya, Hikaru Shindou,
  Mitsuru Makishiba, Asami Nase, Toshinori Honda, Koji Saeki, Ryo Iijima, Hiroyuki
  Ashihara), Sai capitalization, Fujin/Jussaku spellings, dialogue tone fixes (0x6B5CE8,
  0x6BCB80).
- `tools/compliance.py` + `tests/test_compliance.py`: port of game 1's copy gate over the
  whole overlay (19 JP-order pairs, the Avoid list, `Fujiwara no Sai` exempt);
  `tests/test_slots.py` snapshot repinned to the new overlay.
- Routes `p75_ui.txt` / `p75_opt.txt` / `p75_opt2.txt`: freeplay setup plate + option-screen
  probes (softlock repro family on the JP layout).
