"""Open a Ghidra project from CPython via PyGhidra (used by dump_all.py).

Environment:
    GHIDRA_INSTALL_DIR  Ghidra install directory (required)
    JAVA_HOME           JDK home (required)
    GH_PROJ_DIR         Ghidra project directory (default: ./ghidra_proj)
    GH_PROJ_NAME        Ghidra project name (default: txrzero)
    GH_PROG_NAME        Program name inside the project (default: SLUS_201.89)
"""
import os

import pyghidra

pyghidra.start()

from ghidra.base.project import GhidraProject

PROJ_DIR = os.environ.get('GH_PROJ_DIR', os.path.abspath('ghidra_proj'))
PROJ_NAME = os.environ.get('GH_PROJ_NAME', 'txrzero')
PROG_NAME = os.environ.get('GH_PROG_NAME', 'SLUS_201.89')


def open_prog():
    proj = GhidraProject.openProject(PROJ_DIR, PROJ_NAME, True)
    prog = proj.openProgram('/', PROG_NAME, True)
    return proj, prog
