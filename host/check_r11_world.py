"""Native R11 regression: restore a rule cache, preserving the owner's loaded state."""
import argparse
import json
from pathlib import Path
import sqlite3
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'stand')]
from stand import pins, snapdiff, run
from stand.owner_game import write


def check(before, after):
    states=[]; rows=[]
    for directory in (before,after):
        measured=json.loads((directory/'measurement.json').read_text(encoding='utf-8'))
        assert measured['status']=='PASS' and measured['requested_turns']==0
        assert measured['input']['sha256']=='613bc25e528579afc21fa44181edf2b6e74ef301cef72b426ccd04f2e04a2fff'
        native=Path(measured['run_dir'])
        result=json.loads((native/'result.json').read_text(encoding='utf-8'))
        assert not (native/'commands.jsonl').read_text(encoding='utf-8')
        verdict,reasons=run.judge(result,measured['session']['host_exit_code'],False,'load',run_dir=str(native),actions=[])
        assert verdict=='PASS' and not result.get('unsupported_calls'),reasons
        snapshot=Path(measured['turns'][0]['snapshot']['path'])
        state=json.loads(snapshot.read_text(encoding='utf-8'))
        assert state['turn']==128 and (state['map']['w'],state['map']['h'])==(166,118)
        world=state['diagnostics']['options']['world_size'];assert world==5
        path='diagnostics.world_estimated_cities'
        coverage=state['diagnostics']['coverage']
        assert path in coverage['observed'] and not any(p.startswith(path) for p in coverage['missing'])
        connection=sqlite3.connect((native/'gameplay.db').as_uri()+'?mode=ro',uri=True)
        expected=connection.execute('SELECT EstimatedNumCities FROM Worlds WHERE ID=?',(world,)).fetchone()[0]
        connection.close();assert expected==132
        states.append(state)
        rows.append(dict(directory=str(directory),snapshot=run.file_info(snapshot),manifest=run.file_info(native/'manifest.json'),
                         pid=measured['session']['host_pid'],world_size=world,estimate=state['diagnostics']['world_estimated_cities'],database_estimate=expected))
    assert rows[0]['pid']!=rows[1]['pid']
    assert rows[0]['estimate']==0 and rows[1]['estimate']==132
    differences=[p for p in pins.PATHS if snapdiff.get_path(states[0],p)!=snapdiff.get_path(states[1],p)]
    assert not differences,differences
    return dict(status='PASS',checks=rows,nine_paths_unchanged=list(pins.PATHS),
                limit='Native owner T128 load only; continuation and same-profile v2 reload are separate checks.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('before',type=Path);parser.add_argument('after',type=Path)
    parser.add_argument('--out',required=True,type=Path);args=parser.parse_args()
    result=check(args.before,args.after);write(args.out,result);print('PASS: native estimate 0 -> 132, nine PATHS unchanged')


if __name__=='__main__':main()
