"""C5z: the game mode checked without a person (decision 175 admission).

python client/tools/play_smoke.py --data E:\\civ5-c5z-20261021\\play --saves E:\\civ5-c5z-20261021\\saves --label s1
                                  [--save NAME|PATH.Civ5Save] [--previews DIR] [--cap-gb 8]

Runs play.py (game mode) twice with CIV5_PLAY_STATE=1. The client then publishes what its window shows
(client/out/play-state.json: phase, turn, popups, the visible enabled original controls with their window points, own
units and the head unit's legal moves) and takes a preview when asked; all input goes to the client's own window as
ordinary posted mouse/keyboard messages (the queue real input uses), never through the M3/M4 driver.

Pass 1 (MainMenu -> Load Game -> owner's private import; explicit --save is separately qualified): select an own unit via its original ribbon button or map tile; if every own unit
has zero movement, first complete one ordinary End Turn and retain that observation. Move with a right click, End Turn
(answering what the turn shows with the first offered original control), wait for the next turn,
save through TopPanel Menu -> GameMenu -> SaveMenu, exit through GameMenu -> Exit.
Pass 2: the original MainMenu -> Single Player -> Load Game -> the pass-1 save -> LoadScreen Continue -> world;
check the turn, exit through GameMenu.
Checks: the window lived until the menu exit, a native move and T+1 in the decision journal, the save published and loaded, peak process commit
memory <= cap, no client process left. Writes stand/evidence/c5z-<label>.json-ready rows to DATA\\smoke-<label>.json.
"""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import play

REPO = Path(__file__).resolve().parents[2]
user32 = ctypes.WinDLL('user32', use_last_error=True)
user32.PostMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
user32.IsWindow.argtypes = [ctypes.c_void_p]
user32.GetWindowDpiAwarenessContext.argtypes = [ctypes.c_void_p]
user32.GetWindowDpiAwarenessContext.restype = ctypes.c_void_p
user32.SetThreadDpiAwarenessContext.argtypes = [ctypes.c_void_p]
user32.SetThreadDpiAwarenessContext.restype = ctypes.c_void_p
WM_MOUSEMOVE, WM_LBUTTONDOWN, WM_LBUTTONUP, WM_RBUTTONDOWN, WM_RBUTTONUP = 0x200, 0x201, 0x202, 0x204, 0x205
WM_KEYDOWN, WM_KEYUP, WM_CHAR, WM_CLOSE = 0x100, 0x101, 0x102, 0x10
LEADER = ('discussiondialog.xml', 'leaderheadroot.xml', 'diplotrade.xml')
SPLASH = ('techawardpopup.xml', 'wonderpopup.xml', 'neweraPopup.xml', 'goldenagepopup.xml', 'naturalwonderpopup.xml',
          'greatpersonrewardpopup.xml', 'goodyhutpopup.xml', 'barbariancamppopup.xml', 'textpopup.xml')


class Window:
    def __init__(self, out, log, proc=None):
        self.out, self.log, self.state, self.hwnd, self.proc = out, log, {}, None, proc

    def read(self):
        try:
            self.state = json.loads((self.out / 'play-state.json').read_text(encoding='utf-8'))
            self.hwnd = int(self.state['hwnd'])
        except (OSError, ValueError, KeyError):
            pass
        return self.state

    def wait(self, what, pred, timeout=900):
        end = time.time() + timeout
        while time.time() < end:
            st = self.read()
            if st and pred(st):
                return st
            assert not self.proc or self.proc.poll() is None, 'play.py exited while waiting for ' + what
            time.sleep(0.5)
        raise AssertionError('timeout waiting for ' + what + ': ' + json.dumps({k: self.state.get(k) for k in ('phase', 'turn', 'pending', 'kind', 'popups')}))

    def alive(self):
        return bool(self.hwnd) and bool(user32.IsWindow(self.hwnd))

    def post(self, msg, w=0, l=0):
        assert self.alive(), 'client window gone before the menu exit'
        # The published points are client pixels; an unaware sender is virtualized at non-100% desktop DPI.
        context = user32.GetWindowDpiAwarenessContext(self.hwnd)
        if not context:
            raise AssertionError('client DPI context unavailable')
        previous = user32.SetThreadDpiAwarenessContext(context)
        if not previous:
            raise AssertionError('cannot match client DPI context')
        try:
            if not user32.PostMessageW(self.hwnd, msg, w, l):
                raise AssertionError('PostMessageW failed')
        finally:
            if not user32.SetThreadDpiAwarenessContext(previous):
                raise AssertionError('cannot restore sender DPI context')

    def record(self, row):
        self.log.append(row)
        with (self.out / 'play-smoke-input.jsonl').open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(row) + '\n')

    def click(self, at, right=False, why='', timeout=900):
        before = self.read().get('input_serial', 0)
        phase = self.state.get('phase')
        x, y = int(at[0]), int(at[1])
        l = (y << 16) | (x & 0xFFFF)
        self.record(dict(t=round(time.time(), 1), input='right' if right else 'click', at=[x, y], why=why))
        self.post(WM_MOUSEMOVE, 0, l)
        self.post(WM_RBUTTONDOWN if right else WM_LBUTTONDOWN, 2 if right else 1, l)
        self.post(WM_RBUTTONUP if right else WM_LBUTTONUP, 0, l)
        self.wait('mouse input consumed: ' + why, lambda s: s.get('input_serial', 0) > before or s.get('phase') != phase or not self.alive(), timeout)

    def key(self, vk, why=''):
        before = self.read().get('input_serial', 0)
        self.record(dict(t=round(time.time(), 1), input='key', vk=vk, why=why))
        self.post(WM_KEYDOWN, vk, 1)
        self.post(WM_KEYUP, vk, 0xC0000001)
        self.wait('key input consumed: ' + why, lambda s: s.get('input_serial', 0) > before or not self.alive(), 900)

    def type(self, text):
        # As a person replacing the default name: Backspace over it, then the characters. (A posted Ctrl+A would not
        # hold the real Ctrl, so the window's TranslateMessage would add the layout's letter for A.)
        for _ in range(64):
            self.post(WM_KEYDOWN, 0x08, 1); self.post(WM_KEYUP, 0x08, 0xC0000001)
        for ch in text:
            self.post(WM_CHAR, ord(ch), 1)
        time.sleep(1.0)

    def control(self, xml, id_, text=None, fresh=True):
        st = self.read() if fresh else self.state
        for c in st.get('controls', []):
            if c['xml'].lower() == xml.lower() and c['id'] == id_ and (text is None or text in c.get('text', '')):
                return c
        return None

    def press(self, xml, id_, text=None, timeout=120):
        c = self.wait(xml + '/' + id_, lambda st: self.control(xml, id_, text, fresh=False), timeout)
        c = self.control(xml, id_, text)
        self.click(c['at'], why=xml + '/' + id_)

    def shot(self, name, previews):
        if not previews:
            return None
        target = self.out / ('play-shot-' + name + '.png')
        (self.out / 'play-shot.txt').write_text(name)
        end = time.time() + 60
        while time.time() < end and ((self.out / 'play-shot.txt').exists() or not target.exists()):
            time.sleep(0.5)
        time.sleep(1.0)
        from PIL import Image  # previews 1917x1060 (half of 3834x2120)
        previews.mkdir(parents=True, exist_ok=True)
        preview = previews / (name + '.png')
        Image.open(target).resize((1917, 1060), Image.LANCZOS).save(preview)
        target.unlink()
        return dict(name=name, sha256=hashlib.sha256(preview.read_bytes()).hexdigest())


