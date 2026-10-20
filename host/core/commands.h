// Included after host.cpp: candidate discovery never replaces the shared action preflight.
#pragma once

struct CoreCommandTarget { int player, unit, x, y; };

static void tradeCandidate(std::string& choices, Engine& engine, int sequence, int turn, int player,
                           const char* type, int value, const std::string& symbol="-") {
    std::string line=num(turn)+" diplomacy "+num(player)+" -1 "+type+" "+num(g.diplomacyFrom)+" "+num(value)+" "+symbol;
    DiplomacyChoice a; std::string error;
    if(!parseDiplomacyChoice("1",line,turn,a,error) || !checkTradeChoice(engine,a,error)) return;
    choices+=std::string(choices.size()==1?"":",")+"{\"type\":"+jstr(type)+",\"unit\":-1,\"x\":"+num(g.diplomacyFrom)+",\"y\":"+num(value)+",\"symbol\":"+jstr(symbol)+",\"request\":"+jstr("1 "+num(sequence)+" "+line)+"}";
}

struct CoreCommandList {
    ICvGameContext1* ctx;
    Engine& engine;
    int sequence, turn, player;
    std::string json;
    CoreCommandList(ICvGameContext1* c, Engine& e, int s, int t, int p)
        : ctx(c), engine(e), sequence(s), turn(t), player(p), json("[") {}

    void add(const char* type, int unit = -1, int x = -1, int y = -1, const std::string& symbol = "-", const std::vector<PlayerMovePath>* paths=NULL, const PlayerMovePath* preview=NULL) {
        std::string line = num(sequence) + " " + num(turn) + " human_active " + num(player) + " "
            + num(unit) + " " + type + " " + num(x) + " " + num(y) + " " + symbol;
        Action action; std::string error; std::vector<Action> history;
        if (!parseAction(line, sequence, true, history, action, error))
            throw std::runtime_error("legal command candidate: " + error);
        bool allowed = checkAction(ctx, engine, action, error, true, paths);
        if (!g.errMsg.empty()) throw std::runtime_error(g.errMsg);
        if (error.find("cannot observe") != std::string::npos || error.find("unavailable") != std::string::npos)
            throw std::runtime_error("legal command query: " + error);
        if (!allowed) return;
        json += std::string(json.size() == 1 ? "" : ",") + "{\"type\":" + jstr(type)
            + ",\"unit\":" + num(unit) + ",\"x\":" + num(x) + ",\"y\":" + num(y)
            + ",\"symbol\":" + jstr(symbol) + ",\"request\":" + jstr("1 " + line);
        if(preview) json+=",\"path\":{\"turns\":"+num(preview->turns)+",\"plots\":"+preview->plots+",\"columns\":[\"x\",\"y\",\"native_turn\",\"moves_left\"],\"mode\":\"visible_information\",\"preview_flags\":1048834,\"execution_flags\":0}";
        json+="}";
    }

    void registry(const char* type, const char* table, int unit = -1, int x = -1, int y = -1) {
        Database::Results rows;
        std::string sql = std::string("SELECT Type FROM ") + table + " ORDER BY ID";
        if (!engine.db || !engine.db->Execute(rows, sql.c_str()))
            throw std::runtime_error("legal command registry unavailable: " + std::string(table));
        while (rows.Step()) add(type, unit, x, y, rows.GetText(0));
    }

