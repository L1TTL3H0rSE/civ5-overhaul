"""R12 real x64 core script and identical standalone replay; no timeout kills."""
import argparse
import json
import os
from pathlib import Path
import sys
import time
import subprocess
import shutil
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from host.cl3_probe import run as cl3
from stand.bench import agent
from stand.bench.run_episode import wire_command

WORK = ROOT / 'host/work/r12'
cl3.WORK = WORK / 'inputs'


def wire(command, sequence, obs):
    row = wire_command(command, sequence, obs)
    if row['type'] in ('production', 'train', 'project', 'process') and row['unit'] == -1:
        row['unit'] = next(c['id'] for c in obs['own']['cities'] if (c['x'], c['y']) == (row['x'], row['y']))
    return ' '.join(str(row[k]) for k in ('version', 'id', 'turn', 'phase', 'player', 'unit', 'type', 'x', 'y', 'symbol'))


def editor_plan(legal, player, mode='editor'):
    if mode in ('gold', 'gpt'):
        kind = 'deal_' + mode
        candidate = next(row for row in legal['commands'] if row['type'] == kind)
        return [(kind, 2147483647, candidate['symbol'], True),
                (kind, candidate['y'], candidate['symbol'], False), ('diplomacy_choice', 0, '-', False)]
    item = next(row for row in legal['trade']['items'] if row['from'] == player and row['type'] in (5, 11))
    kind = 'deal_open_borders' if item['type'] == 5 else 'deal_embassy'
    plan = [(kind, 0, str(player), True)] if mode == 'duplicate' else [
        ('deal_remove', item['index'], '-', False), (kind, 0, str(player), False)]
    return plan + [('diplomacy_choice', 0, '-', False)]


def preserve_pending_copy(directory, suffix, target, observation):
    """Copy native bytes inside the callback; run the full Python audit after it returns."""
    target.mkdir(parents=True)
    names = dict(snapshot=f'snap_{suffix}.json', observation=f'obs_{suffix}_p{observation["viewer"]["player"]}.json',
                 audit=f'observation_audit_{suffix}.json')
    cl3.require(cl3.read(directory/names['observation']) == observation, 'pending observation differs from native sidecar')
    result = {}
    for kind, name in names.items():
        source, dest = directory/name, target/(kind+'.json')
        if source.stat().st_size >= 1024*1024:
            cl3.memory_gate.disk_wait('pending-copy-'+kind, target/'disk-gates.jsonl')
        shutil.copy2(source, dest)
        result[kind] = cl3.info(dest)
    return result


def audit_pending(directory, pending):
    if not pending:
        return
    with sqlite3.connect((directory/'gameplay.db').as_uri()+'?mode=ro', uri=True) as db:
        promotions = dict(db.execute('SELECT ID,Type FROM UnitPromotions'))
    for item in pending:
        copied = item.get('boundary')
        if copied is None:
            continue  # CL30 --evidence-at-decisions: not a deal decision, no copy taken
        snapshot, obs = (cl3.read(Path(copied[k]['path'])) for k in ('snapshot','observation'))
        player = obs['viewer']['player']
        audit = cl3.stand.validate_observation_audit(cl3.read(Path(copied['audit']['path'])), snapshot, [player])
        cl3.stand.validate_observation(obs, snapshot, audit, player, promotions)
        cl3.stand.validate_combat(snapshot)
        if item.get('answer',{}).get('status') == 'rejected':
            suffix='step_'+str(item['answer']['id'])
            after=cl3.read(directory/('snap_'+suffix+'.json'))
            paths=cl3.compare_paths(snapshot,after)
            cl3.require(obs==cl3.read(directory/('obs_'+suffix+'_p'+str(player)+'.json')), 'pending refusal changed observation')
            item['refusal_unchanged']=dict(tolerance=0,paths=paths,observation_equal=True)
        item['deferred_audit'] = 'PASS'