def yield_visual_check(on, off, restored):
    """Stationary T130 fixture: glyph pixels removed by OFF must return at the same places."""
    from PIL import Image, ImageChops
    with Image.open(on) as a, Image.open(off) as b, Image.open(restored) as c:
        assert a.size == b.size == c.size and min(a.size) >= 500, 'yield frame dimensions differ or are too small'
        # Interior of the accepted Rome viewport, excluding every HUD/minimap/clock edge.
        w, h = a.size
        region = tuple(round(v * extent / original) for v, extent, original in
                       ((1000, w, 3834), (250, h, 2120), (3200, w, 3834), (1650, h, 2120)))
        a, b, c = [im.convert('RGB').crop(region) for im in (a, b, c)]
        def mask(left, right):
            channels = ImageChops.difference(left, right).split()
            return ImageChops.lighter(ImageChops.lighter(*channels[:2]), channels[2]).point(lambda v: 255 if v else 0)
        removed, returned, drift = mask(a, b), mask(b, c), mask(a, c)
        changed = removed.histogram()[255]
        recovered = ImageChops.multiply(removed, ImageChops.invert(drift)).histogram()[255]
        unexpected = ImageChops.multiply(ImageChops.invert(removed), drift).histogram()[255]
        minimum = max(256, round(a.width * a.height * .0001))
        checks = dict(glyphs_removed=minimum <= changed <= a.width * a.height * .1,
                      glyphs_restored=changed >= minimum and recovered >= changed * .99,
                      world_unchanged_outside_glyphs=unexpected <= max(32, changed * .01))
        return dict(region=list(region), removed_pixels=changed, returned_pixels=returned.histogram()[255],
                    recovered_pixels=recovered, unexpected_pixels=unexpected, minimum_pixels=minimum,
                    checks=checks, status='PASS' if all(checks.values()) else 'FAIL')


