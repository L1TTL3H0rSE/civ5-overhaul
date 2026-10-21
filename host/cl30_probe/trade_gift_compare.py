"""CL30 item 4 (decision 170 (b)): trade-gift with --evidence-at-decisions against the last full-evidence run (CL26 batch 1,
read only). Equal = same PASS, same command and answer sequence, same final boundary (semantic paths, observation bytes)
and the same persistence check (save + reload compared on the final state). Usage: trade_gift_compare.py NEW_RUN_DIR."""
import sys
from pathlib import Path
from common import WORK, cl3

OLD = Path('E:/civ5-cl26-20261020/historical/r12/cl26-batch-1-trade-gift')


def summary(run):
    r = cl3.read(run/'run.json'); c = r['core']; final = r['host']['comparisons'][-1]
    return dict(status=r['status'], seconds=r['seconds'], core_turn_seconds=sum(t['seconds'] for t in c['turns']),
                host_seconds=r['host']['seconds'], final_suffix=c['final_suffix'], turns=[t['turn'] for t in c['turns']],
                commands=[x['request'] for x in c['commands']], answers=[p['request'] for p in c['pending_dialogs']],
                copies=sum(1 for p in c['pending_dialogs'] if p.get('boundary')), pending=len(c['pending_dialogs']),
                audited_boundaries=len(c.get('audited_boundaries', [])) if c.get('evidence_at_decisions') else len(c['commands']),
                final_paths=final['paths'], final_observation=final['observation_left']['sha256'],
                reload_paths=c['reload']['comparison']['paths'], reload_observation_equal=c['reload']['comparison']['observation_bytes_equal'],
                host_reload=r['host_reload']['status'], evidence_at_decisions=c.get('evidence_at_decisions', False))


def main():
    old, new = summary(OLD), summary(Path(sys.argv[1]))
    keys = ('status', 'final_suffix', 'turns', 'commands', 'answers', 'final_paths', 'final_observation', 'reload_paths',
            'reload_observation_equal', 'host_reload')
    equal = {k: old[k] == new[k] for k in keys}
    report = dict(status='PASS' if all(equal.values()) and new['status'] == 'PASS' else 'FAIL', equal=equal,
                  old=dict(old, run=str(OLD)), new=dict(new, run=sys.argv[1]),
                  saved_seconds=old['seconds']-new['seconds'])
    cl3.write(WORK/'trade-gift-compare.json', report)
    print(report['status'], {k: v for k, v in equal.items() if not v}, 'seconds', round(old['seconds']), '->', round(new['seconds']),
          'copies', old['copies'], '->', new['copies'], 'audited', old['audited_boundaries'], '->', new['audited_boundaries'])


if __name__ == '__main__':
    main()
