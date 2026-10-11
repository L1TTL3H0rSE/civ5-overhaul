"""Test stand for the headless host (host/CONTRACT.md). One command, one verdict per run, read from result.json.

    python stand/run.py --scenario init|load|new [--repeat N] [--timeout S] [--save F] [--map F] [--turns N]
                        [--command move|none] [--inject X] [--db-source F] [--text-source F] [--dll F] [--host F]

Each repetition gets stand/runs/<UTC yyyymmdd-HHMMSS>-<scenario>-<n>/ with private copies of the inputs,
manifest.json (what went in), host.log (stdout+stderr), result.json (the host's), verdict.json (the runner's).
Exit code: 0 every run PASS (and, with --repeat, every snap_*.json identical); 1 otherwise; 2 refused to run."""
import argparse
import ast
import ctypes
import datetime
import glob
import hashlib
import json
import os
import pathlib
import re
import shutil
import sqlite3
import subprocess
import sys
import time
from contextlib import closing

import snapdiff
import decision_trace
import pins
from bench.agent import DETAILS, PLOT_SYMBOLS, RIVER_EDGES, check_shape, details_shape, validate_citizen_needs

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DOCS = os.path.join(os.environ.get('USERPROFILE', ''), 'Documents', 'My Games', "Sid Meier's Civilization 5")
DEFAULTS = {
    'host': os.path.join(ROOT, 'host', 'out', 'civ5host.exe'),
    'db_source': os.path.join(ROOT, 'host', 'work', 'modded.db'),
    'text_source': os.path.join(ROOT, 'host', 'work', 'localization.db'),
    'dll': os.path.join(DOCS, 'MODS', '(1) Community Patch', 'CvGameCore_Expansion2.dll'),
    'game': r"Z:\SteamLibrary\steamapps\common\Sid Meier's Civilization V",       # the host's own default
    'runs_dir': os.path.join(HERE, 'runs'),
}
STAGES = ('init', 'create', 'load', 'validate', 'command', 'turn', 'snapshot', 'teardown')
MAX_RUN_DIR = 180       # the host (ANSI file APIs) silently fails to write result.json past MAX_PATH; leave room for crashlogs\...


class Refused(Exception):
    """The stand will not start a run (bad or unsafe input); nothing was executed."""


def required_stages(scenario, turns=0, command=None, actions=None):
    if scenario == 'init':
        return ['init', 'teardown']
    if actions is not None:
        return (['init', 'load' if scenario == 'load' else 'create', 'validate', 'command']
                + (['turn'] if any(c['type'] == 'end_turn' for c in actions) else []) + ['snapshot', 'teardown'])
    command = command or ('move' if turns > 0 else 'none')         # the host's default (CONTRACT.md)
    return (['init', 'load' if scenario == 'load' else 'create', 'validate'] + (['command'] if command != 'none' else [])
            + (['turn'] if turns > 0 else []) + ['snapshot', 'teardown'])


def judge(result, exit_code, timed_out, scenario, turns=0, command=None, inject=None, run_dir=None, actions=None, diagnostics=None):
    """(verdict, reasons). result is the parsed result.json or None. Verdicts: PASS FAIL CRASH TIMEOUT USAGE INCONSISTENT."""
    if exit_code == 3 and not timed_out:
        return ('USAGE', []) if result is None else ('INCONSISTENT', ['exit 3 (usage) after result.json was written'])
    stages = (result or {}).get('stages') or {}
    status = (result or {}).get('status')
    running = [s for s in STAGES if stages.get(s) == 'running']
    where = f' in stage {running[0]}' if running else ''
    if timed_out:
        verdict, why = 'TIMEOUT', [f'killed after timeout{where}']
    elif exit_code not in (0, 2, 4):
        verdict, why = 'CRASH', [f'died{where}'] if where else []
    elif result is None or status == 'running':
        return 'INCONSISTENT', [f'exit {exit_code} but result.json ' + ('is missing' if result is None else 'still says running')]
    else:
        verdict, why = ('PASS' if exit_code == 0 else 'FAIL'), []
    if result is None:
        return verdict, why + ['no result.json']
    bad = []
    if result.get('mode') != scenario:
        bad.append(f'mode {result.get("mode")!r} != scenario {scenario!r}')
    if result.get('injected') != inject:
        bad.append(f'injected {result.get("injected")!r} but the runner asked for {inject!r}')
    if verdict == 'PASS':
        need = required_stages(scenario, turns, command, actions)
        if status != 'pass':
            bad.append(f'exit 0 but status {status!r}')
        bad += [f'required stage {s} is {stages.get(s, "absent")}' for s in need if stages.get(s) != 'pass']
        bad += [f'stage {s} is {v}, expected skipped' for s, v in stages.items() if s not in need and v != 'skipped']
        if inject:
            bad.append(f'injected fault {inject!r} but the run passed')
        if 'snapshot' in need:
            snaps = result.get('snapshots') or []
            want = snapshot_names(actions) if actions is not None else ['snap_initial.json'] + (['snap_after_command.json'] if 'command' in need else []) + ['snap_final.json']
            if diagnostics == 'final':
                want = ['snap_final.json']
            bad += [f'required snapshot {s} not listed' for s in want if s not in snaps]
            bad += [f'{s} listed but not written' for s in snaps if run_dir and not os.path.isfile(os.path.join(run_dir, s))]
    elif verdict == 'FAIL':
        if status != 'fail':
            bad.append(f'exit {exit_code} but status {status!r}')
        if 'fail' not in stages.values():
            bad.append('status fail but no stage failed')
        if not result.get('error'):
            bad.append('status fail but error is null')
    return ('INCONSISTENT', bad + why) if bad else (verdict, why)


def exact_keys(value, keys, where):
    if not isinstance(value, dict) or set(value) != set(keys.split()):
        raise Refused(f'{where}: expected exactly fields {keys}; got {list(value) if isinstance(value, dict) else type(value).__name__}')


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise Refused(f'duplicate JSON field {key}')
        obj[key] = value
    return obj


def snapshot_names(actions):
    return ['snap_initial.json'] + [f'snap_{c["params"]["name"]}.json' for c in actions if c['type'] == 'checkpoint'] + ['snap_final.json']


def read_experiment(path):
    try:
        with open(path, encoding='utf-8') as f:
            exp = json.load(f, object_pairs_hook=unique_object)
    except (OSError, ValueError) as e:
        raise Refused(f'experiment {path}: {e}') from e
    exact_keys(exp, 'version name mode fixture environment repeat seed actions conformance' +
               (' intro_greeting' if 'intro_greeting' in exp else ''), 'experiment')
    if exp.get('intro_greeting', 'reject') not in ('reject', 'close'):
        raise Refused('intro_greeting must be reject or close')
    if type(exp['version']) is not int or exp['version'] != 1 or exp['mode'] not in ('load', 'new'):
        raise Refused('experiment requires version 1 and mode load|new')
    if not isinstance(exp['name'], str) or not re.fullmatch(r'[a-z0-9_-]+', exp['name']):
        raise Refused('experiment name must contain only lowercase letters, numbers, _ or -')
    if type(exp['repeat']) is not int or exp['repeat'] != 3 or type(exp['seed']) is not int or not 0 <= exp['seed'] <= 2147483647:
        raise Refused('experiment requires repeat=3 and an integer seed in 0..2147483647')
    fixture = exp['fixture']
    exact_keys(fixture, 'kind path sha256', 'fixture')
    if fixture['kind'] != ('save' if exp['mode'] == 'load' else 'map') or not isinstance(fixture['path'], str) or not fixture['path']:
        raise Refused('fixture kind must match mode and path must be nonempty')
    exact_keys(exp['environment'], 'dll_sha256 db_sha256' +
               ''.join(' '+key for key in ('text_sha256', 'mods_sha256')
                       if isinstance(exp['environment'], dict) and key in exp['environment']), 'environment')
    for label, digest in [('fixture.sha256', fixture['sha256']), *exp['environment'].items()]:
        if not isinstance(digest, str) or not re.fullmatch('[0-9a-f]{64}', digest):
            raise Refused(f'{label}: full lowercase SHA256 required')
    if not isinstance(exp['actions'], list) or not exp['actions']:
        raise Refused('actions must be a nonempty list')
    names = {'initial', 'final'}
    turn, human_phase = None, False
    for seq, c in enumerate(exp['actions'], 1):
        exact_keys(c, 'seq turn phase player unit type params', f'action {seq}')
        if any(type(c[k]) is not int for k in ('seq', 'turn', 'player', 'unit')) or c['seq'] != seq or c['turn'] < 0 or not 0 <= c['player'] < 64:
            raise Refused(f'action {seq}: invalid seq/turn/player/unit')
        if c['phase'] not in ('initial', 'human_active') or c['type'] not in ('checkpoint', 'move', 'skip', 'continue_mission', 'end_turn', 'found', 'research', 'production', 'policy_branch', 'train', 'build', 'attack', 'promote', 'policy', 'project', 'process', 'promotion', 'ranged_attack'):
            raise Refused(f'action {seq}: unknown phase/type')
        if c['phase'] == 'initial' and (human_phase or c['type'] != 'checkpoint'):
            raise Refused(f'action {seq}: initial phase is only valid for initial checkpoints')
        human_phase |= c['phase'] == 'human_active'
        if turn is not None and c['turn'] != turn:
            raise Refused(f'action {seq}: turn must be {turn}; only end_turn advances it')
        turn = c['turn'] + (c['type'] == 'end_turn')
        exact_keys(c['params'], {'move': 'x y', 'checkpoint': 'name', 'research': 'tech', 'production': 'x y building', 'policy_branch': 'branch', 'train': 'x y unit_type', 'build': 'x y build', 'attack': 'x y target_player target_unit', 'promote': 'promotion', 'promotion': 'promotion', 'policy': 'policy', 'project': 'x y project', 'process': 'x y process', 'ranged_attack': 'x y target_player target_unit'}.get(c['type'], ''), f'action {seq} params')
        if c['type'] in ('move', 'skip', 'continue_mission', 'found', 'build', 'attack', 'promote', 'promotion', 'ranged_attack'):
            if c['unit'] < 0:
                raise Refused(f'action {seq}: a concrete unit ID is required')
        elif c['unit'] != -1:
            raise Refused(f'action {seq}: unit must be -1')
        if c['type'] in ('move', 'production', 'train', 'project', 'process', 'build', 'attack', 'ranged_attack') and any(type(c['params'][k]) is not int or c['params'][k] < 0 for k in ('x', 'y')):
            raise Refused(f'action {seq}: coordinates must be nonnegative integers')
        for key, prefix in (('tech', 'TECH_'), ('building', 'BUILDING_'), ('branch', 'POLICY_BRANCH_'), ('unit_type', 'UNIT_'), ('build', 'BUILD_'), ('promotion', 'PROMOTION_'), ('policy', 'POLICY_'), ('project', 'PROJECT_'), ('process', 'PROCESS_')):
            if key in c['params'] and (not isinstance(c['params'][key], str) or len(c['params'][key]) > 96
                                       or not re.fullmatch(prefix + r'[A-Z0-9_]+', c['params'][key])):
                raise Refused(f'action {seq}: {key} must be a {prefix} type string')
        if c['type'] == 'build' and c['params']['build'] != 'BUILD_FARM':
            raise Refused(f'action {seq}: build currently supports only BUILD_FARM')
        if c['type'] in ('attack', 'ranged_attack') and (type(c['params']['target_player']) is not int or not 0 <= c['params']['target_player'] < 64
                or c['params']['target_player'] == c['player'] or type(c['params']['target_unit']) is not int or c['params']['target_unit'] < 0):
            raise Refused(f'action {seq}: attack requires an explicit enemy player and concrete target unit')
        if c['type'] == 'promote' and c['params']['promotion'] not in ('PROMOTION_SHOCK_1', 'PROMOTION_DRILL_1'):
            raise Refused(f'action {seq}: promote supports only first-tier Shock or Drill')
        if c['type'] == 'checkpoint':
            name = c['params']['name']
            if not isinstance(name, str) or not re.fullmatch('[a-z0-9_]{1,48}', name) or name in names or name in ('loaded', 'post_load', 'after_command'):
                raise Refused(f'action {seq}: invalid or duplicate checkpoint name')
            names.add(name)
    conformance = exp['conformance']
    exact_keys(conformance, 'required checkpoints required_fields', 'conformance')
    if type(conformance['required']) is not bool:
        raise Refused('conformance.required must be boolean')
    for key in ('checkpoints', 'required_fields'):
        vals = conformance[key]
        if not isinstance(vals, list) or not vals or any(not isinstance(v, str) or not v for v in vals) or len(set(vals)) != len(vals):
            raise Refused(f'conformance.{key} must be a nonempty list of unique strings')
    if set(conformance['checkpoints']) - names:
        raise Refused('conformance requests an unknown checkpoint')
    for path in conformance['required_fields']:
        try:
            snapdiff.get_path({}, path)
        except ValueError as e:
            raise Refused(str(e)) from e
    return exp