def yield_roundtrip(win, saves, directory):
    """Record first, judge afterwards; a failed optional check still permits the original menu exit."""
    directory.mkdir(parents=True, exist_ok=False)
    result = dict(status='FAIL', captures={}, controls=[], errors=[])
    preference = saves / 'play-map-preferences.json'
    baseline, attempted = None, False
    def shape(values):
        return set(values) == {'GridOn', 'ResourceOn', 'YieldOn'} and all(type(v) is bool for v in values.values())
    def write(name, value):
        path = directory / name
        path.write_text(json.dumps(value, indent=1), encoding='utf-8')
        return path
    def pin(path):
        data = path.read_bytes()
        return dict(path=str(path.resolve()), bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    def options_open():
        return any(win.control('minimappanel.xml', id_) for id_ in ('ShowYield', 'ShowResources', 'ShowGrid', 'HideRecommendation'))
    def press(id_):
        win.wait('original MiniMapPanel/' + id_,
                 lambda st: win.control('minimappanel.xml', id_, fresh=False), 20)
        control = win.control('minimappanel.xml', id_)
        result['controls'].append(dict(control))
        win.click(control['at'], why='minimappanel.xml/' + id_, timeout=20)
    def panel(opened):
        if options_open() != opened:
            press('MapOptionsButton')
        win.wait('Map Options ' + ('open' if opened else 'closed'), lambda st: options_open() == opened, 20)
    def capture(name):
        row = dict(state_before=win.read())
        result['captures'][name] = row
        write(name + '.json', row)
        native = win.out / ('play-shot-yields-' + name + '.png')
        request = win.out / 'play-shot.txt'
        assert not native.exists() and not request.exists(), 'yield screenshot request would overwrite existing evidence'
        request.write_text('yields-' + name)
        win.wait('native yield PNG ' + name, lambda st: not request.exists() and native.exists(), 60)
        data = native.read_bytes()
        assert data.startswith(b'\x89PNG\r\n\x1a\n') and data.endswith(b'IEND\xaeB`\x82'), 'incomplete native yield PNG'
        frozen = directory / (name + '.png')
        with frozen.open('xb') as stream:
            stream.write(data)
        row.update(state=win.read(), native_png=pin(native), png=pin(frozen))
        if preference.exists():
            frozen_preference = directory / (name + '-preferences.json')
            with frozen_preference.open('xb') as stream:
                stream.write(preference.read_bytes())
            row.update(native_preference=pin(preference), preference=pin(frozen_preference), values=json.loads(frozen_preference.read_text()))
        else:
            row['preference'] = dict(path=str(preference.resolve()), absent=True)
        write(name + '.json', row)
    commands = win.out / 'run/commands.jsonl'
    before_commands = commands.read_bytes() if commands.exists() else b''
    (directory / 'commands-before.jsonl').write_bytes(before_commands)
    result['input_start'] = len(win.log)
    try:
        if preference.exists():
            baseline = json.loads(preference.read_text())
            result['baseline'] = dict(source=pin(preference), kind='native preference', values=baseline)
        else:
            profile = win.out / 'sv-profile.json'
            provider = json.loads(profile.read_text())['provider_state']
            options = provider['current_options'] if 'current_options' in provider else provider['committed_options']
            baseline = {key: options['Get' + key] for key in ('GridOn', 'ResourceOn', 'YieldOn')}
            result['baseline'] = dict(source=pin(profile), kind='runtime profile options; native preference absent', values=baseline)
        assert shape(baseline), 'initial native map preference shape unavailable'
        assert not options_open(), 'Map Options already open before roundtrip'
        capture('on')
        assert baseline['YieldOn'] is True, 'ON/OFF/ON fixture requires initial YieldOn=true; no toggles attempted'
        initial = result['captures']['on']['state']
        assert initial.get('phase') == 'world' and initial.get('turn') == 130 and not any(
            initial.get(key) for key in ('pending', 'popups', 'error', 'read_error', 'core_failure')), 'stationary T130 fixture unavailable'
        press('MapOptionsButton')
        win.wait('original Yield Icons checkbox', lambda st: win.control('minimappanel.xml', 'ShowYield'), 20)
        attempted = True
        press('ShowYield')
        win.wait('native YieldOn false', lambda st: preference.exists() and
                 json.loads(preference.read_text()).get('YieldOn') is False, 20)
        panel(False)
        capture('off')
        panel(True)
        press('ShowYield')
        win.wait('native YieldOn true', lambda st: preference.exists() and
                 json.loads(preference.read_text()).get('YieldOn') is True, 20)
        panel(False)
        capture('restored')
    except Exception as error:
        result['errors'].append(str(error))
    finally:
        # Restore the original display setting even when recording or a semantic check fails.
        try:
            if attempted and preference.exists() and json.loads(preference.read_text()).get('YieldOn') != baseline['YieldOn']:
                panel(True)
                press('ShowYield')
                win.wait('restore original native YieldOn', lambda st: preference.exists() and
                         json.loads(preference.read_text()).get('YieldOn') == baseline['YieldOn'], 20)
        except Exception as error:
            result['errors'].append('restore Yield Icons: ' + str(error))
        try:
            panel(False)
        except Exception as error:
            result['errors'].append('close Map Options: ' + str(error))
    try:
        (directory / 'commands-after.jsonl').write_bytes(commands.read_bytes() if commands.exists() else b'')
        result['input_end'] = len(win.log)
        captures = result['captures']
        assert all(captures.get(name, {}).get('png') for name in ('on', 'off', 'restored')), 'incomplete yield image triplet'
        on, off, restored = [captures[name] for name in ('on', 'off', 'restored')]
        keys = ('phase', 'turn', 'sequence', 'phase_core', 'client_pixels', 'backbuffer_pixels', 'scale', 'world')
        stable = lambda st: {key: st.get(key) for key in keys}
        states = [row[key] for row in (on, off, restored) for key in ('state_before', 'state')]
        assert all(stable(st) == stable(states[0]) and st.get('phase') == 'world' and st.get('turn') == 130 and
                   not any(st.get(key) for key in ('pending', 'popups', 'error', 'read_error', 'core_failure')) and
                   not any(c['xml'].lower() == 'minimappanel.xml' and c['id'] in ('ShowYield', 'ShowResources', 'ShowGrid', 'HideRecommendation')
                           for c in st.get('controls', [])) for st in states), 'world/camera changed or Map Options/error remained visible'
        assert shape(off['values']) and shape(restored['values']), 'invalid native map preference shape'
        assert off['values'] == dict(baseline, YieldOn=False) and restored['values'] == baseline, 'yield/resource/grid preference roundtrip failed'
        assert before_commands == (commands.read_bytes() if commands.exists() else b''), 'display toggle issued a gameplay command'
        result['visual'] = yield_visual_check(*(Path(row['png']['path']) for row in (on, off, restored)))
        assert result['visual']['status'] == 'PASS', 'yield glyphs failed world-only restoration check'
        assert not result['errors'], 'yield recording/input failed'
        result['status'] = 'PASS'
    except Exception as error:
        result['errors'].append(str(error))
    result['files'] = [pin(path) for path in sorted(directory.iterdir()) if path.is_file()]
    write('result.json', result)
    return dict(path=str((directory / 'result.json').resolve()), sha256=pin(directory / 'result.json')['sha256'], status=result['status'])


def select_unit(win, unit):
    state = win.read()
    buttons = [c for c in state.get('controls', []) if c.get('xml', '').lower() == 'unitpanel.xml'
               and c.get('id') == 'Button' and c.get('void1') == unit['unit']]
    assert len(buttons) <= 1, 'ambiguous original unit ribbon selection'
    if buttons:
        # Published control centres already pass the client's actual HUD hit test.
        point, route = buttons[0]['at'], 'original UnitPanel ribbon'
    else:
        visible = next((u for u in state.get('world', {}).get('units', []) if u['unit'] == unit['unit']), None)
        assert visible, 'unit is no longer visible and has no original ribbon selection'
        point, route = visible['screen'], 'map'
    win.click(point, why='select unit %d via %s' % (unit['unit'], route))
    return win.read()


def accepted_unit_order(command, requests):
    if command.get('type') not in ('fortify', 'sleep') or command.get('phase') != 'human_active' or \
            not all(isinstance(command.get(k), int) for k in ('seq', 'turn', 'player', 'unit')):
        return False
    request = '1 {seq} {turn} {phase} {player} {unit} {type} -1 -1 -'.format(**command)
    replies = [r.get('reply', {}) for r in requests if r.get('request') == request]
    return len(replies) == 1 and replies[0].get('status') == 'ok' and replies[0].get('id') == command['seq'] and \
        replies[0].get('turn') == command['turn'] and replies[0].get('active_player') == command['player']


def unit_order(win, result, end_button):
    # The original EndTurn handler selects GetFirstReadyUnit; the previous head may already be finished.
    win.click(end_button['at'], why='End Turn selects the next ready unit')
    st = win.read()
    end_button = win.control('actioninfopanel.xml', 'EndTurnButton', fresh=False)
    if st.get('pending') or st.get('popups') or not end_button or 'UNIT' not in end_button.get('text', '').upper():
        return
    unit, turn, sequence = st.get('world', {}).get('head', -1), st.get('turn'), st.get('sequence')
    offered = [c for c in st.get('controls', []) if c.get('xml') == 'unitpanel.xml' and c.get('id') == 'UnitActionButton'
               and c.get('action') in ('MISSION_FORTIFY', 'MISSION_SLEEP')]
    assert unit >= 0 and offered, 'ready unit has no offered supported Fortify/Sleep control'
    action = next((c for c in offered if c['action'] == 'MISSION_FORTIFY'), offered[0])
    use_f = not result.get('hotkey_f') and unit == result.get('moved', {}).get('unit') and \
        result.get('initial_unit_types', {}).get(str(unit)) == 'UNIT_WARRIOR' and action['action'] == 'MISSION_FORTIFY'
    mark = len(journal(win.out))
    if use_f:
        win.key(0x46, why='F for original offered Fortify on the moved warrior')
    else:
        win.click(action['at'], why='original UnitPanel ' + action['action'])
    def completed(current):
        errors = [r for r in journal(win.out)[mark:] if r.get('kind') in ('input_error', 'settle_error')]
        assert not errors, 'unit order refused: ' + str(errors)
        return current.get('sequence', sequence) > sequence
    after = win.wait('native unit order', completed, 120)
    commands = [json.loads(line) for line in (win.out / 'run/commands.jsonl').read_text().splitlines()]
    expected = 'fortify' if action['action'] == 'MISSION_FORTIFY' else 'sleep'
    native = [c for c in commands if c.get('seq') == sequence and c.get('turn') == turn and c.get('unit') == unit and c.get('type') == expected]
    assert len(native) == 1, 'unit order did not submit the exact native mission for the selected unit'
    requests = [json.loads(line) for line in (win.out / 'run/core_requests.jsonl').read_text().splitlines()]
    assert accepted_unit_order(native[0], requests), 'unit order native reply was not ok for the exact request'
    result.setdefault('unit_orders', []).append(dict(unit=unit, turn=turn, action=action, command=native[0], input='F' if use_f else 'button'))
    if use_f:
        keys = [(i, r) for i, r in enumerate(journal(win.out)[mark:], mark) if r.get('kind') == 'key' and r.get('vk') == 0x46]
        assert len(keys) == 1 and keys[0][1].get('hotkey', {}).get('id') == action['void1'], 'F dispatched a different action or no action; no fallback'
        result['hotkey_f'] = dict(unit=unit, turn=turn, vk=0x46, offered=action, sequence=[sequence, after['sequence']], journal_index=keys[0][0])


def answer(win, log):
    """One step of whatever the turn shows, with the first offered original control (as the M4 policy)."""
    st = win.read()
    popups = [p.lower() for p in st.get('popups', [])]
    controls = st.get('controls', [])
    def first(xml, ids):
        for i in ids:
            for c in controls:
                if c['xml'].lower() == xml and c['id'] == i:
                    return c
    for xml in SPLASH:
        c = first(xml.lower(), ('ContinueButton', 'CloseButton'))
        if c:
            return win.click(c['at'], why='splash ' + xml)
    for xml, ids in (('discussiondialog.xml', ('BackButton', 'Button1', 'Button2')), ('diplotrade.xml', ('CancelButton',)),
                     ('leaderheadroot.xml', ('BackButton',))):
        c = first(xml, ids)
        if c:
            return win.click(c['at'], why='diplomacy ' + xml + '/' + c['id'])
    c = first('cityview.xml', ('Button',))
    if c:
        return win.click(c['at'], why='production first list item')
    c = first('eventchoicepopupcity.xml', ('Button',))
    if c and not getattr(win, 'event_selected', False):
        win.event_selected = True
        return win.click(c['at'], why='city event first choice')
    c = first('eventchoicepopupcity.xml', ('ConfirmButton',))
    if c:
        return win.click(c['at'], why='city event confirm')
    techs = [c for c in controls if c['xml'].lower() == 'techtree.xml' and c['id'] == 'TechButton']
    if techs:
        k = getattr(win, 'tech_try', 0)
        win.tech_try = k + 1
        return win.click(techs[k % len(techs)]['at'], why='research TechButton #%d' % k)
    if st.get('pending') and st.get('kind') == 'mandatory_choice':  # the blocking notification opens its chooser
        special = [c for c in controls if c['xml'].lower() == 'notificationpanel.xml' and c['id'] != 'Button']
        if special:
            return win.click(special[0]['at'], why='blocking notification ' + special[0]['id'])
    c = first('actioninfopanel.xml', ('EndTurnButton',))
    if c and 'UNIT' in c.get('text', '').upper():
        return unit_order(win, log, c)
    if c:
        return win.click(c['at'], why='End Turn (or its next mandatory item)')
    return win.key(0x1B, why='Escape (nothing to answer)')


def journal(out):
    p = out / 'c5z-play-journal.jsonl'
    return [json.loads(line) for line in p.read_text(encoding='utf-8').splitlines()] if p.exists() else []


def front_load(win, name, back_escape=False):
    win.wait('MainMenu', lambda s: s.get('phase') == 'front' and win.control('mainmenu.xml', 'SinglePlayerButton', fresh=False), 3600)
    win.press('mainmenu.xml', 'SinglePlayerButton')
    win.press('singleplayer.xml', 'LoadGameButton')
    if back_escape:
        win.press('loadmenu.xml', 'BackButton')
        win.wait('SinglePlayer after Back', lambda s: win.control('singleplayer.xml', 'LoadGameButton', fresh=False))
        win.key(0x1B, why='SinglePlayer Escape')
        win.wait('MainMenu after Escape', lambda s: win.control('mainmenu.xml', 'SinglePlayerButton', fresh=False))
        win.press('mainmenu.xml', 'SinglePlayerButton')
        win.press('singleplayer.xml', 'LoadGameButton')
    win.press('loadmenu.xml', 'Button', text=name)
    win.press('loadmenu.xml', 'StartButton')


def play_command(args, extra):
    tag = args.bundle_dir.name if args.bundle_dir else args.bundle or play.latest_bundle()
    command = [sys.executable, '-B', str(REPO / 'client/tools/play.py'), '--data', str(args.data), '--saves', str(args.saves),
               '--memory-cap-mb', str(int(args.cap_gb * 1024))] + extra
    if args.bundle_dir:
        command += ['--bundle-dir', str(args.bundle_dir)]
    elif args.bundle:
        command += ['--bundle', args.bundle]
    for flag in ('source_runtime', 'owner_save', 'user_settings', 'install', 'mods'):
        value = getattr(args, flag, None)
        if value is not None:
            command += ['--' + flag.replace('_', '-'), str(value)]
    if getattr(args, 'play_3d', False):
        command.append('--play-3d')
    # Resolve only for output discovery; the default launch itself must exercise play.py's resolver.
    return command, tag


def verified_bundle_identity(bundle):
    manifest = (bundle / 'SHA256SUMS').read_bytes()
    play.verify(bundle)
    assert manifest == (bundle / 'SHA256SUMS').read_bytes(), 'bundle manifest changed during verification'
    files = {name.lstrip('*'): digest for digest, name in (line.split(None, 1) for line in manifest.decode().splitlines() if line.strip())}
    return dict(bundle_manifest_sha256=hashlib.sha256(manifest).hexdigest(), bundle_files_sha256=files)


def run_pass(args, label, extra, script):
    command, tag = play_command(args, extra)
    identity = verified_bundle_identity(args.bundle_dir or play.BUNDLES / tag)
    data = args.data
    data.mkdir(parents=True, exist_ok=True)
    out = (data / tag / 'out').resolve()
    for stale in ('play-state.json', 'play-shot.txt'):
        (out / stale).unlink(missing_ok=True)
    env = dict(os.environ, CIV5_PLAY_STATE='1')
    began = time.time()
    output_path = data / ('smoke-' + args.label + '-' + label + '.log')
    output_stream = output_path.open('x', encoding='utf-8')
    proc = subprocess.Popen(command, cwd=REPO, env=env, stdout=output_stream, stderr=subprocess.STDOUT, text=True)
    log, result = [], dict(label=label, command=command, bundle_tag=tag, native_identity=identity)
    # the run directory's client/out holds the state file; find it once the client publishes it
    run_out, win = None, None
    try:
        end = time.time() + 3600
        while run_out is None and time.time() < end:
            if proc.poll() is not None:
                raise AssertionError('play.py ended before the window published its state')
            runs = sorted((out / 'core/runs').glob('game-*'), key=lambda p: p.stat().st_mtime)
            if runs and (runs[-1].resolve() / 'client/out/play-state.json').exists() and runs[-1].stat().st_mtime >= began - 5:
                run_out = runs[-1].resolve() / 'client/out'
            time.sleep(1)
        assert run_out, 'no play-state.json within an hour'
        win = Window(run_out, log, proc)
        result['run_out'] = str(run_out)
        result['executable_sha256'] = hashlib.sha256((run_out / 'client.exe').read_bytes()).hexdigest()
        identity['runtime_lua_sha256'] = hashlib.sha256((run_out / 'r1_lua.dll').read_bytes()).hexdigest()
        assert identity['runtime_lua_sha256'] == identity['bundle_files_sha256']['r1_lua.dll'], 'run Lua differs from verified bundle'
        script(win, result)
        win.wait('process exit after the menu exit', lambda st: not win.alive(), 300)
        result['window_alive_until_menu_exit'] = True
    except Exception as error:
        result['error'] = str(error)
        if win and win.alive():
            win.post(WM_CLOSE)
    finally:
        try:
            proc.wait(timeout=300)
        except subprocess.TimeoutExpired:
            # Only this wrapper's process tree; never a client belonging to another task.
            result['forced_cleanup'] = True
            subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], capture_output=True)
            proc.wait(timeout=30)
        output_stream.close()
        result['play_output'] = output_path.read_text(encoding='utf-8').splitlines()[-12:]
        result['input'] = log
        result['seconds'] = round(time.time() - began)
    result['play_exit'] = proc.returncode
    rows = []
    try:
        rows = journal(run_out) if run_out else []
    except (OSError, ValueError) as error:
        result['error'] = 'invalid play journal: ' + str(error)
    result['journal'] = rows
    decisions = run_out / 'run' / 'commands.jsonl' if run_out else None  # the engine's decision journal
    try:
        result['commands'] = [json.loads(l) for l in decisions.read_text().splitlines()] if decisions and decisions.exists() else []
    except (OSError, ValueError) as error:
        result['commands'] = []
        result['error'] = 'invalid decision journal: ' + str(error)
    requests = run_out / 'run/core_requests.jsonl' if run_out else None
    try:
        result['core_requests'] = [json.loads(l) for l in requests.read_text().splitlines()] if requests and requests.exists() else []
    except (OSError, ValueError) as error:
        result['core_requests'] = []
        result['error'] = 'invalid native reply journal: ' + str(error)
    mem = run_out / 'c5w-memory.jsonl' if run_out else None
    try:
        peaks = [json.loads(l).get('peak_commit_mb', 0) for l in mem.read_text().splitlines()] if mem and mem.exists() else []
    except (OSError, ValueError) as error:
        peaks = []
        result['error'] = 'invalid memory journal: ' + str(error)
    result['peak_private_mb'] = max(peaks) if peaks else None
    result['window_left'] = bool(win and win.alive())
    try:
        core = json.loads((run_out / 'm2-core.json').read_text()) if run_out else {}
        result['core_close_success'] = core.get('close_success', False)
        identity['loaded_files_sha256'] = {name: core.get(field) for name, field in (
            ('civ5core64.dll', 'core_sha256'), ('CvGameCore_Expansion2.dll', 'gamecore_sha256'), ('r1_lua.dll', 'lua_sha256'))}
    except (OSError, ValueError):
        result['core_close_success'] = False
    return result


