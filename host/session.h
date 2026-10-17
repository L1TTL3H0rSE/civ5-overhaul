// Stdio transport only. VP is touched on the caller's simulation thread.
static HANDLE sessionOutput = INVALID_HANDLE_VALUE;
static int sessionId = 0, sessionTurn = -1, sessionPlayer = -1;
static bool sessionHuman = false, sessionClosing = false;
static std::string coreLegalCommands(ICvGameContext1*, Engine&, int);

static bool sessionWrite(const std::string& j) {
    for(size_t at=0;at<j.size();) {
        DWORD wrote=0;
        if(!WriteFile(sessionOutput,j.data()+at,DWORD(j.size()-at),&wrote,NULL) || !wrote) return false;
        at+=wrote;
    }
    return true;
}

static bool sessionReply(const char* status, const char* file, const std::string& error = "") {
    std::string j = "{\"version\":1,\"id\":" + num(sessionId) + ",\"status\":" + jstr(status);
    j += ",\"pid\":" + num(GetCurrentProcessId()) + ",\"turn\":" + num(sessionTurn);
    j += ",\"active_player\":" + num(sessionPlayer) + ",\"phase\":" + jstr(sessionTurn < 0 ? "unavailable" : g.diplomacyFrom >= 0 ? "diplomacy" : sessionHuman ? "human_active" : "initial");
    j += ",\"snapshot\":" + (file ? jstr(file) : "null") + ",\"error\":" + (error.empty() ? "null" : jstr(error))
        + (g.tradeResult.empty()?"":",\"native_result\":"+g.tradeResult) + "}\n";
    return sessionWrite(j);
}

static void sessionState(ICvGameContext1* ctx) {
    sessionTurn = CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetGameTurn();
    sessionPlayer = CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetActivePlayer();
}

static bool sessionLine(std::string& line, std::string& err) {
    line.clear();
    for (;;) {
        int c = getchar();                              // no Game::Update while waiting for input
        if (c == EOF) { err = line.empty() ? "EOF before close" : "truncated request"; return false; }
        if (c == '\n') return true;
        if (line.size() >= 1024) { err = "request exceeds 1024 bytes"; return false; }
        if ((c < 32 && c != '\r' && c != '\t') || c > 126) { err = "request must be ASCII text"; return false; }
        line += char(c);
    }
}

static bool requestId(const std::string& token, int& id) {
    if (token.empty() || token.find_first_not_of("0123456789") != std::string::npos) return false;
    std::istringstream in(token);
    return (in >> id) && id > 0;
}

// Shared by the stdio host and the in-process caller. Only observed host buttons are legal.
struct DiplomacyChoice { int player, from, choice, giver; std::string type; };
static bool diplomacyChoiceAllowed(int state, int choice) {
    if (state == DIPLO_UI_STATE_DISCUSS_COOP_WAR) return choice >= 1 && choice <= 4;
    if (state == DIPLO_UI_STATE_DISCUSS_WORK_WITH_US) return choice == 1 || choice == 2;
    if (state == DIPLO_UI_STATE_BLANK_DISCUSSION_MEAN_HUMAN) return choice == 1 || choice == 2;
    if (state == DIPLO_UI_STATE_TRADE_AI_MAKES_OFFER) return choice >= 0 && choice <= 2;
    if (state == DIPLO_UI_STATE_TRADE_AI_MAKES_GENEROUS_OFFER) return choice == 0 || choice == 1;
    return (state == DIPLO_UI_STATE_BLANK_DISCUSSION || state == DIPLO_UI_STATE_DEFAULT_ROOT) && choice == 0;
}
static bool parseDiplomacyChoice(const std::string& version, const std::string& line, int currentTurn,
                                 DiplomacyChoice& answer, std::string& err) {
    std::istringstream in(line);
    std::string phase, type, symbol, extra;
    int turn = -1, unit = -2;
    answer.player=answer.from=answer.choice=answer.giver=-1;
    bool valid = version == "1" && (in >> turn >> phase >> answer.player >> unit >> type >> answer.from >> answer.choice >> symbol)
        && !(in >> extra) && g.diplomacyFrom >= 0 && turn == currentTurn && phase == "diplomacy"
        && answer.player == g.diplomacyTo && unit == -1 && answer.from == g.diplomacyFrom;
    answer.type=type; answer.giver=-1;
    bool parameters=type=="diplomacy_choice" && diplomacyChoiceAllowed(g.diplomacyState,answer.choice) && symbol=="-";
    if (g.diplomacyState==DIPLO_UI_STATE_TRADE_AI_MAKES_OFFER) {
        if(type=="deal_remove") parameters=answer.choice>=0 && symbol=="-";
        if(type=="deal_gpt" || type=="deal_gold" || type=="deal_embassy" || type=="deal_open_borders") {
            std::istringstream giver(symbol);
            parameters=(type=="deal_embassy" || type=="deal_open_borders"?answer.choice==0:answer.choice>0) && symbol.find_first_not_of("0123456789")==std::string::npos
                && (giver>>answer.giver) && (answer.giver==answer.player || answer.giver==answer.from);
        }
    }
    valid=valid && parameters;
    if (!valid) err = "diplomacy choice not applicable: requires the pending speaker and an observed button";
    return valid;
}

