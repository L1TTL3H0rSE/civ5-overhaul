#include "lua_host.h"
namespace c3 {
void UI::bootstrapTooltips() {
    require(!tooltipContext, "tooltip support already constructed");
    Node *previousRoot = root;
    tooltipContext = loadContext("ToolTips", NULL);
    root = previousRoot;
    initialize(tooltipContext);
    require(tooltipContext->initialized && !tooltipContext->luaFailed && tipRoot && tipContainer && tipLabel && tipGrid,
            "tooltip support initialization failed");
}
void UI::declareTooltip(Node *owner, const Xml &xml) {
    require(tipContainer && tipContainer->alive, "tooltip basic controls must precede type declarations");
    std::string name = xml.get("Name");
    require(owner && !name.empty() && xml.children.size() == 1 && !tooltipTypes.count(name),
            "UNKNOWN malformed/duplicate tooltip type declaration");
    bool saved = instanceConstruction; instanceConstruction = true;
    Node *tip;
    try { tip = create(xml.children[0], tipContainer, owner, owner->instance); }
    catch (...) { instanceConstruction = saved; throw; }
    instanceConstruction = saved;
    tip->hidden = true; initialize(tip); tooltipTypes[name] = tip;
}
void UI::tooltipChanged(Node *node) {
    if (node != tipTarget) return;
    J event = J::object(); event["control"] = node->id; event["context"] = node->instance;
    event["status"] = "UNKNOWN active-target refresh/display; C2-TOOLTIP-10/11"; tooltipRefresh.add(event);
    throw std::runtime_error("UNKNOWN active-target tooltip refresh/display; notification retained");
}
int LuaHost::tooltipCall(lua_State *L, Node *n, const std::string &name) {
    if (name.substr(0, 10) == "TTManager.") {
        int at = lua_istable(L, 1) && !luaControl(L, 1) ? 2 : 1;
        if (name == "TTManager.RegisterBasicControls") {
            Node *controls[4];
            for (int i = 0; i < 4; ++i) {
                controls[i] = luaControl(L, at + i); require(controls[i] && controls[i]->alive, "tooltip basic control required");
            }
            ui.tipRoot = controls[0]; ui.tipContainer = controls[1]; ui.tipLabel = controls[2]; ui.tipGrid = controls[3]; return 0;
        }
        if (name == "TTManager.GetTypeControlTable") {
            std::string type = luaL_checkstring(L, at); require(lua_istable(L, at + 1), "tooltip output table required");
            if (ui.tooltipTypes.count(type)) fillInstance(L, at + 1, ui.tooltipTypes[type]); return 0;
        }
        return -1;
    }
    if (name.substr(0, 8) != "Control.") return -1;
    std::string method = name.substr(8);
    if (method != "SetToolTipString" && method != "GetToolTipString" && method != "SetToolTipType" &&
        method != "SetToolTipCallback" && method != "LocalizeAndSetToolTip") return -1;
    require(n && n->alive, "tooltip control is destroyed");
    int at = luaControl(L, 1) ? 2 : 1;
    if (method == "GetToolTipString") {
        if (n->toolTipString.empty()) lua_pushnil(L); else push(L, n->toolTipString); return 1;
    }
    if (method == "SetToolTipCallback") {
        require(lua_isfunction(L, at), "UNKNOWN malformed/cleared tooltip callback");
        if (n->handlers.count("tooltip")) luaL_unref(L, LUA_REGISTRYINDEX, n->handlers["tooltip"]);
        lua_pushvalue(L, at); n->handlers["tooltip"] = luaL_ref(L, LUA_REGISTRYINDEX);
        n->toolTipEligible = true; return 0;
    }
    if (method == "SetToolTipType") {
        n->toolTipType = lua_isnoneornil(L, at) ? J() : J(luaL_checkstring(L, at));
        n->toolTipEligible = n->toolTipType.type != J::Null;
    } else {
        std::string text = lua_isnoneornil(L, at) ? "" : luaL_checkstring(L, at);
        if (method == "LocalizeAndSetToolTip") {
            J args = J::array(); for (int i = at + 1; i <= lua_gettop(L); ++i) args.add(get(L, i));
            text = ui.localize(text, args, n);
        }
        n->toolTipString = text; n->toolTipEligible = !text.empty();
        n->xml.attr["ToolTip"] = text;
    }
    ui.tooltipChanged(n); return 0;
}
}
