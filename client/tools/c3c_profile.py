"""Freeze C3c DATA through our loaders, with a separately named runtime fixture.

No game binaries are opened. Owner databases are immutable inputs; all copies
and generated profiles stay in client/out. No credential value is exported.
"""
import argparse
import configparser
from contextlib import closing
import copy
import ctypes
import hashlib
import json
from pathlib import Path
import sqlite3

from asset_inventory import Corpus, GAME, MODS
from m1_profile import destination, prepare


def snapshot(corpus, source):
    for suffix in ('-wal', '-shm', '-journal'):
        if Path(str(source) + suffix).exists():
            raise ValueError(f'profile requires stable SQLite snapshot: {source.name}{suffix}')
    data = corpus.read(source)
    digest = hashlib.sha256(data).hexdigest()
    target = destination(Path('client/out/data') / f'{source.stem}-{digest[:12]}.db')
    if target.exists():
        if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            raise ValueError('existing immutable snapshot hash mismatch')
    else:
        target.write_bytes(data)
    return dict(file=str(target), sha256=digest, source=corpus.key(source), role='DATA snapshot; live FrontEnd NOT VERIFIED')


def rows(snapshot, sql, args=()):
    with closing(sqlite3.connect(Path(snapshot['file']).as_uri() + '?mode=ro&immutable=1', uri=True)) as db:
        db.row_factory = sqlite3.Row
        return [dict(row) for row in db.execute(sql, args)]


def ini(corpus, path, section=None):
    parser = configparser.ConfigParser(interpolation=None, strict=False)
    parser.optionxform = str
    text = corpus.read(path).decode('utf-8-sig')
    parser.read_string((f'[{section}]\n' if section else '') + text)
    return {s: dict(parser[s]) for s in parser.sections()}


def option_fields():
    """The contract table supplies names/types/DATA field mappings, never defaults."""
    contract = Path(__file__).resolve().parents[1] / 'spec/contracts/C2-OPTIONS-menu.md'
    for line in contract.read_text(encoding='utf-8').splitlines():
        if not line.startswith('| ') or '_Cached' not in line:
            continue
        members, kind, field = [x.strip() for x in line.split('|')[1:4]]
        if len(field) < 3 or field[1] != '.' or field[0] not in 'GIATDLR':
            continue
        fields = field.split(',') if 'two numbers' in kind else [field]
        fields = [f.strip().split('=')[0] for f in fields]
        yield members.split(', '), kind.split()[0], [f if '.' in f else fields[0][:2] + f for f in fields]


def options_from_ini(user, graphics):
    sections = dict(G=(user, 'GameSettings'), I=(user, 'InterfaceSettings'), A=(user, 'AutoSave'),
                    T=(user, 'TutorialSettings'), D=(graphics, 'GraphicsDetailSettings'),
                    L=(graphics, 'LeaderheadSettings'), R=(graphics, 'UserSettings'))
    result = {}
    for members, kind, fields in option_fields():
        values = []
        for field in fields:
            data, section = sections[field[0]]
            raw = data[section][field[2:]]
            values.append(bool(int(raw)) if kind == 'boolean' else float(raw) if kind in ('number', 'two') else raw)
        for member in members:
            result[member.removesuffix('_Cached')] = values if kind == 'two' else values[0]
    return result


def desktop_metrics():
    user32 = ctypes.WinDLL('user32', use_last_error=True)
    context = user32.SetThreadDpiAwarenessContext
    context.argtypes, context.restype = [ctypes.c_void_p], ctypes.c_void_p
    previous = context(ctypes.c_void_p(-2))  # Match client.exe's system-DPI-aware manifest.
    if not previous:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        result = [user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)]
        if min(result) <= 0:
            raise ValueError('invalid primary desktop metrics')
        return result
    finally:
        context(previous)


