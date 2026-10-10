"""Aggregate CL0 reports without launching an engine (stdlib only).

python -m host.cl1_surface --session host/work/cl1/session --interfaces host/work/cl1/interface-classes.json --out stand/evidence
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

FAMILIES = ('cpp', 'cpp_helper', 'lua', 'export')
COUNTERS = ('count', 'external_count', 'unknown_origin_count')


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def artifact(path):
    path = Path(path)
    with path.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    return dict(path=str(path.resolve()), sha256=digest, bytes=path.stat().st_size)


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def key(entry):
    return entry['family'], entry['name']


def counters(entry):
    return [entry[name] for name in COUNTERS]


def boundary(entry, values):
    return values[0] if entry['family'] == 'lua' else values[1]


def validate(reports):
    if not reports or reports[0]['reason'] != 'turn_end':
        raise ValueError('Missing first turn snapshot')
    first = reports[0]
    catalog = {key(e): e['id'] for e in first['entries']}
    if len(catalog) != len(first['entries']) or len(set(catalog.values())) != len(catalog):
        raise ValueError('Duplicate catalog entry or ID')
    previous = None
    for index, report in enumerate(reports, 1):
        if (report['build_id'], report['pid']) != (first['build_id'], first['pid']):
            raise ValueError('Mixed build/process reports')
        current = {key(e): e for e in report['entries']}
        if len(current) != len(report['entries']) or {k: e['id'] for k, e in current.items()} != catalog:
            raise ValueError('Changed catalog')
        if report['snapshot_sequence'] != index or report['elapsed_ms'] <= (previous['elapsed_ms'] if previous else 0):
            raise ValueError('Nonconsecutive snapshots or nonincreasing elapsed_ms')
        shutdown = report['reason'] == 'shutdown'
        if shutdown and (index != len(reports) or not previous):
            raise ValueError('Shutdown must follow the final turn snapshot')
        expected = index - int(shutdown)
        if report['reason'] not in ('turn_end', 'shutdown') or report['turn_end_sequence'] != expected:
            raise ValueError('Missing/extra turn marker')
        if report['game_turn'] != first['game_turn'] + expected - 1:
            raise ValueError('Nonconsecutive game turns')
        old = {key(e): e for e in previous['entries']} if previous else {}
        for k, entry in current.items():
            vals = counters(entry)
            if entry['family'] not in FAMILIES or any(type(v) is not int or v < 0 for v in vals):
                raise ValueError('Invalid family/counter')
            if vals[1] + vals[2] > vals[0]:
                raise ValueError('Origin counts exceed total')
            if previous and any(a < b for a, b in zip(vals, counters(old[k]))):
                raise ValueError('Counter regressed')
        previous = report


def analyze(reports, headless, interfaces):
    validate(reports)
    turns = [r for r in reports if r['reason'] == 'turn_end']
    first, last = reports[0], reports[-1]
    manual_turns = len(turns) - 1
    turn_ms = turns[-1]['elapsed_ms'] - first['elapsed_ms']
    baseline = {key(e) for e in headless['exercised_entries']}
    catalog = sorted(first['entries'], key=lambda e: e['id'])
    indexed = [{key(e): e for e in r['entries']} for r in reports]
    rows = []
    for entry in catalog:
        k = key(entry)
        values = [counters(report[k]) for report in indexed]
        increments = [values[0]] + [[a-b for a, b in zip(new, old)] for old, new in zip(values, values[1:])]
        source_class = entry['name'].split('::')[0] if entry['family'] in ('cpp', 'cpp_helper') else None
        ui = interfaces.get(source_class, {})
        tracked_boundary = entry['family'] != 'cpp_helper'
        rows.append(dict(id=entry['id'], family=entry['family'], name=entry['name'],
                         source_class=source_class, interface=ui.get('interface'),
                         headless_exercised=k in baseline if tracked_boundary else None,
                         client_only=(k not in baseline and boundary(entry, values[-1]) > 0) if tracked_boundary else None,
                         session=values[-1], initial=increments[0],
                         turn_deltas=increments[1:len(turns)],
                         shutdown_delta=increments[-1] if last['reason'] == 'shutdown' else None))
    def aggregate(selected, values):
        return dict(entries=sum(boundary(row, value) > 0 for row, value in zip(selected, values)),
                    calls=sum(boundary(row, value) for row, value in zip(selected, values)),
                    count=sum(v[0] for v in values), external_count=sum(v[1] for v in values),
                    unknown_origin_count=sum(v[2] for v in values))
    intervals = []
    for index, report in enumerate(reports):
        previous = reports[index-1] if index else None
        elapsed = report['elapsed_ms'] - (previous['elapsed_ms'] if previous else 0)
        field = 'initial' if not index else 'shutdown_delta' if report['reason'] == 'shutdown' else 'turn_deltas'
        def values_for(group):
            return [r[field][index-1] if field == 'turn_deltas' else r[field] for r in group]
        intervals.append(dict(kind='load_and_automatic_AI_remainder' if not index else report['reason'],
                              from_snapshot=previous['snapshot_sequence'] if previous else None,
                              to_snapshot=report['snapshot_sequence'],
                              from_turn=previous['game_turn'] if previous else None,
                              to_turn=report['game_turn'], elapsed_ms=elapsed,
                              families={f: aggregate([r for r in rows if r['family'] == f], values_for([r for r in rows if r['family'] == f])) for f in FAMILIES},
                              client_only={f: aggregate([r for r in rows if r['family'] == f and r['client_only']], values_for([r for r in rows if r['family'] == f and r['client_only']])) for f in ('cpp', 'lua', 'export')}))
        for group in (intervals[-1]['families'], intervals[-1]['client_only']):
            for values in group.values():
                values['calls_per_second'] = values['calls'] * 1000 / elapsed
    def rate(row):
        calls = boundary(row, row['session'])
        during = sum(boundary(row, v) for v in row['turn_deltas'])
        return dict(name=row['name'], family=row['family'], interface=row['interface'], calls=calls,
                    ten_turn_calls=during, calls_per_turn=during/manual_turns if manual_turns else None,
                    ten_turn_calls_per_second=during*1000/turn_ms if turn_ms else None,
                    session_calls_per_second=calls*1000/last['elapsed_ms'])
    def group_summary(group):
        rates = [rate(row) for row in group]
        during = sum(r['ten_turn_calls'] for r in rates)
        return dict(entries=sum(boundary(r, r['session']) > 0 for r in group),
                    entries_in_turn_window=sum(r['ten_turn_calls'] > 0 for r in rates),
                    calls=sum(r['calls'] for r in rates), ten_turn_calls=during,
                    calls_per_turn=during/manual_turns if manual_turns else None,
                    ten_turn_calls_per_second=during*1000/turn_ms if turn_ms else None)
    totals = {}
    for family in FAMILIES:
        group = [r for r in rows if r['family'] == family]
        totals[family] = dict(catalog_entries=len(group), exercised_total=sum(r['session'][0] > 0 for r in group),
                              **aggregate(group, [r['session'] for r in group]))
    native = [r for r in rows if r['family'] in ('cpp', 'export') and r['client_only']]
    lua = [r for r in rows if r['family'] == 'lua' and r['session'][0]]
    observed = {key(r) for r in rows if r['family'] != 'cpp_helper' and boundary(r, r['session'])}
    return dict(status='MEASURED', build_id=last['build_id'], pid=last['pid'],
                shutdown_status='MEASURED' if last['reason'] == 'shutdown' else 'NOT RUN: shutdown report absent; totals end at last turn',
                counters=list(COUNTERS), session_elapsed_ms=last['elapsed_ms'],
                turn_window=dict(first_snapshot=first['snapshot_sequence'], last_snapshot=turns[-1]['snapshot_sequence'],
                                 from_turn=first['game_turn'], to_turn=turns[-1]['game_turn'], turns=manual_turns, elapsed_ms=turn_ms),
                totals=totals, intervals=intervals,
                headless_entries=dict(Counter(f for f, _ in baseline)),
                shared_entries=dict(Counter(f for f, _ in baseline & observed)),
                headless_only_entries=[dict(family=f, name=n) for f, n in sorted(baseline-observed)],
                client_only={f: group_summary([r for r in rows if r['family'] == f and r['client_only']]) for f in ('cpp', 'lua', 'export')},
                native_client_only_by_class={cls: dict(interface=interfaces.get(cls, {}).get('interface'),
                    **group_summary([r for r in native if r['source_class'] == cls])) for cls in sorted({r['source_class'] for r in native})},
                top_50_client_only=sorted((rate(r) for r in rows if r['client_only']), key=lambda r: (-r['calls'], r['name']))[:50],
                top_50_client_only_native=sorted((rate(r) for r in native), key=lambda r: (-r['calls'], r['name']))[:50],
                top_50_all_native=sorted((dict(client_only=r['client_only'], **rate(r)) for r in rows if r['family'] in ('cpp', 'export') and r['session'][1]), key=lambda r: (-r['calls'], r['name']))[:50],
                lua_bindings=[dict(client_only=r['client_only'], **rate(r)) for r in sorted(lua, key=lambda r: (-r['session'][0], r['name']))],
                entries=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--session', type=Path, required=True)
    parser.add_argument('--interfaces', type=Path, required=True)
    parser.add_argument('--headless', type=Path, default=Path('stand/evidence/cl0-headless-surface.json'))
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    files = sorted((args.session/'reports').glob('cl0-*.json'))
    reports = sorted((read(p) for p in files), key=lambda r: r['snapshot_sequence'])
    for path in files:
        if not path.with_suffix('.txt').is_file() or not path.with_suffix('.txt').stat().st_size:
            raise ValueError(f'Missing text report pair: {path}')
    interfaces = read(args.interfaces)
    headless = read(args.headless)
    receipt = read(args.session/'install-receipt.json')
    if not reports or reports[0]['build_id'] != receipt['build_id'] or receipt['after'] != headless['dll_sha256']:
        raise ValueError('Installation/build receipt does not match reports and headless DLL')
    result = analyze(reports, headless, interfaces)
    if (result['turn_window']['from_turn'], result['turn_window']['to_turn'], result['turn_window']['turns']) != (129, 139, 10):
        raise ValueError('This CL1 report requires the documented T129..139 ten-round session')
    entries = result.pop('entries')
    args.out.mkdir(parents=True, exist_ok=True)
    result['entry_files'] = {}
    for family in FAMILIES:
        path = args.out/f'cl1-entries-{family}.json'
        # Compact rows keep the full zero-inclusive catalog below the 1 MiB git limit.
        group = [r for r in entries if r['family'] == family]
        columns = list(group[0])
        value = dict(family=family, counters=list(COUNTERS), sources='cl1-surface.json#reports',
                     columns=columns, entries=[[r[k] for k in columns] for r in group])
        path.write_text(json.dumps(value, separators=(',', ':'))+'\n', encoding='utf-8')
        if path.stat().st_size > 2**20:
            raise ValueError(f'Artifact exceeds git size limit: {path}')
        result['entry_files'][family] = artifact(path)
    result['reports'] = {str(read(p)['snapshot_sequence']): dict(json=artifact(p), text=artifact(p.with_suffix('.txt'))) for p in files}
    result['inputs'] = dict(headless=artifact(args.headless), interfaces=artifact(args.interfaces),
                           notes=artifact(args.session/'session-notes.txt'), installation=artifact(args.session/'install-receipt.json'), analyzer=artifact(__file__))
    result['inputs']['finish_status'] = artifact(args.session.parent/'game-status.md')
    result['interface_declarations'] = interfaces
    result['limits'] = [
        'external_count means caller outside this gamecore mapping, including supporting DLLs; exe-only module identity is not recorded.',
        'unknown_origin_count is separate and excluded from external/client-only counts.',
        'Lua includes UI, gameplay and map scripts; UI-only binding attribution is NOT RUN because context IDs were not instrumented.',
        'Helpers have totals/deltas, but no external attribution or headless helper list; client-only classification is null.',
        'Client-only is an observed family/name set difference, not subtraction of call volumes or a complete client contract.',
        'Elapsed rates include UI idle time, frames, dialogs, report overhead and AI processing; not CPU time, IPC latency or a speed benchmark.',
        'First snapshot covers load and automatic remainder of AI round; only subsequent turn snapshots are manual-turn deltas.',
        'Shutdown tail includes T139 idle/UI/save/teardown, not an eleventh manual turn.',
        'Class interface is the declared most-derived wrapper base; inherited revisions and individual vtable slots are not distinguished.',
        'Reports are per-counter snapshots, not an atomic freeze of all game threads.'
    ]
    write(args.out/'cl1-surface.json', result)
    (args.out/'cl1-surface.md').write_text(markdown(result), encoding='utf-8')
    print(json.dumps(dict(totals=result['totals'], client_only=result['client_only'], turn_window=result['turn_window']), indent=2))


def markdown(result):
    lines = ['# CL1 client call surface', '',
        'Generated by `python -m host.cl1_surface`; exact counts, input paths and SHA256 are in [cl1-surface.json](cl1-surface.json).', '',
        'The four `cl1-entries-*.json` tables include **all 4,982 catalog entries**, including zeros. `columns` names each row field; count triples are `[count, external_count, unknown_origin_count]`. Session totals use snapshot 12 (shutdown); initial uses snapshot 1 (load plus automatic remainder of the saved AI round); ten `turn_deltas` are snapshots 2−1 through 11−10. The shutdown tail is 12−11. Every triple telescopes exactly to its session total.', '',
        'The manual window is T129→T139, 10 rounds, **895.938 seconds** by DLL elapsed_ms. Whole-session rates include 1,522.156 seconds. Neither rate is a simulation-only benchmark.', '',
        '| Family | Catalog | Called (all origins) | All calls | External entries | External calls | Unknown origin |',
        '|---|---:|---:|---:|---:|---:|---:|']
    for f, v in result['totals'].items():
        lines.append(f"| {f} | {v['catalog_entries']} | {v['exercised_total']} | {v['count']:,} | {v['entries'] if f != 'lua' else 0} | {v['external_count']:,} | {v['unknown_origin_count']} |")
    lines += ['', 'External means outside this DLL, including supporting client DLLs. Helpers have no measured origin. Lua has no context identity, so its 626 bindings are **client-session Lua**, not a proven UI-only list.', '',
        '| Set | Headless | Client | Shared | Client-only | Calls in ten rounds | Calls/round | Calls/s |',
        '|---|---:|---:|---:|---:|---:|---:|---:|']
    for f, v in result['client_only'].items():
        lines.append(f"| {f} | {result['headless_entries'].get(f,0)} | {result['totals'][f]['entries']} | {result['shared_entries'].get(f,0)} | {v['entries']} | {v['ten_turn_calls']:,} | {v['calls_per_turn']:,.1f} | {v['ten_turn_calls_per_second']:,.3f} |")
    lines += ['', 'Client-only is subtraction of family/name sets; call volumes are not subtracted. Headless-only entries remain listed in JSON. The export has no new entry but 22,299,983 observed calls, so absence from the difference does not remove its forwarding cost.', '',
        'Screen exposure (source: session-notes.txt): main menu/Mods/load, map with unit selections and orders, city production choices (Library/Forge), diplomatic statements and offers (France, Venice, Spain, Carthage), discovery popup, and full technology tree (Iron Working). The T139 memory point had an event choice pending; the shutdown tail also includes the save menu and exit confirmation. IGE was enabled but not opened. Counts and rates depend on screen dwell time and frame updates; no controlled per-screen subtraction, Lua UI context tagging, multiplayer, late-game or all-screen coverage was measured.', '',
        '## Per-interval counts', '',
        '| Interval | Seconds | External C++ | Export | Lua | Client-only C++ | Client-only Lua |',
        '|---|---:|---:|---:|---:|---:|---:|']
    for row in result['intervals']:
        label = f"{row['from_turn']}→{row['to_turn']}" if row['kind'] == 'turn_end' else row['kind']
        f, c = row['families'], row['client_only']
        lines.append(f"| {label} | {row['elapsed_ms']/1000:.3f} | {f['cpp']['calls']:,} | {f['export']['calls']:,} | {f['lua']['calls']:,} | {c['cpp']['calls']:,} | {c['lua']['calls']:,} |")
    lines += ['', '## Client-only interface classes', '',
        'Declared most-derived wrapper bases are shown (for example ICvUnit2 extends ICvUnit1, ICvGame2 extends ICvGame1). Counts identify source definitions, not distinct inherited vtable slots. Header paths and hashes are in JSON.', '',
        '| Source class / declared interface | Entries | Session calls | Calls/round | Calls/s in ten rounds |',
        '|---|---:|---:|---:|---:|']
    for cls, v in result['native_client_only_by_class'].items():
        lines.append(f"| {cls} / {v['interface']} | {v['entries']} | {v['calls']:,} | {v['calls_per_turn']:,.1f} | {v['ten_turn_calls_per_second']:,.3f} |")
    lines += ['', '## Top 50 client-only native entries by session external_count', '',
        '| Entry | Session calls | Calls/round | Calls/s in ten rounds |', '|---|---:|---:|---:|']
    for row in result['top_50_client_only_native']:
        lines.append(f"| `{row['name']}` | {row['calls']:,} | {row['calls_per_turn']:,.1f} | {row['ten_turn_calls_per_second']:,.3f} |")
    lines += ['', '## Lua bindings observed in the client session', '',
        'The full sorted list of 626 binding names, session totals, manual-window counts and rates is `lua_bindings` in JSON; `top_50_client_only` also ranks native and Lua entries together. Of these, 591 were absent from the 51-binding headless set (35 overlap). UI-only attribution remains **NOT RUN: the instrumentation combines UI/gameplay/map Lua**. Top 20 below:', '',
        '| Binding | Client-only | Session calls | Calls/round | Calls/s in ten rounds |', '|---|---|---:|---:|---:|']
    for row in result['lua_bindings'][:20]:
        lines.append(f"| `{row['name']}` | {row['client_only']} | {row['calls']:,} | {row['calls_per_turn']:,.1f} | {row['ten_turn_calls_per_second']:,.3f} |")
    return '\n'.join(lines)+'\n'


if __name__ == '__main__':
    main()
