"""Aggregate CL1 memory maps and allocation traffic, never infer heap ownership.

python -m host.cl1_memory --session host/work/cl1/session --out stand/evidence
"""
import argparse
from datetime import datetime
from pathlib import Path

from host.cl1_surface import artifact, read, validate, write
from host.client_memmap import FREE

NAMED_TURNS = {'menu': None, 'loaded': 129, 'turn-01': 130, 'turn-05': 134, 'turn-10': 139}
IMAGE_CLASSES = ('exe', 'gamecore', 'd3d_driver', 'system', 'other', 'unresolved')


def memory_row(data):
    if data['status'] != 'PASS' or data['errors']:
        raise ValueError('Incomplete memory sample')
    if sum(data['bytes'].values()) != data['range']['bytes']:
        raise ValueError('Address space totals do not reconcile')
    if sum(data['image_families'].values()) != data['bytes']['image_committed']:
        raise ValueError('Image classes do not reconcile')
    low_free = []
    for r in data['regions']:
        if r['state'] == FREE:
            start = int(r['base'], 16)
            low_free.append(max(0, min(start+r['bytes'], 2**31)-start))
    return dict(utc=data['utc'], pid=data['pid'], target_bits=data['target_bits'],
                process_created_filetime=data['process_created_filetime'], status=data['status'],
                bytes=data['bytes'], image_families={k: data['image_families'].get(k, 0) for k in IMAGE_CLASSES},
                largest_free_block_bytes=data['largest_free_block']['bytes'],
                below_2GiB_free_bytes=sum(low_free), below_2GiB_largest_free_block_bytes=max(low_free, default=0),
                private_usage_bytes=data['process_memory']['PrivateUsage'],
                working_set_bytes=data['process_memory']['WorkingSetSize'],
                peak_working_set_bytes=data['process_memory']['PeakWorkingSetSize'],
                unresolved_path_bytes=data['unresolved_path_bytes'])


