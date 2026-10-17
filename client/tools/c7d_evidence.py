"""Assemble bounded C7d evidence from private receipts; acceptance notes are reviewed separately."""
import argparse
import json
from pathlib import Path
import subprocess

from c4b_profile import OUT, REPO, identity
from c7d_check import STORAGE, usage


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def ui_summary(path):
    value = read(path)
    row = dict(receipt=identity(path), status=value.get('status'), error=value.get('error'),
        frames=value.get('frames', {}), checkpoints=value.get('checkpoints', {}), input=[])
    for key in ('generation', 'save', 'quick', 'delete', 'load', 'before_continue',
                'overwrite_cancel_old_intact', 'overwrite_failure_old_intact', 'overwrite_sibling',
                'invalid_name_refused', 'original_name_sort_clicked', 'original_auto_filter_clicked',
                'load_return_no_action', 'load_escape_confirmation', 'recovery_controls_verified'):
        if key in value:
            row[key] = value[key]
    for action in value.get('input', []):
        item = {k: action[k] for k in ('source', 'control', 'physical', 'ordinal') if k in action}
        item['callbacks'] = [{k: event.get(k) for k in ('context', 'control', 'phase', 'handler_source',
            'handler_line', 'completed', 'diagnostic', 'return_arity')} for event in action.get('callbacks', [])]
        row['input'].append(item)
    return row


