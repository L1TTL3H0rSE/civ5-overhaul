"""CL31 evidence: stand/evidence/cl31-longgame-labs.json from the runs' reports (no native step)."""
import json
import subprocess
import sys
from pathlib import Path
from common import ROOT, WORK, STORAGE, cl3


def pick(d, *keys):
    return {k: d.get(k) for k in keys}


def longgame(name):
    run = cl3.read(WORK / name / 'run.json'); m = run.get('m4') or {}
    return dict(name=name, status=run.get('status'), error=run.get('error'), seconds=(run.get('finished') or 0) - (run.get('started') or 0),
                raw_reports=[cl3.info(WORK / name / f) for f in ('run.json','m4.json') if (WORK / name / f).is_file()],
                binaries=run.get('binaries'), resume=run.get('resume'), resume_loaded_state=run.get('resume_loaded_state'),
                m4=dict(pick(m, 'status', 'stop', 'error', 'start_turn', 'target_turn', 'reached_turn', 'turns_completed', 'cl29_t140', 'cl31_t160',
                             'save', 'save_unchanged', 'saved', 'reload', 'reload_state_equal', 'reload_observation_equal', 'reload_rule_equal',
                             'static_yield_differences', 'post_load_step'),
                        decisions=[pick(d, 'turn', 'kind', 'blocking', 'state', 'speaker', 'message', 'command', 'control', 'client_refusal',
                                        'dispatch','trade_setup','state41_refusals','response','continuation','terminal13','reply_window','stop') for d in m.get('decisions', [])],
                        turns=[dict(turn=t['turn'], seconds=round(t['seconds'], 1), end_turn=t['end_turn'],
                                    queued_popups=[x for x in t.get('queued_popups', []) if x is not None]) for t in m.get('turns', [])],
                        popups=[pick(p, 'turn', 'blocking', 'popup_name', 'status', 'window_refusals', 'state_equal', 'click_state_equal', 'reason', 'error',
                                     'consumer','consumer_load','delivery_ok','delivery')
                                for p in m.get('cl29_popups', [])],
                        queued=[pick(p, 'turn', 'popup_name', 'popup_info', 'status', 'window_refusals', 'state_equal', 'error','reason',
                                     'consumer','consumer_load','delivery_ok','delivery','own_mutations','state_change')
                                for p in m.get('cl31_queued', [])],
                        info=m.get('cl31_info'), techtree=[pick(t, 'turn', 'status', 'symbol', 'command', 'window_refusals', 'stop') for t in m.get('cl24_techtree', [])],
                        reads=pick(m.get('cl29_reads') or {}, 'turn', 'passed', 'total', 'state_equal', 'inside_response'),
                        leader=pick(m.get('cl29_leader') or {}, 'turn', 'passed', 'total', 'state_equal')))


def main():
    out = dict(schema='cl31-longgame-labs-1', storage=str(STORAGE))
    for name in sys.argv[1:]:
        if name.startswith('labs-'): out[name] = cl3.read(WORK / (name + '.json'))
        elif name.startswith('replay77'): out[name] = cl3.read(WORK / name / 'run.json')
        elif name.startswith('build-'): out[name] = pick(cl3.read(WORK / (name + '.json')), 'status', 'binaries')
        elif (WORK / name / 'run.json').is_file(): out[name] = longgame(name)
        elif (WORK / name).is_file(): out[name] = cl3.read(WORK / name)
    status = subprocess.run([sys.executable, str(ROOT.with_name('civ5-cl30') / 'stand/regress/status.py'), '--data', r'E:\civ5-cl30-20261021\regress'],
                            capture_output=True, text=True)
    out['runner_status'] = status.stdout.splitlines()
    path = ROOT / 'stand/evidence/cl31-longgame-labs.json'
    content = json.dumps(out, indent=1, sort_keys=True, default=str) + '\n'
    assert len(content.encode('utf-8')) <= 1024 * 1024, 'summary exceeds repository limit; retain full raw reports and narrow the summary'
    path.write_text(content, encoding='utf-8')
    print(path, path.stat().st_size)


if __name__ == '__main__': main()
