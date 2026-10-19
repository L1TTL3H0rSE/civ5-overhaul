#include "m3.h"
namespace c3 {
std::string m3MissionCommand(const J &action, const J &mission) {
    require(action.type == J::Object && mission.type == J::Object &&
        action["MissionType"].type == J::Number && action["MissionType"].dump() == mission["ID"].dump(),
        "C5b action is not a loaded mission");
    require(action["ConfirmCommand"].type == J::Bool && !action["ConfirmCommand"].boolean(),
        "C5B-ACTION-CONFIRM: confirmation route is not qualified for this command");
    // C5o M4: MISSION_SLEEP for units without Fortify (CL5 command table: fortify/sleep through ResponsePushMission).
    require((action["Type"].str() == "MISSION_FORTIFY" || action["Type"].str() == "MISSION_SLEEP") && mission["Type"].str() == action["Type"].str(),
        "C5B-ACTION: only the native fortify and sleep missions are enabled; no raw mutator fallback");
    return action["Type"].str() == "MISSION_SLEEP" ? "sleep" : "fortify";
}
std::string m3ReplyFailure(const J &reply, bool nullReply, const std::string &error, bool endTurn) {
    if (nullReply) return error.empty() ? "CL5 NULL reply without error text" : error;
    std::string status = reply["status"].str();
    if (status == "error") return reply["error"].str().empty() ? "CL5 command error without error text" : reply["error"].str();
    if (status == "ok" || status == "rejected" || (endTurn && status == "pending_decision")) return "";
    return "CL5 invalid command reply status";
}
J commandStamp(const J &legal, unsigned long long generation) {
    require(generation != 0, "C5b command has no live generation");
    require(legal["phase"].str() == "human_active", "C5b command requires human_active phase");
    J stamp = J::object();
    std::ostringstream identity; identity << generation; stamp["generation"] = identity.str();
    const char *fields[] = {"turn", "player", "next_sequence"};
    for (int i = 0; i < 3; ++i) {
        const J &value = legal[fields[i]];
        require(value.type == J::Number && value.num() >= (i == 2 ? 1 : 0) && value.num() == floor(value.num()),
            "C5b command envelope requires nonnegative integral turn/player and positive sequence");
        stamp[fields[i]] = value;
    }
    stamp["phase"] = legal["phase"]; return stamp;
}
std::string commandRequest(const J &legal, const J &stamp, unsigned long long generation,
    const std::string &type, int entity, int x, int y, const std::string &symbol) {
    require(commandStamp(legal, generation).dump() == stamp.dump(), "C5b stale generation/phase/turn/player/sequence");
    require(!type.empty() && type.find_first_not_of("abcdefghijklmnopqrstuvwxyz_") == std::string::npos,
        "C5b command type is not a wire token");
    require(!symbol.empty(), "C5b empty command symbol");
    for (size_t i = 0; i < symbol.size(); ++i)
        require((unsigned char)symbol[i] >= 33 && (unsigned char)symbol[i] <= 126, "C5b command symbol is not an ASCII wire token");
    std::string request = "1 " + legal["next_sequence"].dump() + " " + legal["turn"].dump() + " human_active " +
        legal["player"].dump() + " " + J(entity).dump() + " " + type + " " + J(x).dump() + " " + J(y).dump() + " " + symbol;
    require(request.size() <= 1024, "C5b command exceeds wire bound");
    int matches = 0;
    for (size_t i = 0; i < legal["commands"].a.size(); ++i) matches += legal["commands"][i]["request"].str() == request;
    // shortcut: only enumerated native tuples are enabled; qualify extra flag variants before broadening UI coverage.
    require(matches == 1, matches ? "C5b ambiguous native offer" : "C5b command is not a current native offer");
    return request;
}
void m3CommandSelfTest() {
    J pending = parseJson("{\"phase\":\"diplomacy\",\"turn\":128,\"player\":0,\"next_sequence\":2,\"diplomacy\":{\"from\":9,\"state\":12},\"commands\":[{\"request\":\"1 2 128 diplomacy 0 -1 diplomacy_choice 9 0 -\"}]}");
    J input = J::object(); input["stamp"] = m3PendingStamp(pending, 17); input["pending_request"] = pending["commands"][0]["request"];
    require(m3PendingRequest(pending, input, 17, "") == input["pending_request"].str(), "C5d offered pending input");
    for (int test = 0; test < 8; ++test) {
        J changed = pending, received = input; unsigned long long generation = 17; std::string last;
        if (test == 0) generation = 18;
        if (test == 1) received["stamp"]["speaker"] = 16;
        if (test == 2) received["stamp"]["state"] = 4;
        if (test == 3) received["stamp"]["next_sequence"] = 3;
        if (test == 4) received["pending_request"] = "1 2 128 diplomacy 0 -1 diplomacy_choice 16 0 -";
        if (test == 5) last = input["pending_request"].str();
        if (test == 6) changed["commands"].add(changed["commands"][0]);
        if (test == 7) changed["phase"] = "human_active";
        bool refused = false; try { m3PendingRequest(changed, received, generation, last); } catch (const std::exception &) { refused = true; }
        require(refused, "C5d stale/duplicate/wrong-speaker client input must be refused before the original handler");
    }
    require(!m3ReplyFailure(J(), true, "", false).empty(), "C5b NULL remains terminal without an error string");
    require(!m3ReplyFailure(parseJson("{\"status\":\"error\",\"error\":\"\"}"), false, "", false).empty(), "C5b error remains terminal without an error string");
    require(m3ReplyFailure(parseJson("{\"status\":\"rejected\"}"), false, "", false).empty(), "C5b rejection is not a poisoned core");
    require(!m3ReplyFailure(parseJson("{\"status\":\"ready\"}"), false, "", false).empty(), "C5b unexpected status is terminal");
    require(!m3ReplyFailure(parseJson("{\"status\":\"pending_decision\"}"), false, "", false).empty() &&
        m3ReplyFailure(parseJson("{\"status\":\"pending_decision\"}"), false, "", true).empty(), "C5b pending belongs only to interactive end turn");
    J action = parseJson("{\"MissionType\":7,\"Type\":\"MISSION_FORTIFY\",\"ConfirmCommand\":false}");
    J mission = parseJson("{\"ID\":7,\"Type\":\"MISSION_FORTIFY\"}");
    require(m3MissionCommand(action, mission) == "fortify", "C5b loaded mission mapping");
    for (int i = 0; i < 3; ++i) {
        J bad = action; if (i == 0) bad["MissionType"] = 8;
        if (i == 1) bad["Type"] = "MISSION_SLEEP";
        if (i == 2) bad["ConfirmCommand"] = true;
        bool refused = false; try { m3MissionCommand(bad, mission); } catch (const std::exception &) { refused = true; }
        require(refused, "C5b unqualified/confirmation action must not mutate");
    }
    J legal = parseJson("{\"phase\":\"human_active\",\"turn\":129,\"player\":0,\"next_sequence\":4,\"commands\":[{\"request\":\"1 4 129 human_active 0 1002 fortify -1 -1 -\"}]}");
    J stamp = commandStamp(legal, 17);
    require(commandRequest(legal, stamp, 17, "fortify", 1002, -1, -1, "-") == legal["commands"][0]["request"].str(), "C5b offered envelope");
    for (int test = 0; test < 12; ++test) {
        J changed = legal; unsigned long long generation = 17; int entity = 1002; std::string symbol = "-";
        if (test == 0) generation = 18;
        if (test == 1) changed["turn"] = 130;
        if (test == 2) changed["player"] = 1;
        if (test == 3) changed["phase"] = "diplomacy";
        if (test == 4) changed["next_sequence"] = 5;
        if (test == 5) entity = 1003;
        if (test == 6) changed["commands"].add(changed["commands"][0]);
        if (test == 7) symbol = "-\n1";
        if (test == 8) changed["next_sequence"] = 4.5;
        if (test == 9) symbol = std::string(1024, 'X');
        if (test == 10) symbol = std::string(1, char(0x80));
        if (test == 11) symbol = std::string(1, '\0');
        bool refused = false;
        try { commandRequest(changed, stamp, generation, "fortify", entity, -1, -1, symbol); }
        catch (const std::exception &) { refused = true; }
        require(refused, "C5b stale/invalid/duplicate/unoffered request must not submit");
    }
}
}
