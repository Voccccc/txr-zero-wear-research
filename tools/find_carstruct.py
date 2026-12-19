import struct, sys, math

def scan(fn):
    d = open(fn, 'rb').read()
    def f(i): return struct.unpack_from('<f', d, i)[0]
    hits = []
    for b in range(0, len(d) - 0x900, 4):
        v = [f(b + 0x334 + 4*k) for k in range(4)]
        if any(not math.isfinite(x) or x < 1.699 or x > 3.2 for x in v): continue
        base = [f(b + 0x394 + 4*k) for k in range(4)]
        if any(not math.isfinite(x) or x < 1.69 or x > 3.5 for x in base): continue
        if any(v[k] > base[k] + 1e-4 for k in range(4)): continue
        w = [f(b + 0x3a4 + 4*k) for k in range(4)]
        h = f(b + 0x3b4)
        mx = f(b + 0x3b8)
        if not (math.isfinite(h) and 0 <= h <= 1.0): continue
        if not (math.isfinite(mx) and 0.0 <= mx <= 1.01): continue
        if not all(math.isfinite(x) and -0.01 <= x < 5 for x in w): continue
        hits.append((b, v, base, w, h, mx))
    return hits

for fn in sys.argv[1:]:
    hits = scan(fn)
    print(fn, len(hits))
    for h in hits[:20]:
        print(hex(h[0]), 'grip', [round(x,4) for x in h[1]], 'base', [round(x,4) for x in h[2]], 'rate', [round(x,5) for x in h[3]], 'engWear', round(h[4],5), 'max', round(h[5],5))
