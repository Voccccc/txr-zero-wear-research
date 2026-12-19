"""Find MIPS lui + addiu/ori sequences that build a target VA (32-bit MIPS little-endian).

Usage:
    python findrefs.py <elf> <file_base_hex> <va1,va2,...> [code_start_hex] [code_end_hex]

<file_base_hex> is the VA that corresponds to file offset 0
(SLUS_201.89: offset = VA - 0xFFF80, so pass 0xFFF80 for that ELF).

Example (Tokyo Xtreme Racer Zero, SLUS_201.89):
    python findrefs.py SLUS_201.89 0xFFF80 0x371590,0x3716a0
"""
from capstone import *
import re
import sys

LUI = re.compile(r'^(\$\w+), (0x[0-9a-f]+|-\d+)$')
ADD = re.compile(r'^(\$\w+), (\$\w+), (0x[0-9a-f]+|-\d+)$')


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        sys.exit(1)
    elf, base = sys.argv[1], int(sys.argv[2], 0)
    targets = [int(t, 0) for t in sys.argv[3].split(',')]
    start = int(sys.argv[4], 0) if len(sys.argv) > 4 else base
    end = int(sys.argv[5], 0) if len(sys.argv) > 5 else base + 0x220000

    d = open(elf, 'rb').read()
    md = Cs(CS_ARCH_MIPS, CS_MODE_MIPS64 + CS_MODE_LITTLE_ENDIAN)
    res = {t: [] for t in targets}
    insns = []
    for va in range(start, end, 4):
        off = va - base
        if off + 4 > len(d):
            break
        ins = list(md.disasm(d[off:off + 4], va))
        insns.append((va, ins[0].mnemonic, ins[0].op_str) if ins else (va, '?', ''))

    for i, (va, mn, ops) in enumerate(insns):
        if mn != 'lui':
            continue
        m = LUI.match(ops)
        if not m:
            continue
        reg, hi = m.group(1), (int(m.group(2), 0) & 0xFFFF) << 16
        for j in (i + 1, i + 2):
            if j >= len(insns):
                break
            va2, mn2, ops2 = insns[j]
            if mn2 not in ('addiu', 'ori', 'addi'):
                continue
            m2 = ADD.match(ops2)
            if not m2 or m2.group(2) != reg:
                continue
            lo = int(m2.group(3), 0) & 0xFFFFFFFF
            if mn2 != 'ori' and lo >= 0x8000:
                lo -= 0x10000
            val = (hi + lo) & 0xFFFFFFFF
            if val in res:
                res[val].append((hex(va), m2.group(3)))

    for t in targets:
        print(hex(t), len(res[t]), res[t][:10])


if __name__ == '__main__':
    main()
