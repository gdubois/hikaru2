"""Scan every even ROM offset for Thumb BL encodings aimed at one target, with the
`movs rN,#imm` argument that precedes each site. Faster/resync-safe than a linear sweep.
Usage: blscan.py ROM TARGET START END [MODE_REG]
"""
import sys, capstone
rom, tgt = sys.argv[1], int(sys.argv[2], 0)
start, end = int(sys.argv[3], 0), int(sys.argv[4], 0)
reg = sys.argv[5] if len(sys.argv) > 5 else 'r2'
R = open(rom, 'rb').read()
md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_THUMB)
BASE = 0x08000000
for o in range(start, end - 3, 2):
    for ins in md.disasm(R[o:o + 4], BASE + o | 1):
        if ins.mnemonic == 'bl' and int(ins.op_str.lstrip('#'), 16) == tgt:
            args = [f'{m} #{v}' for m, a, v in
                    ((i.mnemonic, i.op_str.split(', ')[0], i.op_str.split('#')[1])
                     for i in md.disasm(R[o - 16:o], BASE + o - 16 | 1)
                     if i.mnemonic in ('movs', 'mov') and '#' in i.op_str)]
            print('%06X  mode-args: %s' % (o, ' | '.join(args)))
