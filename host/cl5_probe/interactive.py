"""CL5 real owner-copy suspension, corrected refusal, delay and standalone replay."""
import argparse
import ctypes as c
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from host.cl3_probe import run as cl3


class Core(cl3.Core):
    def __init__(self, bundle, out):
        super().__init__(bundle, out)
        cl3.signature(self.dll, 'civ5core_end_turn_interactive', c.c_char_p, [c.c_uint64, c.c_uint32])


def envelope(reply, status=None):
    keys = ('version', 'id', 'status', 'pid', 'turn', 'active_player', 'phase', 'snapshot', 'error', 'native_result')
    result = {key: reply[key] for key in keys if key in reply}
    if status:
        result['status'] = status
    return result


def turn(core, out, report, delay=0, refusal=False):
    result = report['core']
    legal = core.json('legal_commands')
    action = next(row for row in legal['commands'] if row['type'] == 'end_turn')
    row = dict(request=action['request'], kind='end_turn', pending=[])
    result['commands'].append(row)
    began = time.perf_counter()
    reply = core.json('end_turn_interactive', 90000)
    outer_finalized = False
    while reply['status'] == 'pending_decision':
        observation = core.json('observe')
        legal = core.json('legal_commands')
        cl3.require(legal == reply['legal'], 'pending immutable legal description differs')
        if reply['decision_kind']=='mandatory_choice':
            if not outer_finalized:
                row.update(reply=envelope(reply,'ok'),seconds=time.perf_counter()-began)
                outer_finalized=True
            result.setdefault('mandatory_blockers',[]).append(dict(turn=reply['turn'],blocking_type=reply['blocking_type']))
            action=next((a for a in legal['commands'] if a['type']=='production' and a['symbol']=='BUILDING_LIBRARY'),None)
            if action is None: action=cl3.choose(legal,observation,False,True)
            cl3.require(action and action['type']!='end_turn','no answer for mandatory choice')
            answer=core.json('submit',action['request'].encode('ascii'))
            cl3.require(answer['status']=='ok','mandatory choice refused: '+json.dumps(answer))
            result['commands'].append(dict(kind=action['type'],request=action['request'],reply=answer))
            reply=core.json('end_turn_interactive',90000)
            continue
        cl3.require(reply['decision_kind'] == 'diplomacy', 'unexpected decision kind')
        if delay:
            start = time.perf_counter()
            while time.perf_counter() - start < delay:
                time.sleep(min(10, delay - (time.perf_counter() - start)))
                cl3.require(core.json('observe') == observation, 'human wait changed observation')
                while core.json('drain_events'):
                    pass
                print('WAIT', round(time.perf_counter() - start, 1), flush=True)
            result['delay_seconds'] = time.perf_counter() - start
            cl3.require(result['delay_seconds'] > 90, 'delay did not exceed historical deadline')
            delay = 0
        current = envelope(reply, 'pending')
        attempts = ('refusal', 'answer') if refusal else ('answer',)
        for kind in attempts:
            legal = core.json('legal_commands')
            action = cl3.diplomacy_answer(legal, observation)
            wire = action['request']
            if kind == 'refusal':
                fields = wire.split(); fields[8] = '99'; wire = ' '.join(fields)
            index = len(result['pending_dialogs'])
            pending = dict(index=index, reply=current, legal=legal, request=wire,
                boundary=cl3.preserve_pending(out/'core', f'step_{current["id"]}', out/'pending'/str(index), observation))
            result['pending_dialogs'].append(pending); row['pending'].append(index)
            answer = core.json('submit', wire.encode('ascii'))
            pending['answer'] = answer
            cl3.require(answer['status'] == ('rejected' if kind == 'refusal' else 'ok'), 'unexpected answer: '+json.dumps(answer))
            if kind == 'refusal':
                cl3.require(core.json('observe') == observation, 'refused answer changed state')
                current = answer
            cl3.write(out/'run.json', report)
        refusal = False
        reply = core.json('end_turn_interactive', 90000)
    if not outer_finalized: row.update(reply=reply, seconds=time.perf_counter()-began)
    cl3.require(reply['status'] == 'ok', 'interactive turn failed: '+json.dumps(reply))
    result['final_suffix'] = f'step_{reply["id"]}'
    cl3.write(out/'run.json', report)
    return reply


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--delay', type=int, default=0)
    parser.add_argument('--cancel', action='store_true')
    args = parser.parse_args()
    out, bundle = args.out.resolve(), args.bundle.resolve()
    cl3.require((ROOT/'host/work/cl5').resolve() in out.parents and not out.exists(), 'new private CL5 run required')
    out.mkdir(parents=True)
    os.environ.update(cl3.ENVIRONMENT)
    os.environ['CIV5_CL4_DISK_GATE_LOG'] = str(out/'disk-gates.jsonl')
    save = (cl3.WORK/cl3.SAVE).resolve(); mods=out/'mods.json'
    cl3.write(mods, cl3.registry(save))
    report = dict(status='RUNNING', input=cl3.info(save), core=dict(commands=[], pending_dialogs=[]))
    cl3.write(out/'run.json', report)
    core = Core(bundle, out)
    try:
        report['core']['load'] = core.open(out/'core', save, mods)
        if args.cancel:
            reply = core.json('end_turn_interactive', 90000)
            cl3.require(reply['status']=='pending_decision', 'cancel needs real pending decision')
            core.close()
            report['cancel'] = 'PASS'
            report['reopen'] = core.open(out/'reopen',save,mods)
            cl3.require(core.json('observe')['turn']==128, 'cancel/reopen did not restore original state')
        else:
            reply=turn(core,out,report,args.delay,True)
            cl3.require(reply['turn']==129, 'Post T128 did not resume to R129')
            core.close()
            report['host'] = cl3.replay(bundle/'civ5host64.exe',out,save,mods,report['core'])
        core.close()
        report['status']='PASS'
    except Exception as error:
        report.update(status='FAIL',error=str(error))
        raise
    finally:
        core.close()
        report['input_unchanged']=cl3.info(save)==report['input']
        cl3.write(out/'run.json',report)
    print(report['status'], flush=True)


if __name__ == '__main__':
    main()