#include "cl10_probe/session.h"
#include "cl12_probe/session.h"
static bool sessionRequestLine(ICvGameContext1* ctx, Engine& engine, std::string& line, std::string& error) {
    while(sessionLine(line,error)) {
        if(cl12LabEnabled() && line=="cl12_seed_spy") {
            bool ok=g.diplomacyFrom<0 && luaL_dostring(engine.script.state(),"Players[0]:EspionageCreateSpy()")==0;
            if(!sessionWrite(ok?"true\n":"false\n")) return false;
            continue;
        }
        if(cl12LabEnabled() && line=="cl12_seed_scratch") {
            if(!sessionWrite(cl12SeedScratch(ctx,engine)?"true\n":"false\n")) return false;
            continue;
        }
        if(cl12LabEnabled() && line=="cl12_resume_state") {
            if(!sessionWrite(cl12ResumeRead()+"\n")) return false;
            continue;
        }
        if(cl12LabEnabled() && line.compare(0,11,"cl12_probe ")==0) {
            std::string result;
            bool ok=cl12LabRead(ctx,engine,line.substr(11),result);
            if(!sessionWrite("{\"ok\":"+std::string(ok?"true":"false")+",\"value\":"+jstr(result)+"}\n")) return false;
            continue;
        }
        if(cl10LabEnabled() && line.compare(0,17,"cl10_cache_probe ")==0) {
            std::string result;
            const std::string number=line.substr(17);
            int index=number.size()==1 && number[0]>='1' && number[0]<='9'?number[0]-'0':number=="10"?10:number=="11"?11:0;
            bool ok=cl10LabRead(ctx,engine,index,result);
            if(!sessionWrite("{\"ok\":"+std::string(ok?"true":"false")+",\"value\":"+jstr(result)+"}\n")) return false;
            continue;
        }
        if(line=="tutorial_level") {
            int level=0;
            if(!engine.tutorialConfigured || !readOnlyScalar(engine.script.state(),"Game.GetTutorialLevel()",level)) {
                if(!sessionWrite("{\"available\":false,\"error\":\"tutorial settings unavailable\"}\n")) return false;
            } else if(!sessionWrite("{\"available\":true,\"level\":"+num(level)+"}\n")) return false;
            continue;
        }
        if(line!="legal_commands" && line!="ui_state" && line!="turn_timer" && line!="player_state") return true;
        try {
            if(line!="legal_commands") {
                if(!sessionWrite((line=="ui_state"?cl5UiState(engine):line=="player_state"?cl7PlayerState(engine):cl5Timer())+"\n")) { error="readback response write failed"; return false; }
                continue;
            }
            if(sessionId==INT_MAX || !sessionWrite(coreLegalCommands(ctx,engine,sessionId+1)+"\n")) {
                error="legal command query write failed or sequence exhausted"; return false;
            }
        } catch(const std::exception& e) { error=e.what(); return false; }
    }
    return false;
}
#include "trade.h"
#include "coop_war.h"
static bool applyDiplomacyChoice(ICvGameContext1* ctx, Engine& engine, const DiplomacyChoice& answer, int turn, std::string& err) {
    if(g.diplomacyState==DIPLO_UI_STATE_DISCUSS_COOP_WAR) return applyCoopWarChoice(ctx,engine,answer,turn,err);
    if(g.diplomacyState==DIPLO_UI_STATE_TRADE_AI_MAKES_OFFER || g.diplomacyState==DIPLO_UI_STATE_TRADE_AI_MAKES_GENEROUS_OFFER) return applyTradeChoice(ctx,engine,answer,turn,err);
    const int player = answer.player, from = answer.from, choice = answer.choice;
    int beforeHuman=-1, beforeAI=-1, afterHuman=-1, afterAI=-1;
    int beforeAssist=0, afterAssist=0, beforeWar=0, afterWar=0, opinionScale=100, assistMinimum=0;
    bool mean = g.diplomacyState==DIPLO_UI_STATE_BLANK_DISCUSSION_MEAN_HUMAN && choice==2;
    std::string war="Teams[Players["+num(from)+"]:GetTeam()]:IsAtWar(Players["+num(player)+"]:GetTeam())";
    std::string assist="Players["+num(from)+"]:GetRecentAssistValue("+num(player)+")";
    if (g.diplomacyState==DIPLO_UI_STATE_BLANK_DISCUSSION_MEAN_HUMAN && !readOnlyScalar(engine.script.state(),assist,beforeAssist)) { err="native warning attitude unavailable"; return false; }
    if (mean && !readOnlyScalar(engine.script.state(),war,beforeWar)) { err="native warning war state unavailable"; return false; }
    if(mean) {
        int speed=-1; Database::Results rule;
        if(!readOnlyScalar(engine.script.state(),"Game.GetGameSpeedType()",speed)
            || !engine.db->Execute(rule,("SELECT OpinionDurationPercent FROM GameSpeeds WHERE ID="+num(speed)).c_str()) || !rule.Step()) { err="native warning opinion duration rule unavailable"; return false; }
        opinionScale=rule.GetInt(0);
        Database::Results limits;
        if(!engine.db->Execute(limits,"SELECT a.Value,b.Value FROM Defines a,Defines b WHERE a.Name='ASSIST_VALUE_PER_OPINION_WEIGHT' AND b.Name='OPINION_WEIGHT_FAILED_ASSIST_MAX'") || !limits.Step()) { err="native warning assistance limits unavailable"; return false; }
        assistMinimum=std::max(-32768,std::min(0,limits.GetInt(0)*-limits.GetInt(1)*opinionScale/100));
    }
    std::string humanFriend="Players["+num(player)+"]:IsDoF("+num(from)+")", aiFriend="Players["+num(from)+"]:IsDoF("+num(player)+")";
    if (!readOnlyScalar(engine.script.state(),humanFriend,beforeHuman) || !readOnlyScalar(engine.script.state(),aiFriend,beforeAI)) { err="native friendship state unavailable"; return false; }
    if (!journal(ctx,"diplomacy",player,-1,"diplomacy_choice","{\"player\":" + num(from) + ",\"choice\":" + num(choice) + "}")) return false;
    g.diplomacyReply=g.diplomacyMessage;
    if (g.diplomacyState==DIPLO_UI_STATE_DISCUSS_WORK_WITH_US || mean) {
        g.diplomacyResponding=true; g.diplomacyReply.clear();
        ctx->GetNetMessageHandler()->ResponseDiplomacyFromUI((PlayerTypes)player,(PlayerTypes)from,
            mean ? FROM_UI_DIPLO_EVENT_MEAN_RESPONSE : FROM_UI_DIPLO_EVENT_WORK_WITH_US_RESPONSE,choice,0);
        g.diplomacyResponding=false;
    }
    if (!g.errMsg.empty()) { err=g.errMsg; return false; }
    if (g.diplomacyReply.empty()) { err="native diplomacy response did not produce its acknowledgment"; return false; }
    if (!readOnlyScalar(engine.script.state(),humanFriend,afterHuman) || !readOnlyScalar(engine.script.state(),aiFriend,afterAI)
        || (!mean && (g.diplomacyState==DIPLO_UI_STATE_DISCUSS_WORK_WITH_US && choice==1 ? afterHuman!=1 || afterAI!=1 : afterHuman!=beforeHuman || afterAI!=beforeAI))) { err="native diplomacy friendship effect mismatch"; return false; }
    if (mean && !readOnlyScalar(engine.script.state(),war,afterWar)) { err="native warning war result unavailable"; return false; }
    int expectedAssist=mean && !beforeWar?std::max(assistMinimum,beforeAssist-300*opinionScale/100):beforeAssist;
    if (g.diplomacyState==DIPLO_UI_STATE_BLANK_DISCUSSION_MEAN_HUMAN
        && (!readOnlyScalar(engine.script.state(),assist,afterAssist) || (afterAssist!=expectedAssist && !(mean && !beforeWar && afterWar && afterAssist==0)))) { err="native warning assistance effect mismatch: before="+num(beforeAssist)+" after="+num(afterAssist)+" expected="+num(expectedAssist); return false; }
    // BLANK_DISCUSSION offers only Back: close this acknowledgment, selecting no further game decision.
    FILE* log=fopen((std::string(g.arg("out"))+"\\diplomacy.jsonl").c_str(),"a");
    if (!log) { err="cannot write diplomacy acknowledgment"; return false; }
    std::string row="{\"turn\":"+num(turn)+",\"from\":"+num(from)+",\"state\":"+num(g.diplomacyState)+",\"choice\":"+num(choice)+",\"friendship_before\":["+num(beforeHuman)+","+num(beforeAI)+"],\"friendship_after\":["+num(afterHuman)+","+num(afterAI)+"],\"message\":"+jstr(g.diplomacyReply);
    if (g.diplomacyState==DIPLO_UI_STATE_BLANK_DISCUSSION_MEAN_HUMAN) row+=",\"recent_assist_before\":"+num(beforeAssist)+",\"recent_assist_after\":"+num(afterAssist);
    if (mean) row+=",\"native_event\":\"FROM_UI_DIPLO_EVENT_MEAN_RESPONSE\",\"opinion_duration_percent\":"+num(opinionScale)+",\"assist_minimum\":"+num(assistMinimum)+",\"at_war_before\":"+num(beforeWar)+",\"at_war_after\":"+num(afterWar);
    row+="}\n";
    bool wrote=fwrite(row.data(),1,row.size(),log)==row.size(); int closed=fclose(log);
    if (!wrote || closed) { err="diplomacy acknowledgment write failed"; return false; }
    if (!g.introductions.empty()) {
        // Native Send stores only the last speaker; complete its active request after the whole copied cohort.
        const QueuedIntroduction next = g.introductions.front(); g.introductions.erase(g.introductions.begin());
        g.diplomacyFrom = next.from; g.diplomacyTo = next.to; g.diplomacyState = DIPLO_UI_STATE_DEFAULT_ROOT;
        g.diplomacyTarget = -1; g.diplomacyMessage = g.diplomacyRawMessage = next.message;
        g.diplomacyTextProvenance = next.provenance; g.diplomacyReply.clear();
        return true;
    }
    ICvPlayer1* human=CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetPlayer((PlayerTypes)player); human->ActiveDiplomacyRequestComplete(); human->Destroy();
    g.diplomacyIntroduction = false;
    g.diplomacyFrom=-1; g.diplomacyTo=-1; g.diplomacyState=-1; g.diplomacyMessage.clear(); engine.ui.diploActive=false;
    return true;
}

