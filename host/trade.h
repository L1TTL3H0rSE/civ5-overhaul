// The AI owns acceptance and counteroffer construction. The host owns only the scratch editor.
static bool checkTradeChoice(Engine& engine, const DiplomacyChoice& a, std::string& err) {
    if(g.diplomacyState!=DIPLO_UI_STATE_TRADE_AI_MAKES_OFFER) return true;
    std::string code;
    if(a.type=="deal_remove") code="if "+num(a.choice)+">=deal:GetNumItems() then return 'deal_remove: native scratch item index absent' end; deal:ResetIterator(); local t,p; for i=0,"+num(a.choice)+" do local d,f,x,y,z,b; t,d,f,x,y,z,b,p=deal:GetNextItem() end; local count=0; deal:ResetIterator(); for i=1,deal:GetNumItems() do local k,d,f,x,y,z,b,g=deal:GetNextItem(); if k==t and p==g then count=count+1 end end; if count~=1 then return 'deal_remove requires one native item for type and giver' end";
    else if(a.type=="deal_gpt" || a.type=="deal_gold") {
        int other=a.giver==a.player?a.from:a.player;
        std::string kind=a.type=="deal_gpt"?"TradeableItems.TRADE_ITEM_GOLD_PER_TURN":"TradeableItems.TRADE_ITEM_GOLD";
        code="if not deal:IsPossibleToTradeItem("+num(a.giver)+","+num(other)+","+kind+","+num(a.choice)+",0,0,false) then return 'native IsPossibleToTradeItem refused: '..deal:GetReasonsItemUntradeable("+num(a.giver)+","+num(other)+","+kind+","+num(a.choice)+",0,0,false) end";
    } else if(a.type=="deal_embassy" || a.type=="deal_open_borders") {
        std::string kind=a.type=="deal_embassy"?"TradeableItems.TRADE_ITEM_ALLOW_EMBASSY":"TradeableItems.TRADE_ITEM_OPEN_BORDERS";
        int other=a.giver==a.player?a.from:a.player;
        code="deal:ResetIterator(); for i=1,deal:GetNumItems() do local t,d,f,x,y,z,b,p=deal:GetNextItem(); if t=="+kind+" and p=="+num(a.giver)+" then return 'native scratch deal already contains this item and giver' end end; if not deal:IsPossibleToTradeItem("+num(a.giver)+","+num(other)+","+kind+",0,0,0,false) then return 'native IsPossibleToTradeItem refused: '..deal:GetReasonsItemUntradeable("+num(a.giver)+","+num(other)+","+kind+",0,0,0,false) end";
    } else if(a.choice==1) code="if deal:GetNumItems()==0 then return 'native trade proposal requires items' end";
    if(code.empty()) return true;
    std::string reason;
    if(!engine.scratchCall(code+"; return ''",&reason)) { err=g.errMsg; return false; }
    if(!reason.empty()) { err=reason; return false; }
    return true;
}

