// Opt-in measurement protocol. The ordinary host protocol is unchanged.
static bool cl10LabEnabled() {
    const char* value=getenv("CIV5_CL10_READ_LAB");
    return value && !strcmp(value,"1");
}
static bool cl10LabSnapshot(ICvGameContext1* ctx,const std::string& label) {
    if(label.empty() || label.size()>48 || label.find_first_not_of("abcdefghijklmnopqrstuvwxyz0123456789_")!=std::string::npos)
        return false;
    std::string name="cl10_"+label;
    if(GetFileAttributesA((std::string(g.arg("out"))+"\\snap_"+name+".json").c_str())!=INVALID_FILE_ATTRIBUTES) return false;
    return snapshot(ctx,name.c_str());
}
static bool cl10LabRead(ICvGameContext1* ctx,Engine& engine,int index,std::string& result) {
    if(index<1 || index>11 || g.diplomacyFrom<0) return false;
    if(engine.ui.scratchDeal==UINT_MAX) {
        CvInterfacePtr<ICvGame1> game(ctx->GetGame());
        CvInterfacePtr<ICvGameDeals1> deals(game->GetGameDeals());
        engine.ui.scratchDeal=deals->CreateDeal();
    }
    const std::string player="Players["+num(g.diplomacyFrom)+"]";
    const std::string expressions[]={
        player+":GetTotalValueToMeNormal(deal)",
        player+":GetTotalValueToMe(deal)",
        player+":IsTradeItemValuedImpossible(TradeableItems.TRADE_ITEM_GOLD,"+num(g.diplomacyTo)+",true,Game.GetDealDuration(),1)",
        "deal:GetRenewDealMessage("+num(g.diplomacyFrom)+","+num(g.diplomacyTo)+")",
        "(function() for city in Players["+num(g.diplomacyTo)+"]:Cities() do return Players["+num(g.diplomacyTo)+"]:GetUnhappinessForecast(city) end end)()",
        "(function() for city in Players["+num(g.diplomacyTo)+"]:Cities() do Game.SetAdvisorRecommenderCity(city);return true end end)()",
        "(function() for p=0,63 do if Players[p]:IsMinorCiv() and Players[p]:IsAlive() and Players[p]:GetNumCities()>0 then return Players[p]:CanMajorBullyGold(0) end end;error('no minor capital') end)()",
        "(function() for p=0,63 do if Players[p]:IsMinorCiv() and Players[p]:IsAlive() and Players[p]:GetNumCities()>0 then return Players[p]:GetMajorBullyValue(0,false) end end;error('no minor capital') end)()",
        "(function() for p=0,63 do if Players[p]:IsMinorCiv() and Players[p]:IsAlive() and Players[p]:GetNumCities()>0 then return Players[p]:CanMajorStartProtection(0) end end;error('no minor capital') end)()",
        "Players[0]:CountAggressiveMilitaryScore("+num(g.diplomacyFrom)+")",
        "(function() for p=0,63 do if Players[p]:IsMinorCiv() and Players[p]:IsAlive() and Players[p]:GetNumCities()>0 then return Players[p]:GetFriendshipChangePerTurnTimes100(0) end end;error('no minor capital') end)()"
    };
    std::string label="p"+num(g.diplomacyFrom)+"_r"+num(index);
    return cl10LabSnapshot(ctx,label+"_before")
        && engine.scratchCall("return tostring("+expressions[index-1]+")",&result)
        && cl10LabSnapshot(ctx,label+"_after");
}
