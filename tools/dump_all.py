"""Decompile every function of the open program and write pseudo.c + funcs.txt.

Requires: PyGhidra with GHIDRA_INSTALL_DIR / JAVA_HOME set, and gh.py next to
this script (which opens the project described by GH_PROJ_DIR / GH_PROJ_NAME /
GH_PROG_NAME).

Output:
    $GH_OUT/pseudo.c   //==== FUNC <addr> <name> size=<n> followed by C
    $GH_OUT/funcs.txt  <addr> <name> <size>

Import as 64-bit MIPS little-endian (MIPS:LE:64:default) so R5900 MMI code
decompiles instead of turning into halt_baddata().
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gh import open_prog
from ghidra.app.decompiler import DecompInterface
from ghidra.util.task import ConsoleTaskMonitor

proj, prog = open_prog()
outdir = os.environ.get('GH_OUT', os.path.abspath('decomp'))
os.makedirs(outdir, exist_ok=True)
fm = prog.getFunctionManager()
monitor = ConsoleTaskMonitor()
decomp = DecompInterface()
decomp.openProgram(prog)
funcs = list(fm.getFunctions(True))
print('TOTAL', len(funcs), flush=True)
t0 = time.time()
n_ok = 0
with open(os.path.join(outdir, 'funcs.txt'), 'w', encoding='utf-8') as fi, \
        open(os.path.join(outdir, 'pseudo.c'), 'w', encoding='utf-8') as fc:
    for i, f in enumerate(funcs):
        ep = f.getEntryPoint().getOffset()
        name = f.getName()
        body = f.getBody()
        size = body.getNumAddresses() if body is not None else 0
        fi.write('%08x %s %d\n' % (ep, name, size))
        try:
            res = decomp.decompileFunction(f, 90, monitor)
            if res.decompileCompleted():
                fc.write('//==== FUNC %08x %s size=%d\n' % (ep, name, size))
                fc.write(res.getDecompiledFunction().getC())
                fc.write('\n')
                n_ok += 1
            else:
                fc.write('//==== FUNC %08x %s DECOMP_FAIL %s\n' % (ep, name, res.getErrorMessage()))
        except Exception as e:  # noqa: BLE001
            fc.write('//==== FUNC %08x %s EXC %s\n' % (ep, name, e))
        if (i + 1) % 100 == 0:
            print('PROGRESS %d/%d ok=%d %.0fs' % (i + 1, len(funcs), n_ok, time.time() - t0), flush=True)
            fc.flush()
            fi.flush()
print('DONE ok=%d total=%d %.0fs' % (n_ok, len(funcs), time.time() - t0), flush=True)
proj.close()