    void interactive() {
        std::string lp="Players["+num(player)+"]";
        int count=0;
        if(!readOnlyScalar(engine.script.state(),lp+":GetNumNotifications()",count)) throw std::runtime_error("notification count unavailable");
        for(int i=0;i<count;++i) {
            int id=-1;
            if(!readOnlyScalar(engine.script.state(),lp+":GetNotificationIndex("+num(i)+")",id)) throw std::runtime_error("notification identity unavailable");
            add("notification_activate",-1,id); add("notification_dismiss",-1,id);
        }
        add("unit_cycle",-1,1,0); add("unit_cycle",-1,0,0); add("unit_cycle",-1,1,1);
        add("end_ready_units",-1,0); add("end_ready_units",-1,1);
        registry("research_choice","Technologies",0,0,-1);
        registry("research_choice","Technologies",1,0,-1);
        add("research_choice",0,0,-1,"NO_TECH");
        if(!readOnlyScalar(engine.script.state(),lp+":GetNumFreeTechs()",count)) throw std::runtime_error("free research count unavailable");
        if(count>0) registry("research_choice","Technologies",0,count,-1);
        for(int victim=0;victim<MAX_MAJOR_CIVS;++victim) if(victim!=player) {
            if(!readOnlyScalar(engine.script.state(),lp+":GetNumTechsToSteal("+num(victim)+")",count)) throw std::runtime_error("stolen research count unavailable");
            if(count>0) registry("research_choice","Technologies",0,0,victim);
        }
        registry("ideology_choice","PolicyBranchTypes"); add("ideology_switch");
        if(!readOnlyScalar(engine.script.state(),lp+":GetNumFreeGreatPeople()",count)) throw std::runtime_error("free great-person count unavailable");
        if(count>0) registry("great_person_choice","Units");
        if(!readOnlyScalar(engine.script.state(),lp+":GetNumFaithGreatPeople()",count)) throw std::runtime_error("faith great-person count unavailable");
        if(count>0) registry("faith_great_person_choice","Units");
        registry("pantheon","Beliefs"); registry("reformation","Beliefs");
        typedef const char* (*Candidates)(int);
        Candidates candidates=(Candidates)GetProcAddress(GetModuleHandleA("CvGameCore_Expansion2.dll"),"Civ5CL5CandidateTuples");
        if(!candidates) throw std::runtime_error("CL5 native candidate export unavailable");
        std::istringstream tuples(candidates(player)); std::string type,symbol; int entity,x,y;
        while(tuples>>type>>entity>>x>>y>>symbol) add(type.c_str(),entity,x,y,symbol);
        candidates=(Candidates)GetProcAddress(GetModuleHandleA("CvGameCore_Expansion2.dll"),"Civ5CL7CandidateTuples");
        if(!candidates) throw std::runtime_error("CL7 native candidate export unavailable");
        const char* values=candidates(player);
        if(!values) throw std::runtime_error("CL7 native candidates unavailable");
        std::istringstream extra(values);
        while(extra>>type>>entity>>x>>y>>symbol) add(type.c_str(),entity,x,y,symbol);
        cl29Candidates(*this,engine,player);  // CL29: archaeology / UN vote / Maya answers while their blocker is up
    }

    void congress() {
        Database::Results rows;
        if (!engine.db->Execute(rows, "SELECT r.ID,d.ID,d.Type FROM Resolutions r JOIN ResolutionDecisions d ON d.Type=r.ProposerDecision ORDER BY r.ID"))
            throw std::runtime_error("legal congress decision registry unavailable");
        std::string metadata = "{";
        while (rows.Step()) metadata += "[" + num(rows.GetInt(0)) + "]={" + num(rows.GetInt(1)) + ","
            + (strcmp(rows.GetText(2), "RESOLUTION_DECISION_NONE") == 0 ? "true" : "false") + "},";
        metadata += "}";
        // Same native candidate getters and CHOICE_NONE rule as observationCongress.
        std::string code = "local l=Game.GetActiveLeague(); local p=" + num(player)
            + "; if not l or not l:IsMember(p) or not l:CanPropose(p) then return {} end; local m=" + metadata
            + "; local o={}; for _,r in ipairs(l:GetInactiveResolutions()) do local d=assert(m[r.Type]); "
            "local choices=l:GetChoicesForDecision(d[1],p); if #choices==0 and d[2] then choices={-1} end; "
            "for _,c in ipairs(choices) do o[#o+1]={'league_enact',r.Type,c} end end; "
            "for _,r in ipairs(l:GetActiveResolutions()) do o[#o+1]={'league_repeal',r.ID,-1} end; return o";
        lua_State* L = engine.script.state(); int top = lua_gettop(L);
        if (luaL_loadstring(L, code.c_str()) || lua_pcall(L, 0, 1, 0) || lua_type(L, -1) != LUA_TTABLE) {
            lua_settop(L, top); throw std::runtime_error("legal congress native candidates unavailable");
        }
        try {
            for (int i = 1; i <= (int)lua_objlen(L, -1); ++i) {
                lua_rawgeti(L, -1, i);
                if (lua_type(L, -1) != LUA_TTABLE) throw std::runtime_error("invalid native congress candidate");
                lua_rawgeti(L, -1, 1); lua_rawgeti(L, -2, 2); lua_rawgeti(L, -3, 3);
                if (lua_type(L, -3) != LUA_TSTRING || lua_type(L, -2) != LUA_TNUMBER || lua_type(L, -1) != LUA_TNUMBER)
                    throw std::runtime_error("invalid native congress candidate fields");
                std::string type = lua_tostring(L, -3); int x = (int)lua_tointeger(L, -2), y = (int)lua_tointeger(L, -1);
                lua_pop(L, 4); add(type.c_str(), -1, x, y);
            }
        } catch (...) { lua_settop(L, top); throw; }
        lua_settop(L, top);
    }
};

