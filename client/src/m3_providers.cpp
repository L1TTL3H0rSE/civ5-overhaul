#include "m3.h"
#include "lua_host.h"
namespace c3 {
J singlePlayerNetworkSession(int gameType);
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
    const J &mode=host.ui.vfs.profile["initial_pregame"]["game_type"];
    require(mode.type==J::Number && mode.num()==0,"C4-QNETWORK: explicit ordinary SP mode required");
    J &network=host.providerState["c4q_network_session"];
    network=singlePlayerNetworkSession((int)mode.num()); network["generation"]=generation.str();
    network["phase"]="successful ordinary SP startup complete";
    network["native_identity"]=native;
    host.effects["c4q_network_startup"]=network;
}
static J unitArtCandidates(const std::string &base,bool cultural,const J &suffix) {
    J candidates=J::array();
    if(cultural) { require(suffix.type==J::String,"C4l owner art suffix provider missing");candidates.add(base+suffix.str()); }
    candidates.add(base);candidates.add("ART_DEF_UNIT_SPEARMAN");return candidates;
}
static J unitArtRow(J row) {
    const char *indices[]={"PortraitIndex","UnitFlagIconOffset"},*atlases[]={"IconAtlas","UnitFlagAtlas"};
    for(int i=0;i<2;++i) {
        if(row[indices[i]].type==J::Null) row[indices[i]]=-1;
        if(row[atlases[i]].type==J::Null) row[atlases[i]]="";
        require(row[indices[i]].type==J::Number && row[atlases[i]].type==J::String,"C4l art icon field types");
    }return row;
}
static J findUnitArt(Database &db,const J &candidates) {
    for(size_t i=0;i<candidates.a.size();++i) {
        J args=J::array();args.add(candidates[i]);J rows=db.query("SELECT * FROM ArtDefine_UnitInfos WHERE Type=? COLLATE BINARY ORDER BY rowid",args);
        if(!rows.a.empty()) return unitArtRow(rows[0]);
    }
    throw std::runtime_error("MEASURE-C4L-UNIT-ART-ERA: no requested or fallback art record");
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
static J eraUnitArt(const std::string &base, int current, const J &eras, int last, const J &rows, J &attempts) {
    std::map<int, std::string> prefixes;
    for (size_t i = 0; i < eras.a.size(); ++i) {
        require(eras[i]["ID"].type == J::Number && eras[i]["ArtPrefix"].type == J::String, "C4o era metadata required");
        std::string prefix = eras[i]["ArtPrefix"].str(); size_t begin = prefix.find_first_not_of(" \t\r\n"), end = prefix.find_last_not_of(" \t\r\n");
        prefix = begin == std::string::npos ? "" : prefix.substr(begin, end-begin+1);
        for (size_t c = 0; c < prefix.size(); ++c) {
            require((unsigned char)prefix[c] < 128, "C4o bounded ASCII era ArtPrefix required");
            if (prefix[c] >= 'a' && prefix[c] <= 'z') prefix[c] -= 'a'-'A';
        }
        prefixes[(int)eras[i]["ID"].num()] = prefix;
    }
    require(current >= 0 && prefixes.count(current), "C4o real owner-team era missing from DATA");
    std::map<std::string, J> art;
    for (size_t i = 0; i < rows.a.size(); ++i) if (!art.count(rows[i]["Type"].str())) art[rows[i]["Type"].str()] = rows[i];
    J selected; int matched = -1; attempts = J::array();
    for (int era = current; era >= 0; --era) {
        require(prefixes.count(era), "C4o era registry gap");
        std::string name = base + "_" + prefixes[era]; attempts.add(name);
        if (art.count(name)) { selected = art[name]; matched = era; break; }
    }
    if (current >= last && matched < current) {
        std::string name = base + "_LATE"; attempts.add(name);
        if (art.count(name)) selected = art[name];
    }
    if (selected.type == J::Null) { attempts.add(base); if (art.count(base)) selected = art[base]; }
    if (selected.type == J::Null) {
        attempts.add("ART_DEF_UNIT_SPEARMAN");
        if (art.count("ART_DEF_UNIT_SPEARMAN")) selected = art["ART_DEF_UNIT_SPEARMAN"];
    }
    require(selected.type == J::Object, "MEASURE-C4O-UNIT-ERA: no requested or fallback art record");
    return unitArtRow(selected);
}
J c4lUnitIconsVector(Vfs &base,const J &in) {
    J out=J::object(),unit,art;
    if(in.has("SQL_PortraitIndex")) {
        art["PortraitIndex"]=in["SQL_PortraitIndex"];art["UnitFlagIconOffset"]=in["SQL_UnitFlagIconOffset"];art["IconAtlas"]=in["IconAtlas"];art["UnitFlagAtlas"]=in["UnitFlagAtlas"];art=unitArtRow(art);
        out["portrait_index"]=art["PortraitIndex"];out["flag_offset"]=art["UnitFlagIconOffset"];out["portrait_atlas"]=art["IconAtlas"];out["flag_atlas"]=art["UnitFlagAtlas"];return out;
    }
    if(in.has("resolved_art")) { unit=in["Units"];art=unitArtRow(in["resolved_art"]); }
    else if(in.has("available_art")) {
        const J &prepared=in["prepared_unit_art"];requireOutputPath(prepared["path"].str());require(hash(readFile(prepared["path"].str()))==prepared["sha256"].str(),"C4l unit-art fixture identity");
        Database db(prepared["path"].str(),false,false,prepared["sqlite"]);require(!in["era_variation"].boolean(),"C4l era variation unavailable");
        art=findUnitArt(db,unitArtCandidates(in["base_art"].str(),in["cultural_variation"].boolean(),in["owner_art_suffix"]));out["selected_art"]=art["Type"];return out;
    } else {
        J profile=jsonFile(in["runtime_profile_file"].str());require(profile["database"]["sha256"].str()==in["database_sha256"].str(),"C4l owner DATA identity");
        Vfs v(base.install,base.mods,"client/spec",profile);UI ui(v,1920,1080,1,false);LuaHost host(ui);unit=host.dataRow("Units",in["unit_type"]);
        require(unit.type==J::Object && unit["UnitArtInfoEraVariation"].num(-1)==0,"C4l no-era owner DATA required");
        art=findUnitArt(host.dataView(),unitArtCandidates(unit["UnitArtInfo"].str(),unit["UnitArtInfoCulturalVariation"].num()!=0,in["supplied_owner_art_suffix"]));
        out["era_query_required"]=false;out["resolved_art"]=art["Type"];out["owner_identity_scope"]="supplied test suffix, not a live owner observation";
    }
    out["portrait_returns"]=iconPair(unit,art,true);out["flag_returns"]=iconPair(unit,art,false);return out;
}
int m3UnitIcon(LuaHost &host, lua_State *L, int type, int owner, bool portrait) {
    require(host.coreHandle && host.coreFailure.empty() && owner >= 0 && owner < 64, "C4l icon requires a live owner");
    J unit = host.dataRow("Units", type);
    require(unit.type == J::Object && unit["UnitArtInfoEraVariation"].type == J::Number, "C4o loaded unit art metadata required");
    bool eraVariation = unit["UnitArtInfoEraVariation"].num() != 0;
    J native = nativeRead(host, L, "local p=assert(Players["+J(owner).dump()+"]); assert(p:GetID()=="+J(owner).dump()+"); return {civilization=p:GetCivilizationType(),minor=p:IsMinorCiv(),minor_type=p:IsMinorCiv() and p:GetMinorCivType() or -1}");
    require(native["civilization"].type == J::Number && native["minor"].type == J::Bool, "C4l real owner identity missing");
    require(unit["UnitArtInfoCulturalVariation"].type == J::Number && unit["UnitArtInfo"].type == J::String,
        "C4l loaded unit art metadata missing");
    if (unit["UnitArtInfoCulturalVariation"].num() != 0) {
        J civ = host.dataRow(native["minor"].boolean() ? "MinorCivilizations" : "Civilizations",
            native[native["minor"].boolean() ? "minor_type" : "civilization"]);
        require(civ["ArtStyleSuffix"].type == J::String, "C4l owner art suffix provider missing");
        native["art_suffix"] = civ["ArtStyleSuffix"];
    }
    J candidates, art;
    if (eraVariation) {
        require(unit["UnitArtInfoCulturalVariation"].num() == 0, "MEASURE-C4O-UNIT-ERA: combined culture/era remains unqualified");
        J team = nativeRead(host, L, "local p=assert(Players["+J(owner).dump()+"]); local id=p:GetTeam(); local t=assert(Teams[id]); return {team=id,era=t:GetCurrentEra()}");
        require(team["team"].type == J::Number && team["era"].type == J::Number, "C4o real owner-team era required");
        native["team"] = team["team"]; native["era"] = team["era"];
        art = eraUnitArt(unit["UnitArtInfo"].str(), (int)team["era"].num(),
            host.dataView().query("SELECT ID,ArtPrefix FROM Eras ORDER BY ID"), host.define("LAST_UNIT_ART_ERA"),
            host.dataView().query("SELECT * FROM ArtDefine_UnitInfos ORDER BY rowid"), candidates);
    } else {
        candidates = unitArtCandidates(unit["UnitArtInfo"].str(), unit["UnitArtInfoCulturalVariation"].num()!=0, native["art_suffix"]);
        art = findUnitArt(host.dataView(), candidates);
    }
    J result = iconPair(unit, art, portrait), trace = J::object();
    trace["unit_type"] = type; trace["owner"] = owner; trace["native_owner"] = native;
    trace["candidates"] = candidates; trace["resolved_art"] = art; trace["portrait"] = portrait; trace["result"] = result;
    if (!host.effects.has("c5b_unit_icons")) host.effects["c5b_unit_icons"] = J::array();
    host.effects["c5b_unit_icons"].add(trace);
    host.push(L, result[0]); host.push(L, result[1]); return 2;
}
void m3ProviderSelfTest() {
    J eraData = jsonFile("client/spec/c4o-unit-art.json");
    require(eraData["selections"].a.size() == 120, "C4o 120 DATA projections required");
    for (size_t i = 0; i < eraData["selections"].a.size(); ++i) {
        const J &test = eraData["selections"][i]; J unit, attempts;
        for (size_t u = 0; u < eraData["units"].a.size(); ++u)
            if (eraData["units"][u]["ID"].num() == test["unit_id"].num()) unit = eraData["units"][u];
        require(unit.type == J::Object, "C4o projection unit present");
        J art = eraUnitArt(unit["UnitArtInfo"].str(), (int)test["owner_team_era"].num(), eraData["eras"],
            (int)eraData["last_unit_art_era"].num(), eraData["art"], attempts);
        require(attempts.dump() == test["attempts"].dump() && art["Type"].str() == test["selected_art"].str(), "C4o candidate order/selection");
        require(iconPair(unit, art, true).dump() == test["portrait"].dump() && iconPair(unit, art, false).dump() == test["flag"].dump(),
            "C4o independent era portrait/flag overrides");
    }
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
