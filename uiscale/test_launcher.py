"""Checks for civ5_uiscale.pyw that need no running game: its own --check against the real exe, the settings
file, the switching of glyph pages, and the watcher loop run against a fake game memory.

    python test_launcher.py
"""
import base64
import importlib.machinery
import importlib.util
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import xml.dom.minidom

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = r"Z:\SteamLibrary\steamapps\common\Sid Meier's Civilization V"
sys.path.insert(0, HERE)
_spec = importlib.util.spec_from_loader('uis', importlib.machinery.SourceFileLoader('uis', os.path.join(HERE, 'civ5_uiscale.pyw')))
uis = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(uis)


def test_check(tmp):
    shutil.copy(os.path.join(GAME, 'CivilizationV_DX11.exe'), tmp)
    uis.check(tmp)


def test_config(tmp):
    ini, logs = os.path.join(tmp, 'civ5_uiscale.ini'), []
    for text, scale, smooth in (('scale = 3', 3, 1), ('; c\nscale=1,5\nsmooth=0\n', 1.5, 0), ('scale = 2.5  \nsmooth = 1', 2.5, 1),
                                ('scale = 9\nsmooth = 7', 3, 1), ('scale = 0.3', 1, 1), ('scale = abc\nsmooth = no', 2, 1),
                                ('', 2, 1), ('scale = 1.2.3', 2, 1), ('; scale = 3\nscale = 1\n; smooth = 0', 1, 1),
                                ('\ufeffscale = 2,5\r\n', 2.5, 1), ('scale = nan', 2, 1)):
        open(ini, 'w', encoding='utf-8').write(text)
        got = uis.read_config(tmp, logs.append)
        assert got == dict(scale=scale, smooth=smooth), (text, got)
        completed = open(ini, encoding='utf-8-sig').read()      # missing settings were added, once
        assert uis.read_config(tmp, lambda s: None) == got and open(ini, encoding='utf-8-sig').read() == completed, text
        assert all(re.search(rf'^\s*{name}\s*=', completed, re.M) for name in uis.CONFIG), completed
    assert len(logs) == 4, logs                                  # abc, no, 1.2.3, nan: each bad value is reported
    return logs[0]


def test_fonts(tmp):
    pkg = os.path.join(tmp, 'Assets', 'DLC', 'UI_4K')
    for k in (2, 3):
        os.makedirs(os.path.join(pkg, f'x{k}'))
        open(os.path.join(pkg, f'x{k}', 'a.dds'), 'w').write(str(k))
    for scale, want in ((2, '2'), (3, '3'), (1.5, '2'), (2.5, '3'), (1, None), (2, '2')):
        uis.use_fonts(tmp, scale)
        files = os.listdir(os.path.join(pkg, 'Fonts'))
        assert (open(os.path.join(pkg, 'Fonts', 'a.dds')).read() if files else None) == want, (scale, files)
    shutil.rmtree(pkg)
    uis.use_fonts(tmp, 2)
    assert not os.path.exists(pkg)


def test_exchange(tmp):
    """what the slider leaves in the game's user data reaches the ini, and the size in use reaches the slider"""
    db, ini = os.path.join(tmp, 'civ5_uiscale-1.db'), os.path.join(tmp, 'civ5_uiscale.ini')
    take = "DELETE FROM SimpleValues WHERE Name = 'Wanted' RETURNING Value"
    assert uis.userdata(db, take) is None                                   # no file yet: made, nothing wanted
    uis.userdata(db, "INSERT INTO SimpleValues VALUES ('Wanted', 2.5)")     # SetValue in the game's Lua
    assert uis.userdata(db, take) == (2.5,) and uis.userdata(db, take) is None
    for scale in (2.0, 2.5):
        uis.userdata(db, "INSERT OR REPLACE INTO SimpleValues VALUES ('Scale', ?)", scale)
    assert uis.userdata(db, 'SELECT count(*), max(Value) FROM SimpleValues') == (1, 2.5)
    open(ini, 'w', encoding='utf-8').write('; note\n  scale = 2\nsmooth = 0\n; scale = 9\n')
    uis.write_config(tmp, 'scale', 2.5)
    assert open(ini, encoding='utf-8').read() == '; note\nscale = 2.5\nsmooth = 0\n; scale = 9\n'
    os.remove(ini)
    uis.write_config(tmp, 'scale', 1.75)
    assert uis.read_config(tmp, None) == dict(scale=1.75, smooth=1)


