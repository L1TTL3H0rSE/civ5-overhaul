// Optional caller-thread progress for the shared host turn loop; absent in the EXE.
struct CoreTurnControl {
    unsigned timeout;
    void (*progress)(void*, const char*);
    void* user;
    bool (*diplomacy)(ICvGameContext1*, Engine&, std::string&);
    DWORD suspendedMilliseconds;
    CoreTurnControl(unsigned milliseconds, void (*callback)(void*, const char*), void* context)
        : timeout(milliseconds), progress(callback), user(context), diplomacy(NULL), suspendedMilliseconds(0) {}
};
static CoreTurnControl* coreTurnControl = NULL;

static void turnProgress(ICvGameContext1* ctx, int start, int frames, DWORD since, const char* status) {
    if (!coreTurnControl || !coreTurnControl->progress) return;
    CvInterfacePtr<ICvGame1> game(ctx->GetGame());
    std::string active = "["; bool first = true;
    for (int p = 0; p < MAX_PLAYERS; ++p) {
        CvInterfacePtr<ICvPlayer1> player(game->GetPlayer((PlayerTypes)p));
        if (player->IsTurnActive()) { active += std::string(first ? "" : ",") + num(p); first = false; }
    }
    std::string json = "{\"version\":1,\"status\":" + jstr(status) + ",\"start_turn\":" + num(start)
        + ",\"turn\":" + num(game->GetGameTurn()) + ",\"frames\":" + num(frames)
        + ",\"elapsed_ms\":" + num(GetTickCount() - since) + ",\"active_players\":" + active + "]}";
    coreTurnControl->progress(coreTurnControl->user, json.c_str());
}