// Keep the enclosing end_turn stack and its AI/movement guards until the player's real answer arrives.
static bool sessionDiplomacy(ICvGameContext1* ctx, Engine& engine, std::string& err) {
    if (coreTurnControl && coreTurnControl->diplomacy) return coreTurnControl->diplomacy(ctx, engine, err);
    if (sessionOutput == INVALID_HANDLE_VALUE) { err = "unsupported: diplomacy requires an interactive player response"; return false; }
    std::string disposition = "pending", reason;
    for (;;) {
        std::string name = "step_" + num(sessionId), file = "snap_" + name + ".json";
        if (!snapshot(ctx, name.c_str())) { err = "diplomacy snapshot failed"; return false; }
        sessionState(ctx);
        if (!sessionReply(disposition.c_str(), file.c_str(), reason)) { err = "diplomacy response write failed"; return false; }
        std::string line, version, idToken, actionLine; int id = 0;
        if (!sessionRequestLine(ctx,engine,line,err)) return false;
        std::istringstream in(line);
        if (!(in >> version >> idToken) || !requestId(idToken, id) || sessionId == INT_MAX || id != sessionId + 1) { err = "invalid diplomacy request id"; return false; }
        sessionId = id;
        g.tradeResult.clear();
        std::getline(in, actionLine);
        DiplomacyChoice answer;
        if (!parseDiplomacyChoice(version, actionLine, sessionTurn, answer, reason) || !checkTradeChoice(engine,answer,reason)) { disposition = "rejected"; continue; }
        if(!applyDiplomacyChoice(ctx, engine, answer, sessionTurn, err)) return false;
        if(g.diplomacyFrom<0) return true;
        disposition=g.diplomacyFrom != answer.from ? "pending" : "ok"; reason.clear();
    }
}