def assemble(notes):
    result = dict(schema='C7d-saveload-1', **notes)
    result['branch'] = subprocess.check_output(['git', 'branch', '--show-current'], cwd=REPO, text=True).strip()
    assert result['branch'] == 'codex/C7d'
    result['launch_head'] = '272e0fa'
    result['commits'] = subprocess.check_output(['git', 'log', '--format=%H %s', '272e0fa..HEAD'], cwd=REPO, text=True).splitlines()
    result['build'] = dict(receipt=identity(OUT / 'build.json'), executable=identity(OUT / 'client.exe'))
    build = read(OUT / 'build.json')
    assert build['completed'] and build['executable_sha256'] == result['build']['executable']['sha256']
    result['build']['source_sha256'] = {k.replace('\\', '/'): v for k, v in build['inputs'].items() if k.replace('\\', '/').startswith('src/')}
    result['build']['working_source_sha256'] = {
        name: identity(REPO / 'client' / name)['sha256'] for name in result['build']['source_sha256']}
    result['build']['unbuilt_source_paths'] = [name for name, digest in result['build']['source_sha256'].items()
        if result['build']['working_source_sha256'][name] != digest]
    families = {row['family'] for row in read(REPO / 'client/spec/c7a-vector-coverage.json')['families']}
    result['formal_vector_execution'] = dict(status='NOT RUN',
        reason='The m4/c7c validators check schemas. C7d runtime scenarios below are separate measured inputs; no formal vector receives inferred execution credit.',
        documents=[])
    for path in sorted((REPO / 'client/spec/contract-vectors').glob('*.json')):
        document = read(path)
        if document.get('family') in families or path.name.startswith('c7c-'):
            result['formal_vector_execution']['documents'].append(dict(source=identity(path),
                family=document['family'], profile=document['profile'],
                vectors=[dict(id=vector['id'], rules=vector['rules'], status='NOT RUN') for vector in document['vectors']]))
    result['checks'] = []
    result['runs'] = []
    result['saved_headers'] = {}
    for path in sorted(OUT.glob('c7d-*.json')):
        value = read(path)
        if not isinstance(value, dict):
            continue
        if 'step' in value and 'commands' in value:
            row = dict(receipt=identity(path))
            for key in ('step', 'status', 'error', 'executable', 'm1', 'sv', 'm2', 'm3', 'm4_contexts', 'previous_attempt'):
                if key in value:
                    row[key] = value[key]
            row['commands'] = [{k: command[k] for k in ('name', 'exit', 'seconds', 'log')} for command in value['commands']]
            result['checks'].append(row)
        if 'scenario' not in value or 'cwd' not in value:
            continue
        output = Path(value['cwd']) / 'client/out'
        assert output.resolve().is_relative_to(STORAGE)
        row = dict(receipt=identity(path), **{k: value[k] for k in ('name', 'scenario', 'executable', 'exit', 'seconds', 'log')})
        row['ui'] = [ui_summary(p) for p in sorted(output.rglob('m4-ui.json'))]
        for ui in row['ui']:
            for kind in ('save', 'quick'):
                saved = ui.get(kind)
                if not saved or saved['path'] in result['saved_headers']:
                    continue
                sidecar = Path(saved['path'] + '.client.json').resolve(strict=True)
                assert sidecar.is_relative_to(STORAGE / 'saves')
                record = identity(sidecar)
                assert record['sha256'] == saved['client_sha256']
                metadata = read(sidecar)
                assert metadata['checkpoint_sha256'] == saved['sha256']
                result['saved_headers'][saved['path']] = dict(publication=saved, sidecar=record,
                    **{key: metadata[key] for key in ('native_header', 'producer', 'strategic')})
        row['cores'] = []
        for core_path in sorted(output.rglob('m2-core.json')):
            core = read(core_path)
            row['cores'].append(dict(receipt=identity(core_path), **{k: core[k] for k in
                ('pid', 'generation_handle', 'load_success', 'load_seconds', 'close_success', 'close_error',
                 'no_live_handle_created', 'save_before', 'save_after', 'core_sha256', 'gamecore_sha256', 'lua_sha256') if k in core}))
        row['reload_preparations'] = [dict(receipt=identity(p), value=read(p)) for p in sorted(output.rglob('m4-next.json'))]
        row['loadscreens'] = [dict(receipt=identity(p), value=read(p)) for p in sorted(output.rglob('c7d-loadscreen.json'))]
        row['native_loadscreen_options'] = [dict(receipt=identity(p), value=read(p))
            for p in sorted(output.rglob('c7d-loadscreen-options.json'))]
        row['frontends'] = []
        for frontend_path in sorted(output.rglob('c7d-frontend.json')):
            frontend = read(frontend_path)
            row['frontends'].append(dict(receipt=identity(frontend_path), missing=frontend['missing'],
                next=frontend.get('next'), header_reads=[call for call in frontend['calls']
                    if call.get('api') == 'PreGame.GetFileHeader']))
        row['autosave'] = [dict(receipt=identity(p), value=read(p)) for p in sorted(output.rglob('m4-autosave.json'))]
        row['previews'] = [dict(receipt=identity(p), frames=read(p)) for p in sorted(output.rglob('c7d-previews.json'))]
        row['comparisons'] = [dict(receipt=identity(p), value=read(p)) for p in sorted(output.rglob('c7d-*-equality.json'))]
        result['runs'].append(row)
    result['compressed_artifacts'] = [dict(manifest=identity(p), files=len(read(p)))
        for p in sorted((STORAGE / 'runs/core/runs').glob('*/c7d-compressed-artifacts.json'))]
    result['resources'] = dict(stored_bytes=usage(), gates={})
    for kind in ('memory-gates', 'disk-gates', 'native-process-waits'):
        aliases = sorted(STORAGE.rglob(kind + '.jsonl'))
        unique = {}
        for path in aliases:
            stat = path.stat()
            unique.setdefault((stat.st_dev, stat.st_ino), path.resolve())
        paths = sorted(unique.values())
        rows = [json.loads(line) for path in paths for line in path.read_text().splitlines() if line.strip()]
        summary = dict(receipts=[identity(p) for p in paths], count=len(rows),
            aliases_deduplicated=len(aliases)-len(paths),
            wait_seconds=sum(r.get('wait_seconds', 0) for r in rows))
        passed = [row for row in rows if not row.get('wait_seconds', 0)]
        summary['passing_count'] = len(passed)
        summary['waiting_count'] = len(rows) - len(passed)
        for key in ('free_commit_mb', 'free_c_gb', 'free_e_gb'):
            values = [r[key] for r in rows if key in r]
            if values:
                summary['minimum_' + key] = min(values)
            values = [r[key] for r in passed if key in r]
            if values:
                summary['minimum_passing_' + key] = min(values)
        result['resources']['gates'][kind] = summary
    assert result['resources']['stored_bytes'] < 30 * 1024**3
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('notes', type=Path, help='reviewed private JSON: status, acceptance, limits, visual observations')
    args = parser.parse_args()
    assert args.notes.resolve().is_relative_to(STORAGE)
    result = assemble(read(args.notes))
    encoded = (json.dumps(result, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    assert len(encoded) <= 1024 * 1024
    destination = REPO / 'stand/evidence/c7d-saveload.json'
    destination.write_bytes(encoded)
    print(destination, len(encoded), identity(destination)['sha256'])


if __name__ == '__main__':
    main()