def action_text(actions):
    lines = []
    for c in actions:
        p = c['params']
        symbol = (f'{p["target_player"]}:{p["target_unit"]}' if c['type'] in ('attack', 'ranged_attack') else
                  next((p[k] for k in ('name', 'tech', 'building', 'branch', 'unit_type', 'build', 'promotion', 'policy', 'project', 'process') if k in p), '-'))
        lines.append(' '.join(str(v) for v in (c['seq'], c['turn'], c['phase'], c['player'], c['unit'], c['type'], p.get('from_player', p.get('event', p.get('resolution', p.get('x', -1)))), p.get('choice', p.get('y', -1)), symbol)))
    return '\n'.join(lines) + '\n'


def player_entities(snapshot, player_id, key):
    values = snapdiff.get_path(snapshot, f'players[id={player_id}].{key}')
    if not isinstance(values, list):
        raise Refused(f'player {player_id}: missing {key} list')
    entities = {}
    for value in values:
        fields = ('id', 'x', 'y') if key == 'cities' else ('id',)
        if (not isinstance(value, dict) or any(type(value.get(k)) is not int or value[k] < 0 for k in fields)
                or value['id'] in entities):
            raise Refused(f'player {player_id}: invalid or duplicate {key} identity')
        entities[value['id']] = value
    return entities


def production_city(snapshot, action):
    """Resolve the declared coordinates within exactly one owned player/city, never a default city."""
    cities = [c for c in player_entities(snapshot, action['player'], 'cities').values()
              if c['x'] == action['params']['x'] and c['y'] == action['params']['y']]
    if len(cities) != 1:
        raise Refused(f'{action["type"]}: expected exactly one owned city at requested coordinates')
    return cities[0]['id']


def validate_economy(snapshot, *, require_policies=False):
    """Economic diagnostics; policies are additive to the historical P2.1 schema."""
    economy = snapdiff.get_path(snapshot, 'diagnostics.economy')
    exact_keys(economy, 'version players', 'diagnostics.economy')
    if type(economy['version']) is not int or economy['version'] != 1 or not isinstance(economy['players'], list):
        raise Refused('economy requires version 1 and players list')
    ids = set()
    for player in economy['players']:
        exact_keys(player, 'id blocking_type known_techs research cities' + (' research_bank' if 'research_bank' in player else '') + (' project_counts' if 'project_counts' in player else '') +
                   (' policies' if require_policies or isinstance(player, dict) and 'policies' in player else ''), 'economy player')
        if (type(player['id']) is not int or player['id'] in ids or not 0 <= player['id'] < 64
                or type(player['blocking_type']) is not int or not isinstance(player['cities'], list)):
            raise Refused('economy player: invalid or duplicate ID, blocking_type or cities')
        ids.add(player['id'])
        if 'project_counts' in player:
            project_ids, project_types = set(), set()
            for row in player['project_counts']:
                exact_keys(row, 'id type count', 'project completion')
                if (any(type(row[k]) is not int or row[k] < 0 for k in ('id', 'count')) or row['id'] in project_ids
                        or not isinstance(row['type'], str) or not re.fullmatch('PROJECT_[A-Z0-9_]+', row['type']) or row['type'] in project_types):
                    raise Refused('invalid project completion identity/count')
                project_ids.add(row['id']); project_types.add(row['type'])
        if 'research_bank' in player:
            validate_progress_bank(player['research_bank'], ('TECH_',), player['research'])
        collections = [('known_techs', player['known_techs'], 'TECH_')]
        if 'policies' in player:
            policies = player['policies']
            exact_keys(policies, 'version culture100 next_cost free owned branches' + (' finishers' if 'finishers' in policies else ''), 'economy policies')
            if 'finishers' in policies:
                seen_finishers = set()
                for row in policies['finishers']:
                    exact_keys(row, 'type policies', 'policy finisher')
                    if row['type'] in seen_finishers or not re.fullmatch('POLICY_[A-Z0-9_]+', row['type']):
                        raise Refused('invalid/duplicate policy finisher')
                    seen_finishers.add(row['type'])
                    collections.append(('finisher requirements', row['policies'], 'POLICY_'))
            if (type(policies['version']) is not int or policies['version'] != 1
                    or any(type(policies[k]) is not int or policies[k] < 0 for k in ('culture100', 'next_cost', 'free'))
                    or not isinstance(policies['branches'], list)):
                raise Refused('economy policies: version 1, nonnegative integer budget and branches list required')
            collections.append(('policies.owned', policies['owned'], 'POLICY_'))
            branch_ids, branch_types = set(), set()
            for branch in policies['branches']:
                exact_keys(branch, 'id type opener unlocked', 'economy policy branch')
                if (type(branch['id']) is not int or branch['id'] < 0 or branch['id'] in branch_ids
                        or not isinstance(branch['type'], str) or not re.fullmatch(r'POLICY_BRANCH_[A-Z0-9_]+', branch['type'])
                        or branch['type'] in branch_types or type(branch['unlocked']) is not bool
                        or branch['opener'] is not None and (not isinstance(branch['opener'], str)
                            or not re.fullmatch(r'POLICY_[A-Z0-9_]+', branch['opener']))):
                    raise Refused('economy policy branch: invalid or duplicate identity, opener or unlocked flag')
                branch_ids.add(branch['id'])
                branch_types.add(branch['type'])
        selections = [('research', player['research'], 'TECH_')]
        city_ids = set()
        for city in player['cities']:
            exact_keys(city, 'id owner x y production built_buildings' + (' production_bank' if 'research_bank' in player else ''), 'economy city')
            if 'research_bank' in player:
                validate_progress_bank(city['production_bank'], ('BUILDING_', 'UNIT_', 'PROJECT_', 'PROCESS_'), city['production'])
            if (any(type(city[k]) is not int or city[k] < 0 for k in ('id', 'owner', 'x', 'y'))
                    or city['id'] in city_ids or city['owner'] != player['id']):
                raise Refused('economy city: invalid or duplicate ID, ownership or coordinates')
            city_ids.add(city['id'])
            collections.append(('built_buildings', city['built_buildings'], 'BUILDING_'))
            production = city['production']
            exact_keys(production, 'kind id type progress100 cost', 'economy production')
            if production['kind'] not in ('none', 'building', 'unit', 'project', 'process'):
                raise Refused('economy production: invalid kind')
            selections.append(('production', production, {'unit':'UNIT_', 'project':'PROJECT_', 'process':'PROCESS_'}.get(production['kind'], 'BUILDING_')))
        for label, values, prefix in collections:
            if (not isinstance(values, list) or any(not isinstance(v, str) or not re.fullmatch(prefix + r'[A-Z0-9_]+', v) for v in values)
                    or len(set(values)) != len(values)):
                raise Refused(f'economy {label}: unique type strings required')
        for label, selection, prefix in selections:
            exact_keys(selection, 'id type progress100 cost' + (' kind' if label == 'production' else ''), f'economy {label}')
            if type(selection['id']) is not int or selection['id'] < -1:
                raise Refused(f'economy {label}: invalid ID')
            if selection['id'] == -1:
                if any(selection[k] is not None for k in ('type', 'progress100', 'cost')) or selection.get('kind', 'none') != 'none':
                    raise Refused(f'economy {label}: idle selection must have null type/progress100/cost')
            elif (not isinstance(selection['type'], str) or not re.fullmatch(prefix + r'[A-Z0-9_]+', selection['type'])
                    or any(type(selection[k]) is not int or selection[k] < 0 for k in ('progress100', 'cost'))
                    or selection.get('kind') == 'none'):
                raise Refused(f'economy {label}: selected type and nonnegative integer progress100/cost required')
    missing = snapdiff.get_path(snapshot, 'diagnostics.coverage.missing')
    if not isinstance(missing, dict) or any(not isinstance(k, str) for k in missing):
        raise Refused('economy requires explicit coverage.missing')
    if any(k in ('diagnostics', 'diagnostics.economy') or k.startswith('diagnostics.economy.') for k in missing):
        raise Refused('economy has a declared coverage gap')


def validate_progress_bank(rows, prefixes, selection):
    if not isinstance(rows, list):
        raise Refused('retained progress requires an array')
    symbols = set()
    for row in rows:
        exact_keys(row, 'id type progress100', 'retained progress')
        if (any(type(row[k]) is not int or row[k] < 0 for k in ('id', 'progress100'))
                or not isinstance(row['type'], str) or row['type'] in symbols
                or not any(re.fullmatch(prefix + r'[A-Z0-9_]+', row['type']) for prefix in prefixes)):
            raise Refused('invalid/duplicate retained progress')
        symbols.add(row['type'])
    if selection['type'] is not None:
        expected = {k: selection[k] for k in ('id', 'type', 'progress100')}
        if expected not in rows:
            raise Refused('selected and retained progress disagree')


def validate_combat_event(event):
    exact_keys(event, 'seq turn phase type attacker defender plot ranged attacker_advances defender_retaliates attacker_inflicts defender_inflicts attacker_before_damage defender_before_damage attacker_final_damage defender_final_damage', 'combat event')
    if (type(event['seq']) is not int or event['seq'] <= 0 or type(event['turn']) is not int or event['turn'] < 0
            or event['phase'] != 'engine_callback' or event['type'] != 'combat'
            or any(type(event[k]) is not bool for k in ('ranged', 'attacker_advances', 'defender_retaliates'))
            or any(type(event[k]) is not int or event[k] < 0 for k in
                   ('attacker_inflicts', 'defender_inflicts', 'attacker_final_damage', 'defender_final_damage'))):
        raise Refused('combat event: invalid sequence, context, flags or damage')
    for key in ('attacker', 'defender'):
        party = event[key]
        exact_keys(party, 'kind player id', f'combat {key}')
        if (party['kind'] not in ('unit', 'city') or type(party['player']) is not int or not 0 <= party['player'] < 64
                or type(party['id']) is not int or party['id'] < 0):
            raise Refused(f'combat {key}: invalid identity')
        damage = event[key + '_before_damage']
        if damage is None and party['kind'] == 'city':
            continue
        if type(damage) is not int or damage < 0:
            raise Refused(f'combat {key}: missing observed damage before combat')
    exact_keys(event['plot'], 'x y', 'combat plot')
    if any(type(event['plot'][k]) is not int or event['plot'][k] < 0 for k in ('x', 'y')):
        raise Refused('combat event: invalid plot coordinates')


