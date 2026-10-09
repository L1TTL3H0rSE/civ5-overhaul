"""Compile installed U1/U2 Lua and run isolated checks with the game's native Lua 5.1.

Usage: python mods/test_u1.py [--root mods/work]
No game process is started. The launcher module is never imported or executed.
"""
import argparse
import ast
import base64
import os
from pathlib import Path
import subprocess
import tempfile

REPO = Path(__file__).resolve().parents[1]
GAME = r"Z:\SteamLibrary\steamapps\common\Sid Meier's Civilization V"
DEFAULT_ROOT = Path(r"C:\Users\Maks\Documents\My Games\Sid Meier's Civilization 5\MODS\Gedemon's YnAEMP v25")


def between(text, start, end):
    return text[text.index(start):text.index(end, text.index(start))]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=DEFAULT_ROOT)
    root = parser.parse_args().root
    # Reuse only the native compiler helper; importing test_launcher would import the launcher.
    source = ast.parse((REPO / 'uiscale/test_launcher.py').read_text(encoding='utf-8'))
    selected = [node for node in source.body if
                isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'LUA_HOST' for t in node.targets)
                or isinstance(node, ast.FunctionDef) and node.name == 'lua']
    assert len(selected) == 2
    env = dict(os=os, base64=base64, subprocess=subprocess, GAME=GAME)
    exec(compile(ast.Module(body=selected, type_ignores=[]), '<native Lua helper>', 'exec'), env)
    run = env['lua']
    files = ['GameSetup/YnaemSetup.lua', 'LUA/YnaemLoading.lua', 'LUA/YnaemInGame.lua']
    text = {rel: (root / rel).read_text(encoding='utf-8-sig') for rel in files}
    setup, loading, ingame = (text[rel] for rel in files)
    functions = (DEFAULT_ROOT / 'LUA/YnaemFunctions.lua').read_text(encoding='utf-8-sig')
    selection = between(setup, 'function ResolveTSLSlots()', 'function OnStartClicked()')
    pulldown = between(setup, 'function GetPlayableCivInfo()', 'function PopulateCivPulldown(')
    minor = between(loading, 'function PlaceTSLMinors()', 'function PopulateWorld ()')
    populate = between(loading, 'function PopulateWorld ()', '-- resource placement functions')
    finalizer = between(ingame, 'function FinalizeCityState(', 'function FinalizeYnaem ()')
    maxminor = between(setup, 'function GetMaxMinor()', 'function YnaemSetup ()')
    vicinity = between(loading, 'function CheckVicinity(', '-- civs and CS placement functions')
    minor_start = between(loading, 'function GetStartingPositionMinorCiv(', '-- PreGame exposes the count')
    europe = (REPO / 'mods/fixtures/europe.lua').read_text(encoding='utf-8')
    launch = between(setup, 'function OnStartClicked()', 'Controls.StartButton:RegisterCallback')
    assert launch.index('ResolveTSLSlots()') < launch.index('Events.SerialEventStartGame()')
    assert 'UPDATE Civilizations SET' not in launch
    assert '--JFD: Remove non-TSL Majors' not in ingame
    harness = (REPO / 'mods/test_u1.lua').read_text(encoding='utf-8')
    for key, value in dict(selection=selection, pulldown=pulldown, minor=minor, populate=populate,
                           functions=functions, finalizer=finalizer, maxminor=maxminor,
                           vicinity=vicinity, minor_start=minor_start, europe=europe).items():
        harness = 'local ' + key + ' = [====[\n' + value + ']====]\n' + harness
    with tempfile.TemporaryDirectory(prefix='civ5-u1-lua-') as tmp:
        assert 'unexpected symbol' in run(tmp, 'bad.lua', 'x = = 1', False)
        assert 'sentinel' in run(tmp, 'bad.lua', 'error("sentinel")', True)
        for rel, code in text.items():
            result = run(tmp, Path(rel).name, code.encode('utf-8').decode('latin-1'), False)
            assert result == 'ok', (rel, result)
            print('SYNTAX PASS:', rel)
        result = run(tmp, 'test_u1.lua', harness.encode('utf-8').decode('latin-1'), True)
        assert result == 'ok', result
        print('PASS: native Lua selection, placement, option-off, shortage and determinism assertions')
        harness = 'local loading = [====[\n' + loading + ']====]\n'
        harness += (REPO / 'mods/test_u2.lua').read_text(encoding='utf-8')
        result = run(tmp, 'test_u2.lua', harness.encode('utf-8').decode('latin-1'), True)
        assert result == 'ok', result
        print('PASS: U2 absent/populated/empty table, option-off, later players, deposits and initialization completion')


if __name__ == '__main__':
    main()
