"""Fix for Vox Populi losing building/unit descriptions after another game is started in the same run of Civ5.

What happens (Lua.log of 2026-10-06): VPUI_core.lua keeps one "VP" object per game in MapModData. Its
GameInfoTypes lookup reads the globals of the context that made the object. When that context is gone by the
time the game's screens load, the lookup dies with "VPUI_core.lua:151: attempt to index global 'DB' (a nil
value)", InfoTooltipInclude.lua stops half-way and GetHelpTextForBuilding and friends are never defined.
The fix: the lookup keeps its own references to DB and GameInfoTypes, the way the file already keeps GameInfo
and print, so an object outlives the context that made it. (Replacing the object instead, as tried first, broke
map scripts: their contexts cannot build a new one.)

    python vpui_core_fix.py              check: the original fails as in the log, the fixed file does not
    python vpui_core_fix.py --install    fix the installed file (the original is kept next to it as .bak)
    python vpui_core_fix.py --uninstall  put the original back
"""
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'uiscale'))
from test_launcher import lua           # runs Lua with the game's own Lua library

TARGET = os.path.expanduser(r"~\Documents\My Games\Sid Meier's Civilization 5\MODS\(1) Community Patch\Core Files\VPUI\VPUI_core.lua")
EDITS = (('''	local print = print;
	local error = error;
''', '''	local print = print;
	local error = error;
	-- Fix: the GameInfoTypes fallback below reads these two from the context that made this object; once that
	-- context is unloaded they are gone (globals disappear, see above), so keep them here like the others
	local DB = DB;
	local GameInfoTypes = GameInfoTypes;
'''),)

LUA_TEST = '''
local made, types = 0, { BUILDING_X = 1 }
local function context( shared, ingame )    -- the globals of a screen: of a game (with MapModData) or of the menus
    return { table = table, math = math, error = error, setmetatable = setmetatable, pairs = pairs,
        print = function( text ) if text == "VPUI - Populating VP core library" then made = made + 1 end end,
        Game = { GetNumYieldTypes = function() return 6 end },
        GameInfo = { GreatPersons = { [0] = { Specialist = "SPECIALIST_WRITER" } } },
        DB = { Query = function() return function() end end },
        MapModData = shared, GameInfoTypes = ingame and types or nil,
        ContextPtr = { LoadNewContext = function() return {} end } }
end
local function include( env )
    local chunk = assert( loadstring( source, "=VPUI_core.lua" ) )
    setfenv( chunk, env )
    chunk()
    return env.MapModData and env.MapModData.VP or env.VP
end

local shared = {}                           -- a game: the first screen makes the object, the others use it
local vp = include( context( shared, true ) )
assert( include( context( shared, true ) ) == vp and made == 1 and vp.GameInfoTypes == types, "one object per game" )
assert( vp.GetGreatPersonInfoFromSpecialist( "SPECIALIST_WRITER" ) and vp.GetNumYields() == 6 )

local menu = context( nil, false )          -- the menus: no MapModData, own object, types read from the database
assert( include( menu ) == menu.VP and include( menu ) == menu.VP and made == 2 and type( menu.VP.GameInfoTypes ) == "table" )

shared = {}                                 -- the next game: the object is left by a context that is gone
local gone = context( shared, false )       -- by the time the screens of the game load
vp = include( gone )
for k in pairs( gone ) do gone[k] = nil end
local now = include( context( shared, true ) )
assert( type( now.GameInfoTypes ) == "table" )     -- the original file fails here, the way the log shows
assert( now == vp and made == 3, "the object is kept" )

local thin = context( shared, false )       -- a map script's context: no GreatPersons table, cannot make the object
thin.GameInfo = {}
assert( include( thin ) == vp and made == 3, "nothing made where it cannot be" )
'''


def fixed(text):
    for old, new in EDITS:
        assert text.count(old) == 1, f'VPUI_core.lua is not the version this fix was written for: no {old!r}'
        text = text.replace(old, new)
    return text


def check(original):
    tmp = tempfile.mkdtemp()
    try:
        run = lambda text: lua(tmp, 'vpui_test.lua', f'local source = [==[\n{text}]==]\n{LUA_TEST}', True)
        before, after = run(original), run(fixed(original))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    assert "VPUI_core.lua:151: attempt to index global 'DB' (a nil value)" in before, before
    assert after == 'ok', after
    print(f'ok: the original fails with "{before}", the fixed file passes')


if __name__ == '__main__':
    backup = TARGET + '.bak'
    if sys.argv[1:] == ['--uninstall']:
        shutil.copyfile(backup, TARGET)
        os.remove(backup)
    else:
        current = open(TARGET, encoding='latin-1', newline='').read()       # newline='': line ends stay as they are
        original = open(backup, encoding='latin-1', newline='').read() if os.path.exists(backup) else current
        unix = original.replace('\r\n', '\n')
        check(unix)
        if sys.argv[1:] == ['--install']:
            if not os.path.exists(backup):
                shutil.copyfile(TARGET, backup)
            open(TARGET, 'w', encoding='latin-1', newline='').write(fixed(unix).replace('\n', '\r\n' if '\r\n' in original else '\n'))
            print('installed:', TARGET)
