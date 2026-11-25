# Reverse-engineering notes (game 2)

Everything here describes **this** dump: `rom/Hikaru no Go 2 (Japan).gba`, SHA-1
`c2ba3a59aaa0a6f607d570500f4d085222869908`, header `HIKARUNOGO2` / game code `AKEJ` / maker `A4`
(Konami), 16 MB, released in Japan 2002-07-18.

- `method.md` - how to probe this ROM, and the Phase-1 questions still open.
- `upstream.md` - what already exists out there, and what it is worth.
- `kinship-with-game1.md` - measured comparison with `../hikaru` (game 1): what the two dumps share, what
  they do not, and which tool scripts can be reused as-is.

Game 1's own RE notes live in `../hikaru/docs/re/` - `graphics.md` there is the method we follow (atlas
records, DMA-to-VRAM proof, sweep cost), but **every address in it is game 1's**. Read it for technique, not
numbers.
