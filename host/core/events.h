#pragma once
#include <float.h>
#include <deque>
#include <locale>
#include <sstream>

// Included after the host's JSON helpers and native/Lua interface declarations.
namespace cl3events {
inline std::string integer(__int64 value) { char b[32]; sprintf(b, "%I64d", value); return b; }
inline std::string boolean(bool value) { return value ? "true" : "false"; }
inline std::string number(double value) {
    if (!_finite(value)) return "{\"opaque\":\"non_finite_number\"}";
    std::ostringstream text;
    text.imbue(std::locale::classic()); text.precision(17); text << value;
    return text.str();
}
inline std::string string(const char* value) { return value ? jstr(value) : "null"; }
inline std::string opaque(bool present) { return present ? "{\"opaque\":true}" : "null"; }
inline std::string identity(int player, int id) {
    return "{\"player\":" + integer(player) + ",\"id\":" + integer(id) + "}";
}
inline std::string unit(ICvUnit1* value) { return value ? identity(value->GetOwner(), value->GetID()) : "null"; }
inline std::string city(ICvCity1* value) { return value ? identity(value->GetOwner(), value->GetID()) : "null"; }
inline std::string plot(const ICvPlot1* value) {
    if (!value) return "null";
    int x, y; value->GetPosition(x, y);
    return "{\"x\":" + integer(x) + ",\"y\":" + integer(y) + "}";
}
inline std::string id(const IDInfo& value) { return identity(value.eOwner, value.iID); }
inline std::string popup(const CvPopupInfo& value) {
    size_t length = 0; while (length < sizeof value.szText && value.szText[length]) ++length;
    return "{\"iData1\":" + integer(value.iData1) + ",\"iData2\":" + integer(value.iData2)
        + ",\"iData3\":" + integer(value.iData3) + ",\"iFlags\":" + integer(value.iFlags)
        + ",\"bOption1\":" + boolean(value.bOption1) + ",\"bOption2\":" + boolean(value.bOption2)
        + ",\"eButtonPopupType\":" + integer(value.eButtonPopupType)
        + ",\"szText\":" + jstr(std::string(value.szText, length)) + "}";
}
template<class T> inline std::string integers(const T* values, int count) {
    if (count < 0 || (!values && count)) return "{\"opaque\":\"invalid_array\"}";
    std::string result = "[";
    for (int i = 0; i < count; ++i) result += (i ? "," : "") + integer(values[i]);
    return result + "]";
}
inline std::string booleans(const bool* values, int count) {
    if (count < 0 || (!values && count)) return "{\"opaque\":\"invalid_array\"}";
    std::string result = "[";
    for (int i = 0; i < count; ++i) result += std::string(i ? "," : "") + boolean(values[i]);
    return result + "]";
}
inline std::string plots(const CvPlotIndexVector& values) {
    std::string result = "[";
    for (unsigned i = 0; i < values.size(); ++i) result += (i ? "," : "") + integer(values[i]);
    return result + "]";
}
inline std::string combat(ICvCombatInfo1* value) {
    if (!value) return "null";
    ICvPlot1* location = value->GetPlot(); std::string result = "{\"plot\":" + plot(location);
    if (location) location->Destroy();
    result += ",\"attacker_advances\":" + boolean(value->GetAttackerAdvances())
        + ",\"visualize\":" + boolean(value->GetVisualizeCombat())
        + ",\"defender_retaliates\":" + boolean(value->GetDefenderRetaliates())
        + ",\"nuclear_damage_level\":" + integer(value->GetNuclearDamageLevel())
        + ",\"ranged\":" + boolean(value->GetAttackIsRanged())
        + ",\"bombing\":" + boolean(value->GetAttackIsBombingMission())
        + ",\"air_sweep\":" + boolean(value->GetAttackIsAirSweep())
        + ",\"defender_captured\":" + boolean(value->GetDefenderCaptured()) + ",\"participants\":[";
    for (int side = 0; side < BATTLE_UNIT_COUNT; ++side) {
        ICvUnit1* u = value->GetUnit((BattleUnitTypes)side);
        ICvCity1* c = value->GetCity((BattleUnitTypes)side);
        result += std::string(side ? "," : "") + "{\"side\":" + integer(side) + ",\"unit\":" + unit(u)
            // GetDamageInflicted fires BattleDamageDelta; observing must not call it again.
            + ",\"city\":" + city(c) + ",\"inflicted\":{\"opaque\":\"getter_fires_GameEvents\"}"
            + ",\"final_damage\":" + integer(value->GetFinalDamage((BattleUnitTypes)side)) + "}";
        if (u) u->Destroy(); if (c) c->Destroy();
    }
    result += "],\"damage_members\":[";
    for (int i = 0; i < value->GetDamageMemberCount(); ++i) {
        const CvCombatMemberEntry* m = value->GetDamageMember(i);
        if (i) result += ",";
        if (!m) { result += "null"; continue; }
        result += "{\"player\":" + integer(m->m_ePlayer) + ",\"id\":" + integer(m->m_iID)
            + ",\"flags\":" + integer(m->m_bfFlags) + ",\"damage\":" + integer(m->m_iDamage)
            + ",\"final_damage\":" + integer(m->m_iFinalDamage) + ",\"max_hit_points\":" + integer(m->m_iMaxHitPoints)
            + ",\"x\":" + integer(m->m_iX) + ",\"y\":" + integer(m->m_iY)
            + ",\"combat_type\":" + integer(m->m_eCombatType) + ",\"era\":" + integer(m->m_eEra)
            + ",\"weapon_type\":" + integer(m->m_uiWeaponType) + ",\"weapon_option\":" + number(m->m_fWeaponOption) + "}";
    }
    return result + "]}";
}

struct Queue {
    std::deque<std::string> records;
    unsigned __int64 sequence;
    Queue() : sequence(0) {}
    size_t size() const { return records.size(); }
    void push(const std::string& record) {
        records.push_back("{\"seq\":" + integer(sequence + 1) + "," + record + "}");
        ++sequence;
    }
    std::string drain(size_t maximum = 4096) {
        std::string result = "[";
        size_t count = std::min(maximum, records.size());
        for (size_t i = 0; i < count; ++i) result += (i ? "," : "") + records[i];
        result += "]";
        for (size_t i = 0; i < count; ++i) records.pop_front();
        return result;
    }
};
static Queue* queue = NULL;
static Queue* uiQueue = NULL;
inline void install(Queue* value, Queue* ui = NULL) { queue = value; uiQueue = ui; }
inline bool active() { return queue != NULL; }
struct Event {
    std::string row;
    bool first;
    bool uiCallback;
    Event(const char* kind, const char* name, const char* dispatch = NULL) : first(true),
        uiCallback(!strcmp(kind, "ui") || !strcmp(kind, "engine")) {
        row = "\"kind\":" + jstr(kind) + ",\"name\":" + jstr(name);
        if (dispatch) row += ",\"dispatch\":" + jstr(dispatch);
        row += ",\"payload\":[";
    }
    void arg(const char* name, const char* type, const std::string& value) {
        row += std::string(first ? "" : ",") + "{\"name\":" + jstr(name) + ",\"type\":" + jstr(type) + ",\"value\":" + value + "}";
        first = false;
    }
    void emit() {
        if (queue) queue->push(row + "]");
        if (uiQueue && uiCallback) uiQueue->push(row + "]");
    }
};

inline int recordLua(lua_State* L) {
    if (!queue) return 0;
    try {
        Event event(luaL_checkstring(L, 1), luaL_checkstring(L, 2), luaL_checkstring(L, 3));
        for (int i = 4; i <= lua_gettop(L); ++i) {
            std::string value;
            int type = lua_type(L, i);
            if (type == LUA_TNIL) value = "null";
            else if (type == LUA_TBOOLEAN) value = boolean(lua_toboolean(L, i) != 0);
            else if (type == LUA_TNUMBER) value = number(lua_tonumber(L, i));
            else if (type == LUA_TSTRING) {
                size_t length = 0; const char* data = lua_tolstring(L, i, &length); value = jstr(std::string(data, length));
            } else value = opaque(true);
            event.arg(integer(i - 4).c_str(), lua_typename(L, type), value);
        }
        event.emit();
    } catch (const std::exception& e) { return luaL_error(L, "%s", e.what()); }
    return 0;
}

// The original GameEvents functions retain their listeners, return values and errors.
static const char* const luaBridge =
    "local record = ...\n"
    "local mt = getmetatable(GameEvents); local original = mt.__index\n"
    "mt.__index = function(t, name)\n"
    "  local ev = original(t, name)\n"
    "  for _, method in ipairs({'Call','TestAll','TestAny','Accumulate'}) do\n"
    "    local f = ev[method]\n"
    "    ev[method] = function(...) record('GameEvents',name,method,...); return f(...) end\n"
    "  end\n"
    "  return ev\n"
    "end\n"
    "LuaEvents = setmetatable({}, {__index = function(t, name)\n"
    "  local listeners = {}; local ev = {}\n"
    "  ev.Add = function(f) assert(type(f)=='function'); listeners[#listeners+1]=f end\n"
    "  ev.Remove = function(f) for i=#listeners,1,-1 do if listeners[i]==f then table.remove(listeners,i) end end end\n"
    "  ev.Call = function(...) record('LuaEvents',name,'Call',...); for _,f in ipairs(listeners) do f(...) end end\n"
    "  setmetatable(ev,{__call=function(_,...) return ev.Call(...) end}); rawset(t,name,ev); return ev\n"
    "end})\n";
inline bool attach(lua_State* L) {
    if (!active()) return true;
    if (luaL_loadstring(L, luaBridge)) return false;
    lua_pushcfunction(L, recordLua);
    return lua_pcall(L, 1, 0, 0) == 0;
}
}
