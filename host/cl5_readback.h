#pragma once
static std::string cl7PlayerState(Engine& engine) {
    typedef const char* (*Read)(int);
    Read read=(Read)GetProcAddress(GetModuleHandleA("CvGameCore_Expansion2.dll"),"Civ5CL7Readback");
    if(!read) throw std::runtime_error("CL7 readback export unavailable");
    const char* value=read(CvInterfacePtr<ICvGame1>(engine.ctx->GetGame())->GetActivePlayer());
    if(!value) throw std::runtime_error("native player state unavailable");
    return value;
}
static std::string cl5UiState(Engine& engine) {
    typedef const char* (*Read)(int);
    Read read=(Read)GetProcAddress(GetModuleHandleA("CvGameCore_Expansion2.dll"),"Civ5CL5Readback");
    if(!read) throw std::runtime_error("CL5 readback export unavailable");
    int player=CvInterfacePtr<ICvGame1>(engine.ctx->GetGame())->GetActivePlayer();
    const char* native=read(player);
    if(!native) throw std::runtime_error("native UI state unavailable");
    return "{\"native\":"+std::string(native)+",\"selection\":{\"player\":"+num(engine.ui.selectedPlayer)+",\"unit\":"+num(engine.ui.selectedUnit)
        +"},\"diplomacy\":{\"speaker\":"+num(g.diplomacyFrom)+",\"state\":"+num(g.diplomacyState)+",\"target\":"+num(g.diplomacyTarget)
        +",\"message\":"+jstr(g.diplomacyMessage)+",\"deal_items\":"+(g.tradeItems.empty()?"[]":g.tradeItems)+"}}";
}
static std::string cl5Timer() {
    typedef const char* (*Read)();
    Read read=(Read)GetProcAddress(GetModuleHandleA("CvGameCore_Expansion2.dll"),"Civ5CL5Timer");
    if(!read) throw std::runtime_error("CL5 timer export unavailable");
    const char* value=read();
    if(!value) throw std::runtime_error("native turn timer unavailable");
    return value;
}