static bool runSession(ICvGameContext1* ctx, Engine& engine, std::string& err) {
    sessionState(ctx);
    if (!sessionReply("ready", "snap_initial.json")) { err = "ready response write failed"; return false; }
    std::vector<Action> history;
    for (;;) {
        std::string line, version, idToken, operation, extra;
        if (!sessionRequestLine(ctx,engine,line,err)) return false;
        std::istringstream in(line);
        int id = 0;
        if (!(in >> version >> idToken) || !requestId(idToken, id) || sessionId == INT_MAX || id != sessionId + 1) {
            err = "invalid request id: expected next positive integer"; return false;
        }
        sessionId = id;                                // consume even a rejected next request
        g.tradeResult.clear();
        std::string actionLine;
        std::getline(in, actionLine);
        std::istringstream command(actionLine);
        command >> operation;
        if (version == "1" && operation == "close" && !(command >> extra)) {
            sessionClosing = true;
            stageBegin("command");
            return stageEnd(snapshot(ctx, "after_command"), "snapshot after session failed");
        }
        Action a;
        err.clear();
        bool valid = version == "1";
        if (!valid) err = "unsupported protocol version";
        else valid = parseAction(num(id) + actionLine, id, sessionHuman, history, a, err) && checkAction(ctx, engine, a, err, true);
        if (!g.errMsg.empty()) { err = g.errMsg; return false; }
        if (valid) {
            stageBegin(a.type == "end_turn" ? "turn" : "command");
            valid = executeAction(ctx, engine, a, err);
            if (!g.errMsg.empty()) return stageEnd(false, g.errMsg);
            // A refusal completes the request, not its effect; Rust still requires unchanged state.
            if (!stageEnd(true)) return false;
            if (valid) {
                sessionHuman = sessionHuman || a.phase == "human_active";
                history.push_back(a);
            }
        }
        const std::string name = "step_" + num(sessionId), file = "snap_" + name + ".json";
        if (!snapshot(ctx, name.c_str())) { err = "session snapshot write failed"; return false; }
        if (!g.errMsg.empty()) { err = g.errMsg; return false; }
        sessionState(ctx);
        if (!sessionReply(valid ? "ok" : "rejected", file.c_str(), err)) { err = "response write failed"; return false; }
    }
}
