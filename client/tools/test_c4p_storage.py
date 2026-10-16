"""Relaunch policy: both disk floors, 60-second retry, E: containment."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import sv_gate
import sv_storage


def main():
    samples = [SimpleNamespace(stdout=s) for s in ('29\n200\n', '40\n99\n', '30\n100\n')]
    rows = []
    with patch.object(sv_gate, 'C4P', True), patch.object(sv_gate.subprocess, 'run', side_effect=samples) as query, \
            patch.object(sv_gate, 'record', side_effect=rows.append), patch.object(sv_gate.time, 'sleep') as sleep:
        sv_gate.disk_gate('test')
    assert [r['wait_seconds'] for r in rows] == [60, 60, 0]
    assert [c.args for c in sleep.call_args_list] == [(60,), (60,)]
    assert all('Get-PSDrive E' in c.args[0][-1] and 'Get-PSDrive D' not in c.args[0][-1] for c in query.call_args_list)
    assert sv_storage.private_path(sv_storage.OUT.resolve() / 'example')
    assert sv_storage.private_path(sv_storage.C4P_RUNS / 'example')
    assert not sv_storage.private_path(Path('C:/unrelated/example'))
    assert not sv_storage.private_path(Path('E:/unrelated/example'))
    print('PASS C4p C>=30/E>=100, exact 60s retries, private E: roots')


if __name__ == '__main__':
    main()
