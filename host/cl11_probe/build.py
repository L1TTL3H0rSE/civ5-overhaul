"""Use the existing host build driver with CL11 paths and admission."""
import runpy
import sys
from common import ROOT, configure

configure()
runpy.run_path(str(ROOT/'host/cl10_probe/build.py'), run_name='__main__')
