#include "sv_session.h"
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
void SvSession::progress(void *user, const char *json) {
    SvSession &s = *(SvSession *)user;
    try {
        J value = s.copied(json); s.report["progress"].add(value); s.drain();
        if (value["status"].str() == "pending") {
            J legal = s.copied(s.legalCommands(s.handle));
            require(s.choice < s.choices.a.size(), "unrecorded diplomacy interruption; no automatic answer");
            const J &record = s.choices[s.choice];
            require(legal["diplomacy"].dump() == record["diplomacy"].dump(), "CL3 resume dialogue changed; explicit choice required");
            const J *candidate = NULL;
            for (size_t i = 0; i < legal["commands"].a.size(); ++i) {
                const J &c = legal["commands"][i]; bool match = true;
                for (auto k = record["choice"].o.begin(); k != record["choice"].o.end(); ++k)
                    match &= c[k->first].dump() == k->second.dump();
                if (match) { require(candidate == NULL, "ambiguous diplomacy choice"); candidate = &c; }
            }
            require(candidate != NULL, "recorded diplomacy response is not currently offered");
            J response = s.copied(s.submit(s.handle, (*candidate)["request"].str().c_str()));
            J row = J::object(); row["dialogue"] = legal["diplomacy"]; row["request"] = (*candidate)["request"];
            row["reply"] = response; row["provenance"] = record["provenance"];
            s.report["diplomacy"].add(row);
            require(response["status"].str() == "ok", "recorded diplomacy response refused"); ++s.choice;
        }
        writeText("client/out/sv-session.json", s.report.dump()+"\n");
    } catch (const std::exception &e) { s.callbackError = e.what(); }
    catch (...) { s.callbackError = "unknown progress exception"; }
}
void SvSession::start(civ5core_handle core, LuaHost &host, const J &profile) {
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
    report["resume_reason"] = "owner-authorized CL3 probe recipe: Post T128 automatic remainder; no new T129 End Turn";
    J result = copied(endTurn(handle, 90000, progress, this));
    report["resume_reply"] = result; report["callback_error"] = callbackError;
    require(callbackError.empty(), callbackError);
    require(result["status"].str() == "ok" && result["turn"].num() == 129 && result["phase"].str() == "human_active",
        "CL3 did not reach accepted human-active T129");
    require(choice == choices.a.size(), "recorded resume dialogue sequence changed");
    svInitialize(host); refresh();
}
void SvSession::refresh() {
    legal = copied(legalCommands(handle));
    J observation = copied(observe(handle));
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
    J row = J::object(); row["request"] = (*candidate)["request"];
    row["reply"] = copied(submit(handle, (*candidate)["request"].str().c_str()));
    report["commands"].add(row);
    require(row["reply"]["status"].str() != "error", "CL3 command error; close poisoned session");
    refresh(); return row["reply"];
}
}