def validate_combat(snapshot):
    """Bounded combat observation; every living root unit must have complete combat feedback."""
    combat = snapdiff.get_path(snapshot, 'diagnostics.combat')
    exact_keys(combat, 'version promotion_types units events last_event' + (' promotion_catalog' if 'promotion_catalog' in combat else ''), 'diagnostics.combat')
    if (type(combat['version']) is not int or combat['version'] != 1
            or not isinstance(combat['promotion_types'], list) or not isinstance(combat['units'], list)):
        raise Refused('combat requires version 1, promotion metadata and unit lists')
    types, promotion_ids = set(), set()
    for promotion in combat['promotion_types']:
        exact_keys(promotion, 'id type', 'combat promotion type')
        if (type(promotion['id']) is not int or promotion['id'] < 0 or promotion['id'] in promotion_ids
                or promotion['type'] not in ('PROMOTION_SHOCK_1', 'PROMOTION_DRILL_1') or promotion['type'] in types):
            raise Refused('combat promotion: invalid or duplicate identity')
        types.add(promotion['type'])
        promotion_ids.add(promotion['id'])
    if types != {'PROMOTION_SHOCK_1', 'PROMOTION_DRILL_1'}:
        raise Refused('combat requires both supported promotion identities')
    if 'promotion_catalog' in combat:
        catalog_ids, catalog_types = set(), set()
        for row in combat['promotion_catalog']:
            exact_keys(row, 'id type insta_heal leader max_hp_change', 'promotion catalog')
            if (type(row['id']) is not int or row['id'] < 0 or row['id'] in catalog_ids
                    or not isinstance(row['type'], str) or not re.fullmatch('PROMOTION_[A-Z0-9_]+', row['type']) or row['type'] in catalog_types
                    or type(row['insta_heal']) is not bool or type(row['leader']) is not bool or type(row['max_hp_change']) is not int):
                raise Refused('invalid/duplicate promotion catalog')
            catalog_ids.add(row['id']); catalog_types.add(row['type'])
        if not types <= catalog_types:
            raise Refused('promotion catalog omits legacy identities')
    units = {}
    for unit in combat['units']:
        exact_keys(unit, 'player id max_hp experience100 level promotion_ready in_combat promotions', 'combat unit')
        if (any(type(unit[k]) is not int for k in ('player', 'id', 'max_hp', 'experience100', 'level'))
                or not 0 <= unit['player'] < 64 or unit['id'] < 0 or unit['max_hp'] <= 0
                or unit['experience100'] < 0 or unit['level'] < 1
                or any(type(unit[k]) is not bool for k in ('promotion_ready', 'in_combat'))
                or not isinstance(unit['promotions'], list)
                or any(type(p) is not int or p < 0 for p in unit['promotions'])
                or len(set(unit['promotions'])) != len(unit['promotions'])
                or (unit['player'], unit['id']) in units):
            raise Refused('combat unit: invalid, missing or duplicate state')
        units[unit['player'], unit['id']] = unit
    players = snapshot.get('players')
    if not isinstance(players, list):
        raise Refused('combat requires the root player/unit lists')
    roots, ids = {}, set()
    for player in players:
        if (not isinstance(player, dict) or type(player.get('id')) is not int or not 0 <= player['id'] < 64
                or player['id'] in ids):
            raise Refused('combat root players: invalid or duplicate identity')
        ids.add(player['id'])
        for identity, unit in player_entities(snapshot, player['id'], 'units').items():
            if any(type(unit.get(k)) is not int or unit[k] < 0 for k in ('damage', 'moves', 'x', 'y')):
                raise Refused('combat root unit: missing or invalid damage, moves or position')
            roots[player['id'], identity] = unit
    if roots.keys() != units.keys():
        raise Refused('combat unit coverage does not match the living root units')
    if any(roots[key]['damage'] >= unit['max_hp'] for key, unit in units.items()):
        raise Refused('combat living unit damage reaches its maximum health')
    if not isinstance(combat['events'], list):
        raise Refused('combat requires an explicit ordered event history')
    event_turn = -1
    for seq, event in enumerate(combat['events'], 1):
        validate_combat_event(event)
        if event['seq'] != seq or event['turn'] < event_turn:
            raise Refused('combat event history omitted or reordered a callback')
        event_turn = event['turn']
    if combat['last_event'] is not None:
        validate_combat_event(combat['last_event'])
    if combat['last_event'] != (combat['events'][-1] if combat['events'] else None):
        raise Refused('combat last_event disagrees with its complete event history')
    missing = snapdiff.get_path(snapshot, 'diagnostics.coverage.missing')
    if not isinstance(missing, dict) or any(not isinstance(k, str) for k in missing):
        raise Refused('combat requires explicit coverage.missing')
    observed = snapdiff.get_path(snapshot, 'diagnostics.coverage.observed')
    if (not isinstance(observed, list) or any(not isinstance(k, str) for k in observed)
            or 'diagnostics.combat' not in observed or any(not isinstance(v, str) or not v for v in missing.values())):
        raise Refused('combat requires explicit observed coverage and missing-field reasons')
    if any(k in ('diagnostics', 'diagnostics.combat') or k.startswith('diagnostics.combat.') for k in missing):
        raise Refused('combat has a declared coverage gap')
    return combat


def validate_city_damage(change):
    exact_keys(change, 'seq turn player id old_damage new_damage observed_damage', 'city damage change')
    if (any(type(change[k]) is not int or change[k] < 0 for k in change)
            or change['seq'] == 0 or change['player'] >= 64):
        raise Refused('city damage change requires a concrete sequence, context, identity and observed damage')


def validate_city_health(snapshot):
    """Read-only health feedback must cover every living city without invented default HP."""
    health = snapdiff.get_path(snapshot, 'diagnostics.city_health')
    exact_keys(health, 'version cities changes', 'diagnostics.city_health')
    if type(health['version']) is not int or health['version'] != 1 or not isinstance(health['cities'], list):
        raise Refused('city health requires version 1 and a city list')
    cities = {}
    for city in health['cities']:
        exact_keys(city, 'player id damage max_hp' + (' max_hp_components' if 'max_hp_components' in city else ''), 'city health')
        if 'max_hp_components' in city:
            parts = city['max_hp_components']
            if not isinstance(parts, list) or len(parts) != 3 or any(type(n) is not int or n < 0 for n in parts) or sum(parts) != city['max_hp']:
                raise Refused('city HP components disagree with maximum')
        if (any(type(city[k]) is not int for k in ('player', 'id', 'damage', 'max_hp'))
                or not 0 <= city['player'] < 64 or city['id'] < 0 or city['max_hp'] <= 0
                or not 0 <= city['damage'] < city['max_hp'] or (city['player'], city['id']) in cities):
            raise Refused('city health has missing, invalid or duplicate identity/HP')
        cities[city['player'], city['id']] = city
    players = snapshot.get('players')
    if not isinstance(players, list):
        raise Refused('city health requires root player/city lists')
    roots, ids = set(), set()
    for player in players:
        if (not isinstance(player, dict) or type(player.get('id')) is not int or not 0 <= player['id'] < 64
                or player['id'] in ids):
            raise Refused('city health root players have invalid or duplicate identity')
        ids.add(player['id'])
        roots.update((player['id'], identity) for identity in player_entities(snapshot, player['id'], 'cities'))
    if roots != cities.keys():
        raise Refused('city health coverage does not match living root cities')
    if not isinstance(health['changes'], list):
        raise Refused('city health requires its complete damage change history')
    turn = -1
    for seq, change in enumerate(health['changes'], 1):
        validate_city_damage(change)
        if change['seq'] != seq or change['turn'] < turn:
            raise Refused('city damage history omitted or reordered a callback')
        turn = change['turn']
    observed = snapdiff.get_path(snapshot, 'diagnostics.coverage.observed')
    missing = snapdiff.get_path(snapshot, 'diagnostics.coverage.missing')
    if (not isinstance(observed, list) or any(not isinstance(k, str) for k in observed)
            or 'diagnostics.city_health' not in observed or not isinstance(missing, dict)
            or any(not isinstance(k, str) or not isinstance(v, str) or not v for k, v in missing.items())):
        raise Refused('city health requires explicit observed/missing coverage')
    if any(k in ('diagnostics', 'diagnostics.city_health') or k.startswith('diagnostics.city_health.') for k in missing):
        raise Refused('city health has a declared coverage gap')
    return health


def observation_name(snapshot_name, player):
    return f'obs_{snapshot_name[5:-5]}_p{player}.json'


def validate_terminal(terminal, team):
    exact_keys(terminal, 'state reason', 'terminal')
    r = terminal['reason']
    exact_keys(r, 'alive observer game_state winner_team victory', 'terminal reason')
    if (type(r['alive']) is not bool or type(r['observer']) is not bool
            or type(r['game_state']) is not int or r['game_state'] not in (0, 1, 2)
            or type(r['winner_team']) is not int or not -1 <= r['winner_team'] < 64
            or (r['winner_team'] == -1) != (r['victory'] is None)
            or r['victory'] is not None and (not isinstance(r['victory'], str)
                or not re.fullmatch('VICTORY_[A-Z0-9_]+', r['victory']))):
        raise Refused('invalid engine terminal reason')
    expected = ('observer' if r['observer'] else 'defeated' if not r['alive'] else
                'victory' if r['winner_team'] == team else 'defeated' if r['winner_team'] >= 0 else 'alive')
    if terminal['state'] != expected:
        raise Refused('terminal state disagrees with engine reason')
    return r['observer'] or not r['alive']


