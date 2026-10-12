#include "sv_session.h"
#include "sv_gate.h"
namespace c3 {
SvSession::SvSession() : handle(0), lua(NULL), observe(NULL), legalCommands(NULL), submit(NULL),
    endTurn(NULL), drainEvents(NULL), lastError(NULL), choice(0), eventSequence(0), report(J::object()) {}
SvSession::~SvSession() {
    if (lua) try { writeText("client/out/sv-session.json", report.dump() + "\n"); }
    catch (const std::exception &e) { fprintf(stderr, "SV session report: %s\n", e.what()); }
}
J SvSession::copied(const char *json) {
    if (!json) throw std::runtime_error(std::string(lastError()));
    return parseJson(std::string(json));
}
void SvSession::drain() {
    for (;;) {
        J events = copied(drainEvents(handle));
        require(events.type == J::Array, "CL3 event array");
        if (events.a.empty()) return;
        FILE *log = fopen("client/out/sv-core-events.jsonl", "ab"); require(log != NULL, "SV event log");
        std::string line = events.dump() + "\n";
        if (line.size() >= 1 << 20) svDiskGate("SV callback journal batch");
        bool written = fwrite(line.data(), 1, line.size(), log) == line.size(); fclose(log);
        require(written, "SV event log write");
        for (size_t i = 0; i < events.a.size(); ++i) {
            unsigned seq = (unsigned)events[i]["seq"].num();
            require(seq == eventSequence+1, "CL3 event sequence gap"); eventSequence = seq;
            std::string name = events[i]["name"].str();
            report["events_by_name"][name] = report["events_by_name"][name].num()+1;
        }
        report["events"] = eventSequence;
        // Full-world callbacks are private diagnostics until C6 fog/event conversion is specified.
    }
}
void SvSession::answerPending() {
    J legal = copied(legalCommands(handle));
    require(choice < choices.a.size(), "unrecorded diplomacy interruption; no automatic answer");
    const J &record = choices[choice];
    J expected = record["diplomacy"];
    const std::string obsolete = "\nThis boundary supports Refuse. Accept and counteroffer are not implemented (R11-04).";
    std::string message = expected["message"].str();
    if (record["choice"]["type"].str() == "diplomacy_choice" && record["choice"]["y"].num() == 0 &&
        message.size() >= obsolete.size() && message.substr(message.size() - obsolete.size()) == obsolete)
        expected["message"] = message.substr(0, message.size() - obsolete.size());
    for (auto field = expected.o.begin(); field != expected.o.end(); ++field)
        require(legal["diplomacy"][field->first].dump() == field->second.dump(), "CL5 resume dialogue/offer changed; recorded answer not applicable");
    const J *candidate = NULL;
    for (size_t i = 0; i < legal["commands"].a.size(); ++i) {
        const J &c = legal["commands"][i]; bool match = true;
        for (auto k = record["choice"].o.begin(); k != record["choice"].o.end(); ++k)
            match &= c[k->first].dump() == k->second.dump();
        if (match) { require(candidate == NULL, "ambiguous diplomacy choice"); candidate = &c; }
    }
    require(candidate != NULL, "recorded diplomacy response is not currently offered");
    svDiskGate("SV native diplomacy audit snapshots");
    J response = copied(submit(handle, (*candidate)["request"].str().c_str()));
    J row = J::object(); row["dialogue"] = legal["diplomacy"]; row["request"] = (*candidate)["request"];
    row["reply"] = response; row["provenance"] = record["provenance"];
    report["diplomacy"].add(row);
    require(response["status"].str() == "ok", "recorded diplomacy response refused"); ++choice;
}
void SvSession::progress(void *user, const char *json) {
    SvSession &s = *(SvSession *)user;
    try {
        J value = s.copied(json); s.report["progress"].add(value); s.drain();
        if (value["status"].str() == "pending") {
            s.answerPending();
        }
        writeText("client/out/sv-session.json", s.report.dump()+"\n");
    } catch (const std::exception &e) { s.callbackError = e.what(); }
    catch (...) { s.callbackError = "unknown progress exception"; }
}
void SvSession::start(civ5core_handle core, LuaHost &host, const J &profile, bool commandExperiment) {
    handle = core; lua = &host; choices = profile["sv_resume_choices"];
    HMODULE module = GetModuleHandleA("civ5core64.dll"); require(module != NULL, "borrow M2 CL3 module");
    observe = (decltype(observe))GetProcAddress(module, "civ5core_observe");
    legalCommands = (decltype(legalCommands))GetProcAddress(module, "civ5core_legal_commands");
    submit = (decltype(submit))GetProcAddress(module, "civ5core_submit");
    endTurn = (decltype(endTurn))GetProcAddress(module, "civ5core_end_turn");
    drainEvents = (decltype(drainEvents))GetProcAddress(module, "civ5core_drain_events");
    lastError = (decltype(lastError))GetProcAddress(module, "civ5core_last_error");
    require(observe && legalCommands && submit && endTurn && drainEvents && lastError, "CL3 session exports missing");
    report["progress"] = J::array(); report["diplomacy"] = J::array(); report["commands"] = J::array();
    report["owner_thread"] = (double)GetCurrentThreadId();
    report["event_presentation"] = "NONE: ordered full-world stream kept private; native conversion UNKNOWN";
    writeText("client/out/sv-core-events.jsonl", "");
    legal = copied(legalCommands(handle)); report["loaded_legal"] = legal;
    J state = svRoot(host, "return {turn=Game.GetGameTurn(),active=Game.GetActivePlayer(),ending=Players[Game.GetActivePlayer()]:IsTurnActive()}");
    require(state["turn"].num() == 128 && state["active"].num() == 0, "primary CL3 load checkpoint changed");
    if(profile["c4m_loaded_capture"].boolean()) {
        require(!commandExperiment,"loaded capture cannot submit commands");report["resume_reason"]="NONE: loaded T128 read-only capture";
        report["resume_api"]="NOT CALLED";svInitialize(host);refresh();
        require(plots["turn"].num()==128 && report["commands"].a.empty(),"loaded capture preserved T128 without commands");return;
    }
    report["resume_reason"] = "owner-authorized CL3 probe recipe: Post T128 automatic remainder; no new T129 End Turn";
    svDiskGate("SV native resume audit snapshots");
    auto interactive = (decltype(&civ5core_end_turn_interactive))GetProcAddress(module, "civ5core_end_turn_interactive");
    require(interactive != NULL, "CL5 interactive continuation export missing");
    J result;
    report["resume_api"] = commandExperiment ? "CL5 interactive; disposable command experiment" : "CL3 synchronous on CL5; unchanged T129 capture state";
    if (!commandExperiment) {
        // A CL5 mandatory pause forbids caller Lua reads; the synchronous API returns the same checkpoint idle.
        result = copied(endTurn(handle, 90000, progress, this));
        require(callbackError.empty(), callbackError); drain();
    } else for (;;) {
        svDiskGate("CL5 interactive continuation audit snapshots");
        result = copied(interactive(handle, 90000));
        report["progress"].add(result); drain();
        writeText("client/out/sv-session.json", report.dump()+"\n");
        if (result["status"].str() != "pending_decision") break;
        if (result["decision_kind"].str() == "mandatory_choice") {
            require(result["turn"].num() == 129 && result["blocking_type"].num() == 2 && !report.has("mandatory_resume_command"),
                "CL-C4G-GAMECORE-SURFACE: no qualified disposable choice for this mandatory checkpoint");
            J current = copied(legalCommands(handle)), selected;
            for (size_t i = 0; i < current["commands"].a.size(); ++i) {
                const J &c = current["commands"][i];
                if (c["type"].str() == "production_push" && c["unit"].num() == 1174 && c["x"].num() == 1 &&
                    c["y"].num() == 4 && c["symbol"].str() == "BUILDING_LIBRARY") {
                    require(selected.type == J::Null, "ambiguous canonical Library tuple"); selected = c;
                }
            }
            require(selected.type != J::Null, "CL5 canonical M3 Library tuple absent; no guessed mandatory answer");
            svDiskGate("CL5 disposable mandatory Library audit snapshots");
            J row = J::object(); row["candidate"] = selected; row["reply"] = copied(submit(handle, selected["request"].str().c_str()));
            row["scope"] = "canonical CL5 M3 Library tuple on disposable command copy; not a HUD capture choice";
            report["mandatory_resume_command"] = row;
            writeText("client/out/sv-session.json", report.dump()+"\n");
            require(row["reply"]["status"].str() == "ok", "canonical Library choice refused"); continue;
        }
        require(result["decision_kind"].str() == "diplomacy", "unqualified CL5 pending decision");
        answerPending();
    }
    report["resume_reply"] = result;
    J checkpoint = copied(legalCommands(handle));
    require(result["status"].str() == "ok" &&
        checkpoint["turn"].num() == 129 && checkpoint["phase"].str() == "human_active", "CL5 did not reach healthy human-active T129");
    require(choice == choices.a.size(), "recorded resume dialogue sequence changed");
    svInitialize(host); refresh();
}
void SvSession::refresh() {
    legal = copied(legalCommands(handle));
    observation = copied(observe(handle));
    writeText("client/out/sv-observation.json", observation.dump()+"\n");
    plots = svPlotSnapshot(*lua);
    require(plots["turn"].num() == legal["turn"].num() && plots["active_player"].num() == legal["player"].num(), "incoherent SV snapshot");
    drain();
    report["checkpoint"] = plots["checkpoint"]; report["plot_counts"] = plots["counts"];
    report["legal_phase"] = legal["phase"]; report["next_sequence"] = legal["next_sequence"];
    writeText("client/out/sv-legal.json", legal.dump()+"\n");
    writeText("client/out/sv-plots.json", plots.dump()+"\n");
    writeText("client/out/sv-session.json", report.dump()+"\n");
}
void SvSession::verifyReadOnly() {
    J currentObservation=copied(observe(handle)),currentLegal=copied(legalCommands(handle));
    bool unchanged=currentObservation.dump()==observation.dump() && currentLegal.dump()==legal.dump() && svPlotSnapshot(*lua).dump()==plots.dump();
    report["read_only_state_unchanged"]=unchanged;
    writeText("client/out/sv-session.json",report.dump()+"\n");
    require(unchanged,"view/HUD/path read changed player observation, legal sequence or plot snapshot");
}
J SvSession::command(int player, int unit, int turn, const std::string &type, int x, int y) {
    require(type == "move" || type == "attack" || type == "ranged_attack", "C6 command ABI gap");
    J current = copied(legalCommands(handle));
    require(current["phase"].str() == "human_active" && current["player"].num() == player && current["turn"].num() == turn,
        "stale C6 selection/turn/phase");
    const J *candidate = NULL;
    for (size_t i = 0; i < current["commands"].a.size(); ++i) {
        const J &c = current["commands"][i];
        if (c["type"].str() == type && c["unit"].num() == unit && c["x"].num() == x && c["y"].num() == y) {
            require(candidate == NULL, "ambiguous bounded command"); candidate = &c;
        }
    }
    require(candidate != NULL, "intent absent from current exact CL3 legal commands");
    std::string query="local u=assert(Players[Game.GetActivePlayer()]:GetUnitByID("+J(unit).dump()+")); "
        "local p=assert(Map.GetPlot("+J(x).dump()+","+J(y).dump()+")); local team=u:GetTeam(); "
        "assert(not u:IsDelayedDeath() and p:IsRevealed(team,false) and p:IsVisible(team,false)); "
        "assert(u:GetDomainType()~=DomainTypes.DOMAIN_AIR); ";
    if (type=="move") {
        // An empty visible destination excludes the native swap branch without an unexposed swap predicate.
        query += "assert(Map.PlotDistance(u:GetX(),u:GetY(),p:GetX(),p:GetY())==1); "
            "assert(p:GetNumUnits()==0 and not u:IsEmbarked() and p:IsWater()==u:GetPlot():IsWater()); return true";
    } else {
        int owner=-1,target=-1;char extra;
        require(sscanf((*candidate)["symbol"].str().c_str(),"%d:%d%c",&owner,&target,&extra)==2 && owner>=0 && target>=0,"identified combat target required");
        query += "local target=assert(Players["+J(owner).dump()+"]:GetUnitByID("+J(target).dump()+")); "
            "assert(not p:IsCity() and target:GetX()==p:GetX() and target:GetY()==p:GetY()); "
            "assert(not target:IsInvisible(team,false,1) and Teams[team]:IsAtWar(target:GetTeam())); "
            "local defenders=0;for i=0,p:GetNumUnits()-1 do local t=p:GetUnit(i);if t:IsCombatUnit() and not t:IsInvisible(team,false,1) then defenders=defenders+1 end end; "
            "assert(defenders==1); ";
        query += type=="ranged_attack" ? "assert(u:IsRanged() and u:CanRangeStrikeAt(p:GetX(),p:GetY(),true,false)); return true" :
            "assert(not u:IsRanged() and Map.PlotDistance(u:GetX(),u:GetY(),p:GetX(),p:GetY())==1); return true";
    }
    require(svRoot(*lua,query).boolean(),"bounded strategic route preflight failed");
    J row = J::object(); row["request"] = (*candidate)["request"];
    svDiskGate("SV native command audit snapshots");
    row["reply"] = copied(submit(handle, (*candidate)["request"].str().c_str()));
    report["commands"].add(row);
    require(row["reply"]["status"].str() != "error", "CL3 command error; close poisoned session");
    refresh(); return row["reply"];
}
}
