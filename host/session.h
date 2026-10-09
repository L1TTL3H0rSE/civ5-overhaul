// Stdio transport only. VP is touched on the caller's simulation thread.
static HANDLE sessionOutput = INVALID_HANDLE_VALUE;
static int sessionId = 0, sessionTurn = -1, sessionPlayer = -1;
static bool sessionHuman = false, sessionClosing = false;

static bool sessionReply(const char* status, const char* file, const std::string& error = "") {
    std::string j = "{\"version\":1,\"id\":" + num(sessionId) + ",\"status\":" + jstr(status);
    j += ",\"pid\":" + num(GetCurrentProcessId()) + ",\"turn\":" + num(sessionTurn);
    j += ",\"active_player\":" + num(sessionPlayer) + ",\"phase\":" + jstr(sessionTurn < 0 ? "unavailable" : sessionHuman ? "human_active" : "initial");
    j += ",\"snapshot\":" + (file ? jstr(file) : "null") + ",\"error\":" + (error.empty() ? "null" : jstr(error)) + "}\n";
    for (size_t at = 0; at < j.size();) {
        DWORD wrote = 0;
        if (!WriteFile(sessionOutput, j.data() + at, DWORD(j.size() - at), &wrote, NULL) || !wrote) return false;
        at += wrote;
    }
    return true;
}

static void sessionState(ICvGameContext1* ctx) {
    sessionTurn = ctx->GetGame()->GetGameTurn();
    sessionPlayer = ctx->GetGame()->GetActivePlayer();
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

static bool runSession(ICvGameContext1* ctx, Engine& engine, std::string& err) {
    sessionState(ctx);
    if (!sessionReply("ready", "snap_initial.json")) { err = "ready response write failed"; return false; }
    std::vector<Action> history;
    for (;;) {
        std::string line, version, idToken, operation, extra;
        if (!sessionLine(line, err)) return false;
        std::istringstream in(line);
        int id = 0;
        if (!(in >> version >> idToken) || !requestId(idToken, id) || sessionId == INT_MAX || id != sessionId + 1) {
            err = "invalid request id: expected next positive integer"; return false;
        }
        sessionId = id;                                // consume even a rejected next request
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
        const std::string name = "step_" + num(id), file = "snap_" + name + ".json";
        if (!snapshot(ctx, name.c_str())) { err = "session snapshot write failed"; return false; }
        if (!g.errMsg.empty()) { err = g.errMsg; return false; }
        sessionState(ctx);
        if (!sessionReply(valid ? "ok" : "rejected", file.c_str(), err)) { err = "response write failed"; return false; }
    }
}