def validate_choices(choices, mandatory, city_ids, *, audit=False, unit_ids=None):
    exact_keys(choices, 'research production policy_branches policies' + (' promotions' if 'promotions' in choices else '') + (' events' if 'events' in choices else '') + (' congress' if 'congress' in choices else '') + (' diplomacy' if 'diplomacy' in choices else ''), 'choices')
    exact_keys(mandatory, 'research production policy blocking_type', 'mandatory')
    if (type(mandatory['research']) is not bool or type(mandatory['policy']) is not bool
            or type(mandatory['blocking_type']) is not int or mandatory['blocking_type'] < -1
            or mandatory['policy'] != (mandatory['blocking_type'] in (0, 11))
            or not isinstance(mandatory['production'], list)
            or any(type(c) is not int or c not in city_ids for c in mandatory['production'])
            or len(set(mandatory['production'])) != len(mandatory['production'])):
        raise Refused('invalid/foreign mandatory choice')
    def candidates(values, prefix):
        if not isinstance(values, list):
            raise Refused('choices must be arrays')
        names, allowed = [], []
        for item in values:
            if audit:
                exact_keys(item, 'type allowed', 'choice getter evidence')
                if type(item['allowed']) is not bool:
                    raise Refused('choice eligibility must be an engine boolean')
                symbol = item['type']
            else:
                symbol = item
            if (not isinstance(symbol, str) or not re.fullmatch(prefix + '[A-Z0-9_]+', symbol)
                    or len(symbol) > 96 or symbol in names):
                raise Refused('invalid/duplicate choice symbol')
            names.append(symbol)
            if not audit or item['allowed']:
                allowed.append(symbol)
        return allowed
    expected = {k: candidates(choices[k], prefix) for k, prefix in (
        ('research', 'TECH_'), ('policy_branches', 'POLICY_BRANCH_'), ('policies', 'POLICY_'))}
    expected['production'] = []
    if not isinstance(choices['production'], list):
        raise Refused('production choices must be an array')
    seen = set()
    for city in choices['production']:
        exact_keys(city, 'city buildings units projects processes', 'city choices')
        if type(city['city']) is not int or city['city'] not in city_ids or city['city'] in seen:
            raise Refused('foreign/duplicate city choices')
        seen.add(city['city'])
        expected['production'].append(dict(city=city['city'], **{k: candidates(city[k], prefix) for k, prefix in (
            ('buildings', 'BUILDING_'), ('units', 'UNIT_'), ('projects', 'PROJECT_'), ('processes', 'PROCESS_'))}))
    if seen != set(city_ids):
        raise Refused('choices omit an own city')
    if 'promotions' in choices:
        expected['promotions'] = []; units = set()
        for row in choices['promotions']:
            exact_keys(row, 'unit promotions', 'promotion choices')
            if type(row['unit']) is not int or row['unit'] < 0 or row['unit'] in units:
                raise Refused('invalid/duplicate promotion unit')
            units.add(row['unit'])
            expected['promotions'].append(dict(unit=row['unit'], promotions=candidates(row['promotions'], 'PROMOTION_')))
        if unit_ids is None or units != unit_ids:
            raise Refused('promotion choices omit or add an own unit')
    if 'diplomacy' in choices:
        dialogs = choices['diplomacy']; expected['diplomacy'] = dialogs
        if not isinstance(dialogs,list) or len(dialogs)>1: raise Refused('invalid diplomacy dialog list')
        for dialog in dialogs:
            exact_keys(dialog,'from state message options','diplomacy')
            if type(dialog['from']) is not int or dialog['from']<0 or type(dialog['state']) is not int or dialog['state'] not in (0,4,12,13,28,30,41) or type(dialog['message']) is not str or not dialog['message']:
                raise Refused('invalid pending diplomacy identity')
            buttons = ([[0,1]] if dialog['state']==41 else [[1,2,3,4]] if dialog['state']==30 else [[1,2]] if dialog['state']==28 else [[1],[1,2]] if dialog['state']==13 else [[0],[0,1,2]] if dialog['state']==4 else [[0]])
            if [o.get('id') for o in dialog['options']] not in buttons: raise Refused('invalid native diplomacy buttons')
            for option in dialog['options']:
                exact_keys(option,'id text_key text','diplomacy option')
                if type(option['id']) is not int or type(option['text_key']) is not str or not option['text_key'].startswith('TXT_KEY_') or type(option['text']) is not str or not option['text']:
                    raise Refused('invalid native diplomacy text')
    if 'congress' in choices:
        expected['congress'] = []
        if not isinstance(choices['congress'], list) or len(choices['congress']) > 1:
            raise Refused('invalid active league list')
        for league in choices['congress']:
            exact_keys(league, 'id remaining can_propose options', 'league')
            if type(league['id']) is not int or league['id'] < 0 or type(league['remaining']) is not int or league['remaining'] < 0 or type(league['can_propose']) is not bool:
                raise Refused('invalid native proposal budget')
            options = []; seen = set()
            for row in league['options']:
                exact_keys(row, 'id choice enact type description choice_text help' + (' allowed' if audit else ''), 'league option')
                if any(type(row[k]) is not int for k in ('id', 'choice')) or type(row['enact']) is not bool or row['id'] < 0 or row['choice'] < -1 or not row['enact'] and row['choice'] != -1:
                    raise Refused('invalid league option identity')
                key = row['enact'], row['id'], row['choice']
                if key in seen or any(type(row[k]) is not str for k in ('type', 'description', 'choice_text', 'help')) or audit and type(row['allowed']) is not bool:
                    raise Refused('invalid/duplicate league option metadata')
                seen.add(key)
                if not audit or row['allowed']: options.append({k:v for k,v in row.items() if k != 'allowed'})
            if not league['can_propose'] and options: raise Refused('league options without native proposal readiness')
            expected['congress'].append(dict(id=league['id'], remaining=league['remaining'], can_propose=league['can_propose'], options=options))
    if 'events' in choices:
        expected['events'] = []; event_ids = set()
        for event in choices['events']:
            exact_keys(event, 'id type description_key description help_key help options' + (' active' if audit else ''), 'event')
            if type(event['id']) is not int or event['id'] < 0 or event['id'] in event_ids or audit and type(event['active']) is not bool:
                raise Refused('invalid/duplicate event identity or activity')
            event_ids.add(event['id']); options = []; option_ids = set()
            for row in [event] + event['options']:
                if row is not event:
                    exact_keys(row, 'id type description_key description help_key help' + (' allowed' if audit else ''), 'event option')
                    if type(row['id']) is not int or row['id'] < 0 or row['id'] in option_ids or audit and type(row['allowed']) is not bool:
                        raise Refused('invalid/duplicate event option identity or legality')
                    option_ids.add(row['id'])
                if type(row['type']) is not str or any(row[k] is not None and type(row[k]) is not str for k in ('description_key', 'description', 'help_key', 'help')):
                    raise Refused('invalid event metadata')
                if row is not event and (not audit or row['allowed']):
                    options.append({k: v for k, v in row.items() if k != 'allowed'})
            if not audit or event['active']:
                expected['events'].append(dict({k: v for k, v in event.items() if k not in ('active', 'options')}, options=options))
    return expected


def validate_own_details(details, snapshot, viewer):
    try:
        check_shape(details, details_shape(details), 'own details')
        validate_citizen_needs(details)
    except ValueError as error:
        raise Refused(str(error)) from error
    if details['version'] != 1 or details['player'] != viewer:
        raise Refused('own details version/player mismatch')
    own = next((p for p in snapshot['players'] if p['id'] == viewer), {'units': [], 'cities': []})
    for kind in ('units', 'cities'):
        if [e['id'] for e in details[kind]] != sorted(e['id'] for e in own[kind]):
            raise Refused('own details contain foreign, missing or duplicate entities')
    for city in details['cities']:
        yields = city['yields']
        if (city['food100'] < 0 or city['growth_threshold'] <= 0 or not yields
                or any(not re.fullmatch('YIELD_[A-Z0-9_]+', y['type']) for y in yields)
                or len({y['type'] for y in yields}) != len(yields)):
            raise Refused('invalid own city food/yields')
    for unit in details['units']:
        mission = unit['mission']
        if unit['activity'] < -1 or mission and (mission['type'] < 0 or not 0 <= mission['push_turn'] <= snapshot['turn']):
            raise Refused('invalid own unit orders')
        if unit.get('can_continue_mission') and mission is None:
            raise Refused('native mission readiness requires a saved mission')


def validate_plot_symbols(symbols, feature, resource, improvement):
    try:
        check_shape(symbols, PLOT_SYMBOLS, 'visible plot symbols')
    except ValueError as error:
        raise Refused(str(error)) from error
    if not re.fullmatch('TERRAIN_[A-Z0-9_]+', symbols['terrain']):
        raise Refused('invalid terrain symbol')
    for field, identity in (('feature', feature), ('resource', resource), ('improvement', improvement)):
        value = symbols[field]
        if ((identity == -1) != (value is None)
                or value is not None and not re.fullmatch(field.upper() + '_[A-Z0-9_]+', value)):
            raise Refused('plot symbol disagrees with visible type identity')


def validate_observation_audit(audit, snapshot, viewers):
    """Debug-only getter evidence. It is never passed to a player observation consumer."""
    exact_keys(audit, 'version turn plots viewers', 'observation audit')
    if (type(audit['version']) is not int or audit['version'] != 1
            or type(audit['turn']) is not int or audit['turn'] != snapshot['turn']):
        raise Refused('observation audit version/turn mismatch')
    width, height = snapshot['map']['w'], snapshot['map']['h']
    coordinates = [(x, y) for y in range(height) for x in range(width)]
    if not isinstance(audit['plots'], list) or not isinstance(audit['viewers'], list):
        raise Refused('observation audit requires plot/viewer arrays')
    for plot in audit['plots']:
        exact_keys(plot, 'x y plot_type terrain feature resource improvement_pillaged route_pillaged', 'audit plot')
        if (any(type(plot[k]) is not int or plot[k] < (-1 if k in ('feature', 'resource') else 0)
                for k in ('x', 'y', 'plot_type', 'terrain', 'feature', 'resource'))
                or any(type(plot[k]) is not bool for k in ('improvement_pillaged', 'route_pillaged'))):
            raise Refused('invalid audit plot state')
    if [(p['x'], p['y']) for p in audit['plots']] != coordinates:
        raise Refused('observation audit omitted/reordered/duplicated a map plot')
    living = sorted((p['id'], u['id']) for p in snapshot['players'] for u in p['units'])
    for viewer in audit['viewers']:
        extended = 'choices' in viewer
        detailed = 'own_details' in viewer
        rivers = any('river_edges' in p for p in viewer['plots'])
        exact_keys(viewer, 'player team plots units' + (' choices mandatory terminal' if extended else '')
                   + (' own_details' if detailed else ''), 'audit viewer')
        if detailed:
            if not extended:
                raise Refused('own details require v2 audit')
            validate_own_details(viewer['own_details'], snapshot, viewer['player'])
        if any(type(viewer[k]) is not int or not 0 <= viewer[k] < 64 for k in ('player', 'team')):
            raise Refused('invalid audit viewer context')
        if not isinstance(viewer['plots'], list) or not isinstance(viewer['units'], list):
            raise Refused('audit viewer requires plot/unit arrays')
        for plot in viewer['plots']:
            exact_keys(plot, 'x y revealed visible owner improvement route resource' + (' symbols' if detailed else '')
                       + (' river_edges' if rivers else ''), 'audit viewer plot')
            if rivers:
                if not detailed or not plot['visible'] and plot['river_edges'] is not None:
                    raise Refused('river edges require visible v2 plots')
                if plot['visible']:
                    try:
                        check_shape(plot['river_edges'], RIVER_EDGES, 'river edges')
                    except ValueError as error:
                        raise Refused(str(error)) from error
            if (any(type(plot[k]) is not int or plot[k] < (-1 if k in ('owner', 'improvement', 'route', 'resource') else 0)
                    for k in ('x', 'y', 'owner', 'improvement', 'route', 'resource'))
                    or plot['owner'] >= 64 or any(type(plot[k]) is not bool for k in ('revealed', 'visible'))
                    or plot['visible'] and not plot['revealed']):
                raise Refused('invalid audit visibility/cached plot state')
        if [(p['x'], p['y']) for p in viewer['plots']] != coordinates:
            raise Refused('audit viewer omitted/reordered/duplicated a map plot')
        if detailed:
            for plot, raw in zip(viewer['plots'], audit['plots']):
                if plot['visible']:
                    validate_plot_symbols(plot['symbols'], raw['feature'], plot['resource'], plot['improvement'])
                elif plot['symbols'] is not None:
                    raise Refused('symbolic plot data under fog')
        for unit in viewer['units']:
            exact_keys(unit, 'player id invisible', 'audit unit')
            if (type(unit['player']) is not int or not 0 <= unit['player'] < 64
                    or type(unit['id']) is not int or unit['id'] < 0 or type(unit['invisible']) is not bool):
                raise Refused('invalid audit unit visibility')
        if [(u['player'], u['id']) for u in viewer['units']] != living:
            raise Refused('audit unit roster differs from living debug units')
        if extended:
            validate_terminal(viewer['terminal'], viewer['team'])
            own = [p for p in snapshot['players'] if p['id'] == viewer['player']]
            if not own and (viewer['terminal']['state'] != 'observer' or viewer['terminal']['reason']['alive']):
                raise Refused('only a never-alive observer may be absent from private player history')
            validate_choices(viewer['choices'], viewer['mandatory'], {c['id'] for p in own for c in p['cities']}, audit=True, unit_ids={u['id'] for p in own for u in p['units']})
    if [v['player'] for v in audit['viewers']] != viewers:
        raise Refused('audit viewers differ from requested ordered players')
    return audit


