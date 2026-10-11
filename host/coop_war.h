// State30 uses the original four DiscussionDialog buttons and the engine-supplied target.
static bool coopWarEffects(Engine& engine, int player, int from, int target, std::string& json) {
    const std::string human="Players["+num(player)+"]", ai="Players["+num(from)+"]", other="Players["+num(target)+"]";
    const std::string expressions[]={ai+":GetRecentAssistValue("+num(player)+")",
        ai+":GetCoopWarAcceptedState("+num(player)+","+num(target)+")",
        human+":GetCoopWarAcceptedState("+num(from)+","+num(target)+")",
        "Teams["+human+":GetTeam()]:IsAtWar("+other+":GetTeam())",
        "Teams["+ai+":GetTeam()]:IsAtWar("+other+":GetTeam())"};
    json="[";
    for(int i=0;i<5;++i) {
        int value=0;
        if(!readOnlyScalar(engine.script.state(),expressions[i],value)) return false;
        json+=std::string(i?",":"")+num(value);
    }
    json+="]"; return true;
}
static bool applyCoopWarChoice(ICvGameContext1* ctx, Engine& engine, const DiplomacyChoice& a, int turn, std::string& error) {
    std::string before,after;
    const int target=g.diplomacyTarget;
    if(!coopWarEffects(engine,a.player,a.from,target,before)) { error="native cooperative war state unavailable"; return false; }
    if(!journal(ctx,"diplomacy",a.player,-1,"diplomacy_choice","{\"player\":"+num(a.from)+",\"choice\":"+num(a.choice)+",\"target\":"+num(target)+"}")) return false;
    g.diplomacyResponding=true; g.diplomacyReply.clear();
    ctx->GetNetMessageHandler()->ResponseDiplomacyFromUI((PlayerTypes)a.player,(PlayerTypes)a.from,
        FROM_UI_DIPLO_EVENT_COOP_WAR_RESPONSE,a.choice,target);
    g.diplomacyResponding=false;
    if(!g.errMsg.empty()) { error=g.errMsg; return false; }
    if(g.diplomacyReply.empty() || !coopWarEffects(engine,a.player,a.from,target,after)) { error="native cooperative war response or effects unavailable"; return false; }
    std::string row="{\"turn\":"+num(turn)+",\"from\":"+num(a.from)+",\"state\":"+num(g.diplomacyState)
        +",\"choice\":"+num(a.choice)+",\"target\":"+num(target)+",\"native_event\":\"FROM_UI_DIPLO_EVENT_COOP_WAR_RESPONSE\","
        "\"columns\":[\"recent_assist\",\"ai_coop_state\",\"human_coop_state\",\"human_at_war_target\",\"ai_at_war_target\"],"
        "\"before\":"+before+",\"after\":"+after+",\"message\":"+jstr(g.diplomacyReply)+"}\n";
    FILE* log=fopen((std::string(g.arg("out"))+"\\diplomacy.jsonl").c_str(),"a");
    if(!log) { error="cannot journal cooperative war response"; return false; }
    bool wrote=fwrite(row.data(),1,row.size(),log)==row.size(); int closed=fclose(log);
    if(!wrote || closed) { error="cooperative war journal write failed"; return false; }
    CvInterfacePtr<ICvPlayer1> human(CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetPlayer((PlayerTypes)a.player));
    human->ActiveDiplomacyRequestComplete();
    g.diplomacyFrom=g.diplomacyTo=g.diplomacyState=g.diplomacyTarget=-1; g.diplomacyMessage.clear(); engine.ui.diploActive=false;
    return true;
}
