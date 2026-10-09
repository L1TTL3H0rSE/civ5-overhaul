// Same resolution and legality getters as LeagueOverview.lua; only this viewer's proposal options.
#pragma once
static std::string observationCongress(Database::Connection* db, lua_State* L, int viewer,
                                       bool audit, DiagnosticCoverage& coverage) {
    Database::Results rows;
    if (!db || !db->Execute(rows, "SELECT r.ID,r.Type,d.ID,d.Type FROM Resolutions r JOIN ResolutionDecisions d ON d.Type=r.ProposerDecision ORDER BY r.ID"))
        return coverage.absent("choices.congress", "resolution decision metadata unavailable");
    std::string metadata = "{";
    while (rows.Step()) metadata += "[" + num(rows.GetInt(0)) + "]={" + jstr(rows.GetText(1)) + "," + num(rows.GetInt(2)) + "," + (strcmp(rows.GetText(3),"RESOLUTION_DECISION_NONE")==0 ? "true" : "false") + "},";
    metadata += "}";
    std::string code = "local l=Game.GetActiveLeague(); if not l or not l:IsMember(" + num(viewer) + ") then return {} end; local p=" + num(viewer)
        + "; local m=" + metadata + "; local o={}; "
        "for _,r in ipairs(l:GetInactiveResolutions()) do local d=m[r.Type]; assert(d,'resolution metadata missing'); "
        // LeagueOverview.SelectProposal and CanProposeEnact both use CHOICE_NONE for this real decision type.
        "local choices=l:GetChoicesForDecision(d[2],p); if #choices==0 and d[3] then choices={-1} end; "
        "for _,c in ipairs(choices) do local a=l:CanPropose(p) and l:CanProposeEnact(r.Type,p,c); "
        "o[#o+1]={enact=true,id=r.Type,type=d[1],choice=c,allowed=a,description=l:GetResolutionName(r.Type,-1,c,false),choice_text=l:GetTextForChoice(d[2],c),help=l:GetResolutionDetails(r.Type,p,-1,c)} end end; "
        "for _,r in ipairs(l:GetActiveResolutions()) do local d=m[r.Type]; assert(d,'active resolution metadata missing'); "
        "o[#o+1]={enact=false,id=r.ID,type=d[1],choice=-1,allowed=l:CanPropose(p) and l:CanProposeRepeal(r.ID,p),description=l:GetResolutionName(r.Type,r.ID,r.ProposerDecision,false),choice_text='',help=l:GetResolutionDetails(r.Type,p,r.ID,r.ProposerDecision)} end; "
        "return {id=l:GetID(),remaining=l:GetRemainingProposalsForMember(p),can_propose=l:CanPropose(p),options=o}";
    int top = lua_gettop(L);
    if (luaL_loadstring(L, code.c_str()) || lua_pcall(L, 0, 1, 0) || lua_type(L,-1) != LUA_TTABLE) {
        lua_settop(L, top); return coverage.absent("choices.congress", "native league options getter failed");
    }
    lua_getfield(L,-1,"id");
    if (lua_isnil(L,-1)) { lua_settop(L,top); return "[]"; }
    if (lua_type(L,-1)!=LUA_TNUMBER) { lua_settop(L,top); return coverage.absent("choices.congress", "native league id missing"); }
    int id = (int)lua_tointeger(L,-1); lua_pop(L,1);
    lua_getfield(L,-1,"remaining");
    if (lua_type(L,-1)!=LUA_TNUMBER) { lua_settop(L,top); return coverage.absent("choices.congress", "native proposal count missing"); }
    int remaining = (int)lua_tointeger(L,-1); lua_pop(L,1);
    lua_getfield(L,-1,"can_propose");
    if (lua_type(L,-1)!=LUA_TBOOLEAN) { lua_settop(L,top); return coverage.absent("choices.congress", "native proposal readiness missing"); }
    bool canPropose=lua_toboolean(L,-1)!=0; lua_pop(L,1);
    std::string out = "[{\"id\":" + num(id) + ",\"remaining\":" + num(remaining) + ",\"can_propose\":" + (canPropose ? "true" : "false") + ",\"options\":[";
    lua_getfield(L,-1,"options"); bool first = true;
    if (lua_type(L,-1)!=LUA_TTABLE) { lua_settop(L,top); return coverage.absent("choices.congress", "native options table missing"); }
    for (int i=1; i <= (int)lua_objlen(L,-1); ++i) {
        lua_rawgeti(L,-1,i); lua_getfield(L,-1,"allowed");
        if (lua_type(L,-1)!=LUA_TBOOLEAN) { lua_settop(L,top); return coverage.absent("choices.congress", "native option legality missing"); }
        bool allowed=lua_toboolean(L,-1)!=0; lua_pop(L,1);
        if (!audit && !allowed) { lua_pop(L,1); continue; }
        out += first ? "{" : ",{"; first=false;
        const char* fields[] = {"id","choice","type","description","choice_text","help","enact"};
        for (int f=0;f<7;++f) {
            lua_getfield(L,-1,fields[f]); int expected=f<2 ? LUA_TNUMBER : f<6 ? LUA_TSTRING : LUA_TBOOLEAN;
            if (lua_type(L,-1)!=expected) { lua_settop(L,top); return coverage.absent("choices.congress", "native league option field type mismatch"); }
            out += std::string(f ? "," : "") + jstr(fields[f]) + ":";
            out += f<2 ? num((int)lua_tointeger(L,-1)) : f<6 ? jstr(lua_tostring(L,-1)) : lua_toboolean(L,-1) ? "true" : "false";
            lua_pop(L,1);
        }
        if (audit) out += std::string(",\"allowed\":") + (allowed ? "true" : "false");
        out += "}"; lua_pop(L,1);
    }
    lua_settop(L,top); return out + "]}]";
}