def validate_observation(value, snapshot, audit, viewer, promotion_types):
    """Strict player DTO plus separate debug cross-checks; no foreign private fields are allowed."""
    extended = value.get('version') == 2
    detailed = 'details' in value.get('own', {})
    exact_keys(value, 'version turn viewer map own contacts plots visible_units visible_cities'
               + (' choices mandatory terminal' if extended else ''), 'player observation')
    exact_keys(value['viewer'], 'player team can_issue_commands', 'observation viewer')
    exact_keys(value['map'], 'width height', 'observation map')
    exact_keys(value['own'], 'units cities economy' + (' details' if detailed else ''), 'observation own')
    if detailed and not extended:
        raise Refused('own details require v2')
    if (type(value['version']) is not int or value['version'] not in (1, 2)
            or type(value['turn']) is not int or value['turn'] != snapshot['turn']
            or any(type(value['viewer'][k]) is not int for k in ('player', 'team'))
            or type(value['viewer']['can_issue_commands']) is not bool
            or any(type(value['map'][k]) is not int or value['map'][k] <= 0 for k in ('width', 'height'))
            or value['map'] != dict(width=snapshot['map']['w'], height=snapshot['map']['h'])):
        raise Refused('invalid observation version/context/map')
    for values in (value['own']['units'], value['own']['cities'], value['contacts'], value['plots'],
                   value['visible_units'], value['visible_cities']):
        if not isinstance(values, list):
            raise Refused('observation entities must be explicit arrays')
    diagnostic = snapshot['diagnostics']
    if diagnostic.get('debug_mode') is not False:
        raise Refused('observation requires a non-debug game')
    players = {p['id']: p for p in snapshot['players']}
    ai = {p['id']: p for p in diagnostic['ai']['players']}
    facts = next(v for v in audit['viewers'] if v['player'] == viewer)
    if detailed != ('own_details' in facts):
        raise Refused('own details missing from observation or audit')
    if detailed:
        validate_own_details(value['own']['details'], snapshot, viewer)
        if value['own']['details'] != facts['own_details']:
            raise Refused('own display details disagree with engine getters')
    own = players.get(viewer)
    if own is None:
        # Closed setup slots are observers and never enter the IsEverAlive debug roster.
        if (not extended or value['terminal']['state'] != 'observer' or value['terminal']['reason']['alive']
                or viewer in ai or value['own']['units'] or value['own']['cities']):
            raise Refused('absent private viewer must be an empty never-alive observer')
        team, observer, can_issue = facts['team'], True, False
        own_units, own_cities = [], []
    else:
        team = ai[viewer]['team']
        observer = any(p['team'] == team and p['observer'] for p in ai.values())
        own_units, own_cities = own['units'], own['cities']
        can_issue = own['alive'] and own['human'] and own['turn_active'] and snapshot['active_player'] == viewer
    if observer and not extended:
        raise Refused('observation viewer team includes an observer')
    if own is not None and own['alive'] is not True and not extended:
        raise Refused('observation viewer is not alive')
    restricted = False
    if extended:
        restricted = validate_terminal(value['terminal'], team)
        can_issue = can_issue and value['terminal']['state'] == 'alive'
        reason = value['terminal']['reason']
        if ((own is not None and reason['alive'] != own['alive']) or reason['observer'] != observer
                or reason['game_state'] != snapshot['game_state']):
            raise Refused('terminal reason disagrees with private engine evidence')
    if value['viewer'] != dict(player=viewer, team=team, can_issue_commands=can_issue):
        raise Refused('observation viewer or command capability disagrees with actual player')
    if facts['team'] != team:
        raise Refused('audit viewer team disagrees with debug player')
    if extended and value['terminal'] != facts['terminal']:
        raise Refused('terminal reason disagrees with engine getters')
    teams = {t['id']: t for t in diagnostic['teams']}
    observer_teams = {p['team'] for p in ai.values() if p['observer']}
    contacts = [dict(player=p, team=a['team'], at_war=teams[team]['at_war'][a['team']])
                for p, a in sorted(ai.items()) if not restricted and p != viewer and a['team'] not in observer_teams
                and teams[team]['met'][a['team']]]
    for contact in value['contacts']:
        exact_keys(contact, 'player team at_war', 'observation contact')
        if any(type(contact[k]) is not int for k in ('player', 'team')) or type(contact['at_war']) is not bool:
            raise Refused('invalid contact identity/war state')
    if value['contacts'] != contacts:
        raise Refused('observation contacts leak or omit actual met players')
    known = {c['player'] for c in contacts} | {viewer, -1}
    combat = {(u['player'], u['id']): u for u in validate_combat(snapshot)['units']}
    health = {(c['player'], c['id']): c for c in validate_city_health(snapshot)['cities']}
    for own_flag, kind, entries in ((True, 'unit', value['own']['units']), (False, 'unit', value['visible_units']),
                                   (True, 'city', value['own']['cities']), (False, 'city', value['visible_cities'])):
        fields = ('id type x y damage max_hp' + (' moves experience100 level promotion_ready promotions' if own_flag else ' owner')
                  if kind == 'unit' else 'id x y name pop damage max_hp' + ('' if own_flag else ' owner'))
        for entity in entries:
            exact_keys(entity, fields, 'observation ' + kind)
            numbers = ['id', 'x', 'y', 'damage', 'max_hp'] + (['moves', 'experience100', 'level'] if own_flag and kind == 'unit' else [])
            if (any(type(entity[k]) is not int or entity[k] < 0 for k in numbers)
                    or entity['max_hp'] <= 0 or entity['damage'] >= entity['max_hp']
                    or not 0 <= entity['x'] < value['map']['width'] or not 0 <= entity['y'] < value['map']['height']
                    or not own_flag and entity['owner'] is not None
                    and (type(entity['owner']) is not int or not 0 <= entity['owner'] < 64)):
                raise Refused('invalid observation entity identity/coordinates/HP')
            if kind == 'city':
                if not isinstance(entity['name'], str) or not entity['name'] or type(entity['pop']) is not int or entity['pop'] <= 0:
                    raise Refused('invalid observation city name/population')
            elif not isinstance(entity['type'], str) or not re.fullmatch(r'UNIT_[A-Z0-9_]+', entity['type']):
                raise Refused('invalid observation unit type')
            elif own_flag:
                if (entity['level'] < 1 or type(entity['promotion_ready']) is not bool
                        or not isinstance(entity['promotions'], list)
                        or any(not isinstance(p, str) or not re.fullmatch(r'PROMOTION_[A-Z0-9_]+', p) for p in entity['promotions'])
                        or len(set(entity['promotions'])) != len(entity['promotions'])):
                    raise Refused('invalid own unit promotions/level/readiness')
    expected_units, expected_cities = [], []
    for unit in sorted(own_units, key=lambda u: u['id']):
        extra = combat[(viewer, unit['id'])]
        expected_units.append(dict(unit, **{k: extra[k] for k in ('max_hp', 'experience100', 'level', 'promotion_ready')},
                                   promotions=[promotion_types[p] for p in extra['promotions']]))
    for city in sorted(own_cities, key=lambda c: c['id']):
        hp = health[(viewer, city['id'])]
        expected_cities.append(dict(city, damage=hp['damage'], max_hp=hp['max_hp']))
    if value['own']['units'] != expected_units or value['own']['cities'] != expected_cities:
        raise Refused('own observation roster/state differs from debug evidence')
    economy = value['own']['economy']
    validate_economy({'diagnostics': {'economy': economy, 'coverage': {'missing': {}}}}, require_policies=True)
    if len(economy['players']) != 1 or economy['players'][0]['id'] != viewer:
        raise Refused('observation economy must contain exactly the viewer')
    economic = economy['players'][0]
    if ((viewer in ai and economic['research']['id'] != ai[viewer]['current_research'])
            or [(c['id'], c['x'], c['y']) for c in economic['cities']]
            != [(c['id'], c['x'], c['y']) for c in expected_cities]):
        raise Refused('own economy research/city identities disagree with debug evidence')
    debug_economy = next((p for p in diagnostic['economy']['players'] if p['id'] == viewer), None)
    if debug_economy is not None and economic != debug_economy:
        raise Refused('own economy disagrees with the separately recorded debug economy')
    if extended:
        city_ids = {c['id'] for c in own_cities}
        validate_choices(value['choices'], value['mandatory'], city_ids, unit_ids={u['id'] for u in value['own']['units']})
        expected = validate_choices(facts['choices'], facts['mandatory'], city_ids, audit=True, unit_ids={u['id'] for u in value['own']['units']})
        if (value['choices'] != expected or value['mandatory'] != facts['mandatory']
                or value['mandatory']['blocking_type'] != economic['blocking_type']):
            raise Refused('choices/mandatory disagree with viewer engine getters')
    for plot in value['plots']:
        exact_keys(plot, 'x y visible owner improvement route current', 'observation plot')
        if (any(type(plot[k]) is not int or plot[k] < (-1 if k in ('improvement', 'route') else 0)
                for k in ('x', 'y', 'improvement', 'route')) or type(plot['visible']) is not bool
                or plot['owner'] is not None and (type(plot['owner']) is not int or not -1 <= plot['owner'] < 64)):
            raise Refused('invalid observed plot state')
        if plot['current'] is not None:
            exact_keys(plot['current'], 'plot_type terrain feature resource improvement_pillaged route_pillaged'
                       + (' symbols' if detailed else '')
                       + (' river_edges' if any('river_edges' in p for p in facts['plots']) else ''), 'visible plot current state')
            if detailed:
                validate_plot_symbols(plot['current']['symbols'], plot['current']['feature'], plot['current']['resource'], plot['improvement'])
            if (any(type(plot['current'][k]) is not int for k in ('plot_type', 'terrain', 'feature', 'resource'))
                    or any(type(plot['current'][k]) is not bool for k in ('improvement_pillaged', 'route_pillaged'))):
                raise Refused('invalid visible plot current fields')
    expected_plots = []
    for raw, cached in zip(audit['plots'], facts['plots']):
        if restricted or not cached['revealed']:
            continue
        current = {k: raw[k] for k in ('plot_type', 'terrain', 'feature', 'resource', 'improvement_pillaged', 'route_pillaged')}
        current['resource'] = cached['resource']
        if detailed:
            current['symbols'] = cached['symbols']
        if 'river_edges' in cached:
            current['river_edges'] = cached['river_edges']
        expected_plots.append(dict(x=raw['x'], y=raw['y'], visible=cached['visible'],
            owner=cached['owner'] if cached['owner'] in known else None, improvement=cached['improvement'], route=cached['route'],
            current=current if cached['visible'] else None))
    if value['plots'] != expected_plots:
        raise Refused('observation revealed/visible/cached plots disagree with independent audit getters')
    visible = {(p['x'], p['y']) for p in facts['plots'] if p['visible']}
    invisible = {(u['player'], u['id']) for u in facts['units'] if u['invisible']}
    expected_units, expected_cities = [], []
    for player, root in sorted(players.items()):
        if player == viewer or restricted:
            continue
        owner = player if player in known else None
        for unit in sorted(root['units'], key=lambda u: u['id']):
            if (unit['x'], unit['y']) in visible and (player, unit['id']) not in invisible:
                expected_units.append(dict(owner=owner, **{k: unit[k] for k in ('id', 'type', 'x', 'y', 'damage')},
                                           max_hp=combat[(player, unit['id'])]['max_hp']))
        for city in sorted(root['cities'], key=lambda c: c['id']):
            if (city['x'], city['y']) in visible:
                hp = health[(player, city['id'])]
                expected_cities.append(dict(city, owner=owner, damage=hp['damage'], max_hp=hp['max_hp']))
    if value['visible_units'] != expected_units or value['visible_cities'] != expected_cities:
        raise Refused('foreign observation roster leaks hidden/invisible objects or omits visible objects')


def check_observation_run(run_dir, viewers, actions=None):
    """Require one strict player view per saved boundary, with named/ack equality."""
    try:
        directory = pathlib.Path(run_dir)
        names = sorted(p.name for p in directory.glob('snap_*.json'))
        if not names:
            raise Refused('no snapshots for player observations')
        expected = {observation_name(name, player) for name in names for player in viewers}
        if {p.name for p in directory.glob('obs_*.json')} != expected:
            raise Refused('missing or unexpected player observation file')
        if {p.name for p in directory.glob('observation_audit_*.json')} != {f'observation_audit_{name[5:]}' for name in names}:
            raise Refused('missing or unexpected observation audit file')
        with closing(sqlite3.connect((directory / 'gameplay.db').resolve().as_uri() + '?mode=ro', uri=True)) as db:
            promotions = dict(db.execute('SELECT ID, Type FROM UnitPromotions'))
        observations = {}
        for name in names:
            snapshot = snapdiff.load(directory / name)
            with open(directory / f'observation_audit_{name[5:]}', encoding='utf-8') as f:
                audit = validate_observation_audit(json.load(f, object_pairs_hook=unique_object), snapshot, viewers)
            for viewer in viewers:
                with open(directory / observation_name(name, viewer), encoding='utf-8') as f:
                    value = json.load(f, object_pairs_hook=unique_object)
                validate_observation(value, snapshot, audit, viewer, promotions)
                observations[(name, viewer)] = value
        for action in actions or []:
            step = f'snap_step_{action["seq"]}.json'
            if action['type'] == 'checkpoint' and step in names:
                named = f'snap_{action["params"]["name"]}.json'
                for viewer in viewers:
                    if observations[(step, viewer)] != observations[(named, viewer)]:
                        raise Refused('named player observation differs from its checkpoint acknowledgment')
        return []
    except (OSError, ValueError, Refused, KeyError, TypeError, StopIteration, sqlite3.Error) as error:
        return [f'player observations: {error}']


