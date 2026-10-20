#include "lua_host.h"
#include "m2_surface.h"
namespace c3 {
static std::string nativeString(lua_State *L, int at, size_t limit = 4096) {
    const char *value = lua_tostring(L, at); std::string text = value ? value : "";
    if (text.size() > limit) text.resize(limit); return text;
}
static J vector(lua_State *L, int at, int count) {
    luaL_checktype(L, at, LUA_TTABLE); J result = J::object(); const char *keys[] = {"x", "y", "z", "w"};
    for (int i = 0; i < count; ++i) { lua_getfield(L, at, keys[i]); result[keys[i]] = (float)lua_tonumber(L, -1); lua_pop(L, 1); }
    return result;
}
static J fields(lua_State *L, int at, const char *textFields, const char *integerFields, const char *booleanFields) {
    luaL_checktype(L, at, LUA_TTABLE); J result = J::object();
    const char *groups[] = {textFields, integerFields, booleanFields};
    for (int kind = 0; kind < 3; ++kind) {
        std::istringstream input(groups[kind]); std::string key;
        while (input >> key) {
            lua_getfield(L, at, key.c_str());
            if (kind == 0) result[key] = nativeString(L, -1);
            else if (kind == 1) result[key] = (int)lua_tointeger(L, -1);
            else result[key] = lua_toboolean(L, -1) != 0;
            lua_pop(L, 1);
        }
    }
    return result;
}
static J convertedPayload(LuaHost &host, lua_State *L, const std::string &event, int first, J &request) {
    const J &entry = nativeEntry(event), &producer = entry["lua_producer"];
    std::string status = producer["status"].str(), name = entry["name"].str(); J args = J::array();
    require(status != "qualified rejection", "native-only event rejects Lua emission: " + event);
    require(status != "UNKNOWN" && status != "partially qualified", "MEASURE-C4G-EVENT-PAYLOAD: " + event + " " + producer["policy"].str());
    if (status == "qualified no payload") return args;
    if (status == "qualified scalar tuple") {
        const J &slots = producer["converted_slots"];
        for (size_t i = 0; i < slots.a.size(); ++i) {
            int at = first - 1 + (int)slots[i]["stack_position"].num(); std::string conversion = slots[i]["conversion"].str();
            if (conversion == "lua_tointeger") args.add((int)lua_tointeger(L, at));
            else if (conversion == "lua_tonumber") args.add(lua_tonumber(L, at));
            else if (conversion == "lua_toboolean") args.add(lua_toboolean(L, at) != 0);
            else if (conversion == "luaL_checklstring") args.add(std::string(luaL_checkstring(L, at)));
            else { require(conversion == "lua_tolstring", "unqualified scalar conversion"); args.add(nativeString(L, at)); }
        }
        return args;
    }
    if (name == "ClearHexHighlightStyle") args.add(nativeString(L, first, 127));
    else if (name == "WorldMouseOver") args.add(lua_toboolean(L, first) != 0);
    else if (name == "SystemUpdateUI") {
        args.add((int)lua_tointeger(L, first)); args.add(nativeString(L, first + 1));
        args.add(0); args.add(0); args.add(""); args.add(""); int integers = 0, strings = 0;
        for (int at = first + 2; at <= lua_gettop(L); ++at) {
            int type = lua_type(L, at);
            if (type == LUA_TBOOLEAN || type == LUA_TNUMBER) {
                int value = type == LUA_TBOOLEAN ? lua_toboolean(L, at) : (int)lua_tointeger(L, at);
                if (integers < 2) args[2 + integers++] = value;
            } else if (type == LUA_TSTRING) { if (strings < 2) args[4 + strings++] = nativeString(L, at); }
            else throw std::runtime_error("SystemUpdateUI variadic argument type");
        }
    } else if (name == "CameraViewChanged" || name == "CameraProjectionChanged") {
        luaL_checktype(L, first, LUA_TTABLE); J matrix = J::array();
        for (int y = 1; y <= 4; ++y) {
            lua_rawgeti(L, first, y); luaL_checktype(L, -1, LUA_TTABLE); J row = J::array();
            for (int x = 1; x <= 4; ++x) { lua_rawgeti(L, -1, x); row.add((float)lua_tonumber(L, -1)); lua_pop(L, 1); }
            lua_pop(L, 1); matrix.add(row);
        }
        args.add(matrix);
    } else if (name == "StateMachineDumpStates") { args.add(0); args.add(0); args.add(J::object()); }
    else if (name == "SerialEventCameraIn" || name == "SerialEventCameraOut") {
        args.add(vector(L, first, 2)); args.add(lua_gettop(L) >= first + 1 ? (float)lua_tonumber(L, first + 1) : 1);
    } else if (name == "SerialEventCameraSetCenterAndZoom") args.add(vector(L, first, 3));
    else if (name == "SerialEventHexHighlight") {
        J hex = vector(L, first, 2); hex["x"] = (int)hex["x"].num(); hex["y"] = (int)hex["y"].num(); hex["z"] = -hex["x"].num() - hex["y"].num();
        args.add(hex); args.add(lua_toboolean(L, first + 1) != 0);
        // C5m: the unchanged EUI style-only form passes a nil color (CityView.lua:1843); C4-SIGNALS-20 defines only
        // the table color, so a nil color stays an UNKNOWN (null) payload, never an invented color.
        if (lua_isnil(L, first + 2)) { args.add(J()); request["color"] = "UNKNOWN nil color (C4-SIGNALS-20 table case only)"; host.ui.issue(event, request["color"].str()); }
        else args.add(vector(L, first + 2, 4));
        request["style"] = nativeString(L, first + 3, 127);
    } else if (name == "SerialEventGameMessagePopup" || name == "SerialEventGameMessagePopupShown") {
        J popup = fields(L, first, "Text Choice1 Choice2 Choice3", "Type Data1 Data2 Data3 Data4 Data5", "Option1 Option2");
        lua_getfield(L, first, "Priority"); popup["Priority"] = lua_isnil(L, -1) ? 10000 : (int)lua_tointeger(L, -1); lua_pop(L, 1); args.add(popup);
    } else if (name == "AdvisorDisplayShow") args.add(fields(L, first, "IDName TitleText BodyText ActivateButtonText Concept1 Concept2 Concept3", "Advisor", "Modal"));
    else if (name == "TaskListUpdate") {
        J task = fields(L, first, "Text", "TaskStatus Index", ""); require(task["TaskStatus"].num() >= 0 && task["TaskStatus"].num() <= 2, "TaskStatus outside 0..2"); args.add(task);
    } else if (name == "ParticleEffectStatsResponse") {
        J particle = fields(L, first, "", "NumSimulatedEffects NumSimulatedEmitters NumSimulatedParticles NumRenderedModels NumRenderedParticles NumRenderedParticlePolys", "");
        for (auto i = particle.o.begin(); i != particle.o.end(); ++i) if (i->second.num() < 0) { host.ui.issue(event, "negative unsigned field yields zero"); i->second = 0; }
        args.add(particle);
    } else if (name == "UnitDataEdited") {
        luaL_checktype(L, first, LUA_TTABLE); J data = J::object(); lua_pushnil(L);
        while (lua_next(L, first)) {
            require(lua_type(L, -2) == LUA_TSTRING && lua_isnumber(L, -1), "bounded UnitDataEdited key/value required");
            size_t size; const char *key = lua_tolstring(L, -2, &size);
            require(size <= 11 && strlen(key) == size, "MEASURE-C4G-EVENT-PAYLOAD: UnitDataEdited key bound");
            data[key] = (float)lua_tonumber(L, -1); lua_pop(L, 1);
        }
        args.add(data); args.add((int)lua_tointeger(L, first + 1)); args.add((int)lua_tointeger(L, first + 2));
        args.add(lua_toboolean(L, first + 3) != 0); args.add((int)lua_tointeger(L, first + 4)); args.add(true);
    } else if (name == "SerialEventFeatureDestroyed" || name == "SerialEventImprovementDestroyed" || name == "SerialEventImprovementIconDestroyed" ||
        name == "SerialEventRawResourceDestroyed" || name == "SerialEventRawResourceIconDestroyed") {
        require(lua_gettop(L) - first + 1 == 2, "destroyed-feature producer requires exactly two coordinates");
        args.add((int)(short)lua_tointeger(L, first)); args.add((int)(short)lua_tointeger(L, first + 1));
    } else if (name == "AudioPlay2DSound") {
        std::string sound = nativeString(L, first); const J &id = host.providerState["audio_scripts"][sound];
        require(id.type == J::Number, "CL-C4G-AUDIO: sound script provider unavailable: " + sound);
        require(id.num() >= 0, "AudioPlay2DSound resolved negative script identifier"); request["sound_id"] = id; request["auxiliary"] = -1;
    } else if (name == "GameplayFX" || name == "SpawnArrowEvent") {
        request["grid"] = numbers((int)(short)lua_tointeger(L, first), (int)(short)lua_tointeger(L, first + 1));
        if (name == "GameplayFX") request["effect"] = (int)lua_tointeger(L, first + 2);
        else request["grid_end"] = numbers((int)(short)lua_tointeger(L, first + 2), (int)(short)lua_tointeger(L, first + 3));
        request["world_provider"] = "CL-C4G-WORLD-C6";
    } else if (name == "RequestYieldDisplay") {
        int mode = (int)lua_tointeger(L, first), x = 0, y = 0;
        J radius;
        if (mode >= 5 && mode <= 7) { x = (short)lua_tointeger(L, first + 1); y = (short)lua_tointeger(L, first + 2); }
        if (mode == 8) { radius = (int)lua_tointeger(L, first + 1); x = (short)lua_tointeger(L, first + 2); y = (short)lua_tointeger(L, first + 3); }
        request["mode"] = mode; request["radius"] = radius; request["grid"] = numbers(x, y);
        J grid=J::object();grid["x"]=x;grid["y"]=y;grid["z"]=-x-y;
        args.add(mode);args.add(mode==8 ? radius : J(0));args.add(grid);
        request["radius_qualification"]=mode==8 ? "supplied AREA radius" : "unspecified integer; not observed";
    } else if (name == "SerialEventCityDestroyed" || name == "HexFOWStateChanged") {
        J xy = vector(L, first, 2); request["grid"] = numbers((int)(short)(int)xy["x"].num(), (int)(short)(int)xy["y"].num());
        request["coordinate_delivery_pending"] = true;
        if (name == "HexFOWStateChanged") {
            int value = (int)lua_tointeger(L, first + 1); args.add(value == 0 ? 2 : value == 2 ? 1 : 0); args.add(lua_toboolean(L, first + 2) != 0);
        } else for (int i = 1; i <= 3; ++i) args.add((int)lua_tointeger(L, first + i));
    } else throw std::runtime_error("CL-C4G-WORLD-C6 / MEASURE-C4G-EVENT-PAYLOAD: qualified coordinate/radius provider required for " + event);
    return args;
}
void LuaHost::consumeNativeEvent(const PendingEvent &event) {
    J record = event.request; record["phase"] = "consume"; record["sequence"] = sequence++;
    if (event.name == "Events.RequestYieldDisplay") {
        J request = event.request; request["consumer_phase"] = "C6 queue drain";
        request["status"] = "C4-WORLDHUD: converted payload delivered; rendering belongs to the selected listener and C6 providers";
        if (!providerState.has("yield_requests")) providerState["yield_requests"] = J::array();
        providerState["yield_requests"].add(request);
    }
    if (event.name == "Events.SerialEventHexGridOn" || event.name == "Events.SerialEventHexGridOff") {
        providerState["grid_requested"] = event.name == "Events.SerialEventHexGridOn";
        record["consumer"] = "C6 grid request retained; render application phase separately qualified";
    }
    if (event.request["coordinate_delivery_pending"].boolean()) {
        record["consumer"] = "CL-C4G-WORLD-C6: native coordinate delivery unavailable; radius outside mode 8 unspecified";
        effects["native_event_requests"].add(record); throw std::runtime_error(record["consumer"].str());
    }
    if (event.name == "Events.ClearHexHighlightStyle") {
        const std::string style = event.args[0].str(); record["removed"] = (int)providerState["hex_highlights"].o.erase(style);
        record["consumer"] = "C6 client highlight style store";
    } else if (event.name == "Events.SerialEventHexHighlight") {
        std::string style = event.request["style"].str(), key = event.args[0].dump();
        if (event.args[1].boolean()) providerState["hex_highlights"][style][key] = event.args[2];
        else providerState["hex_highlights"][style].o.erase(key);
        record["consumer"] = "C6 client highlight style store; CL-C4G-WORLD-C6 projection still unavailable";
    } else if (event.name == "Events.UserRequestClose") closeRequested = true;
    else if (event.name == "Events.AudioPlay2DSound") {
        record["consumer"] = "CL-C4G-AUDIO: live output unavailable";
        ui.issue(event.name, record["consumer"].str());
    } else record["consumer"] = "native-to-Lua bridge; renderer/application effects require their provider";
    effects["native_event_requests"].add(record);
}
int LuaHost::nativeEventCall(lua_State *L, Node *node, const std::string &name) {
    if (!nativeEnabled() || name.substr(0, 7) != "Events.") return -1;
    size_t split = name.find_last_of('.'); std::string event = name.substr(0, split), method = name.substr(split + 1);
    require(nativeEntry(event).type != J::Null, "unknown fixed native event");
    std::vector<Subscription> &list = subscribers[event]; int top = lua_gettop(L);
    if (method == "Add") {
        require(top > 0, "MEASURE-C4G-EVENT-PAYLOAD: missing Add argument");
        if (!lua_isnil(L, top)) { Subscription entry; entry.node = node; lua_pushvalue(L, top); entry.ref = luaL_ref(L, LUA_REGISTRYINDEX); list.push_back(entry); }
        lua_pushvalue(L, top); return 1;
    }
    if (method == "Count") { int count = 0; for (size_t i = 0; i < list.size(); ++i) count += list[i].node == node; lua_pushinteger(L, count); return 1; }
    if (method == "Remove" || method == "RemoveAll") {
        for (size_t i = 0; i < list.size();) {
            lua_rawgeti(L, LUA_REGISTRYINDEX, list[i].ref); bool match = method == "RemoveAll" || lua_rawequal(L, 1, -1); lua_pop(L, 1);
            if (list[i].node == node && match) { luaL_unref(L, LUA_REGISTRYINDEX, list[i].ref); list.erase(list.begin() + i); if (method == "Remove") break; }
            else ++i;
        }
        return 0;
    }
    if (method == "Dispatch") { dispatchLuaEvent(L, event, 1, node); return 0; }
    require(method == "Call" || method == "CallImmediate" || method == "__call", "native event operation");
    PendingEvent pendingEvent; pendingEvent.name = event; pendingEvent.request = J::object();
    pendingEvent.args = convertedPayload(*this, L, event, method == "__call" ? 2 : 1, pendingEvent.request);
    pendingEvent.request["event"] = event; pendingEvent.request["args"] = pendingEvent.args;
    pendingEvent.request["context"] = node ? node->instance : "";
    pendingEvent.request["phase"] = method == "CallImmediate" ? "immediate" : "post"; pendingEvent.request["sequence"] = sequence++;
    if (!effects.has("native_event_requests")) effects["native_event_requests"] = J::array();
    effects["native_event_requests"].add(pendingEvent.request);
    // C5v: the camera move requests (CP InGame edge controls, VP WorldView arrow keys) drive the client's strategic
    // camera (c5t_world.cpp); the native response (speed, acceleration) is UNKNOWN (C6-INPUT-08 contracts the requests only).
    static const char *const verbs[] = {"Start", "Stop"};
    for (const char *verb : verbs) {
        std::string prefix = std::string("Events.SerialEventCamera") + verb + "Moving";
        if (event.compare(0, prefix.size(), prefix) == 0) providerState["c5v_camera_motion"][event.substr(prefix.size())] = verb[2] == 'a';
    }
    // C5o (CL17 client item 2, CL18 client item 3): the Lua-fired SerialEventExitCityScreen (CityView ExitCityScreen)
    // reaches its listeners synchronously, i.e. inside the Library response where CL18 stages the selection.
    bool exitCity = event == "Events.SerialEventExitCityScreen" && (method == "__call" || method == "Call");
    if (exitCity) {
        effects["native_event_requests"].a.back()["phase"] = "synchronous (CL17/CL18 Lua-fired exit)";
        // CL17 client item 3: the CL6 city-screen transition when CityView closes; applied at the next admitted frame.
        providerState["c5o_city_screen_down"] = true;
    }
    if (method == "CallImmediate" || exitCity) {
        consumeNativeEvent(pendingEvent);
        require(event != "Events.AudioPlay2DSound", "AudioPlay2DSound native-to-Lua delivery is rejected");
        dispatchEvent(event, pendingEvent.args);
    } else pending.push_back(pendingEvent);
    return 0;
}
}