static std::string coreLegalCommands(ICvGameContext1* ctx, Engine& engine, int nextSequence) {
    CL9_SCOPE(Legal)
    if (nextSequence <= 0) throw std::runtime_error("legal command sequence exhausted");
    CvInterfacePtr<ICvGame1> game(ctx->GetGame());
    int turn = game->GetGameTurn(), active = game->GetActivePlayer();
    if (active < 0 || active >= MAX_PLAYERS) throw std::runtime_error("no active human player");
    CvInterfacePtr<ICvPlayer1> player(game->GetPlayer((PlayerTypes)active));
    if (!player || !player->IsHuman()) throw std::runtime_error("active player is not human");
    if (g.diplomacyFrom >= 0) {
        if (g.diplomacyTo != active) throw std::runtime_error("pending diplomacy does not belong to the active human");
        std::string choices = "[";
        for (int choice = 0; choice <= 4; ++choice) {
            if (!diplomacyChoiceAllowed(g.diplomacyState, choice)) continue;
            std::string line = num(turn) + " diplomacy " + num(active) + " -1 diplomacy_choice "
                + num(g.diplomacyFrom) + " " + num(choice) + " -";
            DiplomacyChoice answer; std::string error;
            if (!parseDiplomacyChoice("1", line, turn, answer, error)) throw std::runtime_error(error);
            if (!checkTradeChoice(engine,answer,error)) continue;
            choices += std::string(choices.size() == 1 ? "" : ",") + "{\"type\":\"diplomacy_choice\",\"unit\":-1,\"x\":"
                + num(g.diplomacyFrom) + ",\"y\":" + num(choice) + ",\"symbol\":\"-\",\"request\":"
                + jstr("1 " + num(nextSequence) + " " + line) + "}";
        }
        std::string trade;
        if(g.diplomacyState==DIPLO_UI_STATE_TRADE_AI_MAKES_OFFER) {
            std::string count;
            if(!engine.scratchCall("return tostring(deal:GetNumItems())",&count)) throw std::runtime_error(g.errMsg);
            for(int i=0;i<atoi(count.c_str());++i) tradeCandidate(choices,engine,nextSequence,turn,active,"deal_remove",i);
            for(int i=0;i<2;++i) for(int amount=1;amount<=2;++amount) {
                std::string giver=num(i?g.diplomacyFrom:active);
                tradeCandidate(choices,engine,nextSequence,turn,active,"deal_gpt",amount,giver);
                tradeCandidate(choices,engine,nextSequence,turn,active,"deal_gold",amount,giver);
                if(amount==1) {
                    tradeCandidate(choices,engine,nextSequence,turn,active,"deal_embassy",0,giver);
                    tradeCandidate(choices,engine,nextSequence,turn,active,"deal_open_borders",0,giver);
                }
            }
            trade=",\"trade\":{\"items\":"+g.tradeItems+",\"last_result\":"+(g.tradeResult.empty()?"null":g.tradeResult)
                +",\"amount_input\":{\"types\":[\"deal_gold\",\"deal_gpt\"],\"min\":1,\"max\":2147483647,\"validation\":\"native IsPossibleToTradeItem on submit; listed amounts are examples\"}}";
        }
        if(g.diplomacyState==DIPLO_UI_STATE_TRADE_AI_MAKES_GENEROUS_OFFER)
            trade=",\"trade\":{\"items\":"+g.tradeItems+",\"last_result\":"+(g.tradeResult.empty()?"null":g.tradeResult)+"}";
        return "{\"version\":1,\"turn\":" + num(turn) + ",\"player\":" + num(active)
            + ",\"next_sequence\":" + num(nextSequence) + ",\"phase\":\"diplomacy\",\"commands\":" + choices
            + "],\"units\":[],\"diplomacy\":{\"from\":" + num(g.diplomacyFrom) + ",\"state\":" + num(g.diplomacyState)
            + ",\"message\":" + jstr(g.diplomacyMessage) + (g.diplomacyTarget<0?"":",\"target\":"+num(g.diplomacyTarget)) + "}"+trade+",\"limits\":[\"trade editing supports removing unique type/giver items, gold/GPT, embassy, open borders and native equalization\"]}";
    }
    bool humanActive = player->IsTurnActive() && g.diplomacyFrom < 0;
    CoreCommandList commands(ctx, engine, nextSequence, turn, active);
    std::vector<int> units, cities; int it = 0;
    for (ICvUnit1* unit = player->FirstUnit(&it); unit; unit = player->NextUnit(&it)) {
        units.push_back(unit->GetID()); unit->Destroy();
    }
    for (ICvCity1* city = player->FirstCity(&it); city; city = player->NextCity(&it)) {
        cities.push_back(city->GetID()); city->Destroy();
    }
    std::sort(units.begin(), units.end()); std::sort(cities.begin(), cities.end());
    std::string readiness = "[";
    for (size_t i = 0; i < units.size(); ++i) {
        CvInterfacePtr<ICvUnit1> unit(player->GetUnit(units[i]));
        readiness += std::string(i ? "," : "") + "{\"id\":" + num(units[i])
            + ",\"needs_order\":" + (unit->ReadyToSelect() && !unit->IsBusy() && unit->MovesLeft() > 0 ? "true" : "false")
            + ",\"can_continue_mission\":" + (canContinueMission(ctx, unit.get()) ? "true" : "false") + "}";
    }
    readiness += "]";
    if (humanActive) {
        commands.interactive();
        commands.registry("research", "Technologies");
        commands.registry("policy_branch", "PolicyBranchTypes");
        commands.registry("policy", "Policies");
        for (size_t i = 0; i < cities.size(); ++i) {
            CvInterfacePtr<ICvCity1> city(player->GetCity(cities[i]));
            commands.add("city_select",cities[i],city->GetX(),city->GetY());
            commands.add("city_update_citizens",cities[i]);
            commands.registry("production", "Buildings", cities[i], city->GetX(), city->GetY());
            commands.registry("train", "Units", cities[i], city->GetX(), city->GetY());
            commands.registry("project", "Projects", cities[i], city->GetX(), city->GetY());
            commands.registry("process", "Processes", cities[i], city->GetX(), city->GetY());
            const char* tables[]={"Units","Buildings","Projects","Processes"};
            for(int order=0;order<4;++order) commands.registry("production_push",tables[order],cities[i],order,4);
            int count=0;
            if(!readOnlyScalar(engine.script.state(),"Players["+num(active)+"]:GetCityByID("+num(cities[i])+"):GetOrderQueueLength()",count)) throw std::runtime_error("production queue unavailable");
            for(int q=0;q<count;++q) { commands.add("production_pop",cities[i],q); commands.add("production_swap",cities[i],q); }
        }
        CvInterfacePtr<ICvMap1> map(ctx->GetMap());
        std::vector<CoreCommandTarget> targets;
        std::vector<CoreCommandTarget> cityTargets;
        for (int i = 0; i < map->NumPlots(); ++i) {
            CvInterfacePtr<ICvPlot1> plot(map->GetPlotByIndex(i));
            if (!plot->IsVisible(player->GetTeam(), false)) continue;
            if(plot->IsCity()) {
                CvInterfacePtr<ICvCity1> city(plot->GetPlotCity());
                if(city && city->GetOwner()!=active) { CoreCommandTarget target={city->GetOwner(),city->GetID(),city->GetX(),city->GetY()}; cityTargets.push_back(target); }
                continue;
            }
            for (int j = 0; j < plot->GetNumUnits(); ++j) {
                CvInterfacePtr<ICvUnit1> unit(plot->GetUnitByIndex(j));
                if (!unit || unit->GetOwner() == active || !unit->IsCombatUnit() || unit->IsInvisible(player->GetTeam(), false)) continue;
                CoreCommandTarget target = {unit->GetOwner(), unit->GetID(), unit->GetX(), unit->GetY()}; targets.push_back(target);
            }
        }
        for(size_t c=0;c<cities.size();++c) for(size_t j=0;j<targets.size();++j) {
            const CoreCommandTarget& target=targets[j];
            commands.add("city_ranged_attack",cities[c],target.x,target.y,num(target.player)+":"+num(target.unit));
        }
        for (size_t i = 0; i < units.size(); ++i) {
            CvInterfacePtr<ICvUnit1> unit(player->GetUnit(units[i]));
            commands.add("automate",units[i],-1,-1,"AUTOMATE_BUILD"); commands.add("automate",units[i],-1,-1,"AUTOMATE_EXPLORE");
            commands.add("automation_stop",units[i]); commands.add("mission_cancel",units[i]); commands.add("mission_cancel_all",units[i]);
            commands.add("unit_link",units[i]); commands.add("unit_unlink",units[i]);
            commands.add("skip_append",units[i]); commands.registry("build_append","Builds",units[i]);
            commands.registry("promotion", "UnitPromotions", units[i]);
            commands.add("continue_mission", units[i]);
            const char* orders[]={"fortify","sleep","alert","wake","heal","upgrade","pillage"};
            for(int order=0;order<7;++order) commands.add(orders[order],units[i]);
            // CL25 (row 57): path commands for a sleeping/fortified/alert head as the native selection-list move.
            if (!moveHeadReady(engine, active, unit.get())) continue;
            bool ready = unit->ReadyToSelect();
            if (ready) {
                commands.add("skip", units[i]); commands.add("found", units[i]);
                commands.registry("build", "Builds", units[i], unit->GetX(), unit->GetY());
            }
            std::vector<PlayerMovePath> paths; std::string pathError;
            if(!playerMovePaths(engine,active,units[i],paths,pathError)) throw std::runtime_error(pathError);
            for(size_t p=0;p<paths.size();++p) {
                const PlayerMovePath& path=paths[p];
                commands.add("move_to",units[i],path.x,path.y,"-",&paths,&path);
                commands.add("group_move_to",units[i],path.x,path.y,"-",&paths,&path);
                commands.add("embark",units[i],path.x,path.y,"-",&paths,&path);
                commands.add("disembark",units[i],path.x,path.y,"-",&paths,&path);
            }
            CvInterfacePtr<ICvPlot1> from(map->GetPlot(unit->GetX(), unit->GetY()));
            for (int direction = 0; direction < NUM_DIRECTION_TYPES; ++direction) {
                CvInterfacePtr<ICvPlot1> to(from->GetNeighboringPlot((DirectionTypes)direction));
                if (to && to->IsVisible(player->GetTeam(), false)) {
                    int x, y; to->GetPosition(x, y); commands.add("move", units[i], x, y,"-",&paths);
                }
            }
            if (!ready) continue;
            for (size_t j = 0; j < targets.size(); ++j) {
                const CoreCommandTarget& target = targets[j]; std::string symbol = num(target.player) + ":" + num(target.unit);
                commands.add("attack", units[i], target.x, target.y, symbol);
                commands.add("ranged_attack", units[i], target.x, target.y, symbol);
            }
            for(size_t j=0;j<cityTargets.size();++j) {
                const CoreCommandTarget& target=cityTargets[j]; std::string symbol=num(target.player)+":"+num(target.unit);
                commands.add("attack_city",units[i],target.x,target.y,symbol);
                commands.add("ranged_attack_city",units[i],target.x,target.y,symbol);
            }
        }
        Database::Results events;
        if (!engine.db->Execute(events, "SELECT DISTINCT e.ID,c.ID FROM EventChoices c JOIN Event_ParentEvents p ON p.EventChoiceType=c.Type JOIN Events e ON e.Type=p.EventType ORDER BY e.ID,c.ID"))
            throw std::runtime_error("legal player event registry unavailable");
        while (events.Step()) commands.add("event_choice", -1, events.GetInt(0), events.GetInt(1));
        commands.congress(); commands.add("end_turn");
    }
    return "{\"version\":1,\"turn\":" + num(turn) + ",\"player\":" + num(active)
        + ",\"next_sequence\":" + num(nextSequence) + ",\"phase\":"
        + jstr(g.diplomacyFrom >= 0 ? "diplomacy" : humanActive ? "human_active" : "initial")
        + ",\"commands\":" + commands.json + "],\"units\":" + readiness
        + ",\"limits\":[\"legacy move is adjacent; move_to previews traverse visible plots only, ignore invisible stacking units and danger, and may differ from ordinary native execution as information changes\","
          "\"combat requires visible targets and an existing war\","
          "\"only the existing host diplomacy buttons are supported\"]}";
}
