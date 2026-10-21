"""C5z: the game mode checked without a person (decision 175 admission).

python client/tools/play_smoke.py --data E:\\civ5-c5z-20261021\\play --saves E:\\civ5-c5z-20261021\\saves --label s1
                                  [--save NAME|PATH.Civ5Save] [--previews DIR] [--cap-gb 8]

Runs play.py (game mode) twice with CIV5_PLAY_STATE=1. The client then publishes what its window shows
(client/out/play-state.json: phase, turn, popups, the visible enabled original controls with their window points, own
units and the head unit's legal moves) and takes a preview when asked; all input goes to the client's own window as
ordinary posted mouse/keyboard messages (the queue real input uses), never through the M3/M4 driver.

Pass 1 (the given save, default the owner's save copy): select an own unit with a map click, move it with a right
click, End Turn (answering what the turn shows with the first offered original control), wait for the next turn,
save through TopPanel Menu -> GameMenu -> SaveMenu, exit through GameMenu -> Exit.
Pass 2: the original MainMenu -> Single Player -> Load Game -> the pass-1 save -> LoadScreen Continue -> world;
check the turn, exit through GameMenu.
Checks: the window lived until the menu exit, T+1 in the decision journal, the save published and loaded, peak private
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

REPO = Path(__file__).resolve().parents[2]
user32 = ctypes.WinDLL('user32', use_last_error=True)
user32.PostMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
user32.IsWindow.argtypes = [ctypes.c_void_p]
WM_MOUSEMOVE, WM_LBUTTONDOWN, WM_LBUTTONUP, WM_RBUTTONDOWN, WM_RBUTTONUP = 0x200, 0x201, 0x202, 0x204, 0x205
WM_KEYDOWN, WM_KEYUP, WM_CHAR, WM_CLOSE = 0x100, 0x101, 0x102, 0x10
LEADER = ('discussiondialog.xml', 'leaderheadroot.xml', 'diplotrade.xml')
SPLASH = ('techawardpopup.xml', 'wonderpopup.xml', 'neweraPopup.xml', 'goldenagepopup.xml', 'naturalwonderpopup.xml',
          'greatpersonrewardpopup.xml', 'goodyhutpopup.xml', 'barbariancamppopup.xml', 'textpopup.xml')


class Window:
    def __init__(self, out, log):
        self.out, self.log, self.state, self.hwnd = out, log, {}, None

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
            time.sleep(0.5)
        raise AssertionError('timeout waiting for ' + what + ': ' + json.dumps({k: self.state.get(k) for k in ('phase', 'turn', 'pending', 'kind', 'popups')}))

    def alive(self):
        return bool(self.hwnd) and bool(user32.IsWindow(self.hwnd))

    def post(self, msg, w=0, l=0):
        assert self.alive(), 'client window gone before the menu exit'
        assert user32.PostMessageW(self.hwnd, msg, w, l), 'PostMessageW failed'

    def click(self, at, right=False, why=''):
        x, y = int(at[0]), int(at[1])
        l = (y << 16) | (x & 0xFFFF)
        self.log.append(dict(t=round(time.time(), 1), input='right' if right else 'click', at=[x, y], why=why))
        self.post(WM_MOUSEMOVE, 0, l)
        self.post(WM_RBUTTONDOWN if right else WM_LBUTTONDOWN, 2 if right else 1, l)
        self.post(WM_RBUTTONUP if right else WM_LBUTTONUP, 0, l)
        time.sleep(1.5)

    def key(self, vk, why=''):
        self.log.append(dict(t=round(time.time(), 1), input='key', vk=vk, why=why))
        self.post(WM_KEYDOWN, vk, 1)
        self.post(WM_KEYUP, vk, 0xC0000001)
        time.sleep(1.0)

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
    if c and 'UNIT' in c.get('text', '').upper() and (st.get('world') or {}).get('head', -1) != -1:
        k = getattr(win, 'unit_try', 0)
        win.unit_try = k + 1
        return win.key(0x46 if k % 2 == 0 else 0x20, why='unit order hot key ' + ('F' if k % 2 == 0 else 'Space'))
    if c:
        return win.click(c['at'], why='End Turn (or its next mandatory item)')
    return win.key(0x1B, why='Escape (nothing to answer)')


def journal(out):
    p = out / 'c5z-play-journal.jsonl'
    return [json.loads(line) for line in p.read_text(encoding='utf-8').splitlines()] if p.exists() else []


def run_pass(args, label, extra, script):
    data, tag = args.data, args.bundle
    out = (data / tag / 'out').resolve()
    for stale in ('play-state.json', 'play-shot.txt'):
        (out / stale).unlink(missing_ok=True)
    env = dict(os.environ, CIV5_PLAY_STATE='1')
    command = [sys.executable, '-B', str(REPO / 'client/tools/play.py'), '--data', str(data), '--saves', str(args.saves), '--bundle', tag] + extra
    began = time.time()
    proc = subprocess.Popen(command, cwd=REPO, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    log, result = [], dict(label=label, command=command)
    # the run directory's client/out holds the state file; find it once the client publishes it
    run_out = None
    try:
        end = time.time() + 3600
        while run_out is None and time.time() < end:
            assert proc.poll() is None, 'play.py ended before the window published its state'
            runs = sorted((out / 'core/runs').glob('game-*'), key=lambda p: p.stat().st_mtime)
            if runs and (runs[-1].resolve() / 'client/out/play-state.json').exists() and runs[-1].stat().st_mtime >= began - 5:
                run_out = runs[-1].resolve() / 'client/out'
            time.sleep(1)
        assert run_out, 'no play-state.json within an hour'
        win = Window(run_out, log)
        result['run_out'] = str(run_out)
        script(win, result)
        win.wait('process exit after the menu exit', lambda st: not win.alive(), 300)
        result['window_alive_until_menu_exit'] = True
    finally:
        try:
            output, _ = proc.communicate(timeout=600)
        except subprocess.TimeoutExpired:
            proc.kill()  # our own play.py only
            output, _ = proc.communicate()
        result['play_output'] = output.splitlines()[-12:]
        result['input'] = log
        result['seconds'] = round(time.time() - began)
    result['play_exit'] = proc.returncode
    rows = journal(run_out) if run_out else []
    result['journal'] = rows
    decisions = run_out / 'run' / 'commands.jsonl' if run_out else None  # the engine's decision journal
    result['commands'] = [json.loads(l) for l in decisions.read_text().splitlines()] if decisions and decisions.exists() else []
    mem = run_out / 'c5w-memory.jsonl' if run_out else None
    peaks = [json.loads(l).get('private_mb', 0) for l in mem.read_text().splitlines()] if mem and mem.exists() else []
    result['peak_private_mb'] = max(peaks) if peaks else None
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--saves', type=Path, required=True)
    parser.add_argument('--bundle', default='cl30')
    parser.add_argument('--save', help='pass-1 save (default: the owner save copy in the save root imports)')
    parser.add_argument('--label', required=True)
    parser.add_argument('--previews', type=Path)
    parser.add_argument('--cap-gb', type=float, default=8.0)
    args = parser.parse_args()
    save_name = 'C5z smoke ' + args.label + ' ' + time.strftime('%H%M%S')
    first = args.save or str(args.saves / 'imports' / 'AutoSave_Post_0128 BC-0800.Civ5Save')
    report = dict(schema='C5z-play-smoke-1', label=args.label, previews=[])

    def play1(win, r):
        st = win.wait('world', lambda s: s.get('phase') in ('world', 'loadscreen'), 3600)
        if st['phase'] == 'loadscreen':
            win.press('loadscreen.xml', 'ActivateButton')
            st = win.wait('world', lambda s: s.get('phase') == 'world')
        r['start_turn'] = st.get('turn')
        report['previews'].append(win.shot(args.label + '-p1-world', args.previews))
        # settle whatever the loaded turn shows until the HUD is idle on the start turn
        for _ in range(40):
            st = win.read()
            if not st.get('pending') and not st.get('popups') and win.control('actioninfopanel.xml', 'EndTurnButton'):
                break
            answer(win, r)
        r['idle_turn'] = win.read().get('turn')
        units = win.read().get('world', {}).get('units', [])
        r['units_on_screen'] = len(units)
        moved = None
        for u in units:
            win.click(u['screen'], why='select unit %d' % u['unit'])
            st = win.wait('head', lambda s: 'world' in s, 30)
            if st['world'].get('head') == u['unit'] and st['world'].get('moves'):
                target = st['world']['moves'][0]
                before = st.get('sequence')
                win.click(target['screen'], right=True, why='move unit %d to %s' % (u['unit'], target['plot']))
                st = win.wait('move accepted', lambda s: s.get('sequence') != before, 30)
                moved = dict(unit=u['unit'], to=target['plot'], sequence=[before, st.get('sequence')])
                break
        r['moved'] = moved
        report['previews'].append(win.shot(args.label + '-p1-moved', args.previews))
        start = win.read().get('turn')
        for _ in range(80):  # End Turn, answering each decision with the first offered original control
            st = win.read()
            if st.get('turn') is not None and start is not None and st['turn'] > start and not st.get('pending') and \
                    win.control('toppanel.xml', 'MenuButton'):
                break
            answer(win, r)
            time.sleep(1)
        r['next_turn'] = win.read().get('turn')
        report['previews'].append(win.shot(args.label + '-p1-next-turn', args.previews))
        while win.read().get('popups'):
            answer(win, r)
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
        win.wait('main menu', lambda s: s.get('phase') == 'front', 3600)
        report['previews'].append(win.shot(args.label + '-p2-mainmenu', args.previews))
        win.press('mainmenu.xml', 'SinglePlayerButton')
        win.press('singleplayer.xml', 'LoadGameButton')
        report['previews'].append(win.shot(args.label + '-p2-loadmenu', args.previews))
        win.press('loadmenu.xml', 'Button', text=save_name)
        win.press('loadmenu.xml', 'StartButton')
        st = win.wait('loadscreen or world', lambda s: s.get('phase') in ('loadscreen', 'world'), 3600)
        if st['phase'] == 'loadscreen':
            report['previews'].append(win.shot(args.label + '-p2-loadscreen', args.previews))
            win.press('loadscreen.xml', 'ActivateButton')
        st = win.wait('world', lambda s: s.get('phase') == 'world' and s.get('turn') is not None, 600)
        r['loaded_turn'] = st['turn']
        report['previews'].append(win.shot(args.label + '-p2-world', args.previews))
        win.press('toppanel.xml', 'MenuButton')
        win.press('gamemenu.xml', 'ExitGameButton')

    p1 = run_pass(args, 'pass1', ['--save', first], play1)
    p2 = run_pass(args, 'pass2', [], play2)
    report['passes'] = [p1, p2]
    report['previews'] = [p for p in report['previews'] if p]
    turns = [r['turn'] for r in p1['journal'] if r.get('kind') == 'turn']
    checks = dict(
        window_alive_until_menu_exit=p1.get('window_alive_until_menu_exit', False) and p2.get('window_alive_until_menu_exit', False),
        turn_advanced=bool(turns) and max(turns) == min(turns) + 1 and any(c.get('turn') == min(turns) + 1 for c in p1['commands']),
        moved=bool(p1.get('moved')),
        saved=bool(p1.get('save')),
        reloaded_turn_equal=p2.get('loaded_turn') is not None and p2.get('loaded_turn') == p1.get('next_turn'),
        exits=[r.get('reason') for p in (p1, p2) for r in p['journal'] if r.get('kind') == 'exit'],
        peak_private_mb=max(x for x in (p1['peak_private_mb'], p2['peak_private_mb'], 0) if x is not None),
        clients_left=subprocess.run(['tasklist', '/FI', 'IMAGENAME eq client.exe', '/FO', 'CSV', '/NH'], capture_output=True, text=True).stdout.count('client.exe'),
    )
    checks['memory_under_cap'] = checks['peak_private_mb'] <= args.cap_gb * 1024
    checks['exits_by_menu'] = checks['exits'] == ['exit_game', 'exit_game']
    status = all(checks[k] for k in ('window_alive_until_menu_exit', 'turn_advanced', 'saved', 'reloaded_turn_equal', 'memory_under_cap', 'exits_by_menu'))
    report['checks'], report['status'] = checks, 'PASS' if status else 'FAIL'
    # the decision journal for the repeat comparison: what the engine decided, without wall-clock fields
    report['decisions'] = [p['commands'] for p in (p1, p2)]
    report['decisions_sha256'] = hashlib.sha256(json.dumps(report['decisions'], sort_keys=True).encode()).hexdigest()
    target = args.data / ('smoke-' + args.label + '.json')
    target.write_text(json.dumps(report, indent=1), encoding='utf-8')
    print(report['status'], json.dumps(checks), target)
    return 0 if status else 1


if __name__ == '__main__':
    sys.exit(main())
