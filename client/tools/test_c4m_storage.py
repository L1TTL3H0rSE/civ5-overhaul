"""Check C4m's physical budget on a compressed file with two hard links."""
import os
import subprocess
import tempfile
from pathlib import Path

import c4m_check
from sv_gate import disk_gate
from sv_storage import STORAGE


if __name__ == '__main__':
    disk_gate('C4m compressed-storage self-check')
    root = Path(tempfile.mkdtemp(prefix='storage-check-', dir=STORAGE.parent))
    source = root / 'source.txt'
    data = b'C4m storage check\n' * 8192
    source.write_bytes(data)
    os.link(source, root / 'alias.txt')
    c4m_check.STORAGE = root / 'runs'
    before = c4m_check.storage_usage()
    assert before['unique_files'] == 1 and before['unique_logical_bytes'] == len(data)
    subprocess.run(['compact.exe', '/C', str(source)], capture_output=True, check=True)
    after = c4m_check.storage_usage()
    assert after['allocated_bytes'] < len(data) and after['unique_files'] == 1
    assert source.read_bytes() == data == (root / 'alias.txt').read_bytes()
    print('PASS compression accounting, hard-link deduplication, unchanged bytes;', root)