LUA_HOST = r'''
Add-Type @"
using System; using System.Runtime.InteropServices;
public static class Lua {
    const string D = "lua51_Win32.dll"; const CallingConvention C = CallingConvention.Cdecl;
    [DllImport("kernel32", CharSet = CharSet.Unicode)] static extern IntPtr LoadLibrary(string path);
    [DllImport(D, CallingConvention = C)] static extern IntPtr luaL_newstate();
    [DllImport(D, CallingConvention = C)] static extern void luaL_openlibs(IntPtr L);
    [DllImport(D, CallingConvention = C)] static extern int luaL_loadbuffer(IntPtr L, byte[] code, int size, string name);
    [DllImport(D, CallingConvention = C)] static extern int lua_pcall(IntPtr L, int args, int results, int handler);
    [DllImport(D, CallingConvention = C)] static extern IntPtr lua_tolstring(IntPtr L, int index, IntPtr size);
    public static string Run(string dll, string file, bool run) {
        if (LoadLibrary(dll) == IntPtr.Zero) return "cannot load " + dll;
        IntPtr L = luaL_newstate(); luaL_openlibs(L);
        byte[] code = System.IO.File.ReadAllBytes(file);
        if (luaL_loadbuffer(L, code, code.Length, "=" + System.IO.Path.GetFileName(file)) != 0 || (run && lua_pcall(L, 0, 0, 0) != 0))
            return Marshal.PtrToStringAnsi(lua_tolstring(L, -1, IntPtr.Zero));
        return "ok";
    }
}
"@
'''
LUA_TEST = '''
local store, label, shown, hidden, moved, loaded
print = function( _, ok ) loaded = ok end   -- the script reports whether it got through
local function start( scale, w, h )        -- the screen is loaded: size in use, UI size in units
    store, label, shown, hidden, moved, loaded = { Scale = scale }
    Modding = { OpenUserData = function( name, version )
        assert( name == "civ5_uiscale" and version == 1 )
        return { GetValue = function( k ) return store[k] end, SetValue = function( k, v ) store[k] = v end }
    end }
    UIManager = { GetScreenSizeVal = function() return w, h end }
    Controls = {

        UIScaleSlider = { SetValue = function( _, v ) shown = v; moved( v ) end,   -- as if it reports every change
                          RegisterSliderCallback = function( _, f ) moved = f end, SetHide = function( _, h ) hidden = h end },
        UIScaleLabel = { SetText = function( _, s ) label = s end, SetHide = function( _, h ) hidden = h end },
    }
    assert( loadstring( snippet, "=slider" ) )()
    assert( loaded == true )
    UIScaleReset()
end
local function near( a, b ) return math.abs( a - b ) < 1e-9 end

start( 2, 1917, 1060 )                      -- a 3834x2120 window at 2: sizes 1 .. 2.75
assert( hidden == false and label == "UI size: 2" and near( shown, 4 / 7 ), label )
UIScaleSave(); assert( store.Wanted == nil )                                -- OK with the slider untouched
moved( 1 ); assert( label == "UI size: 2.75 (after restart)", label )
UIScaleReset(); assert( label == "UI size: 2" and store.Wanted == nil )     -- cancelled and shown again
moved( 0.2 ); UIScaleSave(); assert( store.Wanted == 1.25, store.Wanted )
UIScaleReset(); assert( label == "UI size: 1.25 (after restart)" and near( shown, 1 / 7 ), label )
moved( 4 / 7 ); UIScaleSave(); assert( store.Wanted == 2 and label == "UI size: 2" )   -- back to the size in use

start( 2.1, 1826, 1010 )                    -- a size typed into the ini stays until the slider is really moved
assert( label == "UI size: 2.1", label ); UIScaleSave(); assert( store.Wanted == nil )

start( 1, 3834, 2120 ); moved( 1 ); assert( label == "UI size: 2.75 (after restart)", label )
start( 1, 7680, 4320 ); moved( 1 ); assert( label == "UI size: 3 (after restart)", label )

start( 1, 1280, 800 )                       -- no room to enlarge anything: no slider
assert( hidden == true ); UIScaleSave(); assert( store.Wanted == nil )

Controls, UIScaleReset = {}, nil            -- our script with a markup that has no slider: no error gets out
assert( loadstring( snippet, "=slider" ) )()
assert( loaded == false and pcall( UIScaleReset ) == false and pcall( UIScaleSave ) == true and store.Wanted == nil )
'''


def lua(tmp, name, text, run):
    """compile (and run) Lua with the game's own Lua library, which is 32-bit: through the 32-bit PowerShell"""
    path = os.path.join(tmp, name)
    open(path, 'w', encoding='latin-1').write(text)
    quoted = lambda s: "'" + s.replace("'", "''") + "'"
    call = f'[Lua]::Run({quoted(os.path.join(GAME, "lua51_Win32.dll"))}, {quoted(path)}, ${run})'
    done = subprocess.run([r'C:\Windows\SysWOW64\WindowsPowerShell\v1.0\powershell.exe', '-NoProfile', '-EncodedCommand',
                           base64.b64encode((LUA_HOST + call).encode('utf-16-le')).decode()], capture_output=True, text=True)
    return done.stdout.strip() or done.stderr.strip()


