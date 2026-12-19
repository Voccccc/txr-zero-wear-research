"""Minimal PS2 ISO9660 reader: list files, extract by path, rsector_size=2048."""
import struct, sys, os, json

SECTOR = 2048

class PS2ISO:
    def __init__(self, path):
        self.path = path
        self.f = open(path, 'rb')
        self.f.seek(16 * SECTOR)
        pvd = self.f.read(SECTOR)
        assert pvd[1:6] == b'CD001', 'no PVD'
        self.root = self._parse_dir_rec(pvd[156:156+255])
        self.files = []
        self._walk(self.root['lba'], self.root['size'], '')
        self.by_path = {x['path']: x for x in self.files}

    def _parse_dir_rec(self, d):
        rec_len = d[0]
        lba = struct.unpack_from('<I', d, 2)[0]
        size = struct.unpack_from('<I', d, 10)[0]
        flags = d[25]
        name_len = d[32]
        name = d[33:33+name_len]
        return {'lba': lba, 'size': size, 'flags': flags, 'name': name}

    def _walk(self, lba, size, prefix):
        data = self._read_sectors(lba, size)
        off = 0
        while off < len(data):
            hdr_len = data[off]
            if hdr_len == 0:
                off = (off // SECTOR + 1) * SECTOR
                continue
            rec = self._parse_dir_rec(data[off:off+255])
            nm = rec['name']
            if nm not in (b'\x00', b'\x01'):
                name = nm.decode('latin-1').split(';')[0]
                full = (prefix + '/' + name) if prefix else name
                if rec['flags'] & 2:
                    self._walk(rec['lba'], rec['size'], full)
                else:
                    self.files.append({'path': full, 'lba': rec['lba'], 'size': rec['size']})
            off += hdr_len

    def _read_sectors(self, lba, size):
        self.f.seek(lba * SECTOR)
        return self.f.read(size)

    def read(self, path):
        e = self.by_path[path]
        return self._read_sectors(e['lba'], e['size'])

    def extract(self, path, out):
        data = self.read(path)
        os.makedirs(os.path.dirname(out), exist_ok=True) if os.path.dirname(out) else None
        with open(out, 'wb') as o: o.write(data)
        return len(data)

if __name__ == '__main__':
    iso = PS2ISO(sys.argv[1])
    if len(sys.argv) == 2:
        print(f'{len(iso.files)} files')
        for x in iso.files:
            print(f"{x['size']:>12} {x['lba']:>8} {x['path']}")
    elif sys.argv[2] == 'extract-all':
        outdir = sys.argv[3]
        json.dump(iso.files, open(os.path.join(outdir, '_manifest.json'), 'w'), indent=1)
        for x in iso.files:
            iso.extract(x['path'], os.path.join(outdir, x['path']))
    else:
        data = iso.read(sys.argv[2])
        out = sys.argv[3] if len(sys.argv) > 3 else os.path.basename(sys.argv[2])
        open(out, 'wb').write(data)
        print('wrote', out, len(data))
