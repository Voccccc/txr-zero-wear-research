"""Disassemble a VA range of a MIPS LE ELF (raw file, given VA->file mapping).

Usage:
    python disasm_range.py <elf> <base_va_hex> <start_va_hex> <size_hex> [consts_hex,...]

Example (SLUS_201.89: offset = VA - 0xFFF80, so pass base 0xFFF80):
    python disasm_range.py SLUS_201.89 0xFFF80 0x15e910 0x188 0x461c4000,0x46ea6000,0x3fd9999a
    python disasm_range.py SLUS_201.89 0xFFF80 0x15a5c0 0x60

Consts (optional) are float bit patterns to flag in the listing.
"""
from capstone import *
import struct
import sys


def main():
    if len(sys.argv) < 5:
        print(__doc__)
        sys.exit(1)
    elf, base = sys.argv[1], int(sys.argv[2], 0)
    start, size = int(sys.argv[3], 0), int(sys.argv[4], 0)
    consts = {int(c, 0) for c in sys.argv[5].split(',')} if len(sys.argv) > 5 else set()

    d = open(elf, 'rb').read()
    md = Cs(CS_ARCH_MIPS, CS_MODE_MIPS64 + CS_MODE_LITTLE_ENDIAN)
    for i in range(0, size, 4):
        va = start + i
        off = va - base
        raw = d[off:off + 4]
        if len(raw) < 4:
            break
        w = struct.unpack('<I', raw)[0]
        if w in consts:
            print('*** const', hex(w), 'at', hex(va))
        ins = list(md.disasm(raw, va))
        if ins:
            x = ins[0]
            print(hex(x.address), hex(w), x.mnemonic, x.op_str)
        else:
            print(hex(va), hex(w), '???')


if __name__ == '__main__':
    main()
