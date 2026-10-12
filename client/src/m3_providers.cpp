#include "m3.h"
#include "lua_host.h"
namespace c3 {
static J nativeRead(LuaHost &host, lua_State *L, const std::string &code) {
    int top = lua_gettop(L), rc = luaL_loadstring(L, code.c_str());
    if (!rc) rc = lua_pcall(L, 0, 1, 0);
    std::string error = rc ? lua_tostring(L, -1) : "";
    J result = rc ? J() : host.get(L, -1); lua_settop(L, top);
    require(rc == 0, "C5b native provider read: " + error); return result;
}
static void sessionReset(J &session, int player) {
    session = J::object(); session["members"] = J::array(); session["members"].add(player);
    session["excluded"] = J::array(); session["present"] = true; session["waiting"] = false;
    session["kicked"] = J::array(); for (int i = 0; i < 64; ++i) session["kicked"].add(false);
}
static void sessionWait(J &session, bool requested) {
    session["waiting"] = requested && session["present"].boolean() &&
        (int)session["members"].a.size() - (int)session["excluded"].a.size() > 1;
}
bool m3IsPlayerKicked(const J &session, int player) {
    require(session["kicked"].a.size() == 64, "C4l explicit session kick state required");
    return player >= 0 && player < 64 && session["kicked"][player].boolean();
}
J c4lSessionVector(const J &in) {
    if (in.has("victory_vector")) throw std::runtime_error("NOT RUN: loaded PreGame identity/victory provider unavailable in pinned CL6");
    J session, out = J::object(); sessionReset(session, 0);
    if (in.has("request")) {
        session["present"] = in["session_present"]; session["members"] = J::array(); session["excluded"] = J::array();
        for (int i=0; i<in["member_count"].num(); ++i) session["members"].add(i);
        for (int i=0; i<in["excluded_count"].num(); ++i) session["excluded"].add(i);
        sessionWait(session, in["request"].boolean()); out["WaitingForRemotePlayers"] = session["waiting"];
    } else if (in.has("player")) {
        require(in["session_initialized"].boolean(), "C4l declared session initialization required");
        for (size_t i=0; i<in["kicked_indices"].a.size(); ++i) session["kicked"][(int)in["kicked_indices"][i].num()] = true;
        out["IsPlayerKicked"] = m3IsPlayerKicked(session, (int)in["player"].num());
    } else if (in["operation"].str() == "session reset") {
        session["waiting"] = in["previous_waiting"];
        for (size_t i=0; i<in["previous_kicked_indices"].a.size(); ++i) session["kicked"][(int)in["previous_kicked_indices"][i].num()] = true;
        sessionReset(session, 0); out["WaitingForRemotePlayers"] = session["waiting"];
        out["kicked_indices"] = J::array(); out["flag_count"] = (int)session["kicked"].a.size();
        for (int i=0; i<64; ++i) if (m3IsPlayerKicked(session,i)) out["kicked_indices"].add(i);
    } else throw std::runtime_error("NOT RUN: C4l session stimulus unavailable");
    return out;
}
void m3InitializeSession(LuaHost &host) {
    require(host.coreHandle && host.coreFailure.empty(), "C5b session requires a healthy loaded core");
    J native = nativeRead(host, host.state,
        "assert(not PreGame.IsMultiplayerGame() and not PreGame.IsHotSeatGame()); "
        "local id=Game.GetActivePlayer(); local p=assert(Players[id]); assert(p:IsHuman()); return {player=id,civilization=p:GetCivilizationType()}");
    require(native["player"].type == J::Number && native["player"].num() >= 0 && native["player"].num() < 64,
        "C5b local SP participant required");
    J &session = host.providerState["c5b_session"];
    sessionReset(session, (int)native["player"].num()); sessionWait(session, false);
    std::ostringstream generation; generation << host.coreHandle; session["generation"] = generation.str();
    session["native_identity"] = native;
    session["initialization"] = "C4-SPSESSION-01/02: new local single-player session; one connected client participant; reset wait and all 64 kick flags";
    host.effects["c5b_session_reset"] = session;
}
static J iconPair(const J &unit, const J &art, bool portrait) {
    const char *index = portrait ? "PortraitIndex" : "UnitFlagIconOffset";
    const char *atlas = portrait ? "IconAtlas" : "UnitFlagAtlas";
    require(art[index].type == J::Null || art[index].type == J::Number, "C4l art icon index type");
    double override = art[index].type == J::Null ? -1 : art[index].num();
    const J &source = override >= 0 ? art : unit;
    require(source[index].type == J::Number && source[atlas].type == J::String, "C4l icon pair unavailable");
    J result = J::array(); result.add(source[index]); result.add(source[atlas]); return result;
}
int m3UnitIcon(LuaHost &host, lua_State *L, int type, int owner, bool portrait) {
    require(host.coreHandle && host.coreFailure.empty() && owner >= 0 && owner < 64, "C4l icon requires a live owner");
    J unit = host.dataRow("Units", type);
    require(unit.type == J::Object && unit["UnitArtInfoEraVariation"].type == J::Number && unit["UnitArtInfoEraVariation"].num() == 0,
        "MEASURE-C4L-UNIT-ART-ERA: only loaded no-era unit art is qualified");
    J native = nativeRead(host, L, "local p=assert(Players["+J(owner).dump()+"]); assert(p:GetID()=="+J(owner).dump()+"); return {civilization=p:GetCivilizationType(),minor=p:IsMinorCiv(),minor_type=p:IsMinorCiv() and p:GetMinorCivType() or -1}");
    require(native["civilization"].type == J::Number && native["minor"].type == J::Bool, "C4l real owner identity missing");
    require(unit["UnitArtInfoCulturalVariation"].type == J::Number && unit["UnitArtInfo"].type == J::String,
        "C4l loaded unit art metadata missing");
    J candidates = J::array(); std::string base = unit["UnitArtInfo"].str();
    if (unit["UnitArtInfoCulturalVariation"].num() != 0) {
        J civ = host.dataRow(native["minor"].boolean() ? "MinorCivilizations" : "Civilizations",
            native[native["minor"].boolean() ? "minor_type" : "civilization"]);
        require(civ["ArtStyleSuffix"].type == J::String, "C4l owner art suffix provider missing");
        native["art_suffix"] = civ["ArtStyleSuffix"]; candidates.add(base+civ["ArtStyleSuffix"].str());
    }
    candidates.add(base); candidates.add("ART_DEF_UNIT_SPEARMAN");
    J art;
    for (size_t i = 0; i < candidates.a.size(); ++i) {
        J args = J::array(); args.add(candidates[i]);
        J rows = host.dataView().query("SELECT * FROM ArtDefine_UnitInfos WHERE Type=? COLLATE BINARY ORDER BY rowid", args);
        if (!rows.a.empty()) { art = rows[0]; break; }
    }
    require(art.type == J::Object, "MEASURE-C4L-UNIT-ART-ERA: no requested or fallback art record");
    J result = iconPair(unit, art, portrait), trace = J::object();
    trace["unit_type"] = type; trace["owner"] = owner; trace["native_owner"] = native;
    trace["candidates"] = candidates; trace["resolved_art"] = art; trace["portrait"] = portrait; trace["result"] = result;
    if (!host.effects.has("c5b_unit_icons")) host.effects["c5b_unit_icons"] = J::array();
    host.effects["c5b_unit_icons"].add(trace);
    host.push(L, result[0]); host.push(L, result[1]); return 2;
}
void m3ProviderSelfTest() {
    J session; sessionReset(session, 0); sessionWait(session, true);
    require(!session["waiting"].boolean() && session["kicked"].a.size() == 64, "C4l explicit SP reset/wait");
    session["members"].add(1); sessionWait(session, true); require(session["waiting"].boolean(), "C4l two eligible participants wait");
    session["excluded"].add(1); sessionWait(session, true); require(!session["waiting"].boolean(), "C4l excluded participant");
    session["excluded"] = J::array(); sessionWait(session, false); require(!session["waiting"].boolean(), "C4l stop wait");
    session["kicked"][0] = true; sessionReset(session, 0);
    for (size_t i = 0; i < session["kicked"].a.size(); ++i) require(!session["kicked"][i].boolean(), "C4l reset clears all kicks");
    J unit = parseJson("{\"PortraitIndex\":3,\"IconAtlas\":\"UNIT_ATLAS_1\",\"UnitFlagIconOffset\":3,\"UnitFlagAtlas\":\"UNIT_FLAG_ATLAS\"}");
    J art = parseJson("{\"PortraitIndex\":null,\"IconAtlas\":\"\",\"UnitFlagIconOffset\":null,\"UnitFlagAtlas\":\"\"}");
    require(iconPair(unit, art, true).dump() == "[3,\"UNIT_ATLAS_1\"]", "C4l SQL NULL portrait preserves -1 fallback");
    art["PortraitIndex"] = 0;
    require(iconPair(unit, art, true).dump() == "[0,\"\"]" && iconPair(unit, art, false).dump() == "[3,\"UNIT_FLAG_ATLAS\"]",
        "C4l independent portrait/flag override; empty atlas does not cancel a nonnegative override");
    art["UnitFlagIconOffset"] = 7; art["UnitFlagAtlas"] = "ART_FLAG";
    require(iconPair(unit, art, false).dump() == "[7,\"ART_FLAG\"]", "C4l flag override");
}
}
