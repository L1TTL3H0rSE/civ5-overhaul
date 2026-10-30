"""Bounded harness Lua tests; no game engine, game data, or save is loaded."""
import ctypes as c
import os
import unittest
from pathlib import Path


class Visibility(unittest.TestCase):
    def check_lua(self, source):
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
            status = lua.luaL_loadstring(state, source.encode())
            if status == 0: status = lua.lua_pcall(state, 0, 0, 0)
            self.assertEqual(status, 0, lua.lua_tolstring(state, -1, None))
        finally:
            lua.lua_close(state)

    @unittest.skipUnless(os.environ.get('CIV5_CL31_NATIVE') == '1', 'explicit native Lua check')
    def test_real_synchronous_handlers_and_errors(self):
        # The presentation definitions precede the event/native bridge. No engine stubs enter this test.
        source = Path(__file__).with_name('harness.lua').read_text().split('-- Synchronous event objects')[0]
        self.check_lua(source + '''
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
''')

    @unittest.skipUnless(os.environ.get('CIV5_CL31_NATIVE') == '1', 'explicit native Lua check')
    def test_actual_harness_game_info_types_lookup(self):
        # Load the complete harness, with no game engine or database attached.
        source = 'GameDefines={}\n' + Path(__file__).with_name('harness.lua').read_text()
        self.check_lua(source + '''
local providerCalls,cacheWrites=0,0
local originalRawset=rawset
rawset=function(t,k,v)
    if t==GameInfoTypes then cacheWrites=cacheWrites+1 end
    return originalRawset(t,k,v)
end
CL15TypeID=function(k)
    providerCalls=providerCalls+1
    assert(k~=nil,'nil lookup reached provider')
    if k=='POLICY_BRANCH_TRADITION' then return 0 end
    if k=='ERA_MEDIEVAL' then return 2 end
end
assert(GameInfoTypes[nil]==nil)
assert(providerCalls==0 and cacheWrites==0 and next(GameInfoTypes)==nil)
assert(GameInfoTypes.POLICY_BRANCH_TRADITION==0 and GameInfoTypes.POLICY_BRANCH_TRADITION==0)
assert(GameInfoTypes.ERA_MEDIEVAL==2 and GameInfoTypes.ERA_MEDIEVAL==2)
assert(providerCalls==2 and cacheWrites==2)
assert(rawget(GameInfoTypes,'POLICY_BRANCH_TRADITION')==0)
assert(GameInfoTypes.UNKNOWN_TYPE==nil and GameInfoTypes.UNKNOWN_TYPE==nil)
assert(providerCalls==4 and cacheWrites==4 and rawget(GameInfoTypes,'UNKNOWN_TYPE')==nil)
assert(GameInfoTypes[nil]==nil and providerCalls==4 and cacheWrites==4)
''')


if __name__ == '__main__': unittest.main()
