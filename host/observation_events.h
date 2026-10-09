// R6: event metadata is public; activity and legality belong only to the observing player.
#pragma once

static std::string eventString(lua_State* L, const std::string& expression, DiagnosticCoverage& coverage) {
    int top = lua_gettop(L); std::string code = "return " + expression;
    bool ok = luaL_loadstring(L, code.c_str()) == 0 && lua_pcall(L, 0, 1, 0) == 0 && lua_type(L, -1) == LUA_TSTRING;
    std::string result = ok ? jstr(lua_tostring(L, -1)) : coverage.absent("choices.events.text", "native localized text getter unavailable");
    lua_settop(L, top); return result;
}
static std::string eventLocalized(lua_State* L, int viewer, const char* key, DiagnosticCoverage& coverage) {
    if (!key) return "null"; // Some internal automatic events have no text metadata.
    return eventString(L, "Players[" + num(viewer) + "]:GetLocalizedTextKey(" + jstr(key) + ")", coverage);
}
static std::string eventText(lua_State* L, int viewer, Database::Results& row, DiagnosticCoverage& coverage, bool choice = false) {
    const char* description = row.GetText(2); const char* help = row.GetText(3);
    return "{\"id\":" + num(row.GetInt(0)) + ",\"type\":" + jstr(row.GetText(1))
        + ",\"description_key\":" + (description ? jstr(description) : "null") + ",\"description\":" + eventLocalized(L, viewer, description, coverage)
        + ",\"help_key\":" + (help ? jstr(help) : "null") + ",\"help\":"
        + (choice ? eventString(L, "Players[" + num(viewer) + "]:GetScaledEventChoiceValue(" + num(row.GetInt(0)) + ",false)", coverage) : eventLocalized(L, viewer, help, coverage));
}

static std::string observationEvents(Database::Connection* db, lua_State* L, int viewer,
                                     bool audit, DiagnosticCoverage& coverage) {
    Database::Results events;
    if (!db || !db->Execute(events, "SELECT ID,Type,Description,Help FROM Events ORDER BY ID"))
        return coverage.absent("choices.events", "event metadata unavailable");
    std::string lp = "Players[" + num(viewer) + "]", out = "["; bool first = true;
    while (events.Step()) {
        int id = events.GetInt(0), active = -1;
        if (!readOnlyScalar(L, lp + ":IsEventActive(" + num(id) + ")", active) || (active != 0 && active != 1))
            return coverage.absent("choices.events", "native event activity getter unavailable");
        if (!active && !audit) continue;
        out += std::string(first ? "" : ",") + eventText(L, viewer, events, coverage);
        if (audit) out += std::string(",\"active\":") + (active ? "true" : "false");
        out += ",\"options\":["; bool firstOption = true;
        if (active) {
            Database::Results choices;
            if (!db->Execute(choices, "SELECT c.ID,c.Type,c.Description,c.Help FROM EventChoices c JOIN Event_ParentEvents p ON p.EventChoiceType=c.Type WHERE p.EventType=? ORDER BY c.ID")
                || !choices.Bind(1, events.GetText(1))) return coverage.absent("choices.events", "event options metadata unavailable");
            while (choices.Step()) {
                int allowed = -1;
                if (!readOnlyScalar(L, lp + ":IsEventChoiceValid(" + num(choices.GetInt(0)) + "," + num(id) + ")", allowed) || (allowed != 0 && allowed != 1))
                    return coverage.absent("choices.events", "native event legality getter unavailable");
                if (!allowed && !audit) continue;
                out += std::string(firstOption ? "" : ",") + eventText(L, viewer, choices, coverage, true);
                if (audit) out += std::string(",\"allowed\":") + (allowed ? "true" : "false");
                out += "}"; firstOption = false;
            }
        }
        out += "]}"; first = false;
    }
    return out + "]";
}
