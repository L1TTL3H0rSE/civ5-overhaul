#include "lua_host.h"
namespace c3 {
int m2Control(LuaHost &host, lua_State *L, Node *n, const std::string &method) {
    UI &ui = host.ui;
    if (method == "DoAutoSize") {
        if (lua_gettop(L) != 1 || luaControl(L, 1) != n) {
            ui.issue("Control.DoAutoSize", "invalid arity; zero results and unchanged geometry", n); return 0;
        }
        ui.autoSizeGrid(n); return 0;
    }
    if (method == "SetFrame") {
        require(lua_gettop(L) == 2 && luaControl(L, 1) == n, "FlipAnim:SetFrame requires self and frame");
        double frame = luaL_checknumber(L, 2);
        require(frame == floor(frame), "UNKNOWN fractional FlipAnim frame");
        ui.setFrame(n, (int)frame); n->explicitFlipFrame = true; return 0;
    }
    if (n->type == "ReplayMap" && (method == "SetMapSize" || method == "SetPlot")) {
        require(luaControl(L, 1) == n, "ReplayMap receiver required");
        J args = J::array();
        for (int i = 2; i <= lua_gettop(L); ++i) args.add(host.get(L, i));
        ui.replayInput(n, method, args);
        throw std::runtime_error("UNKNOWN MEASURE-C4C-REPLAY Lua return stack; input recorded, no return invented");
    }
    return -1;
}
} // namespace c3
