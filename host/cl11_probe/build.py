"""Use the existing host build driver with CL11 paths and admission."""
from common import ROOT, configure
from host.cl10_probe.build import main

configure()
main(('db_x64',),'cl11_probe')
