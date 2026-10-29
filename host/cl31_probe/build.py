"""Use the retained CL10 object recipe with current CL11-line host sources."""
import sys
import time
from common import WORK,configure,memory_gate
from host.cl10_probe.build import main

configure()
if '--name' in sys.argv and sys.argv[sys.argv.index('--name')+1].startswith('final-build-'):
    while not (WORK/'final-build-ready.json').is_file():
        memory_gate.check_deadline('await final CL20 source freeze')
        print('WAIT final CL20 source freeze; no bundle used by a probe is relinked',flush=True)
        time.sleep(60)
from common import commit_sample
commit_sample('build before '+' '.join(sys.argv[1:]))
try:main(('save', 'db_x64', 'r1_lua-link', 'r1_sqlite-link'), 'cl31_probe')
finally:commit_sample('build after '+' '.join(sys.argv[1:]))
