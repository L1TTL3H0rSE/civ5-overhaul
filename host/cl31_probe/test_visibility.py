"""Bounded Lua test of popup dispatch; no game engine, game data, or save is loaded."""
import ctypes as c
import os
import unittest
from pathlib import Path


class Visibility(unittest.TestCase):
    @unittest.skipUnless(os.environ.get('CIV5_CL31_NATIVE') == '1', 'explicit native Lua check')
    def test_real_synchronous_handlers_and_errors(self):
        bundle = Path(os.environ['CIV5_CL31_BUNDLE'])
        with os.add_dll_directory(str(bundle)):
            lua = c.CDLL(str(bundle / 'r1_lua.dll'))
        signatures = {
            'luaL_newstate': (c.c_void_p, []), 'luaL_openlibs': (None, [c.c_void_p]),
            'luaL_loadstring': (c.c_int, [c.c_void_p, c.c_char_p]),
            'lua_pcall': (c.c_int, [c.c_void_p, c.c_int, c.c_int, c.c_int]),
            'lua_tolstring': (c.c_char_p, [c.c_void_p, c.c_int, c.c_void_p]),
            'lua_close': (None, [c.c_void_p]),
        }
        for name, (result, args) in signatures.items():
            f = getattr(lua, name); f.restype = result; f.argtypes = args
        state = lua.luaL_newstate()
        self.assertTrue(state)
        try:
            lua.luaL_openlibs(state)
            # The presentation definitions precede the event/native bridge. No engine stubs enter this test.
            source = Path(__file__).with_name('harness.lua').read_text().split('-- Synchronous event objects')[0]
            source += '''
local ctx=CL15Context('test');local seen={}
ctx:SetShowHideHandler(function(hidden,init) assert(not init);seen[#seen+1]=hidden end)
CL31TrackVisibility(ctx);assert(ctx:IsHidden())
assert(CL31PopupVisibility(ctx,false));assert(not ctx:IsHidden());assert(#seen==1 and seen[1]==false)
assert(CL31PopupVisibility(ctx,false));assert(#seen==1)
ctx:SetHide(true);assert(ctx:IsHidden());assert(#seen==2 and seen[2]==true)
assert(CL31Visibility.test.shows==1 and CL31Visibility.test.hides==1)
assert(not CL31PopupVisibility(CL15Context('untracked'),false))
ctx:SetShowHideHandler(function() error('real handler failure') end)
local ok,err=pcall(CL31PopupVisibility,ctx,false)
assert(not ok and tostring(err):find('real handler failure',1,true))
assert(CL31Visibility.test.shows==2)
'''
            status = lua.luaL_loadstring(state, source.encode())
            if status == 0: status = lua.lua_pcall(state, 0, 0, 0)
            self.assertEqual(status, 0, lua.lua_tolstring(state, -1, None))
        finally:
            lua.lua_close(state)


if __name__ == '__main__': unittest.main()
