"""Compare an own-client M1 capture with the committed C3 diagnostic baseline.

Reads repository/output JSON only. Does not launch either client or infer
reference acceptance from vector results or a visible tree.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path


def compare_labels(baseline, missing):
    before = {row['api']: row['occurrences'] for row in baseline}
    if len(before) != len(baseline):
        raise ValueError('duplicate baseline diagnostic label')
    after = Counter(row['api'] for row in missing)
    return ([dict(api=api, before=count, after=after[api], delta=after[api] - count)
             for api, count in before.items()],
            [dict(api=api, count=after[api], reasons=sorted({r['reason'] for r in missing if r['api'] == api}),
                  contexts=sorted({r['context'] for r in missing if r['api'] == api}))
             for api in sorted(after.keys() - before.keys())])


def nodes(root):
    yield root
    for child in root['children'] + root.get('chrome', []):
        yield from nodes(child)


def main():
    repo = Path(__file__).resolve().parents[2]
    out = repo / 'client/out'
    def load(path):
        return json.loads(path.read_text(encoding='utf-8-sig'))
    baseline = load(repo / 'stand/evidence/c3-m1-spike.json')['m1']
    missing = load(out / 'm1-missing.json')
    table, new = compare_labels(baseline['missing_api_list'], missing)
    assert len(table) == 27 and sum(row['before'] for row in table) == 575
    calls = load(out / 'm1-providers.json')
    sources = load(out / 'm1-lua.json')
    tree = list(nodes(load(out / 'm1-tree.json')))
    paired = [r for r in sources if not r.get('include')]
    main_menu = next(n for n in tree if n['instance'] == 'FrontEnd/MainMenu' and n['type'] == 'Context')
    report = dict(
        status='PARTIAL' if missing else 'RENDERED / NOT VERIFIED',
        diagnostic_total=dict(before=baseline['missing_diagnostic_entries'], after=len(missing)),
        original_27_labels=table, new_diagnostic_labels=new,
        api_counts=dict(sorted(Counter(r['api'] for r in calls).items())),
        source_counts=dict(paired=len(paired), paired_completed=sum(r['completed'] for r in paired),
                           includes=len(sources)-len(paired), completed=sum(r['completed'] for r in sources),
                           failed=sum(not r['completed'] for r in sources)),
        failed_eager_contexts=[dict(context=r['context'], source=r['path']) for r in paired if not r['completed']],
        main_menu={k: main_menu[k] for k in ['visible', 'initialized', 'lua_failed', 'source', 'lua_source']},
        visible_menu_controls=[{k: n[k] for k in ['id', 'rect', 'text', 'texture', 'font', 'font_style']}
                               for n in tree if n['visible'] and n['instance'] == 'FrontEnd/MainMenu' and
                               (n['id'].endswith('Button') or n['id'] in ['Civ5Logo', 'VersionNumber', 'ExpansionRulesSwitch'])],
        lifecycle_callbacks=[r for r in calls if r['api'] == 'Lua.callback'],
        reference_comparison='NOT RUN; separately authorized Astra session is outside C3b',
        artifact_hashes={name: hashlib.sha256((out / name).read_bytes()).hexdigest() for name in
                        ['client.exe', 'r1_lua.dll', 'm1.png', 'm1-tree.json', 'm1-providers.json',
                         'm1-missing.json', 'm1-mounts.json', 'm1-lua.json', 'c3b-profile.json']})
    (out / 'm1-comparison.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f"{len(table)} baseline labels; {len(missing)} diagnostics; {len(new)} new labels; "
          f"{len(paired)} eager contexts attempted; MainMenu visible={main_menu['visible']}")


if __name__ == '__main__':
    main()