def test_slider(tmp):
    """the options screen with the slider is made from EUI's and from the game's own; it is well-formed XML and
    Lua that compiles, and the slider's code does the right thing against stand-ins for the controls"""
    logs, skin = [], os.path.join(tmp, 'Assets', 'DLC', 'UI_4K', 'Fonts')
    uis.add_slider(tmp, logs.append)                                # no UI_4K package: nothing to do
    os.makedirs(skin)
    for src in ('DLC/UI_bc1', 'UI'):
        shutil.copytree(os.path.join(GAME, 'Assets', src, 'Options'), os.path.join(tmp, 'Assets', src, 'Options'))
    for src in ('DLC/UI_bc1', 'UI'):                                # EUI's while it is there, then the game's own
        uis.add_slider(tmp, logs.append)
        assert not logs, logs
        page, code = (open(os.path.join(skin, 'OptionsMenu' + ext), encoding='latin-1').read() for ext in ('.xml', '.lua'))
        ids = [e.getAttribute('ID') for e in xml.dom.minidom.parseString(page).getElementsByTagName('*')]
        assert all(ids.count(i) == 1 for i in ('UIScaleLabel', 'UIScaleSlider')), src
        assert ids.index('VideoPanelBlock') < ids.index('UIScaleLabel') < ids.index('UIScaleSlider') < ids.index('AudioPanel'), src
        original = open(os.path.join(tmp, 'Assets', src, 'Options', 'OptionsMenu.lua'), encoding='latin-1').read()
        hooks = [added for _, added in uis.SLIDER['OptionsMenu.lua'][1:]]
        assert code.startswith(uis.SLIDER_LUA) and len(code) - len(original) == len(uis.SLIDER_LUA) + sum(map(len, hooks)), src
        for name, added in zip(('OnOK', 'UpdateOptionsDisplay'), hooks):
            assert code.count(f'function {name}()\n{added}') == 1, (src, name)
        assert lua(tmp, 'OptionsMenu.lua', code, False) == 'ok', src
        shutil.rmtree(os.path.join(tmp, 'Assets', src))
    uis.add_slider(tmp, logs.append)
    assert logs == ['slider: no options screen found'], logs
    assert 'unexpected symbol' in lua(tmp, 'bad.lua', 'x = = 1', False)     # the host does report errors
    assert 'boom' in lua(tmp, 'bad.lua', 'error("boom")', True)
    result = lua(tmp, 'slider_test.lua', f'local snippet = [==[\n{uis.SLIDER_LUA}]==]\n{LUA_TEST}', True)
    assert result == 'ok', result


def test_watcher():
    mem, logs = {}, []
    uis.rd = lambda h, a, n: bytes(mem.get(a + i, 0) for i in range(n))

    def wr(h, a, data):
        for i, b in enumerate(data):
            mem[a + i] = b
    uis.wr = wr
    uis.hook_mouse = lambda *a: True
    uis.memory = lambda h: 'm'
    uis.time.sleep = lambda s: None
    APP, BASE = 0x5000000, 0x1000000

    def game_sets_mode(w, h):
        wr(0, BASE + uis.APP_PTR, struct.pack('<I', APP))
        wr(0, APP + uis.SIZE_OFF, struct.pack('<ii', w, h))
        wr(0, APP + uis.ORTHO_OFF, struct.pack('<f', 2.0 / w))
        wr(0, APP + uis.ORTHO_OFF + 20, struct.pack('<f', -2.0 / h))
        wr(0, BASE + uis.VIEWPORT_WH, struct.pack('<ii', w, h))

    def state():
        return (struct.unpack('<ii', uis.rd(0, APP + uis.SIZE_OFF, 8)), struct.unpack('<f', uis.rd(0, APP + uis.ORTHO_OFF, 4))[0],
                struct.unpack('<f', uis.rd(0, APP + uis.ORTHO_OFF + 20, 4))[0], struct.unpack('<ii', uis.rd(0, BASE + uis.VIEWPORT_WH, 8)))

    for scale, (w, h), ui in ((2, (3834, 2120), (1917, 1060)), (3, (3834, 2120), (1278, 707)), (1.5, (3840, 2160), (2560, 1440)),
                              (2.5, (3834, 2120), (1534, 848)), (2, (3839, 2159), (1920, 1080))):
        mem.clear()
        game_sets_mode(w, h)
        steps, seen = iter(range(40)), []

        def alive():
            i = next(steps, None)
            if i == 10:
                wr(0, APP + uis.ORTHO_OFF, struct.pack('<f', 2.0 / w))      # the game recomputes its projection
            if i == 20:
                game_sets_mode(1600, 900)                                   # the game changes mode
            if i in (9, 19, 39):
                seen.append(state())
            return i is not None
        uis.keep_scaled(0, 1, BASE, scale, alive, logs.append)
        for (size, m00, m11, vp), (fw, fh) in zip(seen, ((w, h), (w, h), (1600, 900))):
            want = (math.ceil(fw / scale), math.ceil(fh / scale))
            assert size == want == vp, (scale, size, want, vp)
            assert abs(m00 * fw / 2 / scale - 1) < 1e-6 and abs(m11 * fh / -2 / scale - 1) < 1e-6, (scale, m00, m11)
        assert seen[0][0] == ui, (seen[0][0], ui)
    return [l for l in logs if l.startswith('UI')][:3]


if __name__ == '__main__':
    tmp = tempfile.mkdtemp()
    try:
        test_check(tmp)
        print('settings ok; a bad value is reported as:', test_config(tmp))
        test_fonts(tmp)
        print('fonts ok')
        test_exchange(tmp)
        test_slider(tmp)
        print('slider ok')
        print('watcher ok;', test_watcher())
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
