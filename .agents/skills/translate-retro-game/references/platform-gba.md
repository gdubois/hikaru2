# GBA notes

- **Pointers:** u32 `0x08000000 | offset`, 4-byte aligned. **Repoint only inside known pointer tables.** A whole-ROM scan for matching values once hit compressed graphics and corrupted a resource. Never patch words that merely equal an offset; decode the structure that owns them.
- **Compression:** BIOS LZ77 (type 0x10) and 4-bit Huffman. Implement both directions and test the roundtrip on real blocks. EWRAM scene buffers can be too small for English; one project ran scripts uncompressed straight from ROM via a loader patch.
- **Size:**
  - Stay ≤16 MiB when the game uses EEPROM saves and you ship IPS.
  - Going to 32 MiB means xdelta, and you must check the save type still works.
- **Text** is often Shift-JIS, so `jp_left.py --sjis` works directly. Tables of kana in code order (font maps) and kinsoku (line-break rule) tables decode as "text"; exclude them.
- **Older fan patches** sometimes left pointers aimed mid-line into old Japanese or at blank slots. `jp_left.py --gba-ptrs` (without `--orig`) finds them; fix them in a repair table written by the insert step.
- **Assembling:** armips, or keystone from Python. keystone mis-encodes conditional `bl`; check the bytes. Thumb BL reaches only about ±4 MiB: use an `ldr`/`bx` veneer beyond that. Prefix assembly includes literal pools, so it cannot reliably measure label offsets.
- **Fonts:** a VWF hook plus a width table in the wrap code (e.g. box 2×224 px, choices ≤45 chars). A tile-allocating blitter must reuse or free columns it redraws; otherwise VWF exhausts VRAM despite fitting the box.
- **Video registers:** BG scroll registers are write-only; raw I/O dumps cannot recover them. Check DISPCNT before trusting a layer's stale BG registers, and patch the game's shadow copy if VBlank overwrites Lua I/O writes.
- **Tile-drawn art attribution:** corrupt-by-zeroing beats vramfind guesses when tiles are shared or runtime-blitted: map a ROM window to screen rects by booting the screen twice with the window (partly) zeroed and diffing the shots - a 32-byte window costs one boot, and a binary search over which half changed the pixels credits ~all windows in ~7 boots. Get the 8x8 cell origins from the BG grid phase (window start + the map's screen box mod 8), not from a block's bbox - partial blocks report bboxes that only HINT at the origin. First ask the zero-window question for the whole candidate range: if zeroing 0x2000 changes no pixels, that window feeds nothing and reading it was wasted time.
- **Comparing emulator shots to ROM art:** emulators replicate-expand 5-bit channels (`v<<3 | v>>2`), so compare palettes with that expansion or a tile-vs-screenshot match silently scores 0/N.
- **Emulator:** `emu.py game.gba` drives Mesen (windowless, exec hooks, Lua savestates). It needs `tools/mesen/Firmware/gba_bios.bin`: run `scripts/fetch_emu.py gba-bios` once (`setup.md`).
- **Release:** IPS ≤16 MiB (building on an earlier IPS patch means shipping a combined patch or documenting the order). Otherwise xdelta. BPS also works for ≤16 MiB.
