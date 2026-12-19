#!/usr/bin/env python3
"""Mini thumb assembler: keystone encodes, capstone round-trips. Supports
labels `NAME:` (branch targets), `#NAME` literal offsets for
`ldr rX, [pc, #NAME]` (byte-distance semantics), and `.word`/`.byte` data rows
placed after the code. Used by tools/mk_namerow_cave.py (pass 194).
"""
import re
import struct
import sys

from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB
from keystone import Ks, KS_ARCH_ARM, KS_MODE_THUMB

KS = Ks(KS_ARCH_ARM, KS_MODE_THUMB)
CS = Cs(CS_ARCH_ARM, CS_MODE_THUMB)


def _vals(line):
    toks = line.split()[1:]
    if len(toks) == 1 and "," in toks[0]:
        return toks[0].split(",")
    return toks


def _clean(line):
    return line.split("#")[0].strip() if not line.lstrip().startswith(("ldr",)) else line.strip()


def _is_data(line):
    return line.startswith((".word", ".byte"))


COND = {"beq": 0, "bne": 1, "bge": 0xA, "blt": 0xB, "ble": 0xD}


def _branch(mn, dist, pc, line):
    """T1 conditional/b by hand (keystone insists on T2 cond even at dist 0-ish);
    keystone for the wide forms."""
    if mn in COND:
        if -256 <= dist <= 254:
            imm = dist >> 1
            return struct.pack("<H", 0xD000 | (COND[mn] << 8) | (imm & 0xFF)), 2
    elif mn == "b":
        if -2048 <= dist <= 2046:
            imm = dist >> 1
            return struct.pack("<H", 0xE000 | (imm & 0x7FF)), 2
    enc, _ = KS.asm(line, pc)
    return bytes(enc), len(enc)


def _sizes(src, labels, base):
    """Encode every line with the given labels; return per-line (addr, size)."""
    out = []
    pc = base
    for line in src:
        line = line.strip()
        if not line:
            out.append((None, 0))
            continue
        if line.endswith(":") and not line.startswith("."):
            out.append((pc, 0))
            continue
        if line.startswith(".word"):
            out.append((pc, 4 * len(_vals(line))))
            pc += 4 * len(_vals(line))
            continue
        if line.startswith(".byte"):
            out.append((pc, len(_vals(line))))
            pc += len(_vals(line))
            continue
        text = _text(line, pc, labels)
        toks = text.split()
        if toks and toks[0] in COND or (toks and toks[0] == "b"):
            target = int(toks[1], 16)
            chunk, n = _branch(toks[0], target - (pc + 4), pc, text)
        else:
            enc, _ = KS.asm(text, pc)
            if not enc:
                raise SystemExit("keystone cannot encode %r at %#x" % (line, pc))
            chunk, n = bytes(enc), len(enc)
        out.append((pc, n))
        pc += n
    return out, pc


def _resolve(src, base):
    names = []
    for l in src:
        lc = l.strip()
        if lc.endswith(":") and not lc.startswith("."):
            names.append(lc[:-1])
    labels = {n: base + 2 * i for i, n in enumerate(names)}
    for _ in range(10):
        sizes, _end = _sizes(src, labels, base)
        new = {}
        i = 0
        for l in src:
            lc = l.strip()
            if not lc:
                i += 1
                continue
            if lc.endswith(":") and not lc.startswith("."):
                new[lc[:-1]] = sizes[i][0]
            i += 1
        if new == labels:
            return labels
        labels = new
    raise SystemExit("label layout did not converge")


def _text(line, pc, labels):
    def lit(m):
        name = m.group(1)
        addr = labels.get(name)
        if addr is None:
            raise SystemExit("unresolved literal label %s" % name)
        # keystone/capstone take the ldr-literal immediate as a byte offset
        # (imm12 = bytes >> 2); the pool word must be 4-aligned.
        return "#%d]" % (addr - ((pc + 4) & ~3))

    text = re.sub(r"#([A-Za-z_][A-Za-z0-9_]*)\]", lit, line)
    for name, addr in labels.items():
        text = re.sub(r"\b%s\b" % name, hex(addr) if addr is not None else "0", text)
    return text


def assemble(src, base):
    labels = _resolve(src, base)
    out = bytearray()
    pc = base
    for line in src:
        line = line.strip()
        if not line:
            continue
        if line.endswith(":") and not line.startswith("."):
            continue
        if line.startswith(".word"):
            for v in _vals(line):
                out += int(v, 0).to_bytes(4, "little")
            pc += 4 * len(_vals(line))
            continue
        if line.startswith(".byte"):
            for v in _vals(line):
                out.append(int(v, 0))
            pc += len(_vals(line))
            continue
        text = _text(line, pc, labels)
        toks = text.split()
        if toks and toks[0] in COND or (toks and toks[0] == "b"):
            target = int(toks[1], 16)
            chunk, n = _branch(toks[0], target - (pc + 4), pc, text)
            out += chunk
            pc += n
            continue
        enc, _ = KS.asm(text, pc)
        if not enc:
            raise SystemExit("keystone cannot encode %r at %#x" % (line, pc))
        out += bytes(enc)
        pc += len(enc)
    return bytes(out)


def verify(data, base):
    """Round-trip: disassemble, re-encode each instruction, bytes must match."""
    bad = 0
    pos = 0
    for i in CS.disasm(data, base):
        n = i.size
        chunk = data[pos:pos + n]
        pos += n
        if len(chunk) != n:
            print("TRUNCATED at", hex(i.address))
            bad += 1
            continue
        if i.mnemonic in COND or i.mnemonic == "b":
            # hand-encoded T1 branches: re-derive the word from capstone's target
            tgt = int(i.op_str.replace("#", ""), 16)
            imm = (tgt - (i.address + 4)) >> 1
            if i.mnemonic in COND:
                exp = struct.pack("<H", 0xD000 | (COND[i.mnemonic] << 8) | (imm & 0xFF))
            else:
                exp = struct.pack("<H", 0xE000 | (imm & 0x7FF))
            if exp != chunk:
                print("MISMATCH %08x  %s %s  enc=%s got=%s"
                      % (i.address, i.mnemonic, i.op_str, exp.hex(), chunk.hex()))
                bad += 1
            continue
        enc, _ = KS.asm("%s %s" % (i.mnemonic, i.op_str), i.address)
        if bytes(enc) != chunk:
            print("MISMATCH %08x  %s %s  enc=%s got=%s"
                  % (i.address, i.mnemonic, i.op_str, bytes(enc).hex(), chunk.hex()))
            bad += 1
    if pos != len(data):
        print("LEFTOVER", data[pos:].hex())
        bad += 1
    return bad


if __name__ == "__main__":
    src = [l.rstrip("\n") for l in open(sys.argv[1], encoding="utf-8")]
    base = int(sys.argv[2], 16)
    data = assemble(src, base)
    print("len:", len(data))
    print("bytes:", data.hex())
    for i in CS.disasm(data, base):
        print("%08x  %-6s %s" % (i.address, i.mnemonic, i.op_str))
    bad = verify(data, base)
    print("roundtrip mismatches:", bad)