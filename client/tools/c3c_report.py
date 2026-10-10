"""Account for every C3c eager attempt and every C3b diagnostic label.

Reads own-client outputs and committed evidence only; never accepts a hidden
exception, a visible frame, or an UNKNOWN as native conformance.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

from m1_report import compare_labels, nodes
from a4_compare import decode_png, stability


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def baseline_labels(evidence):
    old = evidence['m1']
    labels = [dict(api=r['api'], occurrences=r['after']) for r in old['original_27_labels'] if r['after']]
    labels += [dict(api=r['api'], occurrences=r['count']) for r in old['new_diagnostic_labels']]
    if len({r['api'] for r in labels}) != len(labels) or sum(r['occurrences'] for r in labels) != 202:
        raise ValueError('C3b baseline is not the declared 202 diagnostics')
    return labels


def context_table(sources, tree, calls, missing):
    by_instance = {n['instance']: n for n in tree if n['type'] == 'Context'}
    contexts = []
    for source in sources:
        if source.get('include'):
            continue
        node = by_instance[source['context']]
        callbacks = [r for r in calls if r['api'] == 'Lua.callback' and r['context'] == source['context']]
        failed_callbacks = [r for r in callbacks if r.get('completed') is False]
        diagnostics = [r for r in missing if r['context'] == source['context']]
        contexts.append(dict(source, top_level_completed=source['completed'],
            completed=source['completed'] and not failed_callbacks,
            diagnostic_free=not diagnostics,
            initialized=node['initialized'], hidden=node['hidden'],
            callback_count=len(callbacks), failed_callbacks=failed_callbacks,
            diagnostic_labels=dict(Counter(r['api'] for r in diagnostics)),
            failure_stage=source.get('failure_stage') or ('callback' if failed_callbacks else None)))
    if len(contexts) != 45 or len({r['context'] for r in contexts}) != 45:
        raise ValueError('every one of the 45 eager contexts must have an actual attempt')
    includes = [r for r in sources if r.get('include')]
    return dict(contexts=contexts, includes=includes,
        counts=dict(attempted=len(contexts), completed=sum(r['completed'] for r in contexts),
                    failed=sum(not r['completed'] for r in contexts), include_attempts=len(includes),
                    diagnostic_free=sum(r['diagnostic_free'] for r in contexts),
                    include_completed=sum(r['completed'] for r in includes),
                    include_failed=sum(not r['completed'] for r in includes)))


def event_observation(calls, effects):
    shown = [r for r in calls if r['api'] == 'Lua.callback' and r['context'] == 'FrontEnd/MainMenu'
             and r.get('phase') == 'show' and r['args'] and r['args'][0] is False]
    posts = [r for r in effects['events'] if r.get('stage') == 'post' and r['event'] == 'Events.SystemUpdateUI'
             and r['args'] == [6, 'MainMenu']]
    handlers = [r for r in calls if r['api'] == 'Lua.callback' and r.get('event') == 'Events.SystemUpdateUI'
                and r['context'] == 'FrontEnd/MainMenu' and r['args'] == [6, 'MainMenu']]
    complete = bool(shown and posts and handlers and all(r.get('completed') for r in shown + handlers))
    ordered = bool(complete and shown[-1]['exit_sequence'] < handlers[0]['enter_sequence']
                   and shown[-1]['enter_sequence'] < posts[-1]['sequence'] < shown[-1]['exit_sequence'])
    return dict(shown_handlers=shown, restore_posts=posts, restore_handlers=handlers,
                shown_and_restore_completed=complete, post_within_show_dispatch_after_return=ordered,
                event_records=effects['events'], native_frame_schedule='NOT RUN; explicit fixture pump')


def capture_observation(repo, out, baseline):
    frames = load(out / 'm1-profile.json').get('capture_frames', [])
    decoded = []
    for frame in frames:
        path = (repo / frame['file']).resolve()
        if not path.is_relative_to(out.resolve()):
            raise ValueError('capture must stay beneath client/out')
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != frame['sha256']:
            raise ValueError('capture hash changed')
        decoded.append((path.name, decode_png(data)))
    result = stability(decoded)
    gaps = [(b['qpc_ticks'] - a['qpc_ticks']) * 1000 / a['qpc_frequency'] for a, b in zip(frames, frames[1:])]
    result.update(frames_metadata=frames, intervals_ms=gaps,
        spacing_verified=len(frames)==3 and all(gap>=500 for gap in gaps),
        capture='same own-client process; hidden window; exact D3D11 backbuffer; no input or masks',
        c3b_sha256=baseline['artifacts']['client/out/m1.png']['sha256'],
        byte_identical_to_c3b=bool(frames and frames[0]['sha256']==baseline['artifacts']['client/out/m1.png']['sha256']),
        owner_reference='NOT RUN; original-client acceptance NOT VERIFIED')
    if not result['spacing_verified']:
        result['status'] = 'NOT VERIFIED'
    return result


def provider_basis(api):
    exact = {
        'Control.GetSize': 'C2-LAYOUT-06: control size',
        'Control.SetTextureOffsetVal': 'C2-TEXTURE-02: source-origin property; final raster convention UNKNOWN',
        'Control.SetVoid1': 'C2-INPUT-03 / C2-DEFAULTS: stored callback payload; interaction NOT RUN',
        'Control.SetToolTipString': 'UNKNOWN C2-TOOLTIP; inherited passive storage rejected in cold profile',
        'Control.BuildInstanceForControlAtIndex': 'UNKNOWN: C2-INSTANCE specifies BuildInstance/BuildInstanceForControl/BuildEntry only',
        'Locale.GetSupportedLanguages': 'UNKNOWN C2-OPTIONS-menu-14',
        'Locale.ToLower': 'UNKNOWN C2-LOCALE-06',
        'Locale.Compare': 'UNKNOWN C2-LOCALE-06',
        'Modding.GetModBrowserInstalledListings': 'C2-MOD-menu-16: read-only installed listings',
        'Network.IsDedicatedServer': 'C2-NET-menu-03: declared ordinary-client mode',
    }
    if api in exact:
        return exact[api]
    for prefix, basis in [
        ('DB.', 'C2-DB-02/04'), ('DBIterator.', 'C2-DB-03/05/06/09'),
        ('GameInfo', 'C2-DB-07/08/09/10; unchanged EUI owns its separate Lua cache'),
        ('GameDefines.', 'C2-DB-10; required profile constants validated at bootstrap'),
        ('PreGame.', 'C2-PREGAME-menu-03/04/13/14; declared 64-slot adapter'),
        ('LuaEvents.', 'C2-EVENT-07 through 10: synchronous bus and early no-replay call'),
        ('Events.', 'C2-EVENT: registration and distinct queue records; native producer/frame timing UNKNOWN'),
    ]:
        if api.startswith(prefix):
            return basis
    return 'UNKNOWN: no mapped public contract; requires audit before qualification'


def main():
    repo = Path(__file__).resolve().parents[2]
    out = repo / 'client/out'
    baseline = load(repo / 'stand/evidence/c3b-m1.json')
    missing, calls, sources = [load(out / f'm1-{name}.json') for name in ('missing', 'providers', 'lua')]
    tree = list(nodes(load(out / 'm1-tree.json')))
    contexts = context_table(sources, tree, calls, missing)
    write(out / 'm1-contexts.json', contexts)
    effects = load(out / 'm1-provider-effects.json')
    events = event_observation(calls, effects)
    write(out / 'm1-events.json', events)
    capture = capture_observation(repo, out, baseline)
    write(out / 'm1-stability.json', capture)
    labels, new = compare_labels(baseline_labels(baseline), missing)
    for row in labels:
        row['remaining_reasons'] = sorted({r['reason'] for r in missing if r['api'] == row['api']})
        row['remaining_contexts'] = sorted({r['context'] for r in missing if r['api'] == row['api']})
        row['category'] = ('cascade' if row['api'] in ('Lua.execute', 'include') else
                           'callback' if row['api'] == 'Lua.callback' else
                           'XML/text' if row['api'] in ('Locale/XML.String', 'EditBox.Obscure') else
                           'member lookup' if row['api'] in ('Map.GetPlot', 'OptionsManager.GetMaxResolution', 'PreGame.GetCivilization') else
                           'provider/control call')
    previous = baseline['m1']['api_counts']
    new_calls = [r for r in calls if r['api'] not in previous]
    normalize = lambda name: re.sub(r'\.(\d+)(?=\.|$)', '.*', name)
    new_apis = sorted({normalize(r['api']) for r in new_calls})
    details = []
    for api in new_apis:
        matching = [r for r in new_calls if normalize(r['api']) == api]
        details.append(dict(api=api, count=len(matching),
            failed=sum(bool(r.get('diagnostic')) for r in matching),
            contract_basis=provider_basis(api),
            contexts=sorted({r['context'] for r in matching}), examples=matching[:3]))
    counts = Counter(r['api'] for r in calls)
    core = [r for r in sources if r['path'].endswith('/EUI_core_library.lua')]
    names = [r for r in contexts['contexts'] if r['path'].endswith('/SetCivNames.lua')]
    name_fields = {r['context']: {n['id']:n['text'] for n in tree if n['instance']==r['context'] and
        n['id'] in ('EditCivLeader','EditCivName','EditCivShortName','EditCivAdjective')} for r in names}
    artifacts = ['client.exe', 'r1_lua.dll', 'm1.png', 'm1-tree.json', 'm1-providers.json', 'm1-missing.json',
                 'm1-lua.json', 'm1-contexts.json', 'm1-events.json', 'm1-mounts.json', 'c3c-profile.json',
                 'm1-pregame.json', 'm1-provider-effects.json', 'm1-provider-state.json',
                 'm1-profile.json', 'm1-stability.json', 'm1-2.png', 'm1-3.png', 'm1-run.json']
    report = dict(status='PARTIAL' if missing or contexts['counts']['failed'] else 'DECLARED RUN COMPLETE / NOT VERIFIED',
        diagnostic_total=dict(before=202, after=len(missing)), c3b_label_comparison=labels,
        newly_reached_diagnostics=new, context_summary=contexts['counts'],
        shown_and_restore_completed=events['shown_and_restore_completed'],
        capture=capture,
        restore_order_verified_in_fixture=events['post_within_show_dispatch_after_return'],
        eui_core=dict(attempts=len(core), completed=sum(r['completed'] for r in core),
                      Map_GetPlot_observations=counts['Map.GetPlot'],
                      unresolved_global_reads=[r for r in effects.get('unknown_global_reads', []) if r['global']=='InStrategicView']),
        unresolved_global_reads=effects.get('unknown_global_reads', []),
        set_civ_names=dict(attempts=len(names), completed=sum(r['completed'] for r in names), resolved_fields=name_fields),
        newly_reached_providers=details, all_exact_arguments_results_arity='m1-providers.json (hashed below)',
        visible_menu_controls=[{k:n[k] for k in ['id','rect','text','texture','font','font_style']}
            for n in tree if n['visible'] and n['instance']=='FrontEnd/MainMenu' and
            (n['id'].endswith('Button') or n['id'] in ['Civ5Logo','VersionNumber','ExpansionRulesSwitch'])],
        reference_comparison='NOT RUN; owner-profile parity NOT VERIFIED',
        artifact_hashes={name:hashlib.sha256((out/name).read_bytes()).hexdigest() for name in artifacts if (out/name).is_file()})
    write(out / 'm1-comparison.json', report)
    print(json.dumps({k:report[k] for k in ['status','diagnostic_total','context_summary','shown_and_restore_completed','set_civ_names']}))


if __name__ == '__main__':
    main()