def same_native_identity(passes):
    if not passes:
        return False
    identity = passes[0].get('native_identity') or {}
    files = identity.get('bundle_files_sha256') or {}
    required = {'civ5core64.dll', 'CvGameCore_Expansion2.dll', 'r1_lua.dll', 'r1_sqlite.dll', 'zlib1.dll'}
    return bool(identity.get('bundle_manifest_sha256')) and required <= files.keys() and \
        identity.get('runtime_lua_sha256') == files['r1_lua.dll'] and \
        identity.get('loaded_files_sha256') == {name: files[name] for name in ('civ5core64.dll', 'CvGameCore_Expansion2.dll', 'r1_lua.dll')} and \
        all(p.get('native_identity') == identity for p in passes)


def repeat_equal(prior, current):
    before, after = prior.get('passes', []), current.get('passes', [])
    return prior.get('status') == 'PASS' and current.get('status') == 'PASS' and len(before) == len(after) == 2 and \
        prior.get('decisions') == current.get('decisions') and same_native_identity(before + after) and \
        bool(after[0].get('executable_sha256')) and all(p.get('executable_sha256') == after[0]['executable_sha256'] for p in before + after)


def admission(p1, p2, cap_gb):
    turns = [r['turn'] for r in p1.get('journal', []) if r.get('kind') == 'turn']
    start, move_turn, end = p1.get('start_turn'), p1.get('move_turn'), p1.get('next_turn')
    bootstrap = p1.get('bootstrap')
    expected = [start, move_turn, end] if bootstrap else [start, end]
    moved = p1.get('moved') or {}
    sequence = moved.get('sequence') or []
    hotkey = p1.get('hotkey_f') or {}
    hotkey_sequence = hotkey.get('sequence') or []
    hotkey_index = hotkey.get('journal_index', -1)
    hotkey_row = p1.get('journal', [])[hotkey_index] if isinstance(hotkey_index, int) and 0 <= hotkey_index < len(p1.get('journal', [])) else {}
    peaks = [p.get('peak_private_mb') for p in (p1, p2)]
    exits = [r.get('reason') for p in (p1, p2) for r in p.get('journal', []) if r.get('kind') == 'exit']
    return dict(
        window_alive_until_menu_exit=all(p.get('window_alive_until_menu_exit', False) for p in (p1, p2)),
        turn_advanced=isinstance(move_turn, int) and end == move_turn + 1 and turns == expected and
                      any(c.get('turn') == end for c in p1.get('commands', [])),
        bootstrap_valid=(not bootstrap and start == move_turn) or (bool(bootstrap) and isinstance(start, int) and
            move_turn == start + 1 and bootstrap.get('from') == start and bootstrap.get('to') == move_turn and
            bool(bootstrap.get('units')) and all(u.get('moves') == 0 for u in bootstrap['units']) and
            bool(bootstrap.get('probes')) and all(p.get('selected') and not p.get('moves') for p in bootstrap['probes'])),
        moved=bool(moved) and moved.get('from') != moved.get('to') and moved.get('after') == moved.get('to') and
              isinstance(moved.get('unit'), int) and moved['unit'] >= 0 and moved.get('after_unit') == moved['unit'] and
              moved.get('turn') == move_turn and moved.get('offer', {}).get('type') == 'move' and moved['offer'].get('plot') == moved.get('to') and
              len(moved.get('sequence', [])) == 2 and all(isinstance(n, int) for n in moved['sequence']) and
              moved['sequence'][1] > moved['sequence'][0],
        native_move_submitted=bool(moved) and any(r.get('kind') == 'right' and r.get('move', {}).get('kind') == 'right_move' and
            r['move'].get('result') == 'submitted' and r['move'].get('offers') == 1 and
            r['move'].get('head') == moved.get('unit') and r['move'].get('plot') == moved.get('to') for r in p1.get('journal', [])) and
            any(c.get('type') in ('move', 'move_to') and c.get('unit') == moved.get('unit') and c.get('turn') == move_turn
                and sequence and c.get('seq') == sequence[0] and
                [c.get('params', {}).get('x'), c.get('params', {}).get('y')] == moved.get('to')
                for c in p1.get('commands', [])),
        native_hotkey_f=hotkey.get('vk') == 0x46 and hotkey.get('unit') == moved.get('unit') and
            p1.get('initial_unit_types', {}).get(str(hotkey.get('unit'))) == 'UNIT_WARRIOR' and hotkey.get('turn') == move_turn and
            hotkey.get('offered', {}).get('action') == 'MISSION_FORTIFY' and isinstance(hotkey.get('offered', {}).get('void1'), int) and hotkey['offered']['void1'] >= 0 and
            hotkey_row.get('kind') == 'key' and hotkey_row.get('vk') == 0x46 and hotkey_row.get('lua_handled') is False and
            hotkey_row.get('hotkey', {}).get('id') == hotkey.get('offered', {}).get('void1') and
            len(hotkey_sequence) == 2 and all(isinstance(n, int) for n in hotkey_sequence) and hotkey_sequence[1] > hotkey_sequence[0] and
            any(c.get('type') == 'fortify' and c.get('unit') == hotkey.get('unit') and c.get('turn') == move_turn and c.get('seq') == hotkey_sequence[0] and
                accepted_unit_order(c, p1.get('core_requests', []))
                for c in p1.get('commands', [])),
        unit_orders_accepted=bool(p1.get('unit_orders')) and all(
            order.get('command') in p1.get('commands', []) and order.get('unit') == order.get('command', {}).get('unit') and
            order.get('turn') == order.get('command', {}).get('turn') and
            order.get('action', {}).get('action') == {'fortify': 'MISSION_FORTIFY', 'sleep': 'MISSION_SLEEP'}.get(order.get('command', {}).get('type')) and
            accepted_unit_order(order.get('command', {}), p1.get('core_requests', [])) for order in p1.get('unit_orders', [])),
        saved=bool(p1.get('save')),
        reloaded_turn_equal=p2.get('loaded_turn') is not None and p2.get('loaded_turn') == p1.get('next_turn'),
        memory_under_cap=all(p is not None and 0 < p <= cap_gb * 1024 for p in peaks),
        exits_by_menu=exits == ['exit_game', 'exit_game'],
        main_menu=p1.get('front') == 'MainMenu' and p2.get('front') == 'MainMenu',
        back_escape=p1.get('back_escape', False),
        processes_closed=all(p.get('play_exit') == 0 and not p.get('window_left', True) and not p.get('forced_cleanup') for p in (p1, p2)),
        core_closed=all(p.get('core_close_success', False) for p in (p1, p2)),
        same_executable=bool(p1.get('executable_sha256')) and p1.get('executable_sha256') == p2.get('executable_sha256'),
        same_native_identity=same_native_identity([p1, p2]),
        no_errors=all(not p.get('error') for p in (p1, p2)),
        no_input_errors=not any(r.get('kind') in ('input_error', 'settle_error') or
            (r.get('kind') == 'save_load_error' and r.get('error')) for p in (p1, p2) for r in p.get('journal', [])),
    )