def compare_observations(run_dirs, viewers, first_diffs=None, *, snapshot_files=None):
    names = snapshot_files if snapshot_files is not None else {p.name for d in run_dirs for p in pathlib.Path(d).glob('snap_*.json')}
    expected = {observation_name(name, viewer) for name in names for viewer in viewers}
    return compare_snapshots(run_dirs, expected, first_diffs, expected_only=True)[1]


def prepare_experiment(a):
    a.experiment_data, a.pins = None, None
    if a.state_hash_every != 1 and (a.experiment or a.session_client or a.observe_players):
        raise Refused('sparse state hashes require --scenario without session/player observations')
    if a.session_client and not a.experiment:
        raise Refused('--session-client requires --experiment')
    if not a.experiment:
        if a.observe_players and a.scenario != 'new' and not (a.scenario == 'load' and a.observation_version == 2):
            raise Refused('--observe-players requires a new game or load with explicit version 2')
        a.repeat = 1 if a.repeat is None else a.repeat
        return
    exp = read_experiment(a.experiment)
    if a.observe_players and exp['mode'] != 'new' and not (exp['mode'] == 'load' and a.observation_version == 2):
        raise Refused('--observe-players requires a new game or load with explicit version 2')
    if a.diagnostics == 'final':
        raise Refused('--experiment requires its checkpoints; use --scenario for final-only observation controls')
    if a.turns is not None or a.command is not None or a.seed is not None or a.inject is not None:
        raise Refused('--experiment owns turns, command, seed and injection; do not override them')
    if a.repeat is not None and a.repeat != exp['repeat']:
        raise Refused('--experiment requires exactly three repetitions')
    a.experiment_data, a.scenario, a.repeat, a.seed = exp, exp['mode'], exp['repeat'], exp['seed']
    try:
        a.pins = pins.read(a.experiment)                # None: no reviewed run pinned yet (status NOT_CHECKED)
    except (OSError, ValueError) as e:
        raise Refused(str(e)) from e
    kind = exp['fixture']['kind']
    if getattr(a, 'map' if kind == 'save' else 'save') is not None:
        raise Refused('fixture override does not match experiment mode')
    path = getattr(a, kind) or os.path.join(os.path.dirname(os.path.abspath(a.experiment)), exp['fixture']['path'])
    setattr(a, kind, os.path.abspath(path))
    inputs = [(kind, path, exp['fixture']['sha256']), ('dll', a.dll, exp['environment']['dll_sha256']), ('db', a.db_source, exp['environment']['db_sha256'])]
    if 'text_sha256' in exp['environment']:
        inputs.append(('text', a.text_source, exp['environment']['text_sha256']))
    mods = getattr(a, 'mods', None)
    if bool(mods) != ('mods_sha256' in exp['environment']):
        raise Refused('--mods and experiment environment.mods_sha256 must be supplied together')
    if mods:
        inputs.append(('mods', mods, exp['environment']['mods_sha256']))
    for label, path, expected in inputs:
        if not os.path.isfile(path) or sha256(path) != expected:
            raise Refused(f'{label}: input SHA256 does not match experiment ({expected})')


def check_experiment_run(run_dir, exp):
    """Execution evidence is independent from reference conformance and repeatability."""
    problems = []
    try:
        with open(os.path.join(run_dir, 'commands.jsonl'), encoding='utf-8') as f:
            lines = list(f)
        if any(not line.endswith('\n') for line in lines):
            raise Refused('truncated command journal entry')
        journal = [json.loads(line, object_pairs_hook=unique_object) for line in lines]
        expected = []
        checkpoint = 'initial'
        for action in exp['actions']:
            if action['type'] == 'checkpoint':
                checkpoint = action['params']['name']
            if action['type'] in ('production', 'train'):
                before = snapdiff.load(os.path.join(run_dir, f'snap_{checkpoint}.json'))
                city = production_city(before, action)
                economic_city = snapdiff.get_path(before, f'diagnostics.economy.players[id={action["player"]}].cities[id={city}]')
                if not isinstance(economic_city, dict) or any(type(economic_city.get(k)) is not int or economic_city[k] != v
                        for k, v in dict(owner=action['player'], x=action['params']['x'], y=action['params']['y']).items()):
                    raise Refused(f'{action["type"]}: prior checkpoint economy city ownership/coordinates do not match')
                action = dict(action, params=dict(action['params'], city=city))
            expected.append(action)
        diff = snapdiff.first_diff(expected, journal)
        if diff:
            problems.append('command journal: ' + snapdiff.describe(diff))
    except (OSError, ValueError, Refused) as e:
        problems.append(f'command journal: {e}')
    for name in snapshot_names(exp['actions']):
        try:
            snap = snapdiff.load(os.path.join(run_dir, name))
            if type(snap.get('version')) is not int or snap['version'] != 2:
                problems.append(f'{name}: snapshot version 2 required')
        except (OSError, ValueError, AttributeError) as e:
            problems.append(f'{name}: {e}')
    return problems


def read_session_result(run_dir, observe_players=None):
    """Keep the host's outcome separate from its supervising client's exit code."""
    try:
        with open(os.path.join(run_dir, 'session_result.json'), encoding='utf-8') as f:
            result = json.load(f, object_pairs_hook=unique_object)
        observation_fields = ' observation_mode observe_players' if 'observation_mode' in result or 'observe_players' in result else ''
        exact_keys(result, 'version status error host_exit_code host_pid' + observation_fields, 'session_result.json')
        if observation_fields:
            viewers = result['observe_players']
            if (not isinstance(viewers, list) or any(type(p) is not int or not 0 <= p < 64 for p in viewers)
                    or len(viewers) != len(set(viewers))
                    or result['observation_mode'] != ('player_v1' if viewers else 'debug_control')):
                raise Refused('session_result.json: invalid observation mode/viewers')
        if (observe_players and not observation_fields
                or observation_fields and observe_players is not None and result['observe_players'] != observe_players):
            raise Refused('session_result.json: requested player observations were not used')
        if (type(result['version']) is not int or result['version'] != 1
                or result['status'] not in ('pass', 'fail')
                or (result['error'] is not None and not isinstance(result['error'], str))
                or (result['status'] == 'pass') != (result['error'] is None)
                or any(result[k] is not None and type(result[k]) is not int for k in ('host_exit_code', 'host_pid'))
                or (result['host_pid'] is not None and result['host_pid'] <= 0)):
            raise Refused('session_result.json: invalid field value')
        return result, []
    except (OSError, ValueError, Refused) as e:
        return {}, [f'session result: {e}']


def check_session_run(run_dir, actions, host_pid):
    """A passing session must acknowledge every exact request with a saved, matching state."""
    try:
        with open(os.path.join(run_dir, 'protocol.jsonl'), encoding='utf-8') as f:
            lines = f.readlines()
        if any(not line.endswith('\n') for line in lines):
            raise Refused('protocol.jsonl: truncated entry')
        entries = [json.loads(line, object_pairs_hook=unique_object) for line in lines]
        requests = ['1 ' + line for line in action_text(actions).splitlines()] + [f'1 {len(actions) + 1} close']
        if len(entries) != 1 + 2 * len(requests):
            raise Refused('protocol.jsonl: incomplete or extra request/response entries')
        phase, snapshot = 'initial', None
        for index, entry in enumerate(entries):
            exact_keys(entry, 'direction line', f'protocol entry {index}')
            if not isinstance(entry['line'], str):
                raise Refused(f'protocol entry {index}: line must be text')
            if index % 2:
                action_index = index // 2
                request = requests[action_index]
                if action_index < len(actions) and actions[action_index]['type'] in ('production', 'train'):
                    action = dict(actions[action_index], unit=production_city(snapshot, actions[action_index]))
                    request = '1 ' + action_text([action]).strip()
                if entry != {'direction': 'request', 'line': request}:
                    raise Refused(f'protocol entry {index}: request differs from actions')
                continue
            if entry['direction'] != 'response':
                raise Refused(f'protocol entry {index}: expected response')
            response = json.loads(entry['line'], object_pairs_hook=unique_object)
            exact_keys(response, 'version id status pid turn active_player phase snapshot error', f'response {index // 2}')
            seq = index // 2
            status = 'ready' if seq == 0 else 'closed' if seq == len(requests) else 'ok'
            name = 'snap_initial.json' if seq == 0 else 'snap_final.json' if status == 'closed' else f'snap_step_{seq}.json'
            if 0 < seq <= len(actions) and actions[seq - 1]['phase'] == 'human_active':
                phase = 'human_active'
            if (any(type(response[k]) is not int for k in ('version', 'id', 'pid', 'turn', 'active_player'))
                    or response['version'] != 1 or response['id'] != seq or response['status'] != status
                    or response['pid'] != host_pid or response['snapshot'] != name
                    or response['phase'] != phase or response['error'] is not None):
                raise Refused(f'response {seq}: invalid acknowledgment/metadata')
            if 0 < seq <= len(actions):
                action = actions[seq - 1]
                if (response['turn'] != action['turn'] + (action['type'] == 'end_turn')
                        or action['phase'] == 'human_active' and response['active_player'] != action['player']):
                    raise Refused(f'response {seq}: state does not match accepted action')
            snapshot = snapdiff.load(os.path.join(run_dir, name))
            if (not isinstance(snapshot, dict) or type(snapshot.get('version')) is not int or snapshot['version'] != 2
                    or any(type(snapshot.get(k)) is not int or snapshot[k] != response[k] for k in ('turn', 'active_player'))):
                raise Refused(f'response {seq}: metadata differs from snapshot {name}')
            if 0 < seq <= len(actions) and actions[seq - 1]['type'] == 'checkpoint':
                named = f'snap_{actions[seq - 1]["params"]["name"]}.json'
                difference = snapdiff.first_diff(snapshot, snapdiff.load(os.path.join(run_dir, named)))
                if difference:
                    raise Refused(f'response {seq}: checkpoint {named} differs from acknowledgment: ' + snapdiff.describe(difference))
        return []
    except (OSError, ValueError, Refused) as e:
        return [f'session protocol: {e}']


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def file_info(path):
    path = os.fspath(path)
    if not os.path.isfile(path):
        return {'path': path, 'missing': True}
    st = os.stat(path)
    return {'path': path, 'sha256': sha256(path), 'size': st.st_size,
            'mtime_utc': datetime.datetime.fromtimestamp(st.st_mtime, datetime.timezone.utc).isoformat()}


def check_db(src):
    if not os.path.isfile(src):
        raise Refused(f'database {src} does not exist')
    for side in ('-wal', '-journal'):
        if os.path.exists(src + side):
            raise Refused(f'{src}{side} exists: the database is open or was not closed cleanly; copy it again with the game closed')


def sqlite_copy(src, dst):
    """Consistent copy through SQLite's backup API; refuses a source that may be open or mid-transaction."""
    check_db(src)
    try:
        with closing(sqlite3.connect(pathlib.Path(src).resolve().as_uri() + '?mode=ro', uri=True)) as a, closing(sqlite3.connect(dst)) as b:
            a.backup(b)
    except sqlite3.DatabaseError as e:
        raise Refused(f'{src}: {e}')


def git_state():
    def git(*args):
        r = subprocess.run(['git', '-C', ROOT, *args], capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else None
    status = git('status', '--porcelain')
    return {'head': git('rev-parse', 'HEAD'), 'dirty': None if status is None else bool(status)}


def build_defines():
    """DEFINES from host/build.py, read without running it."""
    for node in ast.parse(pathlib.Path(ROOT, 'host', 'build.py').read_text(encoding='utf-8')).body:
        if isinstance(node, ast.Assign) and any(getattr(t, 'id', None) == 'DEFINES' for t in node.targets):
            return ast.literal_eval(node.value)


def is_fake(host):
    return os.path.basename(host) == 'fake_host.py'


def make_run_dir(base, name):
    path, k = os.path.join(base, name), 1
    if len(path) + 3 > MAX_RUN_DIR:
        raise Refused(f'run directory path is {len(path)} characters; the host needs it under {MAX_RUN_DIR} (use a shorter --runs-dir)')
    while True:
        try:
            os.makedirs(path)
            return path
        except FileExistsError:                         # same second, same scenario: <name>.2, <name>.3, ...
            k += 1
            path = os.path.join(base, f'{name}.{k}')


def kill_tree(proc):
    """Kills the process tree this runner started, by PID - never by name."""
    subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], capture_output=True)
    try:
        proc.wait(timeout=30)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()


