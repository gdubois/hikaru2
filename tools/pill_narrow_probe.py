#!/usr/bin/env python3
"""pill_narrow_probe.py - pass 207 sweep harness for the stager narrow branch.

Patches the stager narrow read+pack at ROM offset 0x42B98 (region 0x42B98-0x42BB3,
28 bytes, before the shared mask/additive tail at 0x42BB4) on a scratch copy of the
build ROM, so window-base and pack variants can be swept on-screen.

Combos (all keep r2 = the composed word feeding the gate-1 additive tail):
  A  base 0 (mov r3,r1) + 24-bit pack (3 B read, n6/n7 zero)
  B  base -4 (shipped window) + 24-bit pack
  D  base 0 + shipped pack (>>4 + byte4<<28)
  E  base 0 + full 32-bit word pack (wide-style, no shift)

    python3 tools/pill_narrow_probe.py SCRATCH_IN SCRATCH_OUT COMBO
"""
import shutil
import sys

OFF = 0x42B98          # ROM offset of the narrow branch head (VA 0x08042B98)
LEN = 28               # bytes available before the shared tail at 0x42BB4

NOP = b'\x00\xbf'

# hand-encoded from the shipped bytes; mov r3,r1 = 0x4648
MOVR3R1 = b'\x48\x46'
LD0 = b'\x1a\x78'                    # ldrb r2, [r3]
LD1 = b'\x58\x78'                    # ldrb r0, [r3, #1]
LSL8 = b'\x00\x02'                   # lsls r0, r0, #8
ORR0 = b'\x02\x43'                   # orrs r2, r0
LD2 = b'\x99\x78'                    # ldrb r1, [r3, #2]
LD3 = b'\xd8\x78'                    # ldrb r0, [r3, #3]
ORR1 = b'\x01\x43'                   # orrs r1, r0
LSL16 = b'\x09\x04'                  # lsls r1, r1, #16
ORR2 = b'\x0a\x43'                   # orrs r2, r1
SHR4 = b'\x12\x09'                   # lsrs r2, r2, #4
LD4 = b'\x18\x79'                    # ldrb r0, [r3, #4]
LSL28 = b'\x00\x07'                  # lsls r0, r0, #28
ADD4 = b'\x12\x18'                   # adds r2, r2, r0

PACK24 = LD0 + LD1 + LSL8 + ORR0 + LD2 + LSL16 + ORR2
PACKSHIP = LD0 + LD1 + LSL8 + ORR0 + LD2 + LD3 + LSL8 + ORR1 + LSL16 + ORR2 + SHR4 + LD4 + LSL28 + ADD4
PACKWIDE = LD0 + LD1 + LSL8 + ORR0 + LD2 + LD3 + LSL8 + ORR1 + LSL16 + ORR2

COMBOS = {
    'A': MOVR3R1 + PACK24,
    'B': PACK24,
    'D': PACKSHIP,  # control: shipped pack at shipped window
    'E': MOVR3R1 + PACKWIDE,
}


def main(argv):
    src, dst, combo = argv[1], argv[2], argv[3]
    body = COMBOS[combo]
    assert len(body) <= LEN, combo
    shutil.copyfile(src, dst)
    with open(dst, 'r+b') as f:
        f.seek(OFF)
        old = f.read(LEN)
        assert old[:2] == b'\x1a\x78', 'narrow branch head moved: %s' % old[:4].hex()
        f.seek(OFF)
        f.write(body + NOP * ((LEN - len(body)) // 2))
    print('%s patched %06X: %s' % (combo, OFF, body.hex()))


if __name__ == '__main__':
    main(sys.argv)
