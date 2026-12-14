"""Post-process a glyphsrc.py watchpoint log: dump the staged wide-SRCBUF
band bytes per press frame and search the ROM for the staged words under
pixel-transform permutations (run 8 probe A).

Usage: python3 tools/bandbytes.py work/run8/a_band_full.log
The log grammar is glyphsrc.py's (`f=FRAME pc=... addr=... old=... new=...`).
Cell region: slot-3 cell 0x02032AFC..0x02032B20 (9 u32 words); band base
0x020329B8 (see docs/re/name-entry-doubling.md §9 addenda 4-7).
"""
import sys
from collections import defaultdict

LOG = sys.argv[1] if len(sys.argv) > 1 else 'work/run8/a_band_full.log'
CELL_LO, CELL_HI = 0x02032AFC, 0x02032B20
cells = defaultdict(lambda: defaultdict(dict))
for line in open(LOG):
    if 'f=' not in line or 'pc=' not in line:
        continue
    f = int(line.split('f=')[1].split()[0], 10)
    a = int(line.split('addr=')[1].split()[0], 16)
    n = int(line.split('new=')[1].split()[0], 16)
    if CELL_LO <= a < CELL_HI and a % 4 == 0:
        cells[f][(a - CELL_LO) // 4] = n

def hexes(w):
    return ' '.join('%08X' % w[i] for i in range(len(w)))

for f in sorted(cells):
    ws = [cells[f].get(i, 0) for i in range(9)]
    print('f=%d slot3 n=%d: %s' % (f, sum(1 for w in ws if w), hexes(ws)))

try:
    rom = open('rom/Hikaru no Go 2 (Japan).gba', 'rb').read()
except OSError:
    rom = None
if rom is None:
    sys.exit(0)
def perms(stream):
    raw = bytes.fromhex(stream.replace(' ', ''))
    hx = stream.replace(' ', '')
    hi = bytes(int(c, 16) for c in hx[0::2])
    lo = bytes(int(c, 16) for c in hx[1::2])
    cm = b''.join(bytes((hi[i], lo[i])) for i in range(len(hi)))
    ns = bytes((b & 0xF) << 4 | (b >> 4) for b in raw)
    out = {'le': raw,
           'rev': raw[::-1],
          'nibswap': ns,
          'nibswap_rev': ns[::-1],
          'colmajor': cm,
          'colmajor_rev': cm[::-1]}
    nib = []
    for w in stream.split():
        nib += [(int(w, 16) >> s) & 0xF for s in (28, 24, 20, 16, 12, 8, 4, 0)]
    nib += [0] * (64 - len(nib))
    def planar(bitorder):
        buf = bytearray()
        for b in bitorder:
            row = 0
            for i, n in enumerate(nib):
                row = (row << 1) | ((n >> b) & 1)
                if i % 8 == 7:
                    buf += bytes([row & 0xFF])
                    row = 0
        return bytes(buf)
    out['planar_msb'] = planar((3, 2, 1, 0))
    out['planar_lsb'] = planar((0, 1, 2, 3))
    out['planar_msb_rev'] = out['planar_msb'][::-1]
    out['planar_lsb_rev'] = out['planar_lsb'][::-1]
    out['nibstream'] = bytes([(n >> 4) & 0xF for n in nib]) + bytes([n & 0xF for n in nib])
    out['nibstream_rev'] = out['nibstream'][::-1]
    return out
for f in sorted(cells):
    ws = [cells[f].get(i, 0) for i in range(9)]
    stream = ' '.join('%08X' % w for w in ws)
    print('f=%d patterns:' % f)
    for name, p in perms(stream).items():
        i = rom.find(p)
        print(' ', name, '->', '0x%08X' % (0x08000000 + i) if i >= 0 else 'NONE')
