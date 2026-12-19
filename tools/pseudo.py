"""Query a decompilation dump produced by dump_all.py (or Ghidra's pseudo.c).

Format expected per function block:
    //==== FUNC <hex addr> <name> size=<n>
    <C code>

Usage:
    python pseudo.py <dump.c> list
    python pseudo.py <dump.c> get FUN_0015e910
    python pseudo.py <dump.c> get 15e910
    python pseudo.py <dump.c> callers FUN_0015e910
    python pseudo.py <dump.c> search "0x37fd64"
"""
import os
import re
import sys

_cache = {}


def load(path):
    if path in _cache:
        return _cache[path]
    s = open(path, encoding='utf-8', errors='replace').read()
    blocks = re.split(r'(?=//==== FUNC )', s)
    funcs, byname = {}, {}
    for b in blocks:
        m = re.match(r'//==== FUNC ([0-9a-f]+) (\S+) size=(\d+)', b)
        if not m:
            continue
        addr, name, size = int(m.group(1), 16), m.group(2), int(m.group(3))
        b = b.replace('\r\n', '\n').replace('\r', '\n')
        funcs[addr] = {'addr': addr, 'name': name, 'size': size, 'text': b}
        byname[name] = addr
    _cache[path] = (funcs, byname)
    return _cache[path]


def get(path, name_or_addr):
    funcs, byname = load(path)
    if isinstance(name_or_addr, str) and name_or_addr in byname:
        a = byname[name_or_addr]
    else:
        a = int(name_or_addr, 16)
    return funcs.get(a)


def callers(path, name):
    funcs, byname = load(path)
    pat = name + '('
    out = []
    for a, f in funcs.items():
        if a == byname.get(name):
            continue
        if pat in f['text']:
            out.append((a, f['name']))
    return sorted(out)


def search(path, pattern):
    funcs, _ = load(path)
    rx = re.compile(pattern)
    return [(a, f['name'], m.start()) for a, f in funcs.items()
            for m in [rx.search(f['text'])] if m]


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    path, cmd = sys.argv[1], sys.argv[2]
    if cmd == 'list':
        funcs, _ = load(path)
        for a in sorted(funcs):
            print('%08x %-20s %6d' % (a, funcs[a]['name'], funcs[a]['size']))
    elif cmd == 'get':
        f = get(path, sys.argv[3])
        print(f['text'] if f else 'not found')
    elif cmd == 'callers':
        for a, n in callers(path, sys.argv[3]):
            print('%08x %s' % (a, n))
    elif cmd == 'search':
        for a, n, off in search(path, sys.argv[3]):
            print('%08x %s (+%d)' % (a, n, off))