def allocation_rates(reports):
    validate(reports)
    output = []
    previous = None
    for report in reports:
        families = {a['family']: a for a in report['allocations']}
        if len(families) != len(report['allocations']):
            raise ValueError('Duplicate allocation family')
        before = {a['family']: a for a in previous['allocations']} if previous else {}
        if previous and families.keys() != before.keys():
            raise ValueError('Allocation families changed')
        elapsed = report['elapsed_ms'] - (previous['elapsed_ms'] if previous else 0)
        row = dict(from_snapshot=previous['snapshot_sequence'] if previous else None,
                   to_snapshot=report['snapshot_sequence'],
                   kind=report['reason'] if previous else 'load_and_automatic_AI_remainder',
                   from_turn=previous['game_turn'] if previous else None, to_turn=report['game_turn'],
                   elapsed_ms=elapsed, families={})
        for name, after in families.items():
            values = {field: after[field] - before.get(name, {}).get(field, 0)
                      for field in ('allocated_bytes', 'requested_bytes', 'allocation_count')}
            if any(type(v) is not int or v < 0 for v in values.values()):
                raise ValueError('Allocation traffic counter regressed')
            row['families'][name] = dict(**values, allocated_bytes_per_second=values['allocated_bytes']*1000/elapsed,
                                       requested_bytes_per_second=values['requested_bytes']*1000/elapsed)
        output.append(row)
        previous = report
    manual = [r for r in output if r['kind'] == 'turn_end']
    elapsed = sum(r['elapsed_ms'] for r in manual)
    totals = {}
    for name in output[0]['families']:
        a = sum(r['families'][name]['allocated_bytes'] for r in manual)
        q = sum(r['families'][name]['requested_bytes'] for r in manual)
        totals[name] = dict(allocated_bytes=a, requested_bytes=q,
                            allocated_bytes_per_turn=a/len(manual) if manual else None,
                            requested_bytes_per_turn=q/len(manual) if manual else None,
                            allocated_bytes_per_second=a*1000/elapsed if elapsed else None,
                            requested_bytes_per_second=q*1000/elapsed if elapsed else None)
    return dict(intervals=output, manual_window=dict(turns=len(manual), elapsed_ms=elapsed, families=totals),
                live_gamecore_heap='NOT MEASURABLE: cross-module/unobserved frees drift live counters; imported/aligned allocations are outside coverage.',
                negative_live_counter_snapshots=[dict(snapshot=r['snapshot_sequence'], family=a['family'], counter_value=a['live_bytes'])
                    for r in reports for a in r['allocations'] if a['live_bytes'] < 0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--session', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--x64', type=Path)
    args = parser.parse_args()
    timeline = []
    for p in args.session.glob('memory-*.json'):
        point = p.stem.removeprefix('memory-')
        if point not in NAMED_TURNS and not point[:3].isdigit():
            continue
        row = memory_row(read(p))
        row.update(point=point, kind='named' if point in NAMED_TURNS else 'periodic',
                   game_turn=NAMED_TURNS.get(point), raw=artifact(p), text=artifact(p.with_suffix('.txt')))
        timeline.append(row)
    timeline.sort(key=lambda r: r['utc'])
    if {r['point'] for r in timeline if r['kind'] == 'named'} != NAMED_TURNS.keys():
        raise ValueError('Missing named memory points')
    if len({(r['pid'], r['process_created_filetime'], r['target_bits']) for r in timeline}) != 1:
        raise ValueError('Mixed client processes')
    start = datetime.fromisoformat(timeline[0]['utc'])
    for r in timeline:
        r['elapsed_seconds'] = (datetime.fromisoformat(r['utc'])-start).total_seconds()
    report_files = sorted((args.session/'reports').glob('cl0-*.json'))
    reports = sorted((read(p) for p in report_files), key=lambda r: r['snapshot_sequence'])
    if any(r['target_bits'] != 32 or r['pid'] != reports[0]['pid'] for r in timeline):
        raise ValueError('Memory samples do not belong to the instrumented x86 client')
    if (reports[0]['game_turn'], reports[-1]['game_turn']) != (129, 139):
        raise ValueError('Named CL1 turns do not match the report session')
    owner = args.session/'owner-play-v3-003824.json'
    a3_log = Path('stand/playlogs/2026-10-10-000519.md')
    a3_line = '00:10:20 memory: private 2349 MB, address space 3044 of 4096 MB, largest free block 1004 MB'
    if a3_line not in a3_log.read_text(encoding='utf-8'):
        raise ValueError('A3 source line changed')
    result = dict(status='MEASURED', unit='bytes; presentation tables use MiB = 2**20 bytes',
                  sources=dict(analyzer=artifact(__file__), collector=artifact('host/client_memmap.py'),
                               notes=artifact(args.session/'session-notes.txt'),
                               reports={str(read(p)['snapshot_sequence']): artifact(p) for p in report_files}),
                  timeline=timeline, named_points=[r for point in NAMED_TURNS for r in timeline if r['point'] == point],
                  periodic_samples=sum(r['kind'] == 'periodic' for r in timeline),
                  timeline_extrema={field: {op: dict(value=fn(timeline, key=lambda r:r[field])[field],
                      source=fn(timeline,key=lambda r:r[field])['raw']) for op,fn in (('min',min),('max',max))}
                      for field in ('private_usage_bytes','largest_free_block_bytes','below_2GiB_largest_free_block_bytes')},
                  allocation_traffic=allocation_rates(reports),
                  owner_v3=dict(**memory_row(read(owner)),raw=artifact(owner),game_turn_approx=100,
                                turn_source='Owner brief says approximately T100; memory map carries no game-turn field.'),
                  a3=dict(source=artifact(a3_log), status_source=artifact(args.session.parent/'A3-status.md'),
                          unit_source=artifact('uiscale/civ5_uiscale.pyw'), line=a3_line,
                          private_usage_mib_floor=2349, used_address_mib_floor=3044,
                          largest_free_block_mib_floor=1004, final_save_turn=6, exact_sampler_turn=None,
                          turn_limit='A3 ends at T6; the 00:10:20 line has no embedded turn. Launcher MB means truncated MiB (>>20).'),
                  x64=read(args.x64) if args.x64 else dict(status='NOT RUN: x64 receipt not supplied to analyzer'),
                  limits=[
                      'MEM_PRIVATE does not identify the allocating module. Gamecore IMAGE bytes are mapped code/data extent, not its heap.',
                      'Unpacked assets, Lua and driver heaps may be private. Image module classes do not measure all renderer/asset memory.',
                      'PrivateUsage and committed PRIVATE use different accounting; do not sum them or subtract IMAGE from PrivateUsage.',
                      'Periodic samples have timestamps, not game turns. Only named turns are bound by session-notes.txt; no turn interpolation.',
                      'The region walk is non-atomic. Extrema are sampled points, not guaranteed instantaneous peaks.',
                      'Allocation/requested deltas measure covered gamecore allocation-site traffic, not live ownership or removable memory.',
                      'x64 host process footprint includes adapters, Lua, databases, diagnostics and allocator slack; not a module-owned heap census.',
                      'B4 uses a different architecture/dependency profile. If the same save fails, fallback bytes cannot be subtracted from T129 client bytes.'
                  ])
    if args.x64:
        result['sources']['x64'] = artifact(args.x64)
    args.out.mkdir(parents=True, exist_ok=True)
    write(args.out/'cl1-memory.json',result)
    (args.out/'cl1-memory.md').write_text(markdown(result),encoding='utf-8')
    print('Memory points:',len(timeline),'periodic:',result['periodic_samples'])
    print('Allocation manual window:',result['allocation_traffic']['manual_window'])


def markdown(result):
    def mib(value): return f'{value/2**20:,.3f}'
    lines = ['# CL1 client memory and gamecore allocation traffic', '',
        'All displayed sizes are **MiB**; exact bytes, UTC timestamps, source paths and SHA256 are in [cl1-memory.json](cl1-memory.json).', '',
        '| Named point | Game turn | PRIVATE committed | PrivateUsage | IMAGE | MAPPED | Reserved | Free | Largest free | Largest below 2 GiB |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in result['named_points']:
        b=r['bytes']
        values=[b['private_committed'],r['private_usage_bytes'],b['image_committed'],b['mapped_committed'],b['reserved'],b['free'],r['largest_free_block_bytes'],r['below_2GiB_largest_free_block_bytes']]
        lines.append(f"| {r['point']} | {r['game_turn'] if r['game_turn'] is not None else 'menu'} | "+' | '.join(map(mib,values))+' |')
    lines += ['', 'Image by module class (mapped image extent, **not heap ownership**):', '',
        '| Point | EXE | Gamecore | D3D/driver | System | Other | Unresolved |','|---|---:|---:|---:|---:|---:|---:|']
    for r in result['named_points']:
        lines.append(f"| {r['point']} | "+' | '.join(mib(r['image_families'][k]) for k in IMAGE_CLASSES)+' |')
    lines += ['', '## Complete sampled timeline', '',
        'Five named points plus the 78 approximately 20-second samples. Periodic samples have no exact turn tag; `—` preserves that gap. MSK is UTC+03:00. Full per-class image totals for every point are in JSON.', '',
        '| UTC | Point | T | PRIVATE committed | PrivateUsage | IMAGE | Largest free | Largest below 2 GiB |',
        '|---|---|---:|---:|---:|---:|---:|---:|']
    for r in result['timeline']:
        values=[r['bytes']['private_committed'],r['private_usage_bytes'],r['bytes']['image_committed'],r['largest_free_block_bytes'],r['below_2GiB_largest_free_block_bytes']]
        lines.append(f"| {r['utc'][11:23]} | {r['point']} | {r['game_turn'] if r['game_turn'] is not None else '—'} | "+' | '.join(map(mib,values))+' |')
    lines += ['', '## Covered gamecore allocation traffic', '',
        '**Live gamecore heap is not measurable with these counters.** Negative live values are retained as evidence of cross-module drift, never used as memory size. The following rows are only consecutive-snapshot allocated/requested deltas. Usable bytes and requested bytes are identical in this ten-turn window; initial/shutdown intervals are separate in JSON.', '',
        '| Turn interval | Seconds | Global allocated/requested | Wrapper allocated/requested | Direct malloc allocated/requested | Global MiB/s |',
        '|---|---:|---:|---:|---:|---:|']
    for r in result['allocation_traffic']['intervals']:
        if r['kind'] != 'turn_end': continue
        families=r['families']; g=families['global_new_delete']
        cells=[f"{mib(families[k]['allocated_bytes'])} / {mib(families[k]['requested_bytes'])}" for k in ('global_new_delete','interface_heap','direct_malloc_free')]
        lines.append(f"| {r['from_turn']}→{r['to_turn']} | {r['elapsed_ms']/1000:.3f} | "+' | '.join(cells)+f" | {mib(g['allocated_bytes_per_second'])} |")
    lines += ['', 'Ten-turn averages:', '', '| Family | MiB/turn allocated | MiB/s allocated |', '|---|---:|---:|']
    for name,v in result['allocation_traffic']['manual_window']['families'].items():
        lines.append(f"| {name} | {mib(v['allocated_bytes_per_turn'])} | {mib(v['allocated_bytes_per_second'])} |")
    r=result['owner_v3']
    lines += ['', f"Owner V3 sample ({r['utc']}, approximately T100 per owner): PRIVATE committed **{mib(r['bytes']['private_committed'])}**, PrivateUsage **{mib(r['private_usage_bytes'])}**, IMAGE **{mib(r['bytes']['image_committed'])}**, largest free **{mib(r['largest_free_block_bytes'])}** MiB. Separate process; not a matched CL0 control.", '',
        'A3 (session ending at T6): `00:10:20 memory: private 2349 MB, address space 3044 of 4096 MB, largest free block 1004 MB`. These are truncated MiB (launcher `>>20`), not exact byte counts. The line itself has no turn tag; final save T6 comes from the A3 status. This is an additional early-game point, not the T129 state.', '',
        'Limits: private pages cannot be separated into assets/UI/core by VirtualQueryEx. Allocation rate is not removable heap. A headless x64 process contains the core plus its support runtime and diagnostics; a fallback at another turn is not a same-state subtraction.']
    x64=result['x64']
    if 'measurement' in x64:
        point=x64['measurement']['points']['load'];row=point['summary']
        lines += ['', '## x64: fallback load measured, two-turn continuation blocked', '',
            f"Requested input load: **FAIL**, exit {x64['requested']['exit_code']}, `{x64['requested']['engine_reason']}`. Exact save/binary hashes, commands and logs are in `x64` in JSON.", '',
            'The retained B4 O1 **43-civ build** matches the published B4 owner_2 executable/DLL/dependency hashes. Among the copied saves checked, T42 is the newest loadable one. The x64 snapshot exposes **10 live majors, 3 live minors and barbarians**, on a 166×118 map. This is not the current T129/20-civ state. All 43 rejected loads (including final CL0 T139 and the preserved post-session T128 copy) retain their exact engine reason.', '',
            '| x64 point | PRIVATE committed | PrivateUsage | IMAGE | Gamecore IMAGE | MAPPED | Working set |',
            '|---|---:|---:|---:|---:|---:|---:|',
            f"| T42, idle ready, PID {row['pid']} | {mib(row['bytes']['private_committed'])} | {mib(row['private_usage_bytes'])} | {mib(row['bytes']['image_committed'])} | {mib(row['image_families']['gamecore'])} | {mib(row['bytes']['mapped_committed'])} | {mib(row['working_set_bytes'])} |", '',
            '**After two turns: NOT RUN.** Two guarded interactive attempts stop at T42: `rejection: snapshot changed at players[0].units[3].moves`. The saved Worker route executes during a rejected end-turn request. An explicit Worker skip is also rejected as not applicable. Existing batch `--turns 2` stops with `the human cannot end the turn: 1 skips, 1000 presses` (exit 2, teardown pass). No guard or engine code was changed.', '',
            'An earlier idle T42 sample and the batch initial-validation sample are retained separately in the failure receipts. Neither is a T44 sample. The batch validation sample overlaps checkpoint work and is not substituted for idle readiness.', '',
            f"Total: **{x64['total_x64_host_processes']} x64 host processes**, zero x86 hosts/game launches by CL1. One fallback load-check closes successfully; continuation qualification remains FAIL. Same-state T129 x64 comparison is **NOT RUN**; no fallback/client byte subtraction is valid."]
    return '\n'.join(lines)+'\n'


if __name__ == '__main__':
    main()
