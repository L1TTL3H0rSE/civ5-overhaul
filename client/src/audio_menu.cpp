#include "lua_host.h"
namespace c3 {
static void soundTypes(const Xml &xml, J &knobs) {
    if (xml.tag == "SoundType") {
        require(!xml.get("name").empty(), "AudioParams SoundType name required"); knobs.add(xml.get("name"));
    }
    for (size_t i = 0; i < xml.children.size(); ++i) soundTypes(xml.children[i], knobs);
}
int LuaHost::audioCall(lua_State *L, const std::string &name) {
    bool lookup = name == "GetVolumeKnobIDFromName";
    if (!lookup && name != "GetVolumeKnobValue") return -1;
    require(providerState["audio_initialized"].type == J::Bool, "UNKNOWN audio model readiness; explicit profile required");
    std::string requested;
    double id = -1;
    if (lookup) { requested = luaL_checkstring(L, 1); for (size_t i = 0; i < requested.size(); ++i) {
        require((unsigned char)requested[i] < 128, "UNKNOWN non-ASCII knob name"); requested[i] = (char)toupper((unsigned char)requested[i]);
    } } else { id = luaL_checknumber(L, 1); require(id == floor(id), "UNKNOWN fractional knob id"); }
    if (!providerState["audio_initialized"].boolean()) { lua_pushnumber(L, lookup ? -1 : 0); return 1; }
    if (!providerState.has("audio_knobs")) {
        Xml xml = ui.vfs.xml(providerState["sound_types_file"].str());
        const Xml *types = xml.child("SoundTypes"); require(types != NULL, "AudioParams SoundTypes missing");
        J knobs = J::array(); knobs.add("MASTER"); soundTypes(*types, knobs); providerState["audio_knobs"] = knobs;
    }
    const J &knobs = providerState["audio_knobs"];
    if (lookup) {
        for (size_t i = 0; i < knobs.a.size(); ++i) if (knobs[i].str() == requested) { lua_pushinteger(L, (int)i); return 1; }
        lua_pushinteger(L, -1); return 1;
    }
    if (id < 0 || id >= knobs.a.size()) { lua_pushnumber(L, 0); return 1; }
    std::string knob = knobs[(size_t)id].str();
    if (providerState["settled_knob_gains"].has(knob)) {
        const J &gain = providerState["settled_knob_gains"][knob]; require(gain.type == J::Number, "profile gain must be numeric");
        push(L, gain); return 1;
    }
    const char *names[] = {"USER_VOLUME_MUSIC", "USER_VOLUME_SFX", "USER_VOLUME_SPEECH", "USER_VOLUME_AMBIENCE"};
    const char *fields[] = {"Music.Volume", "Effects.Volume", "Speech.Volume", "Ambience.Volume"};
    for (int i = 0; i < 4; ++i) if (knob == names[i]) {
        const J &persisted = providerState["persisted_volumes"]; require(persisted.type == J::Object, "profile volume settings required");
        double percent = persisted.has(fields[i]) ? persisted[fields[i]].num(-1) : 100;
        require(!persisted.has(fields[i]) || (persisted[fields[i]].type == J::Number && percent == floor(percent)), "integer persisted volume required");
        lua_pushnumber(L, std::max(0.0, std::min(100.0, percent)) / 100); return 1;
    }
    throw std::runtime_error("UNKNOWN gain for non-user audio knob " + knob);
}
}
