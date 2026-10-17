// Opt-in standalone measurement of the same native scratch/read bodies as client Lua.
static bool cl12LabEnabled() {
    const char* value=getenv("CIV5_CL12_READ_LAB");return value && !strcmp(value,"1");
}
static std::string cl12ResumeRead() {
    typedef const char* (*Read)();
    Read read=(Read)GetProcAddress(GetModuleHandleA("CvGameCore_Expansion2.dll"),"Civ5CL12ResumeRead");
    const char* value=read?read():NULL;return value?value:"null";
}
static bool cl12SeedScratch(ICvGameContext1* ctx,Engine& engine) {
    if(g.diplomacyFrom>=0) return false;
    if(engine.ui.scratchDeal==UINT_MAX) {
        CvInterfacePtr<ICvGameDeals1> deals(CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetGameDeals());
        engine.ui.scratchDeal=deals->CreateDeal();
    }
    return engine.scratchCall("deal:SetFromPlayer(0);deal:SetToPlayer(9);deal:AddGoldTrade(0,1);assert(deal:GetNumItems()==1)");
}
static bool cl12LabRead(ICvGameContext1* ctx,Engine& engine,const std::string& operation,std::string& result) {
    if(g.diplomacyFrom<0 || (operation!="clear" && operation!="parties" && operation!="spies" && operation!="civlist" && operation!="proposal" && operation!="concessions" && operation!="tutorial")) return false;
    if(operation=="clear" && g.diplomacyState!=DIPLO_UI_STATE_BLANK_DISCUSSION) return false;
    if(operation=="parties" && g.diplomacyState!=DIPLO_UI_STATE_TRADE_AI_MAKES_OFFER) return false;
    if(engine.ui.scratchDeal==UINT_MAX) {
        CvInterfacePtr<ICvGameDeals1> deals(CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetGameDeals());
        engine.ui.scratchDeal=deals->CreateDeal();
    }
    std::string expression=operation=="clear"?
        "local before=deal:GetNumItems();deal:ClearItems();return tostring(before)..':'..tostring(deal:GetNumItems())":
        "local rows=Players["+num(g.diplomacyTo)+"]:GetEspionageSpies();local out={} "
        "for _,row in ipairs(rows) do local keys={};for k in pairs(row) do keys[#keys+1]=k end;table.sort(keys);"
        "local fields={};for _,k in ipairs(keys) do fields[#fields+1]=k..'='..tostring(row[k]) end;"
        "out[#out+1]=table.concat(fields,';') end;return table.concat(out,'|')";
    std::string label="p"+num(g.diplomacyFrom)+"_"+operation;
    if(operation=="parties") expression="deal:SetFromPlayer("+num(g.diplomacyTo)+");deal:SetToPlayer("+num(g.diplomacyFrom)+");return tostring(deal:GetFromPlayer())..':'..tostring(deal:GetToPlayer())";
    if(operation=="tutorial") expression="return tostring(Game.GetTutorialLevel())..':'..tostring(Game.IsStaticTutorialActive())..':'..tostring(Game.IsPaused())";
    if(operation=="proposal" || operation=="concessions") {
        if(!cl10LabSnapshot(ctx,"cl12_"+label+"_before")) return false;
        if(operation=="concessions") result=cl3events::boolean(engine.ui.IsAIRequestingConcessions());
        else {
            CvInterfacePtr<ICvGameDeals1> deals(CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetGameDeals());
            result=num(deals->HasMadeProposal((PlayerTypes)g.diplomacyTo));
        }
        return cl10LabSnapshot(ctx,"cl12_"+label+"_after");
    }
    if(operation=="civlist") {
        const char* root=getenv("CIV5_CL12_ROOT");if(!root) return false;
        std::ifstream input((std::string(root)+"/host/cl12_probe/civ_list.lua").c_str());
        if(!input) return false;
        std::ostringstream text;text<<input.rdbuf();expression=text.str();
    }
    return cl10LabSnapshot(ctx,"cl12_"+label+"_before") && engine.scratchCall(expression,&result)
        && cl10LabSnapshot(ctx,"cl12_"+label+"_after");
}