def prepare_run(a, n, stamp, git, defines, *, interactive=False):
    """Private inputs and provenance shared by fixed scenarios and the B1 interactive caller."""
    exp = a.experiment_data
    run_dir = make_run_dir(a.runs_dir, f'{stamp}-{exp["name"] if exp else a.scenario}-{n}')
    db, text = os.path.join(run_dir, 'gameplay.db'), os.path.join(run_dir, 'localization.db')
    sqlite_copy(a.db_source, db)
    sqlite_copy(a.text_source, text)
    host = os.path.abspath(a.host)
    cmd = ([sys.executable, host] if host.endswith('.py') else [host]) + \
          ['--mode', a.scenario, '--out', run_dir, '--dll', a.dll, '--db', db, '--text', text]
    inputs = {'dll': file_info(a.dll), 'db': {'source': file_info(a.db_source), 'copy': file_info(db)},
              'text': {'source': file_info(a.text_source), 'copy': file_info(text)}}
    inputs['game'] = {n: file_info(os.path.join(a.game, n)) for n in         # the game's own libraries the host loads (read-only, for the record)
                      ('CvGameDatabaseWin32Final Release.dll', 'CvLocalizationWin32Final Release.dll', 'lua51_Win32.dll', 'zlib1.dll', os.path.join('Locale', 'icudt44l.dat'))}
    cmd += ['--game', a.game]
    for key in ('save', 'map', 'mods'):
        src = getattr(a, key, None)
        if src is None:
            continue
        src = os.path.abspath(src)
        dst = src                                       # a missing fixture goes through as is: the host must say exit 3
        if os.path.isfile(src):
            # Keep a loaded checkpoint separate from the next save written by the client.
            dst = os.path.join(run_dir, ('input-' if key == 'save' else '') + os.path.basename(src))
            shutil.copy2(src, dst)
        cmd += [f'--{key}', dst]
        inputs[key] = {'source': file_info(src), 'copy': file_info(dst)}
    for key in ('turns', 'command', 'inject', 'seed', 'post_load', 'diagnostics'):
        if getattr(a, key) is not None:
            cmd += ['--' + key.replace('_', '-'), str(getattr(a, key))]
    if a.state_hash_every != 1:
        cmd += ['--state-hash-every', str(a.state_hash_every)]
    if a.observe_players:
        cmd += ['--observe-players', ','.join(map(str, a.observe_players))]
    if a.observation_version is not None:
        cmd += ['--observation-version', str(a.observation_version)]
    references = {}
    if exp:
        cmd += ['--intro-greeting', exp.get('intro_greeting', 'reject')]
        with open(os.path.join(run_dir, 'experiment.json'), 'w', encoding='utf-8') as f:
            json.dump(exp, f, indent=2)
        if not interactive:
            actions = os.path.join(run_dir, 'actions.txt')
            pathlib.Path(actions).write_text(action_text(exp['actions']), encoding='ascii')
            cmd += ['--actions', actions] if not a.session_client else []
            inputs['actions'] = file_info(actions)
        cmd += ['--command', 'none']
        inputs['experiment'] = file_info(os.path.abspath(a.experiment))
        if a.reference_dir:
            os.mkdir(os.path.join(run_dir, 'reference'))
            for checkpoint in exp['conformance']['checkpoints']:
                name = f'snap_{checkpoint}.json'
                src, dst = os.path.join(a.reference_dir, name), os.path.join(run_dir, 'reference', name)
                if os.path.isfile(src):
                    shutil.copy2(src, dst)
                references[checkpoint] = {'source': file_info(src), 'copy': file_info(dst)}
    if a.reference_trace:
        src = os.path.abspath(a.reference_trace)
        dst = os.path.join(run_dir, 'reference_trace.log')
        if os.path.isfile(src):
            shutil.copy2(src, dst)
        references['trace'] = {'source': file_info(src), 'copy': file_info(dst)}
    if a.session_client:
        cmd = [a.session_client, 'session', '--host', host] + (['--interactive'] if interactive else ['--actions', actions]) + ['--out', run_dir,
               '--timeout-ms', str(max(1, int(a.timeout * 1000))), '--'] + cmd[2 if host.endswith('.py') else 1:]
    started = datetime.datetime.now(datetime.timezone.utc)
    manifest = {'scenario': a.scenario, 'repetition': n, 'repeat': a.repeat, 'started_utc': started.isoformat(),
                'timeout_s': a.timeout, 'command_line': cmd, 'runner_argv': a.argv, 'git': git,
                'host': dict(file_info(host), fake=is_fake(host), build_defines=None if is_fake(host) else defines),
                'inputs': inputs, 'references': references,
                'observation_mode': 'player_v1' if a.observe_players else 'debug_control',
                'observe_players': a.observe_players,
                'symbols': {'host': file_info(os.path.splitext(host)[0] + '.pdb'),
                            'dll': file_info(os.path.splitext(a.dll)[0] + '.pdb')},
                'environment': {k: os.environ.get(k) for k in ('CIV5_P15_TRACE', 'CIV5_STATE_DUMP')}}
    if a.session_client:
        manifest.update(transport='session-stdio-v1', session_client=file_info(a.session_client))
    with open(os.path.join(run_dir, 'manifest.json'), 'w', encoding='utf-8') as f:
        json.dump(manifest, f, indent=1)
    return run_dir, cmd


def run_once(a, n, stamp, git, defines):
    exp, host = a.experiment_data, os.path.abspath(a.host)
    run_dir, cmd = prepare_run(a, n, stamp, git, defines)

    timed_out = False
    with open(os.path.join(run_dir, 'host.log'), 'wb') as log:
        t0 = time.monotonic()
        proc = subprocess.Popen(cmd, cwd=run_dir, stdout=subprocess.DEVNULL if a.session_client else log,
                                stderr=log if a.session_client else subprocess.STDOUT, stdin=subprocess.DEVNULL)
        try:
            code = proc.wait(timeout=a.timeout + (5 if a.session_client else 0))
        except subprocess.TimeoutExpired:
            timed_out = True
            kill_tree(proc)
            code = proc.returncode
        except BaseException:                           # Ctrl+C: never leave the host behind
            kill_tree(proc)
            raise
        wall = time.monotonic() - t0

    client_code, host_pid, session, session_problems = code, proc.pid, {}, []
    if a.session_client:
        session, session_problems = read_session_result(run_dir, a.observe_players)
        code, host_pid = session.get('host_exit_code'), session.get('host_pid')
        timed_out |= (session.get('error') or '').startswith('timeout:')
    result, bad_json = None, None
    try:
        with open(os.path.join(run_dir, 'result.json'), encoding='utf-8') as f:
            result = json.load(f)
    except FileNotFoundError:
        pass
    except ValueError as e:
        bad_json = f'result.json is not valid JSON: {e}'
    if bad_json:
        verdict, why = 'INCONSISTENT', [bad_json]
    else:
        verdict, why = judge(result, code, timed_out, a.scenario, a.turns or 0, a.command, a.inject, run_dir, exp['actions'] if exp else None, a.diagnostics)
    if a.session_client:
        if client_code != 0 or session.get('status') != 'pass':
            session_problems.append(f'session client exit {client_code}: {session.get("error") or "missing successful session result"}')
        if verdict == 'PASS':
            session_problems += check_session_run(run_dir, exp['actions'], host_pid)
            if session_problems:
                verdict = 'INCONSISTENT' if session.get('status') == 'pass' else 'FAIL'
        elif code is None and not timed_out:
            verdict = 'INCONSISTENT'
        why += session_problems
    if exp and verdict == 'PASS':
        why += check_experiment_run(run_dir, exp)
        if why:
            verdict = 'INCONSISTENT'
    if a.observe_players and verdict == 'PASS':
        why += check_observation_run(run_dir, a.observe_players, exp['actions'] if exp else None)
        if why:
            verdict = 'INCONSISTENT'
    err = (result or {}).get('error') or None
    rec = {'verdict': verdict, 'why': why, 'injected': (result or {}).get('injected') or a.inject,
           'stages': {s: v for s, v in ((result or {}).get('stages') or {}).items() if v != 'skipped'},
           'error': f'{err.get("stage")}: {err.get("message")}' if err else None,
           'exit_code': code, 'timed_out': timed_out, 'wall_s': round(wall, 2), 'pid': host_pid,
           'fake_host': is_fake(host), 'run_dir': run_dir}
    if a.session_client:
        rec.update(client_exit_code=client_code, client_pid=proc.pid, session=session)
    with open(os.path.join(run_dir, 'verdict.json'), 'w', encoding='utf-8') as f:
        json.dump(rec, f, indent=1)
    print(line(rec), flush=True)
    return rec


def line(rec):
    head = ('[FAKE HOST] ' if rec['fake_host'] else '') + f'{rec["verdict"]:<12}'
    if rec['injected']:
        head += f' [injected fault: {rec["injected"]}]'
    stages = ' '.join(f'{s}:{v}' for s, v in rec['stages'].items()) or 'no stages'
    error = (rec['error'] or '').splitlines()[0][:140] if rec['error'] else ''
    code = 'killed' if rec['timed_out'] else 'unknown' if rec['exit_code'] is None else (f'0x{rec["exit_code"] & 0xFFFFFFFF:08X}' if rec['exit_code'] not in (0, 2, 3, 4) else rec['exit_code'])
    parts = [head, stages, error and f'error {error}', '; '.join(rec['why']), f'exit={code} {rec["wall_s"]}s', rec['run_dir']]
    return ' | '.join(p for p in parts if p)


def keep_first_diff(first_diffs, run_dir, area, checkpoint, difference, reason=None):
    if first_diffs is not None and run_dir not in first_diffs:
        path, left, right = difference
        first_diffs[run_dir] = dict(area=area, checkpoint=checkpoint, path=path, left=left, right=right)
        if reason:
            first_diffs[run_dir]['reason'] = reason


def compare_snapshots(run_dirs, expected_names=(), first_diffs=None, *, expected_only=False):
    """Compare every snapshot, or explicit names only for batch/session transport comparison."""
    names = sorted(set(expected_names) | (set() if expected_only else {os.path.basename(f) for d in run_dirs for f in glob.glob(os.path.join(d, 'snap_*.json'))}))
    problems = []
    for name in names:
        files = [os.path.join(d, name) for d in run_dirs]
        missing = [f for f in files if not os.path.isfile(f)]
        if missing:
            problems += [f'{name} missing in {os.path.dirname(f)}' for f in missing]
            for f in missing:
                keep_first_diff(first_diffs, os.path.dirname(f), 'snapshot_repeatability', name, ('<file>', snapdiff.MISSING, 'required snapshot'))
            continue
        try:
            current_file = files[0]
            base = snapdiff.load(files[0])
            for f in files[1:]:
                current_file = f
                d = snapdiff.first_diff(base, snapdiff.load(f))
                if d:
                    problems.append(f'{name} run 1 vs {os.path.basename(os.path.dirname(f))}: {snapdiff.describe(d)}')
                    for directory in (run_dirs[0], os.path.dirname(f)):
                        keep_first_diff(first_diffs, directory, 'snapshot_repeatability', name, d)
        except (OSError, ValueError) as e:
            problems.append(f'{name}: {e}')
            keep_first_diff(first_diffs, os.path.dirname(current_file), 'snapshot_repeatability', name, ('<file>', 'invalid snapshot', 'valid snapshot'), str(e))
    return names, problems