def freeze(game, mods, inputs):
    profile = prepare(game, mods, inputs)
    corpus = Corpus({'game': game, 'mods': mods, 'user': mods.parent})
    db = snapshot(corpus, mods.parent / 'cache/Civ5DebugDatabase.db')
    localization = snapshot(corpus, mods.parent / 'cache/Localization-Merged.db')
    history = snapshot(corpus, mods.parent / 'cache/Civ5UserHistoryDatabase.db')
    config = ini(corpus, mods.parent / 'config.ini')
    user = ini(corpus, mods.parent / 'UserSettings.ini')
    graphics = ini(corpus, mods.parent / 'GraphicsSettingsDX11.ini')
    launcher = ini(corpus, game / 'civ5_uiscale.ini', 'launcher')
    # Whitelist the settings consumed by the adapter; never serialize passwords.
    setting_names = ('LastCiv LastSpeed LastMapScript LastMapSize LastMapScriptRandom LastMapSizeRandom '
                     'LastDifficulty PersistAdvancedSettings').split()
    settings = {key: config['UserSettings'][key] for key in setting_names}
    for key in setting_names:
        if key != 'LastMapScript':
            settings[key] = int(settings[key])
    for key in ('LastMapScriptRandom', 'LastMapSizeRandom', 'PersistAdvancedSettings'):
        settings[key] = bool(settings[key])
    language = next(values['Language'] for values in config.values() if 'Language' in values)
    if language != 'en_US':
        raise ValueError(f'uncontracted language snapshot: {language}')
    options = options_from_ini(user, graphics)
    persisted_mode = options['GetResolution']
    # Native ordered DXGI mode identities and cache initialization await Astra.
    modes = [[1280, 720, 60, 0, 0, 0], [1920, 1080, 60, 0, 0, 0], [3840, 2160, 60, 0, 0, 0]]
    options['GetResolution'] = 2
    options['GetTurnNotifySmtpPassword'] = ''
    desktop = desktop_metrics()
    defines = {r['Name']: r['Value'] for r in rows(db, 'SELECT Name, Value FROM Defines')}
    bounds = {k: int(defines[k]) for k in ('MAX_PLAYERS', 'MAX_CIV_PLAYERS', 'MAX_MAJOR_CIVS')}
    if bounds['MAX_PLAYERS'] <= bounds['MAX_CIV_PLAYERS']:
        raise ValueError('profile slots cannot satisfy inclusive EUI bound')
    handicap = int(defines['STANDARD_HANDICAP'])
    initial = dict(game_type=0, internet=False, private_game=False, game_started=False,
        map_script='', random_map_script=False, random_world_size=False, world_size=2,
        game_speed=int(defines['STANDARD_GAMESPEED']), era=int(defines['STANDARD_ERA']),
        num_minor_civs=-1, max_turns=0, active_player=-1, load_wb_scenario=False,
        persist_settings=False, quick_combat=False, quick_movement=False, turn_timer=0,
        game_options={}, map_options={}, victories={}, slots={})
    for i in range(bounds['MAX_PLAYERS']):
        initial['slots'][str(i)] = dict(civilization=-1, color=-1, handicap=handicap, team=i,
            status=2, claim=0, ready=False, leader_name='', civilization_description='',
            civilization_short_description='', civilization_adjective='', nickname='', password='')
    advanced = {table: rows(history, 'SELECT * FROM ' + table) for table in (
        'AdvancedSettings', 'AdvancedSettings_Civilizations', 'AdvancedSettings_DisabledVictoryTypes',
        'AdvancedSettings_GameOptions', 'AdvancedSettings_MapOptions')}
    availability = {}
    for name in {settings['LastMapScript'], *(r['MapType'] for r in advanced['AdvancedSettings'] if r['MapType'])}:
        path = Path(name)
        if not path.is_absolute():
            path = game / path
        availability[name] = path.is_file()
        if path.is_file():
            corpus.record(path)
    profile.update(schema='C3c-cold-menu-profile-1', name='C3c-debug-snapshot-runtime-fixture-v1',
        owner_parity='NOT VERIFIED', database=db, localization=dict(localization, language=language),
        history=history, settings={'UserSettings': settings}, advanced_settings=advanced,
        file_availability=availability, pregame_bounds=bounds, initial_pregame=initial,
        launcher_settings=launcher,
        provenance=dict(database='owner last-game Debug DATA; live FrontEnd not captured',
            pregame='open VP computational fixture; installed DLL defaults/bounds NOT VERIFIED',
            display='primary desktop measured by GetSystemMetrics in system-DPI-aware context; ordered modes are named fixture',
            persisted_FSResID=persisted_mode, mode_index='fixture index 2, not owner FSResID',
            options='whitelisted INI DATA; committed/cache equality is a fixture choice',
            credential='fixture absent; owner presence UNKNOWN, no credential provider read or value exported',
            capabilities='fixture AA 0/1/2/4/8, medium leader and GPU decode true; owner UNKNOWN'))
    state = profile['provider_state']
    state.update(cold_frontend=True, mode_list=modes, desktop=desktop,
                 medium_leaders_allowed=True, aa_samples=[0, 1, 2, 4, 8], gpu_decode=True,
                 smtp_credential_present=False, committed_options=options, cached_options=copy.deepcopy(options))
    state.update(active_language=language,
                 language_tables={table: rows(localization, 'SELECT * FROM ' + table)
                                  for table in ('Languages', 'SpokenLanguages')},
                 settings={'Language': language, 'AudioLanguage': next(
                     values['AudioLanguage'] for values in config.values() if 'AudioLanguage' in values)},
                 audio_initialized=True, sound_types_file='game/Assets/Sounds/XML/AudioParams.xml',
                 persisted_volumes={key: int(user.get('User Settings', {}).get(key, 100))
                                    for key in ('Music.Volume', 'Effects.Volume', 'Speech.Volume', 'Ambience.Volume')})
    corpus.record(game / 'Assets/Sounds/XML/AudioParams.xml')
    corpus.record(game / 'Locale/icudt44l.dat')
    profile['provenance'].update(audio='initialized own read-only knob model fixture; four persisted percentages; native readiness UNKNOWN',
        locale='language rows from this hashed localization snapshot; explicit en_US Windows ICU backend, full ICU 4.4 parity NOT VERIFIED')
    profile['data_reads'].update(corpus.reads)
    corpus.check_unchanged()
    return profile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--install', type=Path, default=GAME)
    parser.add_argument('--mods', type=Path, default=MODS)
    parser.add_argument('--inputs', type=Path, default=Path('client/m1-inputs.json'))
    parser.add_argument('--out', type=Path, default=Path('client/out/c3c-profile.json'))
    parser.add_argument('--selected-ui-set', default='Expansion2', help='C2-LOAD-25 declared UI set; owner source parity unknown')
    parser.add_argument('--ui-platform', default='PC')
    args = parser.parse_args()
    inputs = json.loads(args.inputs.read_text(encoding='utf-8'))
    inputs.update(selected_ui_set=args.selected_ui_set, current_platform=args.ui_platform)
    profile = freeze(args.install.resolve(), args.mods.resolve(), inputs)
    destination(args.out).write_text(json.dumps(profile, indent=2) + '\n', encoding='utf-8')
    print(profile['name'], 'owner parity NOT VERIFIED;', len(profile['data_reads']), 'DATA identities')


if __name__ == '__main__':
    main()
