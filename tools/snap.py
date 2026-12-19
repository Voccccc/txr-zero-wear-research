"""Snapshot EE RAM via PINE. Usage: python snap.py out.bin [start_hex] [size_hex]"""
import sys, struct, time
from pine import Pine

def snap(p, addr=0, size=0x2000000, chunk=0x40000):
    out = bytearray()
    t0 = time.time()
    while len(out) < size:
        n = min(chunk, size - len(out))
        n32 = n // 4
        base = addr + len(out)
        cmds = [b'\x02' + struct.pack('<I', base + 4*i) for i in range(n32)]
        # PINE request limit 650000 bytes: n32*5 + 4 <= 650000
        r = p.batch(cmds)
        out += r
    return bytes(out), time.time() - t0

if __name__ == '__main__':
    out = sys.argv[1]
    addr = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0
    size = int(sys.argv[3], 16) if len(sys.argv) > 3 else 0x2000000
    p = Pine()
    data, dt = snap(p, addr, size)
    open(out, 'wb').write(data)
    print(f'wrote {out} {len(data)} bytes in {dt:.1f}s  status={p.status()}')