def verify_host_reload(out, host_result, label='host-reload'):
    """Reload the standalone producer's own v2 file with unchanged identity guards."""
    directory=out/label
    cl3.require(WORK.resolve() in directory.resolve().parents and not directory.exists(), 'fresh private standalone reload required')
    cl3.memory_gate.disk_wait('r12-host-reload', out/'disk-gates.jsonl')
    cl3.copy_databases(directory)
    save=out/'host/checkpoint.c5rt'
    report=dict(status='RUNNING',input=cl3.info(save))
    command=list(host_result['command'])
    for flag in ('--session','--save-out','--profile'):
        i=command.index(flag); del command[i:i+2]
    for flag,value in (('--out',directory),('--db',directory/'gameplay.db'),
                       ('--text',directory/'localization.db'),('--save',save)):
        command[command.index(flag)+1]=str(value)
    report['command']=command
    try:
        cl3.memory_gate.wait('r12-standalone-v2-load',out/'memory-gates.jsonl')
        began=time.perf_counter()
        with (directory/'process.log').open('wb') as log:
            child=subprocess.Popen(command,cwd=directory,env=dict(os.environ,**cl3.ENVIRONMENT),stdout=log,stderr=subprocess.STDOUT)
            report.update(pid=child.pid,exit=child.wait())
        report['seconds']=time.perf_counter()-began
        result=cl3.read(directory/'result.json')
        verdict,reasons=cl3.stand.judge(result,report['exit'],False,'load',0,'none',run_dir=str(directory))
        cl3.require(verdict=='PASS','standalone reload: '+str(reasons))
        report['comparison']=cl3.compare_boundaries(out/'host',directory,'final','initial')
        cl3.require(cl3.info(save)==report['input'],'standalone checkpoint changed')
        report.update(status='PASS',input_unchanged=True)
    except Exception as error:
        report.update(status='FAIL',error=str(error))
    cl3.write(out/(label+'.json'),report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--save', default=cl3.SAVE)
    parser.add_argument('--turns', type=int, default=6)
    parser.add_argument('--hostile', action='store_true')
    parser.add_argument('--coop-choice', type=int, choices=(1,2,3,4), default=1)
    parser.add_argument('--checkpoint-turn', type=int, help='also preserve a healthy intermediate v2 checkpoint')
    parser.add_argument('--trade', choices=('accept','edit','counter','editor','duplicate','gold','gpt','embassy','embassy-duplicate','gift','malformed'))
    parser.add_argument('--core-only', action='store_true')
    parser.add_argument('--query-legal', action='store_true', help='compare R12 standalone pending legal queries')
    parser.add_argument('--evidence-at-decisions', action='store_true', help='CL30 (decision 170 (b)): pending copy/audit and '
                        'legal query only at the deal decision (gift, state 41); boundary audits only after such turns and the last turn')
    parser.add_argument('--organic', action='store_true', help='B1 discovery: list mandatory choices; submit ordinary B1 orders directly')
    parser.add_argument('--native-b1-moves', action='store_true', help='retain B1 ranking and Skip fallback, restricting move candidates to native legal_commands')
    parser.add_argument('--reference-t152', type=Path, help='read-only R11 final snapshot, compared on reaching the reconstructed boundary')
    parser.add_argument('--finish-existing', action='store_true', help='finish reload/replay after a recorded harness-only failure')
    parser.add_argument('--bundle', type=Path, default=ROOT/'host/out/x64-43')
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    out = args.out.resolve()
    if not args.worker:
        cl3.require(WORK.resolve() in out.parents and (args.finish_existing or not out.exists()), 'fresh private R12 output required')
        began=time.perf_counter()
        child=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),*sys.argv[1:],'--worker'])
        code=child.wait()
        if out.exists():
            cl3.write(out/'process.json',dict(pid=child.pid,exit=code,seconds=time.perf_counter()-began))
            report_path=out/'run.json'
            if report_path.exists():
                report=cl3.read(report_path)
                if code and report['status']=='RUNNING':
                    report.update(status='FAIL',error='native worker exited before finalization',native_exit=code)
                    cl3.write(report_path,report)
        return code
    if args.finish_existing:
        cl3.require(WORK.resolve() in out.parents and out.is_dir(), 'existing private R12 run required')
        report=cl3.read(out/'run.json'); result=report['core']; bundle=args.bundle.resolve()
        cl3.require(result.get('save') and result.get('final_suffix') and all(r['reply']['status']=='ok' for r in result['commands']), 'cannot recover an unfinished native command')
        cl3.require(cl3.info(Path(result['save']['path']))==result['save'], 'checkpoint changed')
        os.environ.update(cl3.ENVIRONMENT)
        core=cl3.Core(bundle,out)
        try:
            result['reload']=core.open(out/'verified-reload',Path(result['save']['path']),out/'mods.json')
            core.json('observe')
            result['reload']['comparison']=cl3.compare_boundaries(out/'core',out/'verified-reload',result['final_suffix'],'initial')
            core.close(); result['status']='PASS'
            report['host']=cl3.replay(bundle/'civ5host64.exe',out,Path(report['input']['path']),out/'mods.json',result)
            report['host_reload']=verify_host_reload(out,report['host'])
            cl3.require(report['host_reload']['status']=='PASS','standalone v2 reload failed')
            report['recovered_harness_error']=report.pop('error',None)
            report['status']='PASS'
        except Exception as error:
            report.update(status='FAIL',error=str(error))
        finally:
            core.close(); cl3.write(out/'run.json',report)
        return 0 if report['status']=='PASS' else 1
    cl3.require(WORK.resolve() in out.parents and not out.exists(), 'fresh R12 output required')
    out.mkdir(parents=True)
    bundle = args.bundle.resolve()
    save = (cl3.WORK / args.save).resolve()
    mods = out / 'mods.json'
    cl3.write(mods, cl3.registry(cl3.WORK / cl3.SAVE))
    os.environ.update(cl3.ENVIRONMENT)
    report = dict(status='RUNNING', input=cl3.info(save), environment=cl3.ENVIRONMENT,
                  callback_observations='API at callback entry, native command sidecars after edits; copied-byte audits run after end_turn returns',
                  binaries=[cl3.info(p) for p in [bundle/'civ5host64.exe', *sorted(bundle.glob('*.dll'))]],
                  core=dict(status='RUNNING', pid=os.getpid(), commands=[], pending_dialogs=[], turns=[], choices=[]))
    result = report['core']
    report['b1_move_profile']='native-filtered' if args.native_b1_moves else 'legacy-geometric'
    result['native_move_filters']=[]
    result['query_pending_legal']=args.query_legal
    result['evidence_at_decisions']=args.evidence_at_decisions
    cl3.write(out/'run.json', report)
    core = cl3.Core(bundle, out)
    directory = out/'core'
    errors = []

    def record():
        cl3.write(out/'run.json', report)

    def drain():
        while core.json('drain_events'):
            pass

    def progress(_, payload):
        try:
            row = json.loads(payload)
            drain()
            if row['status'] != 'pending':
                return
            obs = core.json('observe')
            legal = core.json('legal_commands')
            while obs['choices']['diplomacy']:
                dialog = obs['choices']['diplomacy'][0]
                choice = 2 if args.hostile and dialog['state'] == 13 else min(o['id'] for o in dialog['options'])
                if dialog['state'] == 30:
                    choice = args.coop_choice
                if dialog['state'] == 41 and args.trade == 'gift':
                    choice = 1
                plan = [('diplomacy_choice', button, '-', button==99) for button in
                        ([99, choice] if (args.hostile and dialog['state'] == 13) or (dialog['state'] == 30 and not args.organic) else [choice])]
                if args.trade and args.trade not in ('embassy','embassy-duplicate','gift') and dialog['state']==4:
                    plan=[]
                    if args.trade=='accept' and not result.get('trade_refusal_exercised'):
                        plan=[('deal_remove',999,'-',True)]
                        result['trade_refusal_exercised']=True
                    if args.trade in ('edit','counter'):
                        remove=next(item for item in legal['trade']['items'] if item['from']==0)
                        plan += [('deal_remove',remove['index'],'-',False),
                                 ('diplomacy_choice',1 if args.trade=='edit' else 2,'-',False)]
                    plan += [('diplomacy_choice',0 if args.trade=='edit' else 1,'-',False)]
                    if args.trade in ('editor', 'duplicate', 'gold', 'gpt'):
                        plan = editor_plan(legal, obs['viewer']['player'], args.trade)
                    if args.trade == 'malformed':
                        plan = [('diplomacy_choice','oops','-',True),('diplomacy_choice',0,'-',False)]
                if args.trade in ('embassy','embassy-duplicate') and dialog['state'] == 4 and any(i['type']==11 for i in legal['trade']['items']):
                    plan = editor_plan(legal, obs['viewer']['player'], 'duplicate' if args.trade=='embassy-duplicate' else 'editor')
                decision = not args.evidence_at_decisions or dialog['state'] == 41
                for kind,button,symbol,refusal in plan:
                    index = len(result['pending_dialogs'])
                    pending_started = time.perf_counter()
                    if decision:
                        legal = core.json('legal_commands')
                        sequence = legal['next_sequence']
                        cl3.require(not args.evidence_at_decisions or sequence == row['id']+1, 'next_sequence is not reply id + 1')
                    else:
                        sequence = row['id']+1  # the core's next sequence (checked against legal_commands at every decision)
                    request = f'1 {sequence} {obs["turn"]} diplomacy 0 -1 {kind} {dialog["from"]} {button} {symbol}'
                    pending = dict(index=index, reply={k:v for k,v in row.items() if k!='legal'}, request=request, state=dialog['state'])
                    if decision:
                        pending.update(legal=legal, boundary=preserve_pending_copy(directory, f'step_{row["id"]}', out/'pending'/str(index), obs))
                    pending['copy_seconds'] = time.perf_counter()-pending_started
                    result['pending_dialogs'].append(pending)
                    record()
                    submit_started = time.perf_counter()
                    answer = core.json('submit', request.encode('ascii'))
                    pending['submit_seconds'] = time.perf_counter()-submit_started
                    pending['answer'] = answer
                    record()
                    cl3.require(answer['status'] == ('rejected' if refusal else 'ok'), 'diplomacy result: '+json.dumps(answer))
                    row = answer
                    obs = cl3.read(directory/f'obs_step_{answer["id"]}_p{obs["viewer"]["player"]}.json')
                    if not obs['choices']['diplomacy']:
                        break
                cl3.require(not obs['choices']['diplomacy'] or obs['choices']['diplomacy'][0]['state'] != dialog['state'],
                            'trade edit sequence left the same mandatory response pending')
        except Exception as error:
            errors.append(str(error))
            report['callback_errors'] = errors
            record()

    callback = cl3.PROGRESS(progress)
    started = previous = time.perf_counter()
    try:
        result['load'] = core.open(directory, save, mods)
        obs = core.json('observe')
        initial = obs['turn']
        suffix = 'initial'
        sequence = 1
        for _ in range(1600):
            if not result['turns'] or result['turns'][-1]['turn'] != obs['turn']:
                now = time.perf_counter()
                result['turns'].append(dict(turn=obs['turn'], seconds=now-previous,
                    private_bytes=cl3.private_bytes(), snapshot=cl3.info(directory/f'snap_{suffix}.json')))
                previous = now
                print('TURN', obs['turn'], result['turns'][-1]['seconds'], flush=True)
                if args.checkpoint_turn == obs['turn']:
                    checkpoint = out/f'checkpoint-t{obs["turn"]}.c5rt'
                    core.checked(core.dll.civ5core_save(core.handle, cl3.encoded(checkpoint)))
                    result['intermediate_save'] = cl3.info(checkpoint)
                if args.reference_t152 and obs['turn']==152:
                    result['r11_t152'] = dict(reference=cl3.info(args.reference_t152), tolerance=0,
                        paths=cl3.compare_paths(cl3.read(args.reference_t152), cl3.read(directory/f'snap_{suffix}.json')))
                    record()
            if obs['turn'] >= initial + args.turns:
                break
            response = agent.decide(obs)
            cl3.require(response['command'] is not None, 'B1 blocked: '+str(response['reason']))
            command = response['command']
            mandatory_choice = obs['mandatory']['blocking_type'] not in (-1, 5)
            legal = core.json('legal_commands') if not args.organic or mandatory_choice else None
            if args.native_b1_moves and command['type']=='move':
                legal = legal or core.json('legal_commands')
                filtered = agent.decide(obs, legal_moves={(c['unit'],c['x'],c['y']) for c in legal['commands'] if c['type']=='move'})['command']
                cl3.require(filtered is not None, 'native move filter has no B1 fallback')
                if filtered != command:
                    result['native_move_filters'].append(dict(turn=obs['turn'],proposed=command,selected=filtered,
                        native_unit_options=[c for c in legal['commands'] if c['unit']==command['unit']]))
                command=filtered
            request = wire(command, sequence, obs)
            if legal:
                cl3.require(request in [a['request'] for a in legal['commands']], 'B1 command missing from legal_commands: '+request)
            if obs['mandatory']['blocking_type'] not in (-1, 5):
                result['choices'].append(dict(turn=obs['turn'], mandatory=obs['mandatory'], choices=obs['choices'], legal=legal))
            pending_start = len(result['pending_dialogs'])
            step_started = time.perf_counter()
            result['pending_request'] = request
            record()
            reply = core.json('end_turn', 90000, callback, None) if command['type']=='end_turn' else core.json('submit', request.encode('ascii'))
            audit_pending(directory, result['pending_dialogs'][pending_start:])
            result['commands'].append(dict(request=request, reply=reply, kind=command['type'],
                pending=list(range(pending_start,len(result['pending_dialogs']))), seconds=time.perf_counter()-step_started))
            del result['pending_request']
            record()
            cl3.require(not errors, '; '.join(errors))
            cl3.require(reply['status']=='ok', 'native command failed: '+json.dumps(reply))
            sequence = reply['id'] + 1
            suffix = f'step_{reply["id"]}'
            obs = core.json('observe')
            decided = any(p.get('boundary') for p in result['pending_dialogs'][pending_start:])
            if not args.evidence_at_decisions or decided or obs['turn'] >= initial + args.turns:
                _, obs = cl3.boundary(directory, suffix, obs)
                result.setdefault('audited_boundaries', []).append(suffix)
            drain()
        else:
            raise ValueError('1600 command limit')
        result['final_suffix'] = suffix
        checkpoint = out/'checkpoint.c5rt'
        core.checked(core.dll.civ5core_save(core.handle, cl3.encoded(checkpoint)))
        result['save'] = cl3.info(checkpoint)
        core.close()
        result['reload'] = core.open(out/'reload', checkpoint, mods)
        core.json('observe')
        result['reload']['comparison'] = cl3.compare_boundaries(directory, out/'reload', suffix, 'initial')
        core.close()
        result['status'] = 'PASS'
        record()
        if not args.core_only:
            report['host'] = cl3.replay(bundle/'civ5host64.exe', out, save, mods, result)
            report['host_reload'] = verify_host_reload(out, report['host'])
            cl3.require(report['host_reload']['status']=='PASS','standalone v2 reload failed')
        report['status'] = 'PASS'
    except Exception as error:
        report.update(status='FAIL', error=str(error))
        print('FAIL', error, flush=True)
    finally:
        core.close()
        report['seconds'] = time.perf_counter()-started
        report['input_unchanged'] = cl3.info(save)==report['input']
        if not report['input_unchanged']:
            report.update(status='FAIL',preservation_error='owner input copy changed')
        record()
    return 0 if report['status']=='PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
