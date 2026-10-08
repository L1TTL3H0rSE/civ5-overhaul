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
               (' text_sha256' if isinstance(exp['environment'], dict) and 'text_sha256' in exp['environment'] else ''), 'environment')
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
        if c['phase'] not in ('initial', 'human_active') or c['type'] not in ('checkpoint', 'move', 'skip', 'end_turn', 'found', 'research', 'production', 'policy_branch', 'train', 'build', 'attack', 'promote'):
            raise Refused(f'action {seq}: unknown phase/type')
        if c['phase'] == 'initial' and (human_phase or c['type'] != 'checkpoint'):
            raise Refused(f'action {seq}: initial phase is only valid for initial checkpoints')
        human_phase |= c['phase'] == 'human_active'
        if turn is not None and c['turn'] != turn:
            raise Refused(f'action {seq}: turn must be {turn}; only end_turn advances it')
        turn = c['turn'] + (c['type'] == 'end_turn')
        exact_keys(c['params'], {'move': 'x y', 'checkpoint': 'name', 'research': 'tech', 'production': 'x y building', 'policy_branch': 'branch', 'train': 'x y unit_type', 'build': 'x y build', 'attack': 'x y target_player target_unit', 'promote': 'promotion'}.get(c['type'], ''), f'action {seq} params')
        if c['type'] in ('move', 'skip', 'found', 'build', 'attack', 'promote'):
            if c['unit'] < 0:
                raise Refused(f'action {seq}: a concrete unit ID is required')
        elif c['unit'] != -1:
            raise Refused(f'action {seq}: unit must be -1')
        if c['type'] in ('move', 'production', 'train', 'build', 'attack') and any(type(c['params'][k]) is not int or c['params'][k] < 0 for k in ('x', 'y')):
            raise Refused(f'action {seq}: coordinates must be nonnegative integers')
        for key, prefix in (('tech', 'TECH_'), ('building', 'BUILDING_'), ('branch', 'POLICY_BRANCH_'), ('unit_type', 'UNIT_'), ('build', 'BUILD_'), ('promotion', 'PROMOTION_')):
            if key in c['params'] and (not isinstance(c['params'][key], str) or len(c['params'][key]) > 96
                                       or not re.fullmatch(prefix + r'[A-Z0-9_]+', c['params'][key])):
                raise Refused(f'action {seq}: {key} must be a {prefix} type string')
        if c['type'] == 'build' and c['params']['build'] != 'BUILD_FARM':
            raise Refused(f'action {seq}: build currently supports only BUILD_FARM')
        if c['type'] == 'attack' and (type(c['params']['target_player']) is not int or not 0 <= c['params']['target_player'] < 64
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
        symbol = (f'{p["target_player"]}:{p["target_unit"]}' if c['type'] == 'attack' else
                  next((p[k] for k in ('name', 'tech', 'building', 'branch', 'unit_type', 'build', 'promotion') if k in p), '-'))
        lines.append(' '.join(str(v) for v in (c['seq'], c['turn'], c['phase'], c['player'], c['unit'], c['type'], p.get('x', -1), p.get('y', -1), symbol)))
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


def trained_unit(before, after, action):
    """A queue becoming idle is not proof: observe one new owned unit of the requested type."""
    old = player_entities(before, action['player'], 'units')
    matches = [unit for identity, unit in player_entities(after, action['player'], 'units').items()
               if identity not in old and unit.get('type') == action['params']['unit_type']]
    if len(matches) > 1:
        raise Refused('train: expected exactly one new owned unit of the requested type')
    return matches[0] if matches else None


def validate_economy(snapshot, *, require_policies=False):
    """Economic diagnostics; policies are additive to the historical P2.1 schema."""
    economy = snapdiff.get_path(snapshot, 'diagnostics.economy')
    exact_keys(economy, 'version players', 'diagnostics.economy')
    if type(economy['version']) is not int or economy['version'] != 1 or not isinstance(economy['players'], list):
        raise Refused('economy requires version 1 and players list')
    ids = set()
    for player in economy['players']:
        exact_keys(player, 'id blocking_type known_techs research cities' +
                   (' policies' if require_policies or isinstance(player, dict) and 'policies' in player else ''), 'economy player')
        if (type(player['id']) is not int or player['id'] in ids or not 0 <= player['id'] < 64
                or type(player['blocking_type']) is not int or not isinstance(player['cities'], list)):
            raise Refused('economy player: invalid or duplicate ID, blocking_type or cities')
        ids.add(player['id'])
        collections = [('known_techs', player['known_techs'], 'TECH_')]
        if 'policies' in player:
            policies = player['policies']
            exact_keys(policies, 'version culture100 next_cost free owned branches', 'economy policies')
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
            exact_keys(city, 'id owner x y production built_buildings', 'economy city')
            if (any(type(city[k]) is not int or city[k] < 0 for k in ('id', 'owner', 'x', 'y'))
                    or city['id'] in city_ids or city['owner'] != player['id']):
                raise Refused('economy city: invalid or duplicate ID, ownership or coordinates')
            city_ids.add(city['id'])
            collections.append(('built_buildings', city['built_buildings'], 'BUILDING_'))
            production = city['production']
            exact_keys(production, 'kind id type progress100 cost', 'economy production')
            if production['kind'] not in ('none', 'building', 'unit'):
                raise Refused('economy production: invalid kind')
            selections.append(('production', production, 'UNIT_' if production['kind'] == 'unit' else 'BUILDING_'))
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


def validate_work(snapshot):
    """P2.3 farm diagnostics: absent progress/improvement data must never look idle."""
    work = snapdiff.get_path(snapshot, 'diagnostics.work')
    exact_keys(work, 'version build plots', 'diagnostics.work')
    if type(work['version']) is not int or work['version'] != 1 or not isinstance(work['plots'], list):
        raise Refused('work requires version 1 and plots list')
    build = work['build']
    exact_keys(build, 'id type improvement_id improvement_type', 'work build')
    if (any(type(build[k]) is not int or build[k] < 0 for k in ('id', 'improvement_id'))
            or build['type'] != 'BUILD_FARM' or build['improvement_type'] != 'IMPROVEMENT_FARM'):
        raise Refused('work requires concrete BUILD_FARM and IMPROVEMENT_FARM identities')
    indices, coordinates = set(), set()
    for plot in work['plots']:
        exact_keys(plot, 'index x y owner improvement_id improvement_type pillaged yields progress build_time', 'work plot')
        if (any(type(plot[k]) is not int or plot[k] < 0 for k in ('index', 'x', 'y', 'progress'))
                or plot['index'] in indices or (plot['x'], plot['y']) in coordinates
                or type(plot['owner']) is not int or not -1 <= plot['owner'] < 64
                or type(plot['pillaged']) is not bool):
            raise Refused('work plot: invalid/duplicate identity, ownership, pillaged flag or progress')
        indices.add(plot['index'])
        coordinates.add((plot['x'], plot['y']))
        if type(plot['improvement_id']) is not int or plot['improvement_id'] < -1:
            raise Refused('work plot: invalid improvement ID')
        if plot['improvement_id'] == -1:
            if plot['improvement_type'] is not None or plot['pillaged']:
                raise Refused('work plot: absent improvement must have null type and cannot be pillaged')
        elif not isinstance(plot['improvement_type'], str) or not re.fullmatch(r'IMPROVEMENT_[A-Z0-9_]+', plot['improvement_type']):
            raise Refused('work plot: concrete improvement type required')
        if (plot['improvement_id'] == build['improvement_id']) != (plot['improvement_type'] == build['improvement_type']):
            raise Refused('work plot: farm improvement identity mismatch')
        if not isinstance(plot['yields'], list) or len(plot['yields']) != 3 or any(type(v) is not int for v in plot['yields']):
            raise Refused('work plot: three integer food/production/gold yields required')
        if not isinstance(plot['build_time'], list):
            raise Refused('work plot: build_time list required')
        players = set()
        for timing in plot['build_time']:
            exact_keys(timing, 'player value', 'work build_time')
            if (type(timing['player']) is not int or not 0 <= timing['player'] < 64 or timing['player'] in players
                    or type(timing['value']) is not int or timing['value'] < 0):
                raise Refused('work build_time: unique player and nonnegative integer time required')
            players.add(timing['player'])
    missing = snapdiff.get_path(snapshot, 'diagnostics.coverage.missing')
    if not isinstance(missing, dict) or any(not isinstance(k, str) for k in missing):
        raise Refused('work requires explicit coverage.missing')
    if any(k in ('diagnostics', 'diagnostics.work') or k.startswith('diagnostics.work.') for k in missing):
        raise Refused('work has a declared coverage gap')
    return work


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
    exact_keys(combat, 'version promotion_types units events last_event', 'diagnostics.combat')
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
        exact_keys(city, 'player id damage max_hp', 'city health')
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


def check_city_effects(run_dir, exp, *, turns=5, require_completed=False):
    """Bounded city smoke: real state changes, not merely accepted commands or equal repeats."""
    checkpoints = {c['params']['name']: c['turn'] for c in exp['actions'] if c['type'] == 'checkpoint'}
    required = {'after_found', 'after_choices'} | {f'turn_{n}' for n in range(1, turns + 1)}
    if not required <= checkpoints.keys():
        raise Refused('city smoke is missing required effect checkpoints')
    snapshots = {name: snapdiff.load(os.path.join(run_dir, f'snap_{name}.json'))
                 for name in ('initial', *checkpoints, 'final')}
    for snapshot in snapshots.values():
        validate_economy(snapshot, require_policies=require_completed)
    last = next(reversed(checkpoints))
    difference = snapdiff.first_diff(snapshots[last], snapshots['final'])
    if difference:
        raise Refused(f'final changed state after {last}: ' + snapdiff.describe(difference))
    foundings = [c for c in exp['actions'] if c['type'] == 'found']
    if not foundings:
        raise Refused('city smoke requires an explicit founding')
    founding = foundings[0]
    if (any(checkpoints[name] != founding['turn'] for name in ('after_found', 'after_choices'))
            or any(checkpoints[f'turn_{n}'] != founding['turn'] + n for n in range(1, turns + 1))):
        raise Refused('city smoke checkpoint turns do not match the declared advances')
    researches = [c for c in exp['actions'] if c['type'] == 'research']
    if not researches or not require_completed and len(researches) != 1:
        raise Refused('city smoke requires an explicit research choice')
    research = researches[0]
    productions = [c for c in exp['actions'] if c['type'] in ('production', 'train')]
    if not productions or not require_completed and len(productions) != 1:
        raise Refused('city smoke requires an explicit production choice')
    production = productions[0]
    if len([c for c in exp['actions'] if c['type'] == 'end_turn']) != turns:
        raise Refused(f'city smoke requires exactly {turns} explicit end_turn actions')
    player_path = f'players[id={founding["player"]}]'
    settler = player_entities(snapshots['initial'], founding['player'], 'units').get(founding['unit'])
    if not isinstance(settler, dict) or (settler.get('x'), settler.get('y')) != (production['params']['x'], production['params']['y']):
        raise Refused('initial settler does not occupy the declared founding coordinates')
    city_id = production_city(snapshots['after_found'], production)
    initial_cities = player_entities(snapshots['initial'], founding['player'], 'cities')
    founded_cities = player_entities(snapshots['after_found'], founding['player'], 'cities')
    if (city_id in initial_cities or set(founded_cities) != set(initial_cities) | {city_id}
            or any((c['x'], c['y']) == (production['params']['x'], production['params']['y'])
                   or (c['x'], c['y']) != (founded_cities[id]['x'], founded_cities[id]['y'])
                   for id, c in initial_cities.items())):
        raise Refused('after_found: expected exactly one new own city and unchanged existing city identities')
    economy_path = f'diagnostics.economy.{player_path}'
    # Every additional city must consume its concrete Settler at an observed before/after boundary.
    founded, consumed = {founding['seq']: (city_id, production['params']['x'], production['params']['y'])}, {founding['unit']: founding['seq']}
    for action in foundings[1:]:
        index = action['seq'] - 1
        adjacent = exp['actions'][index - 1:index] + exp['actions'][index + 1:index + 2]
        if (index < 1 or len(adjacent) != 2 or action['player'] != founding['player']
                or action['unit'] in consumed or any(c['type'] != 'checkpoint' or c['turn'] != action['turn']
                or c['player'] != action['player'] for c in adjacent)):
            raise Refused('later founding requires a unique Settler and adjacent same-turn checkpoints')
        before, after = (snapshots[c['params']['name']] for c in adjacent)
        settler = player_entities(before, action['player'], 'units').get(action['unit'])
        before_cities, after_cities = (player_entities(s, action['player'], 'cities') for s in (before, after))
        added = set(after_cities) - set(before_cities)
        if (not settler or settler.get('type') != 'UNIT_SETTLER' or len(added) != 1
                or set(after_cities) != set(before_cities) | added
                or action['unit'] in player_entities(after, action['player'], 'units')
                or any((c['x'], c['y']) != (after_cities[i]['x'], after_cities[i]['y']) for i, c in before_cities.items())):
            raise Refused('later founding requires exactly one new own city and the consumed observed Settler')
        identity, = added
        coordinates = (settler.get('x'), settler.get('y'))
        economic = snapdiff.get_path(after, economy_path + f'.cities[id={identity}]')
        if ((after_cities[identity]['x'], after_cities[identity]['y']) != coordinates
                or not isinstance(economic, dict)
                or (economic['owner'], economic['x'], economic['y']) != (action['player'], *coordinates)):
            raise Refused('later founding lacks matching new-city ownership and Settler coordinates')
        founded[action['seq']] = (identity, *coordinates)
        consumed[action['unit']] = action['seq']
    choices, declared = {}, {}
    for action in exp['actions']:
        if action['type'] in ('research', 'production', 'train'):
            key = 'research' if action['type'] == 'research' else ('production', action['params']['x'], action['params']['y'])
            declared[key] = action
        elif action['type'] == 'checkpoint':
            choices[action['params']['name']] = dict(declared)
    choices['final'] = dict(declared)
    if any(('production', x, y) not in declared for _, x, y in founded.values()):
        raise Refused('every founded city requires an explicit production choice')
    train_before, born = {}, {}
    for choice in [c for c in productions if c['type'] == 'train']:
        before = exp['actions'][choice['seq'] - 2] if choice['seq'] > 1 else {}
        if before.get('type') != 'checkpoint' or before['turn'] != choice['turn'] or before['player'] != choice['player']:
            raise Refused('train requires an immediately preceding same-turn checkpoint')
        train_before[choice['seq']] = snapshots[before['params']['name']]
    for choice in researches[1:] + productions[1:]:
        index = choice['seq'] - 1
        if index < 1 or index + 1 >= len(exp['actions']):
            raise Refused('follow-up choice requires adjacent effect checkpoints')
        before, after = exp['actions'][index - 1], exp['actions'][index + 1]
        if (before['type'] != 'checkpoint' or after['type'] != 'checkpoint'
                or any(c['turn'] != choice['turn'] or c['player'] != choice['player'] for c in (before, after))):
            raise Refused('follow-up choice requires adjacent effect checkpoints')
    previous = {key: None for key in declared}
    selected = dict(previous)
    completed = {key: set() for key in declared}
    progressed = {key: False for key in declared}
    checkpoint_seq = {c['params']['name']: c['seq'] for c in exp['actions'] if c['type'] == 'checkpoint'}
    checkpoint_seq['final'] = len(exp['actions']) + 1
    for name in (*checkpoints, 'final'):
        snapshot = snapshots[name]
        turn = founding['turn'] + turns if name == 'final' else checkpoints[name]
        if type(snapshot.get('turn')) is not int or snapshot['turn'] != turn:
            raise Refused(f'{name}: expected turn {turn}')
        if type(snapshot.get('active_player')) is not int or snapshot['active_player'] != founding['player']:
            raise Refused(f'{name}: expected active founding player')
        if production_city(snapshot, production) != city_id:
            raise Refused(f'{name}: founded city ID changed')
        own_cities = player_entities(snapshot, founding['player'], 'cities')
        expected_cities = dict(initial_cities)
        for seq, (identity, x, y) in founded.items():
            if seq < checkpoint_seq[name]:
                expected_cities[identity] = dict(x=x, y=y)
        if (set(own_cities) != set(expected_cities) or any((own_cities[i]['x'], own_cities[i]['y']) != (c['x'], c['y'])
                for i, c in expected_cities.items())):
            raise Refused(f'{name}: founded city identities disappeared, moved or changed outside a founding')
        for identity, coordinates in expected_cities.items():
            economic = snapdiff.get_path(snapshot, economy_path + f'.cities[id={identity}]')
            if (not isinstance(economic, dict)
                    or (economic['owner'], economic['x'], economic['y']) != (founding['player'], coordinates['x'], coordinates['y'])):
                raise Refused(f'{name}: founded city economy ownership/coordinates missing or changed')
        if any(seq < checkpoint_seq[name] and identity in player_entities(snapshot, founding['player'], 'units')
               for identity, seq in consumed.items()):
            raise Refused(f'{name}: founding settler was not consumed')
        player = snapdiff.get_path(snapshot, economy_path)
        city = snapdiff.get_path(snapshot, economy_path + f'.cities[id={city_id}]')
        if not isinstance(player, dict) or not isinstance(city, dict) or any(city[k] != value
                for k, value in dict(owner=founding['player'], x=production['params']['x'], y=production['params']['y']).items()):
            raise Refused(f'{name}: founded city ownership/coordinates missing or changed')
        if name == 'after_found':
            if research['params']['tech'] in player['known_techs'] or production['params'].get('building') in city['built_buildings']:
                raise Refused('after_found: selected technology/building already completed')
            continue
        trained = {}
        for training in [c for c in productions if c['type'] == 'train' and c['seq'] < checkpoint_seq[name]]:
            unit = trained_unit(train_before[training['seq']], snapshot, training)
            identity = born.get(training['seq'])
            settled = (identity is not None and training['params']['unit_type'] == 'UNIT_SETTLER'
                       and identity in consumed and consumed[identity] < checkpoint_seq[name])
            if identity is not None and (unit is None and not settled or unit is not None and unit['id'] != identity):
                raise Refused(f'{name}: trained unit identity disappeared or changed')
            production_key = ('production', training['params']['x'], training['params']['y'])
            training_city_id = production_city(snapshot, training)
            training_city = snapdiff.get_path(snapshot, economy_path + f'.cities[id={training_city_id}]')
            if unit is not None:
                if (training_city['production']['kind'] == 'unit'
                        and training_city['production']['type'] == training['params']['unit_type']
                        and choices[name].get(production_key) == training):
                    raise Refused(f'{name}: trained unit appeared before its production completed')
                born[training['seq']] = unit['id']
            if unit is not None or settled:
                trained.setdefault(training_city_id, []).append(training['params']['unit_type'])
        for label, choice in choices[name].items():
            is_production = label != 'research'
            label_name = 'production' if is_production else 'research'
            if is_production:
                selected_city_id = production_city(snapshot, choice)
                selected_city = snapdiff.get_path(snapshot, economy_path + f'.cities[id={selected_city_id}]')
                if (not isinstance(selected_city, dict)
                        or (selected_city['owner'], selected_city['x'], selected_city['y']) != (choice['player'], *label[1:])):
                    raise Refused(f'{name}: selected city ownership/coordinates missing or changed')
                state, key = selected_city['production'], 'building'
                finished = selected_city['built_buildings'] + trained.get(selected_city_id, [])
            else:
                state, key, finished = player['research'], 'tech', player['known_techs']
            is_training = choice['type'] == 'train'
            if is_training:
                key = 'unit_type'
            target = choice['params'][key]
            done = target in finished
            if not completed[label] <= set(finished):
                raise Refused(f'{name}: completed {label_name} disappeared')
            if choice != selected[label]:
                prior = selected[label]
                prior_key = 'unit_type' if prior and prior['type'] == 'train' else 'building' if is_production else 'tech'
                if prior and prior['params'][prior_key] not in completed[label]:
                    raise Refused(f'{name}: previous {label_name} has not completed before replacement')
                if done or state['type'] != target:
                    raise Refused(f'{name}: explicit {label_name} choice was not applied')
                selected[label], previous[label] = choice, None
            if not done:
                if state['type'] != target or (is_production and state['kind'] != ('unit' if is_training else 'building')):
                    raise Refused(f'{name}: {label_name} selection changed before completion')
                progress = state['progress100']
                if previous[label] is not None:
                    identity, amount = previous[label]
                    if state['id'] != identity:
                        raise Refused(f'{name}: {label_name} identity changed before completion')
                    if progress < amount:
                        raise Refused(f'{name}: {label_name} progress regressed')
                    if name.startswith('turn_') and progress == amount:
                        raise Refused(f'{name}: no {label_name} progress or completion during end_turn')
                    progressed[label] |= progress > amount
                previous[label] = (state['id'], progress)
            if done:
                completed[label].add(target)
    for label in previous:
        if not (progressed[label] or completed[label]):
            raise Refused(f'{turns} turns produced no {label} progress or completion')
        original = research['params']['tech'] if label == 'research' else production['params'].get('building', production['params'].get('unit_type'))
        if (require_completed and label in ('research', ('production', production['params']['x'], production['params']['y']))
                and original not in completed[label]):
            raise Refused(f'{turns} turns did not complete selected {label}')
    if any(action['unit'] not in born.values() for action in foundings[1:]):
        raise Refused('later founding did not consume an observed trained Settler')


def check_policy_effects(run_dir, exp):
    """Each declared paid branch opening must preserve earlier ownership and spend its observed budget."""
    choices = [c for c in exp['actions'] if c['type'] == 'policy_branch']
    if not choices or len({c['player'] for c in choices}) != 1:
        raise Refused('policy smoke requires explicit choices for one observed player')
    old_fixture = exp['name'] in ('tiny_map_policy_completion', 'tiny_map_policy_completion_plot_init')
    if old_fixture and (len(choices) != 1 or choices[0]['params']['branch'] != 'POLICY_BRANCH_TRADITION'):
        raise Refused('P2.2 policy smoke requires exactly one Tradition branch opening')
    path = f'diagnostics.economy.players[id={choices[0]["player"]}]'
    checkpoints = [('initial', 0)] + [(c['params']['name'], c['seq']) for c in exp['actions'] if c['type'] == 'checkpoint']
    checkpoints.append(('final', len(exp['actions']) + 1))
    snapshots = {name: snapdiff.load(os.path.join(run_dir, f'snap_{name}.json'))
                 for name, _ in checkpoints}
    for snapshot in snapshots.values():
        validate_economy(snapshot, require_policies=True)
    initial = snapdiff.get_path(snapshots['initial'], path + '.policies')
    transitions = [(0, initial['branches'], set(initial['owned']))]
    for choice in choices:
        index = exp['actions'].index(choice)
        adjacent = exp['actions'][index - 1:index] + exp['actions'][index + 1:index + 2]
        if (index < 1 or len(adjacent) != 2 or any(c['type'] != 'checkpoint' or c['turn'] != choice['turn']
                or c['player'] != choice['player'] for c in adjacent)):
            raise Refused('policy choice requires adjacent same-turn before/after checkpoints')
        names = [c['params']['name'] for c in adjacent]
        if len(set(names)) != 2 or old_fixture and names != ['before_policy', 'after_policy']:
            raise Refused('policy choice requires unique adjacent before_policy/after_policy checkpoints')
        if any(snapshots[name]['turn'] != choice['turn'] or snapshots[name]['active_player'] != choice['player'] for name in names):
            raise Refused('policy checkpoints disagree with the declared turn/player')
        before, after = (snapdiff.get_path(snapshots[name], path) for name in names)
        old, new = before['policies'], after['policies']
        matching = [b for b in old['branches'] if b['type'] == choice['params']['branch']]
        if len(matching) != 1 or matching[0]['opener'] is None:
            raise Refused('policy choice requires its observed branch and concrete opener')
        branch, = matching
        if old_fixture and branch['opener'] != 'POLICY_TRADITION':
            raise Refused('policy smoke requires the Tradition branch and its observed opener')
        if before['blocking_type'] != 0 or after['blocking_type'] in (0, 11):
            raise Refused('policy choice must clear the mandatory policy blocker')
        if branch['unlocked'] or branch['opener'] in old['owned']:
            raise Refused(f'{names[0]}: branch/opener already owned')
        if old['free'] != 0 or old['next_cost'] <= 0 or old['culture100'] < old['next_cost'] * 100:
            raise Refused(f'{names[0]}: mandatory paid choice lacks its culture budget')
        if new['free'] != 0 or new['culture100'] != old['culture100'] - old['next_cost'] * 100:
            raise Refused(f'{names[1]}: culture/free budget does not match exactly one paid choice')
        if new['next_cost'] <= old['next_cost']:
            raise Refused(f'{names[1]}: next policy cost did not increase')
        expected_branches = [dict(b, unlocked=True) if b['id'] == branch['id'] else b for b in old['branches']]
        expected_owned = set(old['owned']) | {branch['opener']}
        if new['branches'] != expected_branches or set(new['owned']) != expected_owned:
            raise Refused(f'{names[1]}: expected exactly the chosen branch and opener ownership effect')
        transitions.append((choice['seq'], expected_branches, expected_owned))
    for name, seq in checkpoints:
        _, branches, owned = next(state for state in reversed(transitions) if state[0] < seq or state[0] == seq == 0)
        policies = snapdiff.get_path(snapshots[name], path + '.policies')
        if policies['branches'] != branches or set(policies['owned']) != owned:
            raise Refused(f'{name}: branch/opener ownership changed outside the declared choice')


def check_worker_effects(run_dir, exp, *, yield_delta):
    """One observed Worker birth followed by real, unpillaged Farm completion and yields."""
    training, = [c for c in exp['actions'] if c['type'] == 'train' and c['params']['unit_type'] == 'UNIT_WORKER']
    building, = [c for c in exp['actions'] if c['type'] == 'build']
    if training['params']['unit_type'] != 'UNIT_WORKER' or building['params']['build'] != 'BUILD_FARM':
        raise Refused('worker smoke requires UNIT_WORKER and BUILD_FARM')
    if building['player'] != training['player']:
        raise Refused('worker smoke requires the training player to own the builder')
    checkpoints = {c['params']['name']: c for c in exp['actions'] if c['type'] == 'checkpoint'}
    snapshots = {name: snapdiff.load(os.path.join(run_dir, f'snap_{name}.json'))
                 for name in ('initial', *checkpoints, 'final')}
    work = {name: validate_work(snapshot) for name, snapshot in snapshots.items()}
    if any(value['build'] != work['initial']['build'] for value in work.values()):
        raise Refused('farm build/improvement identity changed')
    before_training = exp['actions'][training['seq'] - 2] if training['seq'] > 1 else {}
    if (before_training.get('type') != 'checkpoint' or before_training['turn'] != training['turn']
            or before_training['player'] != training['player']):
        raise Refused('train requires an immediately preceding same-turn checkpoint')
    worker = trained_unit(snapshots[before_training['params']['name']], snapshots['final'], training)
    if worker is None or worker['id'] != building['unit']:
        raise Refused('build must use the exact newly trained Worker identity')
    index = building['seq'] - 1
    for neighbor, name in ((index - 1, 'before_build'), (index + 1, 'after_build')):
        if not 0 <= neighbor < len(exp['actions']):
            raise Refused('build requires adjacent before_build/after_build checkpoints')
        checkpoint = exp['actions'][neighbor]
        if (checkpoint['type'] != 'checkpoint' or checkpoint['params']['name'] != name
                or checkpoint['turn'] != building['turn'] or checkpoint['player'] != building['player']):
            raise Refused('build requires adjacent before_build/after_build checkpoints')

    def target(name):
        matches = [plot for plot in work[name]['plots']
                   if (plot['x'], plot['y']) == (building['params']['x'], building['params']['y'])]
        if len(matches) != 1:
            raise Refused(f'{name}: missing or ambiguous farm target')
        return matches[0]

    before = target('before_build')
    unit = player_entities(snapshots['before_build'], building['player'], 'units').get(building['unit'])
    if (not unit or unit.get('type') != 'UNIT_WORKER' or type(unit.get('moves')) is not int or unit['moves'] <= 0
            or (unit.get('x'), unit.get('y')) != (before['x'], before['y'])):
        raise Refused('before_build: movable trained Worker must occupy the target')
    starting_moves = unit['moves']
    if before['owner'] != building['player'] or before['improvement_id'] != -1 or before['progress'] != 0:
        raise Refused('before_build: an owned unimproved target with no existing build progress is required')
    timings = [t['value'] for t in before['build_time'] if t['player'] == building['player']]
    if len(timings) != 1:
        raise Refused('before_build: missing build time for the builder player')
    expected_yields = [value + change for value, change in zip(before['yields'], yield_delta)]
    mission_path = f'diagnostics.ai.players[id={building["player"]}].units[id={building["unit"]}].mission'
    mission = snapdiff.get_path(snapshots['after_build'], mission_path)
    started_unit = player_entities(snapshots['after_build'], building['player'], 'units').get(building['unit'], {})
    completed, progress = False, before['progress']
    after = [name for name, c in checkpoints.items() if c['seq'] > building['seq']] + ['final']
    for name in after:
        plot = target(name)
        unit = player_entities(snapshots[name], building['player'], 'units').get(building['unit'])
        if (not unit or unit.get('type') != 'UNIT_WORKER' or (unit.get('x'), unit.get('y')) != (before['x'], before['y'])
                or plot['index'] != before['index'] or plot['owner'] != building['player']):
            raise Refused(f'{name}: worker/target identity, coordinates or ownership changed')
        if name == 'after_build' and (type(unit.get('moves')) is not int or not 0 <= unit['moves'] < starting_moves):
            raise Refused('after_build: build did not spend worker movement')
        timings = [t['value'] for t in plot['build_time'] if t['player'] == building['player']]
        if len(timings) != 1:
            raise Refused(f'{name}: missing build time for the builder player')
        done = plot['improvement_id'] == work[name]['build']['improvement_id'] and not plot['pillaged']
        if done:
            if plot['progress'] != 0 or plot['yields'] != expected_yields:
                raise Refused(f'{name}: completed farm requires reset progress and the observed yield change')
            completed = True
        elif completed:
            raise Refused(f'{name}: completed unpillaged farm disappeared')
        else:
            if any(plot[key] != before[key] for key in ('improvement_id', 'improvement_type', 'pillaged')):
                raise Refused(f'{name}: pending farm changed improvement identity or pillage state')
            advancing = name == 'after_build' or name.startswith('turn_')
            # The initial build spends this turn's work; the first turn boundary may only restore movement.
            restored = (name == f'turn_{building["turn"] + 1}' and plot['progress'] == progress
                        and started_unit.get('moves') == 0 and type(unit.get('moves')) is int and unit['moves'] > 0
                        and isinstance(mission, dict) and type(mission.get('type')) is int and mission['type'] >= 0
                        and mission.get('data1') == work[name]['build']['id']
                        and mission.get('data2') == -1 and mission.get('flags') == 0 and mission.get('push_turn') == building['turn']
                        and not snapdiff.compare_required(snapshots[name], snapshots['after_build'], [mission_path]))
            if (plot['progress'] <= 0 or (plot['progress'] <= progress and not restored if advancing else plot['progress'] != progress)
                    or plot['progress'] >= timings[0]):
                raise Refused(f'{name}: no farm progress or actual unpillaged completion')
            progress = plot['progress']
    if not completed:
        raise Refused('worker smoke did not complete an unpillaged farm')


def read_combat_events(run_dir):
    with open(os.path.join(run_dir, 'combat.jsonl'), encoding='utf-8') as f:
        lines = list(f)
    if any(not line.endswith('\n') for line in lines):
        raise Refused('truncated combat journal entry')
    events = [json.loads(line, object_pairs_hook=unique_object) for line in lines]
    turn = -1
    for seq, event in enumerate(events, 1):
        validate_combat_event(event)
        if event['seq'] != seq or event['turn'] < turn:
            raise Refused('combat journal sequence/turn regressed or omitted an event')
        turn = event['turn']
    return events


def read_city_damage(run_dir):
    with open(os.path.join(run_dir, 'city_damage.jsonl'), encoding='utf-8') as f:
        lines = list(f)
    if any(not line.endswith('\n') for line in lines):
        raise Refused('truncated city damage journal entry')
    changes = [json.loads(line, object_pairs_hook=unique_object) for line in lines]
    turn = -1
    for seq, change in enumerate(changes, 1):
        validate_city_damage(change)
        if change['seq'] != seq or change['turn'] < turn:
            raise Refused('city damage journal omitted or reordered a callback')
        turn = change['turn']
    return changes


def check_combat_turn(before, after):
    """Reconcile human units/cities across one turn's observed combat, including every hit before a death."""
    old, new = validate_combat(before), validate_combat(after)
    if after['turn'] != before['turn'] + 1 or after['active_player'] != before['active_player']:
        raise Refused('combat turn requires consecutive boundaries for the same human player')
    if new['events'][:len(old['events'])] != old['events']:
        raise Refused('combat turn rewrote its earlier callbacks')
    events = new['events'][len(old['events']):]
    player = before['active_player']
    old_units = {u['id']: u for u in old['units'] if u['player'] == player}
    new_units = {u['id']: u for u in new['units'] if u['player'] == player}
    before_roots, after_roots = (player_entities(s, player, 'units') for s in (before, after))
    for identity, unit in old_units.items():
        damage, hit = before_roots[identity]['damage'], False
        for event in events:
            for side, incoming in (('attacker', 'defender_inflicts'), ('defender', 'attacker_inflicts')):
                if event[side] != dict(kind='unit', player=player, id=identity):
                    continue
                observed = event[side + '_before_damage']
                if (event['turn'] != before['turn'] or damage >= unit['max_hp']
                        or observed != damage and (hit or observed > damage)):
                    raise Refused('combat turn has a missing hit, revived unit or inconsistent observed starting damage')
                # A skipped unit may heal before its first AI hit. Read the callback getter, never infer it.
                damage = observed
                if side == 'attacker' and event['ranged']:
                    if event['defender_inflicts'] != 0:
                        raise Refused('ranged combat unexpectedly retaliated')
                else:
                    damage += event[incoming]
                    if damage != event[side + '_final_damage']:
                        raise Refused('combat turn callback damage does not account for the observed hit')
                hit = True
        root, retained = after_roots.get(identity), new_units.get(identity)
        if damage >= unit['max_hp']:
            if root is not None or retained is not None:
                raise Refused('combat turn retained a lethally damaged unit')
        elif (root is None or retained is None or retained['in_combat']
                or retained['max_hp'] != unit['max_hp'] or retained['experience100'] < unit['experience100']
                or root['type'] != before_roots[identity]['type']
                or (root['damage'] != damage if hit else root['damage'] > damage)):
            raise Refused('combat turn lost a survivor or disagrees with its observed damage/experience')
    if (any(event[side]['kind'] == 'city' and event[side]['player'] == player
            for event in events for side in ('attacker', 'defender'))
            or any('city_health' in state.get('diagnostics', {}) for state in (before, after))):
        old_health, new_health = (validate_city_health(state) for state in (before, after))
        if new_health['changes'][:len(old_health['changes'])] != old_health['changes']:
            raise Refused('city combat turn rewrote its earlier damage callbacks')
        changes = new_health['changes'][len(old_health['changes']):]
        if any(not before['turn'] <= c['turn'] <= after['turn'] for c in changes):
            raise Refused('city damage callback has the wrong turn boundary')
        old_cities = {c['id']: c for c in old_health['cities'] if c['player'] == player}
        new_cities = {c['id']: c for c in new_health['cities'] if c['player'] == player}
        if any(c['player'] == player and c['id'] not in old_cities for c in changes):
            raise Refused('city damage callback references an unobserved human city')
        if any(event[side]['id'] not in old_cities for event in events for side in ('attacker', 'defender')
               if event[side]['kind'] == 'city' and event[side]['player'] == player):
            raise Refused('city combat references an unobserved human city')
        for city in old_cities.values():
            damage = city['damage']
            city_changes = [c for c in changes if (c['player'], c['id']) == (player, city['id'])]
            for change in city_changes:
                if change['observed_damage'] != change['old_damage'] or change['old_damage'] != damage:
                    raise Refused('city damage callback does not continue the observed HP chain')
                damage = change['new_damage']
            matched, next_change = set(), 0
            for event in events:
                for side, incoming in (('attacker', 'defender_inflicts'), ('defender', 'attacker_inflicts')):
                    if event[side] != dict(kind='city', player=player, id=city['id']):
                        continue
                    observed = event[side + '_before_damage']
                    if type(observed) is not int or event['turn'] != before['turn']:
                        raise Refused('city combat lacks consistent observed damage before every hit')
                    if side == 'attacker' and event['ranged']:
                        if event['defender_inflicts'] != 0:
                            raise Refused('ranged city combat unexpectedly retaliated')
                        if observed not in [city['damage']] + [c['new_damage'] for c in city_changes]:
                            raise Refused('ranged city attacker has unobserved starting damage')
                        continue
                    if observed + event[incoming] != event[side + '_final_damage']:
                        raise Refused('city combat callback damage does not account for the observed hit')
                    if event[incoming] == 0:
                        continue
                    found = next((i for i in range(next_change, len(city_changes))
                                  if (city_changes[i]['turn'], city_changes[i]['old_damage'], city_changes[i]['new_damage'])
                                  == (event['turn'], observed, event[side + '_final_damage'])), None)
                    if found is None:
                        raise Refused('city combat hit lacks its actual damage-change callback')
                    matched.add(found)
                    next_change = found + 1
            if any(c['new_damage'] > c['old_damage'] and i not in matched for i, c in enumerate(city_changes)):
                raise Refused('city damage increased without a matching combat callback')
            retained = new_cities.get(city['id'])
            if retained is None or retained['damage'] != damage:
                raise Refused('city combat lost an owned city or disagrees with its resolved health')


def check_city_health_phase(before, after, *, policy_opened=False):
    """Same-turn actions retain city HP; only a policy opening can change maximum HP."""
    if not any('city_health' in state.get('diagnostics', {}) for state in (before, after)):
        return
    if before['turn'] != after['turn'] or before['active_player'] != after['active_player']:
        raise Refused('same-phase city health requires matching turn/player')
    old, new = (validate_city_health(state) for state in (before, after))
    if new['changes'][:len(old['changes'])] != old['changes']:
        raise Refused('same-phase city health rewrote its earlier damage callbacks')
    player = before['active_player']
    prior = {c['id']: c for c in old['cities'] if c['player'] == player}
    current = {c['id']: c for c in new['cities'] if c['player'] == player}
    old_roots, new_roots = (player_entities(state, player, 'cities') for state in (before, after))
    for identity, city in prior.items():
        retained = current.get(identity)
        if (retained is None or retained['damage'] != city['damage']
                or not policy_opened and retained['max_hp'] != city['max_hp']
                or any(new_roots[identity][key] != old_roots[identity][key] for key in ('x', 'y'))):
            raise Refused('same-phase city health changed retained damage, maximum HP or identity')
    if any(c['damage'] != 0 for identity, c in current.items() if identity not in prior):
        raise Refused('new own city has unexplained initial damage')
    for change in new['changes'][len(old['changes']):]:
        if change['turn'] != before['turn']:
            raise Refused('same-phase city damage callback has the wrong turn')
        if change['player'] == player:
            city = current.get(change['id'])
            if city is None or any(change[key] != city['damage']
                                   for key in ('old_damage', 'new_damage', 'observed_damage')):
                raise Refused('same-phase city damage callback changed the observed HP chain')


def check_combat_effects(run_dir, exp, *, promotion_heal):
    """Match each declared attack to its callback and resolved state, then prove the earned promotion."""
    checkpoints = {c['params']['name']: c for c in exp['actions'] if c['type'] == 'checkpoint'}
    snapshots = {name: snapdiff.load(os.path.join(run_dir, f'snap_{name}.json'))
                 for name in ('initial', *checkpoints, 'final')}
    combat = {name: validate_combat(snapshot) for name, snapshot in snapshots.items()}
    if any('city_health' in snapshot.get('diagnostics', {}) for snapshot in snapshots.values()):
        city_changes = read_city_damage(run_dir)
        previous_count = 0
        for name, snapshot in snapshots.items():
            health = validate_city_health(snapshot)
            count = len(health['changes'])
            if (health['changes'] != city_changes[:count] or count < previous_count
                    or count and city_changes[count - 1]['turn'] > snapshot['turn']
                    or count < len(city_changes) and city_changes[count]['turn'] < snapshot['turn']):
                raise Refused(f'{name}: city damage history disagrees with its chronological journal prefix')
            previous_count = count
        if previous_count != len(city_changes):
            raise Refused('final city damage history omits a journal entry')
    metadata = combat['initial']['promotion_types']
    if any(value['promotion_types'] != metadata for value in combat.values()):
        raise Refused('combat promotion metadata changed')
    events = read_combat_events(run_dir)
    previous_seq = 0
    for name, value in combat.items():
        event = value['last_event']
        seq = event['seq'] if event is not None else 0
        if value['events'] != events[:seq]:
            raise Refused(f'{name}: combat event history disagrees with the journal prefix')
        if seq < previous_seq or seq > len(events) or seq and (event != events[seq - 1] or event['turn'] > snapshots[name]['turn']):
            raise Refused(f'{name}: last combat event does not match its chronological journal')
        if seq < len(events) and events[seq]['turn'] < snapshots[name]['turn']:
            raise Refused(f'{name}: last combat event omits a callback from an earlier turn')
        previous_seq = seq
    if previous_seq != len(events):
        raise Refused('final combat event omits a journal entry')
    previous, previous_seq = snapshots['initial'], 0
    for name in checkpoints:
        current = snapshots[name]
        if current['turn'] > previous['turn']:
            check_combat_turn(previous, current)
        else:
            policy_opened = any(c['type'] == 'policy_branch'
                                for c in exp['actions'][previous_seq:checkpoints[name]['seq']])
            check_city_health_phase(previous, current, policy_opened=policy_opened)
        previous, previous_seq = current, checkpoints[name]['seq']
    difference = snapdiff.first_diff(snapshots[next(reversed(checkpoints))], snapshots['final'])
    if difference:
        raise Refused('close changed the last combat checkpoint: ' + snapdiff.describe(difference))
    attacks = [c for c in exp['actions'] if c['type'] == 'attack']
    if not attacks:
        raise Refused('combat smoke requires an explicit attack')
    xp_gained = False
    for action in [c for c in exp['actions'] if c['type'] in ('attack', 'promote')]:
        index = action['seq'] - 1
        if index < 1 or index + 1 >= len(exp['actions']):
            raise Refused('combat action requires adjacent effect checkpoints')
        adjacent = (exp['actions'][index - 1], exp['actions'][index + 1])
        if any(c['type'] != 'checkpoint' or c['turn'] != action['turn'] or c['player'] != action['player'] for c in adjacent):
            raise Refused('combat action requires adjacent same-turn effect checkpoints')
        before_name, after_name = (c['params']['name'] for c in adjacent)
        before, after = snapshots[before_name], snapshots[after_name]
        if any(state.get('turn') != action['turn'] or state.get('active_player') != action['player'] for state in (before, after)):
            raise Refused('combat checkpoints disagree with action turn/player')
        before_units = {(u['player'], u['id']): u for u in combat[before_name]['units']}
        after_units = {(u['player'], u['id']): u for u in combat[after_name]['units']}
        actor = (action['player'], action['unit'])
        old = before_units.get(actor)
        if old is None or old['in_combat']:
            raise Refused(f'{before_name}: acting unit missing or still in combat')
        old_root = player_entities(before, actor[0], 'units')[actor[1]]
        old_event, event = combat[before_name]['last_event'], combat[after_name]['last_event']
        if action['type'] == 'promote':
            promotion_id, = [p['id'] for p in metadata if p['type'] == action['params']['promotion']]
            new = after_units.get(actor)
            root = player_entities(after, actor[0], 'units').get(actor[1])
            if (not old['promotion_ready'] or promotion_id in old['promotions'] or new is None or root is None
                    or new['in_combat'] or new['level'] != old['level'] + 1 or new['experience100'] != old['experience100']
                    or new['max_hp'] != old['max_hp'] or set(new['promotions']) != set(old['promotions']) | {promotion_id}
                    or event != old_event):
                raise Refused(f'{after_name}: promotion lacks exactly one earned ownership/level effect')
            if (any(root[k] != old_root[k] for k in ('x', 'y', 'moves', 'type'))
                    or root['damage'] != max(0, old_root['damage'] - promotion_heal)):
                raise Refused(f'{after_name}: promotion changed position/movement or has the wrong observed heal')
            for name, checkpoint in checkpoints.items():
                if checkpoint['seq'] > action['seq']:
                    retained = next((u for u in combat[name]['units'] if (u['player'], u['id']) == actor), None)
                    if retained is None or not set(new['promotions']) <= set(retained['promotions']) or retained['level'] < new['level']:
                        raise Refused(f'{name}: earned promotion or its unit disappeared')
            continue
        target = (action['params']['target_player'], action['params']['target_unit'])
        defender = before_units.get(target)
        target_root = player_entities(before, target[0], 'units').get(target[1])
        if (defender is None or defender['in_combat'] or target_root is None or old_root['moves'] <= 0
                or (target_root['x'], target_root['y']) != (action['params']['x'], action['params']['y'])):
            raise Refused(f'{before_name}: attack requires a movable attacker and the exact live target')
        teams = [snapdiff.get_path(before, f'diagnostics.ai.players[id={p}].team') for p in (actor[0], target[0])]
        if any(type(team) is not int or team < 0 for team in teams):
            raise Refused('attack team identity unavailable')
        war_paths = [f'diagnostics.teams[id={a}].at_war[{b}]' for a, b in (teams, teams[::-1])]
        if any(snapdiff.get_path(before, path) is not True for path in war_paths) or snapdiff.compare_required(after, before, war_paths):
            raise Refused('attack requires existing war and must not declare war')
        if (event is None or event['seq'] != (old_event['seq'] if old_event else 0) + 1
                or event['turn'] != action['turn'] or event['ranged'] or event['attacker_inflicts'] <= 0
                or event['attacker'] != dict(kind='unit', player=actor[0], id=actor[1])
                or event['defender'] != dict(kind='unit', player=target[0], id=target[1])
                or event['plot'] != dict(x=action['params']['x'], y=action['params']['y'])):
            raise Refused(f'{after_name}: attack lacks its new exact melee combat event')
        if not event['defender_retaliates'] and event['defender_inflicts'] != 0:
            raise Refused(f'{after_name}: combat flags contradict retaliation')
        for key, identity, old_unit, root_before, inflicted in (
                ('attacker', actor, old, old_root, event['defender_inflicts']),
                ('defender', target, defender, target_root, event['attacker_inflicts'])):
            damage = event[key + '_final_damage']
            if event[key + '_before_damage'] != root_before['damage'] or damage != event[key + '_before_damage'] + inflicted:
                raise Refused(f'{after_name}: {key} callback damage does not account for inflicted damage')
            new = after_units.get(identity)
            root = player_entities(after, identity[0], 'units').get(identity[1])
            if damage >= old_unit['max_hp']:
                if new is not None or root is not None:
                    raise Refused(f'{after_name}: lethally damaged {key} was not removed')
                continue
            if (new is None or root is None or new['in_combat'] or root['damage'] != damage
                    or root['type'] != root_before['type'] or new['max_hp'] != old_unit['max_hp']
                    or new['level'] != old_unit['level'] or new['promotions'] != old_unit['promotions']
                    or new['experience100'] < old_unit['experience100']):
                raise Refused(f'{after_name}: surviving {key} disagrees with resolved combat')
            advances = key == 'attacker' and event['attacker_advances'] and event['defender_final_damage'] >= defender['max_hp']
            expected_xy = (action['params']['x'], action['params']['y']) if advances else (root_before['x'], root_before['y'])
            if (root['x'], root['y']) != expected_xy or key == 'attacker' and root['moves'] >= root_before['moves']:
                raise Refused(f'{after_name}: attack did not spend movement or resolve the reported position')
            if key == 'attacker':
                xp_gained |= new['experience100'] > old_unit['experience100']
    if not xp_gained:
        raise Refused('combat smoke gained no observed attacker experience')


def observation_name(snapshot_name, player):
    return f'obs_{snapshot_name[5:-5]}_p{player}.json'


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
        exact_keys(viewer, 'player team plots units', 'audit viewer')
        if any(type(viewer[k]) is not int or not 0 <= viewer[k] < 64 for k in ('player', 'team')):
            raise Refused('invalid audit viewer context')
        if not isinstance(viewer['plots'], list) or not isinstance(viewer['units'], list):
            raise Refused('audit viewer requires plot/unit arrays')
        for plot in viewer['plots']:
            exact_keys(plot, 'x y revealed visible owner improvement route resource', 'audit viewer plot')
            if (any(type(plot[k]) is not int or plot[k] < (-1 if k in ('owner', 'improvement', 'route', 'resource') else 0)
                    for k in ('x', 'y', 'owner', 'improvement', 'route', 'resource'))
                    or plot['owner'] >= 64 or any(type(plot[k]) is not bool for k in ('revealed', 'visible'))
                    or plot['visible'] and not plot['revealed']):
                raise Refused('invalid audit visibility/cached plot state')
        if [(p['x'], p['y']) for p in viewer['plots']] != coordinates:
            raise Refused('audit viewer omitted/reordered/duplicated a map plot')
        for unit in viewer['units']:
            exact_keys(unit, 'player id invisible', 'audit unit')
            if (type(unit['player']) is not int or not 0 <= unit['player'] < 64
                    or type(unit['id']) is not int or unit['id'] < 0 or type(unit['invisible']) is not bool):
                raise Refused('invalid audit unit visibility')
        if [(u['player'], u['id']) for u in viewer['units']] != living:
            raise Refused('audit unit roster differs from living debug units')
    if [v['player'] for v in audit['viewers']] != viewers:
        raise Refused('audit viewers differ from requested ordered players')
    return audit


def validate_observation(value, snapshot, audit, viewer, promotion_types):
    """Strict player DTO plus separate debug cross-checks; no foreign private fields are allowed."""
    exact_keys(value, 'version turn viewer map own contacts plots visible_units visible_cities', 'player observation')
    exact_keys(value['viewer'], 'player team can_issue_commands', 'observation viewer')
    exact_keys(value['map'], 'width height', 'observation map')
    exact_keys(value['own'], 'units cities economy', 'observation own')
    if (type(value['version']) is not int or value['version'] != 1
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
    team = ai[viewer]['team']
    if any(p['team'] == team and p['observer'] for p in ai.values()):
        raise Refused('observation viewer team includes an observer')
    own = players[viewer]
    if own['alive'] is not True:
        raise Refused('observation viewer is not alive')
    can_issue = own['alive'] and own['human'] and own['turn_active'] and snapshot['active_player'] == viewer
    if value['viewer'] != dict(player=viewer, team=team, can_issue_commands=can_issue):
        raise Refused('observation viewer or command capability disagrees with actual player')
    facts = next(v for v in audit['viewers'] if v['player'] == viewer)
    if facts['team'] != team:
        raise Refused('audit viewer team disagrees with debug player')
    teams = {t['id']: t for t in diagnostic['teams']}
    observer_teams = {p['team'] for p in ai.values() if p['observer']}
    contacts = [dict(player=p, team=a['team'], at_war=teams[team]['at_war'][a['team']])
                for p, a in sorted(ai.items()) if p != viewer and a['team'] not in observer_teams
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
    for unit in sorted(own['units'], key=lambda u: u['id']):
        extra = combat[(viewer, unit['id'])]
        expected_units.append(dict(unit, **{k: extra[k] for k in ('max_hp', 'experience100', 'level', 'promotion_ready')},
                                   promotions=[promotion_types[p] for p in extra['promotions']]))
    for city in sorted(own['cities'], key=lambda c: c['id']):
        hp = health[(viewer, city['id'])]
        expected_cities.append(dict(city, damage=hp['damage'], max_hp=hp['max_hp']))
    if value['own']['units'] != expected_units or value['own']['cities'] != expected_cities:
        raise Refused('own observation roster/state differs from debug evidence')
    economy = value['own']['economy']
    validate_economy({'diagnostics': {'economy': economy, 'coverage': {'missing': {}}}}, require_policies=True)
    if len(economy['players']) != 1 or economy['players'][0]['id'] != viewer:
        raise Refused('observation economy must contain exactly the viewer')
    economic = economy['players'][0]
    if (economic['research']['id'] != ai[viewer]['current_research']
            or [(c['id'], c['x'], c['y']) for c in economic['cities']]
            != [(c['id'], c['x'], c['y']) for c in expected_cities]):
        raise Refused('own economy research/city identities disagree with debug evidence')
    debug_economy = next((p for p in diagnostic['economy']['players'] if p['id'] == viewer), None)
    if debug_economy is not None and economic != debug_economy:
        raise Refused('own economy disagrees with the separately recorded debug economy')
    for plot in value['plots']:
        exact_keys(plot, 'x y visible owner improvement route current', 'observation plot')
        if (any(type(plot[k]) is not int or plot[k] < (-1 if k in ('improvement', 'route') else 0)
                for k in ('x', 'y', 'improvement', 'route')) or type(plot['visible']) is not bool
                or plot['owner'] is not None and (type(plot['owner']) is not int or not -1 <= plot['owner'] < 64)):
            raise Refused('invalid observed plot state')
        if plot['current'] is not None:
            exact_keys(plot['current'], 'plot_type terrain feature resource improvement_pillaged route_pillaged', 'visible plot current state')
            if (any(type(plot['current'][k]) is not int for k in ('plot_type', 'terrain', 'feature', 'resource'))
                    or any(type(plot['current'][k]) is not bool for k in ('improvement_pillaged', 'route_pillaged'))):
                raise Refused('invalid visible plot current fields')
    expected_plots = []
    for raw, cached in zip(audit['plots'], facts['plots']):
        if not cached['revealed']:
            continue
        current = {k: raw[k] for k in ('plot_type', 'terrain', 'feature', 'resource', 'improvement_pillaged', 'route_pillaged')}
        current['resource'] = cached['resource']
        expected_plots.append(dict(x=raw['x'], y=raw['y'], visible=cached['visible'],
            owner=cached['owner'] if cached['owner'] in known else None, improvement=cached['improvement'], route=cached['route'],
            current=current if cached['visible'] else None))
    if value['plots'] != expected_plots:
        raise Refused('observation revealed/visible/cached plots disagree with independent audit getters')
    visible = {(p['x'], p['y']) for p in facts['plots'] if p['visible']}
    invisible = {(u['player'], u['id']) for u in facts['units'] if u['invisible']}
    expected_units, expected_cities = [], []
    for player, root in sorted(players.items()):
        if player == viewer:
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
    a.experiment_data = None
    if a.session_client and not a.experiment:
        raise Refused('--session-client requires --experiment')
    if not a.experiment:
        if a.observe_players and a.scenario != 'new':
            raise Refused('--observe-players requires a new game')
        a.repeat = 1 if a.repeat is None else a.repeat
        return
    exp = read_experiment(a.experiment)
    if a.observe_players and exp['mode'] != 'new':
        raise Refused('--observe-players requires a new game')
    if a.diagnostics == 'final':
        raise Refused('--experiment requires its checkpoints; use --scenario for final-only observation controls')
    if a.turns is not None or a.command is not None or a.seed is not None or a.inject is not None:
        raise Refused('--experiment owns turns, command, seed and injection; do not override them')
    if a.repeat is not None and a.repeat != exp['repeat']:
        raise Refused('--experiment requires exactly three repetitions')
    a.experiment_data, a.scenario, a.repeat, a.seed = exp, exp['mode'], exp['repeat'], exp['seed']
    kind = exp['fixture']['kind']
    if getattr(a, 'map' if kind == 'save' else 'save') is not None:
        raise Refused('fixture override does not match experiment mode')
    path = getattr(a, kind) or os.path.join(os.path.dirname(os.path.abspath(a.experiment)), exp['fixture']['path'])
    setattr(a, kind, os.path.abspath(path))
    inputs = [(kind, path, exp['fixture']['sha256']), ('dll', a.dll, exp['environment']['dll_sha256']), ('db', a.db_source, exp['environment']['db_sha256'])]
    if 'text_sha256' in exp['environment']:
        inputs.append(('text', a.text_source, exp['environment']['text_sha256']))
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
    if exp['name'] in ('tiny_map_city_five_turns', 'tiny_map_policy_completion',
                       'tiny_map_policy_completion_plot_init', 'tiny_map_worker_farm', 'tiny_map_combat_promotion',
                       'tiny_hill_two_city_fifty_turns'):
        try:
            development = exp['name'] == 'tiny_hill_two_city_fifty_turns'
            policy = development or exp['name'] in ('tiny_map_policy_completion', 'tiny_map_policy_completion_plot_init')
            fighting = development or exp['name'] == 'tiny_map_combat_promotion'
            worker = fighting or exp['name'] == 'tiny_map_worker_farm'
            check_city_effects(run_dir, exp, turns=50 if development else 30 if fighting else 29 if policy else 27 if worker else 5,
                               require_completed=policy or worker)
            if development:
                if len([c for c in exp['actions'] if c['type'] == 'found']) != 2:
                    raise Refused('P2.5 development fixture requires exactly two observed foundings')
                validate_city_health(snapdiff.load(os.path.join(run_dir, 'snap_final.json')))
            if policy:
                check_policy_effects(run_dir, exp)
            if worker:
                check_worker_effects(run_dir, exp, yield_delta=(1, 0, 0))
            if fighting:
                if not development and len([c for c in exp['actions'] if c['type'] == 'promote']) != 1:
                    raise Refused('P2.4 combat fixture requires exactly one earned promotion')
                check_combat_effects(run_dir, exp, promotion_heal=10)
            if exp.get('intro_greeting', 'reject') != 'close':
                raise Refused('city smoke requires an explicitly declared intro_greeting close policy')
            with open(os.path.join(run_dir, 'events.jsonl'), encoding='utf-8') as f:
                lines = list(f)
            if any(not line.endswith('\n') for line in lines):
                raise Refused('truncated greeting event')
            events = [json.loads(line, object_pairs_hook=unique_object) for line in lines]
            expected = [dict(seq=1, turn=3 if development else 2, phase='engine_callback', type='intro_greeting',
                             **{'from': 1}, state=0, animation=1, data=-1, action='close')]
            difference = snapdiff.first_diff(events, expected)
            if difference:
                raise Refused('intro greeting events: ' + snapdiff.describe(difference))
        except (OSError, ValueError, Refused, KeyError, TypeError) as e:
            problems.append(f'city effects: {e}')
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


def run_once(a, n, stamp, git, defines):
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
    for key in ('save', 'map'):
        src = getattr(a, key)
        if src is None:
            continue
        src = os.path.abspath(src)
        dst = src                                       # a missing fixture goes through as is: the host must say exit 3
        if os.path.isfile(src):
            dst = os.path.join(run_dir, os.path.basename(src))
            shutil.copy2(src, dst)
        cmd += [f'--{key}', dst]
        inputs[key] = {'source': file_info(src), 'copy': file_info(dst)}
    for key in ('turns', 'command', 'inject', 'seed', 'post_load', 'diagnostics'):
        if getattr(a, key) is not None:
            cmd += ['--' + key.replace('_', '-'), str(getattr(a, key))]
    if a.observe_players:
        cmd += ['--observe-players', ','.join(map(str, a.observe_players))]
    references = {}
    if exp:
        cmd += ['--intro-greeting', exp.get('intro_greeting', 'reject')]
        with open(os.path.join(run_dir, 'experiment.json'), 'w', encoding='utf-8') as f:
            json.dump(exp, f, indent=2)
        actions = os.path.join(run_dir, 'actions.txt')
        pathlib.Path(actions).write_text(action_text(exp['actions']), encoding='ascii')
        cmd += (['--actions', actions] if not a.session_client else []) + ['--command', 'none']
        inputs['experiment'] = file_info(os.path.abspath(a.experiment))
        inputs['actions'] = file_info(actions)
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
        cmd = [a.session_client, 'session', '--host', host, '--actions', actions, '--out', run_dir,
               '--timeout-ms', str(max(1, int(a.timeout * 1000))), '--'] + cmd[2 if host.endswith('.py') else 1:]
    started = datetime.datetime.now(datetime.timezone.utc)
    manifest = {'scenario': a.scenario, 'repetition': n, 'repeat': a.repeat, 'started_utc': started.isoformat(),
                'timeout_s': a.timeout, 'command_line': cmd, 'runner_argv': sys.argv, 'git': git,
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
    """Compare every combat and observed city damage callback, including earlier AI events."""
    problems = []
    journals = [('combat.jsonl', read_combat_events)]
    if any(os.path.isfile(os.path.join(d, 'city_damage.jsonl')) for d in run_dirs):
        journals.append(('city_damage.jsonl', read_city_damage))
    for name, read in journals:
        base = None
        for directory in run_dirs:
            try:
                events = read(directory)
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
    summary = {
        'execution': {'status': 'PASS' if records and all(r['verdict'] == 'PASS' for r in records) else 'FAIL', 'runs': len(records)},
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
    p.add_argument('--turns', type=int)
    p.add_argument('--seed', type=int)
    p.add_argument('--post-load', choices=['water', 'landmasses', 'baseline'], help='landmasses (host default) calls ICvMap1::RecalculateLandmasses after load, matching the original client map block; water is the earlier water-flag-only restore; baseline disables both for regression proof')
    p.add_argument('--diagnostics', choices=['full', 'final'])
    p.add_argument('--observe-players', type=parse_observe_players, default=[], help='ordered player views, e.g. 0,1; new games only')
    p.add_argument('--command', choices=['move', 'none'])
    p.add_argument('--inject', help='host fault injection: assert, dllassert, unsupported, hang, crash, stuckturn')
    for key in ('db_source', 'text_source', 'dll', 'game', 'host', 'runs_dir'):
        p.add_argument('--' + key.replace('_', '-'), dest=key, default=DEFAULTS[key], help=f'default {DEFAULTS[key]}')
    a = p.parse_args(argv)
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
        if a.experiment_data and any(c['type'] == 'attack' for c in a.experiment_data['actions']):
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
    ok = ok and summary['conformance']['status'] != 'FAIL' and summary['trace_repeatability']['status'] != 'FAIL'
    print(f'{sum(r["verdict"] == "PASS" for r in records)}/{len(records)} execution PASS; overall {"PASS" if ok else "FAIL"}')
    return (0 if ok else 1), records


if __name__ == '__main__':
    sys.exit(main()[0])
