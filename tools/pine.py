"""PCSX2 PINE IPC client (binary protocol, TCP port 28011 on Windows).
Framing: request = u32 len_including_this + command bytes; reply = u32 len_including_this, 1 status byte (0 ok), payloads."""
import socket, struct

class Pine:
    def __init__(self, host='127.0.0.1', port=28011):
        self.host, self.port = host, port

    def _xfer(self, cmds: bytes) -> bytes:
        s = socket.create_connection((self.host, self.port), timeout=10)
        try:
            s.sendall(struct.pack('<I', 4 + len(cmds)) + cmds)
            hdr = b''
            while len(hdr) < 4:
                c = s.recv(4 - len(hdr))
                if not c: raise ConnectionError('closed')
                hdr += c
            total = struct.unpack('<I', hdr)[0]
            body = b''
            while len(body) < total - 4:
                c = s.recv(total - 4 - len(body))
                if not c: raise ConnectionError('closed')
                body += c
            return body
        finally:
            s.close()

    def batch(self, cmds):
        body = self._xfer(b''.join(cmds))
        if not body or body[0] != 0:
            raise RuntimeError(f'PINE command failed: status={body[:1]!r}')
        return body[1:]

    def read32(self, addr):
        r = self.batch([b'\x02' + struct.pack('<I', addr)])
        return struct.unpack('<I', r[:4])[0]

    def read8(self, addr):
        return self.batch([b'\x00' + struct.pack('<I', addr)])[0]

    def read16(self, addr):
        return struct.unpack('<H', self.batch([b'\x01' + struct.pack('<I', addr)])[:2])[0]

    def read64(self, addr):
        return struct.unpack('<Q', self.batch([b'\x03' + struct.pack('<I', addr)])[:8])[0]

    def write8(self, addr, val):
        self.batch([b'\x04' + struct.pack('<I', addr) + bytes([val & 0xFF])])

    def write16(self, addr, val):
        self.batch([b'\x05' + struct.pack('<I', addr) + struct.pack('<H', val & 0xFFFF)])

    def write32(self, addr, val):
        self.batch([b'\x06' + struct.pack('<I', addr) + struct.pack('<I', val & 0xFFFFFFFF)])

    def read(self, addr, n):
        """Read n bytes using 32-bit reads; returns bytes."""
        n32 = n // 4
        cmds = [b'\x02' + struct.pack('<I', addr + 4*i) for i in range(n32)]
        r = self.batch(cmds)
        out = b''.join(r[4*i:4*i+4] for i in range(n32))
        for i in range(n32*4, n):
            out += bytes([self.read8(addr + i)])
        return out

    def version(self):
        r = self.batch([b'\x08'])
        ln = struct.unpack('<I', r[:4])[0]
        return r[4:4+ln].decode('latin-1')

    def status(self):
        return struct.unpack('<I', self.batch([b'\x0f'])[:4])[0]

    def title(self):
        r = self.batch([b'\x0b']); ln = struct.unpack('<I', r[:4])[0]; return r[4:4+ln].decode('latin-1')

    def gameid(self):
        r = self.batch([b'\x0c']); ln = struct.unpack('<I', r[:4])[0]; return r[4:4+ln].decode('latin-1')

    def uuid(self):
        r = self.batch([b'\x0d']); ln = struct.unpack('<I', r[:4])[0]; return r[4:4+ln].decode('latin-1')

if __name__ == '__main__':
    p = Pine()
    print('version', p.version())
    try: print('title', p.title(), '| id', p.gameid(), '| uuid', p.uuid(), '| status', p.status())
    except Exception as e: print('info err', e)
    print('mem@0x100000', p.read(0x100000, 16).hex())