def compare_combat_journals(run_dirs, first_diffs=None):
    """Compare every callback journal (combat, city damage, greeting) across runs, including earlier AI events."""
    problems = []
    for name in pins.JOURNALS:
        if not any(os.path.isfile(os.path.join(d, name)) for d in run_dirs):
            continue
        base = None
        for directory in run_dirs:
            try:
                events = pins.read_journal(os.path.join(directory, name))
                if base is None:
                    base = events
                else:
                    difference = snapdiff.first_diff(base, events)
                    if difference:
                        problems.append(f'{name} run 1 vs {os.path.basename(directory)}: ' + snapdiff.describe(difference))
                        for path in (run_dirs[0], directory):
                            keep_first_diff(first_diffs, path, 'combat_repeatability', name, difference)
            except (OSError, ValueError, Refused) as error:
                problems.append(f'{name} in {directory}: {error}')
                keep_first_diff(first_diffs, directory, 'combat_repeatability', name,
                                ('<file>', 'missing or invalid journal', 'complete ordered journal'), str(error))
    return problems


def assess(a, records, repeat_problems, first_diffs=None):
    """Persist the four independent claims; execution PASS never implies conformance."""
    exp = a.experiment_data
    first_diffs = {} if first_diffs is None else first_diffs
    conformance_problems, coverage, trace_problems = [], [], []
    snapshot_checked = bool(exp and (exp['conformance']['required'] or a.reference_dir))
    checked = snapshot_checked or bool(a.reference_trace)
    if exp:
        for rec in records:
            for checkpoint in exp['conformance']['checkpoints']:
                name = f'snap_{checkpoint}.json'
                actual = os.path.join(rec['run_dir'], name)
                reference = os.path.join(rec['run_dir'], 'reference', name)
                try:
                    data = snapdiff.load(actual)
                    coverage.append({'run_dir': rec['run_dir'], 'checkpoint': checkpoint, **data.get('diagnostics', {}).get('coverage', {'observed': [], 'missing': {'diagnostics.coverage': 'snapshot did not report coverage'}})})
                except (OSError, ValueError, AttributeError, TypeError) as e:
                    coverage.append({'run_dir': rec['run_dir'], 'checkpoint': checkpoint, 'observed': [], 'missing': {'snapshot': str(e)}})
                    if snapshot_checked:
                        conformance_problems.append(f'{actual}: {e}')
                        keep_first_diff(first_diffs, rec['run_dir'], 'snapshot_conformance', name, ('<file>', 'missing or invalid snapshot', 'required snapshot'), str(e))
                    continue
                if snapshot_checked:
                    try:
                        ref = snapdiff.load(reference)
                        issues = snapdiff.compare_required(data, ref, exp['conformance']['required_fields'])
                        conformance_problems += [f'{actual}: {p}' for p in issues]
                        if issues:
                            path = issues[0].partition(':')[0]
                            keep_first_diff(first_diffs, rec['run_dir'], 'snapshot_conformance', name,
                                            (path, snapdiff.get_path(data, path), snapdiff.get_path(ref, path)), issues[0])
                    except (OSError, ValueError) as e:
                        conformance_problems.append(f'{reference}: {e}')
                        keep_first_diff(first_diffs, rec['run_dir'], 'snapshot_conformance', name, ('<file>', 'snapshot available', 'missing or invalid reference'), str(e))
    if a.reference_trace:
        traces = []
        for rec in records:
            directory = rec['run_dir']
            actual, reference = os.path.join(directory, 'host.log'), os.path.join(directory, 'reference_trace.log')
            try:
                trace = decision_trace.read_trace(actual)
                traces.append((directory, trace))
            except (OSError, ValueError) as e:
                message = f'{actual}: {e}'
                conformance_problems.append(message)
                trace_problems.append(message)
                keep_first_diff(first_diffs, directory, 'trace_conformance', 'host.log', ('<trace>', 'missing or invalid trace', 'complete ordered trace'), str(e))
                continue
            try:
                difference = decision_trace.first_diff(trace, decision_trace.read_trace(reference))
                if difference:
                    conformance_problems.append(f'{actual}: {snapdiff.describe(difference)}')
                    keep_first_diff(first_diffs, directory, 'trace_conformance', 'host.log', difference)
            except (OSError, ValueError) as e:
                conformance_problems.append(f'{reference}: {e}')
                keep_first_diff(first_diffs, directory, 'trace_conformance', 'host.log', ('<trace>', 'trace available', 'missing or invalid reference'), str(e))
        if traces and a.repeat > 1:
            for directory, trace in traces[1:]:
                difference = decision_trace.first_diff(traces[0][1], trace)
                if difference:
                    trace_problems.append(f'{directory}: {snapdiff.describe(difference)}')
                    for compared in (traces[0][0], directory):
                        keep_first_diff(first_diffs, compared, 'trace_repeatability', 'host.log', difference)
    pin_problems = []
    if a.pins:
        for rec in records:
            pin_problems += [f'{rec["run_dir"]}: {p}' for p in pins.check(rec['run_dir'], exp, a.pins)]
    summary = {
        'execution': {'status': 'PASS' if records and all(r['verdict'] == 'PASS' for r in records) else 'FAIL', 'runs': len(records)},
        'pins': {'status': ('FAIL' if pin_problems else 'PASS') if a.pins else 'NOT_CHECKED',
                 'reviewed_run': a.pins['provenance']['run_dir'] if a.pins else None, 'problems': pin_problems},
        'repeatability': {'status': ('FAIL' if repeat_problems else 'PASS') if a.repeat > 1 and a.scenario != 'init' else 'NOT_CHECKED', 'problems': repeat_problems},
        'trace_repeatability': {'status': ('FAIL' if trace_problems else 'PASS') if a.reference_trace and a.repeat > 1 else 'NOT_CHECKED', 'problems': trace_problems},
        'conformance': {'status': ('FAIL' if conformance_problems else 'PASS') if checked else 'NOT_CHECKED', 'required': bool(a.reference_trace or exp and exp['conformance']['required']), 'problems': conformance_problems},
        'coverage': {'status': 'REPORTED' if coverage else 'NOT_CHECKED', 'snapshots': coverage},
    }
    for rec in records:
        rec.update(summary)
        with open(os.path.join(rec['run_dir'], 'first_diff.json'), 'w', encoding='utf-8') as f:
            json.dump(first_diffs.get(rec['run_dir']), f, indent=1)
        with open(os.path.join(rec['run_dir'], 'verdict.json'), 'w', encoding='utf-8') as f:
            json.dump(rec, f, indent=1)
    print(' | '.join(f'{name}={value["status"]}' for name, value in summary.items()))
    for problem in pin_problems:
        print('PIN DIFF ' + problem)
    for problem in conformance_problems:
        print('CONFORMANCE ' + problem)
    for problem in trace_problems:
        print('TRACE DIFF ' + problem)
    return summary


def parse_observe_players(value):
    if not re.fullmatch(r'(?:0|[1-9][0-9]*)(?:,(?:0|[1-9][0-9]*))*', value):
        raise argparse.ArgumentTypeError('expected ordered comma-separated player IDs')
    players = [int(p) for p in value.split(',')]
    if any(p >= 64 for p in players) or len(set(players)) != len(players):
        raise argparse.ArgumentTypeError('observation players must be unique IDs in 0..63')
    return players


def positive_interval(value):
    try:
        number = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError('expected a positive 32-bit integer')
    if not 1 <= number <= 2147483647:
        raise argparse.ArgumentTypeError('expected a positive 32-bit integer')
    return number


def parse(argv):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument('--scenario', choices=['init', 'load', 'new'])
    source.add_argument('--experiment', help='strict fixed experiment JSON; requires three repetitions')
    p.add_argument('--session-client', help='Rust session executable; requires --experiment')
    p.add_argument('--reference-dir', help='directory with reference snap_<checkpoint>.json files')
    p.add_argument('--reference-trace', help='original game decision log; requires exact ordered trace conformance')
    p.add_argument('--repeat', type=int)
    p.add_argument('--timeout', type=float, default=120, help='seconds per run (default 120)')
    p.add_argument('--save')
    p.add_argument('--map')
    p.add_argument('--mods', help='explicit activated-mod/DLC registry JSON; copied and hashed in run provenance')
    p.add_argument('--turns', type=int)
    p.add_argument('--seed', type=int)
    p.add_argument('--post-load', choices=['water', 'landmasses', 'baseline'], help='landmasses (host default) calls ICvMap1::RecalculateLandmasses after load, matching the original client map block; water is the earlier water-flag-only restore; baseline disables both for regression proof')
    p.add_argument('--diagnostics', choices=['full', 'final'])
    p.add_argument('--state-hash-every', type=positive_interval, default=1,
                   help='serialize every Nth turn plus initial/final; batch only, default 1')
    p.add_argument('--observe-players', type=parse_observe_players, default=[], help='ordered player views, e.g. 0,1; new games or explicit v2 load')
    p.add_argument('--observation-version', type=int, choices=(1, 2))
    p.add_argument('--command', choices=['move', 'none'])
    p.add_argument('--inject', help='host fault injection: assert, dllassert, unsupported, hang, crash, stuckturn')
    for key in ('db_source', 'text_source', 'dll', 'game', 'host', 'runs_dir'):
        p.add_argument('--' + key.replace('_', '-'), dest=key, default=DEFAULTS[key], help=f'default {DEFAULTS[key]}')
    a = p.parse_args(argv)
    a.argv = sys.argv[1:] if argv is None else list(argv)
    a.dll, a.runs_dir = os.path.abspath(a.dll), os.path.abspath(a.runs_dir)
    if a.session_client:
        a.session_client = os.path.abspath(a.session_client)
    return a


def main(argv=None):
    """Returns (exit code, records)."""
    a = parse(argv)
    if os.name == 'nt':     # a crashing host exits with its code instead of waiting on a Windows error dialog; children inherit this
        ctypes.windll.kernel32.SetErrorMode(0x0001 | 0x0002)       # SEM_FAILCRITICALERRORS | SEM_NOGPFAULTERRORBOX
    records = []
    try:
        prepare_experiment(a)
        if a.repeat < 1 or a.timeout <= 0:
            raise Refused('repeat and timeout must be positive')
        if a.reference_dir and not a.experiment_data:
            raise Refused('--reference-dir requires --experiment')
        if a.reference_dir:
            try:
                kind = snapdiff.load(os.path.join(a.reference_dir, 'provenance.json')).get('kind')
            except (OSError, ValueError, AttributeError) as e:
                raise Refused(f'--reference-dir needs provenance.json: {e}') from e
            if kind != 'independent-original-client':
                raise Refused(f'--reference-dir provenance kind {kind!r} is not independent-original-client')
        if not os.path.isfile(a.host):
            raise Refused(f'host {a.host} does not exist (python host/build.py)')
        if a.session_client and not os.path.isfile(a.session_client):
            raise Refused(f'session client {a.session_client} does not exist')
        check_db(a.db_source)
        check_db(a.text_source)
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d-%H%M%S')
        git, defines = git_state(), build_defines()
        for n in range(1, a.repeat + 1):
            records.append(run_once(a, n, stamp, git, defines))
    except Refused as e:
        print(f'stand: refused: {e}')
        return 2, records
    ok = all(r['verdict'] == 'PASS' for r in records)
    problems, first_diffs = [], {}
    if a.repeat > 1:
        names, problems = compare_snapshots([r['run_dir'] for r in records], snapshot_names(a.experiment_data['actions']) if a.experiment_data else (), first_diffs)
        for p in problems:
            print(f'SNAPSHOT DIFF {p}')
        if names and not problems:
            print(f'snapshots agree: {", ".join(names)} x {len(records)} runs')
        elif not names:
            print('no snapshots to compare')
        if a.experiment_data:
            combat_problems = compare_combat_journals([r['run_dir'] for r in records], first_diffs)
            for p in combat_problems:
                print(f'COMBAT DIFF {p}')
            problems += combat_problems
        if a.observe_players:
            observation_problems = compare_observations([r['run_dir'] for r in records], a.observe_players, first_diffs)
            for p in observation_problems:
                print(f'OBSERVATION DIFF {p}')
            problems += observation_problems
        ok = ok and not problems
    summary = assess(a, records, problems, first_diffs)
    ok = ok and all(summary[k]['status'] != 'FAIL' for k in ('pins', 'conformance', 'trace_repeatability'))
    print(f'{sum(r["verdict"] == "PASS" for r in records)}/{len(records)} execution PASS; overall {"PASS" if ok else "FAIL"}')
    return (0 if ok else 1), records


if __name__ == '__main__':
    sys.exit(main()[0])