static bool applyTradeChoice(ICvGameContext1* ctx, Engine& engine, const DiplomacyChoice& a, int turn, std::string& err) {
    std::string before=g.tradeItems;
    if(!journal(ctx,"diplomacy",a.player,-1,a.type.c_str(),"{\"player\":"+num(a.from)+",\"choice\":"+num(a.choice)+",\"giver\":"+num(a.giver)+"}")) return false;
    g.tradeResult.clear();
    bool finished=false;
    if(a.type=="deal_remove") {
        std::string code="deal:ResetIterator(); local t,p; for i=0,"+num(a.choice)+" do local d,f,x,y,z,b; t,d,f,x,y,z,b,p=deal:GetNextItem() end; deal:RemoveByType(t,p)";
        if(!engine.scratchCall(code)) { err=g.errMsg; return false; }
        g.tradeResult="{\"status\":\"edited\",\"operation\":\"remove\"}";
    } else if(a.type=="deal_gpt" || a.type=="deal_gold") {
        bool gpt=a.type=="deal_gpt";
        std::string code="deal:RemoveByType(TradeableItems."+std::string(gpt?"TRADE_ITEM_GOLD_PER_TURN":"TRADE_ITEM_GOLD")+","+num(a.giver)+"); deal:"+(gpt?"AddGoldPerTurnTrade(":"AddGoldTrade(")+num(a.giver)+","+num(a.choice)+(gpt?",Game.GetDealDuration()":"")+")";
        if(!engine.scratchCall(code)) { err=g.errMsg; return false; }
        g.tradeResult="{\"status\":\"edited\",\"operation\":"+jstr(a.type)+"}";
    } else if(a.type=="deal_embassy" || a.type=="deal_open_borders") {
        std::string code="deal:"+std::string(a.type=="deal_embassy"?"AddAllowEmbassy(":"AddOpenBorders(")+num(a.giver)+(a.type=="deal_embassy"?"":",Game.GetDealDuration()")+")";
        if(!engine.scratchCall(code)) { err=g.errMsg; return false; }
        g.tradeResult="{\"status\":\"edited\",\"operation\":"+jstr(a.type)+"}";
    } else if(a.choice==0) {
        if(!engine.scratchCall("deal:ClearItems(); Players["+num(a.from)+"]:DoTradeScreenClosed(true)")) { err=g.errMsg; return false; }
        g.tradeResult="{\"status\":\"declined\"}"; finished=true;
    } else {
        CvInterfacePtr<ICvPlayer1> player(CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetPlayer((PlayerTypes)a.from));
        CvInterfacePtr<ICvDealAI1> ai(player->GetDealAI());
        CvInterfacePtr<ICvDeal1> deal(engine.ui.GetScratchDeal());
        if(a.choice==2) {
            bool good=false,cant=false;
            bool matched=ai->DoEqualizeDealWithHuman(deal.get(),(PlayerTypes)a.player,false,false,good,cant);
            g.tradeResult="{\"status\":"+jstr(matched?"counteroffer":"cannot_match")+",\"good_to_begin_with\":"+(good?"true":"false")+",\"cant_match\":"+(cant?"true":"false")+"}";
        } else {
            if(!engine.scratchCall("deal:SetFromPlayer("+num(a.player)+"); deal:SetToPlayer("+num(a.from)+")")) { err=g.errMsg; return false; }
            g.diplomacyResponding=true; g.diplomacyReply.clear();
            int response=ai->DoHumanOfferDealToThisAI(deal.get());
            g.diplomacyResponding=false;
            if(!g.errMsg.empty()) { err=g.errMsg; return false; }
            finished=!g.tradeResult.empty();
            if(!finished) g.tradeResult="{\"status\":\"ai_refused\",\"response\":"+num(response)+",\"message\":"+jstr(g.diplomacyReply)+"}";
            if(g.diplomacyReply.empty()) { err="native trade proposal produced no acknowledgment"; return false; }
        }
    }
    if(!engine.refreshTradeItems()) { err=g.errMsg; return false; }
    std::string row="{\"turn\":"+num(turn)+",\"from\":"+num(a.from)+",\"command\":"+jstr(a.type)+",\"choice\":"+num(a.choice)+",\"before\":"+before+",\"after\":"+g.tradeItems+",\"result\":"+g.tradeResult+"}\n";
    FILE* log=fopen((std::string(g.arg("out"))+"\\trade_actions.jsonl").c_str(),"a");
    if(!log) { err="cannot journal native trade result"; return false; }
    bool wrote=fwrite(row.data(),1,row.size(),log)==row.size(); int closed=fclose(log);
    if(!wrote || closed) { err="native trade journal write failed"; return false; }
    if(finished) {
        if(a.choice!=0 && !engine.scratchCall("Players["+num(a.from)+"]:DoTradeScreenClosed(false)")) { err=g.errMsg; return false; }
        engine.ui.releaseScratchDeal();
        CvInterfacePtr<ICvPlayer1> human(CvInterfacePtr<ICvGame1>(ctx->GetGame())->GetPlayer((PlayerTypes)a.player));
        human->ActiveDiplomacyRequestComplete();
        g.diplomacyFrom=g.diplomacyTo=g.diplomacyState=-1; g.diplomacyMessage.clear(); engine.ui.diploActive=false;
    } else g.diplomacyMessage="Trade with player "+num(a.from)+".\nItems: "+g.tradeItems+"\nNative response: "+g.tradeResult;
    return true;
}
