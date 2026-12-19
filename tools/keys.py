"""Send keyboard input to the currently focused Windows app (PCSX2).
Usage: python keys.py <key> [hold_ms] [repeat] ...   e.g. python keys.py return 50 1 down 50 2 k 50 1
Keys: return, down, up, left, right, escape, space, tab, backspace, 1..4, a..z
Uses SendInput with scancodes so DirectInput/SDL apps see it."""
import ctypes, sys, time
from ctypes import wintypes

user32 = ctypes.windll.user32

SCAN = {
 'return': 0x1C, 'escape': 0x01, 'space': 0x39, 'tab': 0x0F, 'backspace': 0x0E,
 'up': 0x48, 'down': 0x50, 'left': 0x4B, 'right': 0x4D,
 'lshift': 0x2A, 'rshift': 0x36, 'lctrl': 0x1D, 'lalt': 0x38,
}
for c in 'abcdefghijklmnopqrstuvwxyz': SCAN[c] = {'a':0x1E,'b':0x30,'c':0x2E,'d':0x20,'e':0x12,'f':0x21,'g':0x22,'h':0x23,'i':0x17,'j':0x24,'k':0x25,'l':0x26,'m':0x32,'n':0x31,'o':0x18,'p':0x19,'q':0x10,'r':0x13,'s':0x1F,'t':0x14,'u':0x16,'v':0x2F,'w':0x11,'x':0x2D,'y':0x15,'z':0x2C}[c]
for d in '0123456789':
    SCAN[d] = {c: v for c, v in zip('1234567890', [0x02,0x03,0x04,0x05,0x06,0x07,0x08,0x09,0x0A,0x0B])}[d]
SCAN['1']=0x02; SCAN['2']=0x03; SCAN['3']=0x04; SCAN['4']=0x05

class KEYBDINPUT(ctypes.Structure):
    _fields_ = [('wVk', wintypes.WORD), ('wScan', wintypes.WORD), ('dwFlags', wintypes.DWORD), ('time', wintypes.DWORD), ('dwExtraInfo', ctypes.c_void_p)]
class MOUSEINPUT(ctypes.Structure):
    _fields_ = [('dx', wintypes.LONG), ('dy', wintypes.LONG), ('mouseData', wintypes.DWORD), ('dwFlags', wintypes.DWORD), ('time', wintypes.DWORD), ('dwExtraInfo', ctypes.c_void_p)]
class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [('uMsg', wintypes.DWORD), ('wParamL', wintypes.WORD), ('wParamH', wintypes.WORD)]
class INPUTUNION(ctypes.Union):
    _fields_ = [('ki', KEYBDINPUT), ('mi', MOUSEINPUT), ('hi', HARDWAREINPUT)]
class INPUT(ctypes.Structure):
    _fields_ = [('type', wintypes.DWORD), ('u', INPUTUNION)]

def send_scan(scan, up=False):
    inp = INPUT()
    inp.type = 1
    inp.u.ki.wVk = 0
    inp.u.ki.wScan = scan
    inp.u.ki.dwFlags = 0x0008 | (0x0002 if up else 0)
    inp.u.ki.time = 0
    inp.u.ki.dwExtraInfo = None
    user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))

def tap(key, hold_ms=60):
    scan = SCAN[key.lower()]
    send_scan(scan, False)
    time.sleep(hold_ms / 1000.0)
    send_scan(scan, True)

if __name__ == '__main__':
    args = sys.argv[1:]
    if args and args[0] == 'down':
        send_scan(SCAN[args[1].lower()], False); print('down', args[1]); sys.exit(0)
    if args and args[0] == 'up':
        send_scan(SCAN[args[1].lower()], True); print('up', args[1]); sys.exit(0)
    if args and args[0] == 'hold':
        send_scan(SCAN[args[1].lower()], False)
        time.sleep(float(args[2]))
        send_scan(SCAN[args[1].lower()], True)
        print('held', args[1], args[2]); sys.exit(0)
    i = 0
    while i < len(args):
        key = args[i]
        hold = 60; rep = 1
        if i + 1 < len(args) and args[i+1].replace('.', '', 1).isdigit(): hold = int(args[i+1]); i += 1
        if i + 1 < len(args) and args[i+1].isdigit(): rep = int(args[i+1]); i += 1
        for _ in range(rep):
            tap(key, hold); time.sleep(0.12)
        i += 1
    print('sent', args)