def smoke_save_name(label, timestamp):
    # The original SaveMenu NameBox accepts 32 characters, including the prefix and clock.
    if len(label) > 15 or not all(c.isalnum() or c in ' ._-' for c in label):
        label = hashlib.sha256(label.encode('utf-8')).hexdigest()[:15]
    return f'C5z smoke {label} {timestamp}'


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--saves', type=Path, required=True)
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument('--bundle', help='explicit published bundle; omitted by default to exercise play.py selection')
    selection.add_argument('--bundle-dir', type=Path, help='explicit verified candidate bundle; its directory name is the data tag')
    parser.add_argument('--source-runtime', type=Path)
    parser.add_argument('--owner-save', type=Path)
    parser.add_argument('--user-settings', type=Path)
    parser.add_argument('--install', type=Path)
    parser.add_argument('--mods', type=Path)
    parser.add_argument('--play-3d', action='store_true')
    parser.add_argument('--save', help='pass-1 save (default: the owner save copy in the save root imports)')
    parser.add_argument('--label', required=True)
    parser.add_argument('--previews', type=Path)
    parser.add_argument('--yield-roundtrip', action='store_true', help='after pass-2 world preview, check original Yield Icons ON/OFF/ON in a stationary T130 view')
    parser.add_argument('--cap-gb', type=float, default=8.0)
    parser.add_argument('--compare', type=Path, help='require identical decision journals to this completed smoke report')
    args = parser.parse_args()
    if args.yield_roundtrip and not (args.play_3d and args.previews):
        parser.error('--yield-roundtrip requires --play-3d and --previews')
    save_name = smoke_save_name(args.label, time.strftime('%H%M%S'))
    first = args.save or str(args.saves / 'imports' / 'AutoSave_Post_0128 BC-0800.Civ5Save')
    report = dict(schema='C5z-play-smoke-1', label=args.label, previews=[])

    def advance_turn(win, r):
        start = win.read().get('turn')
        for _ in range(80):
            st = win.read()
            if st.get('turn') == start + 1 and not st.get('pending') and not st.get('popups') and \
                    win.control('toppanel.xml', 'MenuButton'):
                return st['turn']
            answer(win, r)
            time.sleep(1)
        raise AssertionError('End Turn did not complete exactly one turn')

    def move_unit(win):
        probes = []
        for u in win.read().get('world', {}).get('units', []):
            st = select_unit(win, u)
            if st['world'].get('head') == u['unit'] and st['world'].get('wake_offered'):
                wake = next((c for c in st.get('controls', []) if c.get('action') == 'COMMAND_WAKE'), None)
                if wake:
                    win.click(wake['at'], why='UnitPanel Wake')
                    st = win.read()
            probes.append(dict(unit=u['unit'], selected=st['world'].get('head') == u['unit'],
                               moves=st['world'].get('moves', []), wake_offered=st['world'].get('wake_offered', False)))
            targets = [m for m in st['world'].get('moves', []) if m['type'] == 'move']
            if not probes[-1]['selected'] or not targets:
                continue
            target, before, origin, turn = targets[0], st.get('sequence'), st['world']['head_plot'], st['turn']
            win.click(target['screen'], right=True, why='move unit %d to %s' % (u['unit'], target['plot']))
            st = win.wait('move accepted at target', lambda s: s.get('sequence') != before and
                          s.get('world', {}).get('head') == u['unit'] and s['world'].get('head_plot') == target['plot'], 120)
            return dict(unit=u['unit'], **{'from': origin}, to=target['plot'], after=st['world']['head_plot'],
                        after_unit=st['world']['head'], turn=turn, offer=target, sequence=[before, st.get('sequence')]), probes
        return None, probes

    def play1(win, r):
        r['front'] = 'explicit-save' if args.save else 'MainMenu'
        if not args.save:
            front_load(win, Path(first).stem, back_escape=True)
            r['back_escape'] = True
        st = win.wait('world', lambda s: s.get('phase') in ('world', 'loadscreen'), 3600)
        if st['phase'] == 'loadscreen':
            report['previews'].append(win.shot(args.label + '-p1-loadscreen', args.previews))
            win.press('loadscreen.xml', 'ActivateButton')
            st = win.wait('world', lambda s: s.get('phase') == 'world')
        r['start_turn'] = st.get('turn')
        initial = json.loads((win.out / 'run/obs_initial_p0.json').read_text())
        r['initial_unit_types'] = {str(u['id']): u['type'] for u in initial['own']['units']}
        report['previews'].append(win.shot(args.label + '-p1-world', args.previews))
        # settle whatever the loaded turn shows until the HUD is idle on the start turn
        for _ in range(40):
            st = win.read()
            if not st.get('pending') and not st.get('popups') and win.control('actioninfopanel.xml', 'EndTurnButton'):
                break
            answer(win, r)
        r['idle_turn'] = win.read().get('turn')
        moved, probes = move_unit(win)
        r['initial_unit_probes'] = probes
        if not moved:
            observation = win.out / 'run/obs_initial_p0.json'
            raw = observation.read_bytes()
            initial = json.loads(raw)
            units = initial['own']['units']
            assert initial['turn'] == win.read()['turn'] and units and all(u['moves'] == 0 for u in units), \
                'no visible move: bootstrap requires proof that every initial own unit has zero movement'
            assert probes and all(p['selected'] and not p['moves'] for p in probes), 'unit selection or legal-offer probe failed'
            r['bootstrap'] = dict(reason='all initial own units have zero movement; selected visible units have no legal moves',
                                  **{'from': initial['turn']}, units=units, probes=probes,
                                  observation=dict(path=str(observation), sha256=hashlib.sha256(raw).hexdigest()))
            r['bootstrap']['to'] = advance_turn(win, r)
            moved, r['post_bootstrap_unit_probes'] = move_unit(win)
        assert moved, 'no real unit move completed'
        r['moved'] = moved
        r['move_turn'] = moved['turn']
        report['previews'].append(win.shot(args.label + '-p1-moved', args.previews))
        r['next_turn'] = advance_turn(win, r)
        assert r.get('hotkey_f'), 'no qualified moved warrior with an offered Fortify action was exercised by F'
        report['previews'].append(win.shot(args.label + '-p1-next-turn', args.previews))
        for _ in range(40):
            if not win.read().get('popups'):
                break
            answer(win, r)
        assert not win.read().get('popups'), 'popups did not close before saving'
        win.press('toppanel.xml', 'MenuButton')
        win.press('gamemenu.xml', 'SaveGameButton')
        win.press('savemenu.xml', 'NameBox')
        win.type(save_name)
        report['previews'].append(win.shot(args.label + '-p1-save-name', args.previews))
        win.key(0x0D, why='SaveMenu Return')
        st = win.wait('saved', lambda s: isinstance(s.get('last_save'), dict) and s['last_save'].get('name') == save_name, 120)
        r['save'] = st['last_save']
        if win.control('savemenu.xml', 'BackButton'):
            win.press('savemenu.xml', 'BackButton')
        if not win.control('gamemenu.xml', 'ExitGameButton'):
            win.press('toppanel.xml', 'MenuButton')
        win.press('gamemenu.xml', 'ExitGameButton')

    def play2(win, r):
        front_load(win, save_name)
        r['front'] = 'MainMenu'
        st = win.wait('loadscreen or world', lambda s: s.get('phase') in ('loadscreen', 'world'), 3600)
        if st['phase'] == 'loadscreen':
            report['previews'].append(win.shot(args.label + '-p2-loadscreen', args.previews))
            win.press('loadscreen.xml', 'ActivateButton')
        st = win.wait('world', lambda s: s.get('phase') == 'world' and s.get('turn') is not None, 600)
        r['loaded_turn'] = st['turn']
        report['previews'].append(win.shot(args.label + '-p2-world', args.previews))
        if args.yield_roundtrip:
            r['yield_roundtrip'] = yield_roundtrip(win, args.saves, args.previews / (args.label + '-yield-roundtrip'))
        win.press('toppanel.xml', 'MenuButton')
        win.press('gamemenu.xml', 'ExitGameButton')

    p1 = run_pass(args, 'pass1', ['--save', first] if args.save else [], play1)
    report['passes'] = [p1]
    target = args.data / ('smoke-' + args.label + '.json')
    target.write_text(json.dumps(report, indent=1), encoding='utf-8')
    p2 = run_pass(args, 'pass2', [], play2) if not p1.get('error') else dict(error='pass 1 failed; reload not attempted')
    report['passes'] = [p1, p2]
    report['previews'] = [p for p in report['previews'] if p]
    checks = admission(p1, p2, args.cap_gb)
    status = all(checks.values())
    report['checks'], report['status'] = checks, 'PASS' if status else 'FAIL'
    # the decision journal for the repeat comparison: what the engine decided, without wall-clock fields
    report['decisions'] = [p.get('commands', []) for p in (p1, p2)]
    report['decisions_sha256'] = hashlib.sha256(json.dumps(report['decisions'], sort_keys=True).encode()).hexdigest()
    if args.compare:
        prior = json.loads(args.compare.read_text(encoding='utf-8'))
        checks['repeat_equal'] = repeat_equal(prior, report)
        report['compared_with'] = dict(path=str(args.compare), sha256=hashlib.sha256(args.compare.read_bytes()).hexdigest())
        status = all(checks.values())
        report['status'] = 'PASS' if status else 'FAIL'
    if args.yield_roundtrip:
        report['optional_checks'] = dict(yield_roundtrip=p2.get('yield_roundtrip', {}).get('status') == 'PASS')
        status = status and all(report['optional_checks'].values())
        report['status'] = 'PASS' if status else 'FAIL'
    target = args.data / ('smoke-' + args.label + '.json')
    target.write_text(json.dumps(report, indent=1), encoding='utf-8')
    print(report['status'], json.dumps(checks), target)
    return 0 if status else 1


if __name__ == '__main__':
    sys.exit(main())
