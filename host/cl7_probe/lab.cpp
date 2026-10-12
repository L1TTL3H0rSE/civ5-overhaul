// Explicit copied-session setup, never a player command or a persisted owner-save edit.
struct Cl7LabPlayer : CvPlayer {
    static void updateMight(CvPlayer& player) { (player.*&Cl7LabPlayer::updateMightStatistics)(); }
};
static CvUnit* cl7LabUnit(CvPlayer& p,const char* type,CvPlot* plot) {
    CvUnit* unit=p.initUnit((UnitTypes)GC.getInfoTypeForString(type),plot->getX(),plot->getY());
    if(unit) { unit->restoreFullMoves(); unit->SetActivityType(ACTIVITY_AWAKE); }
    return unit;
}
static CvCity* cl7LabMinor(CvPlayer& p) {
    for(int target=MAX_MAJOR_CIVS;target<MAX_PLAYERS;++target) {
        CvPlayer& minor=GET_PLAYER((PlayerTypes)target);
        if(minor.isAlive() && minor.isMinorCiv() && minor.getCapitalCity() && !GET_TEAM(p.getTeam()).isAtWar(minor.getTeam())) {
            bool initialized=GC.getGame().isFinalInitialized(); GC.getGame().setFinalInitialized(false);
            GET_TEAM(p.getTeam()).meet(minor.getTeam(),false); GC.getGame().setFinalInitialized(initialized);
            minor.getCapitalCity()->plot()->setRevealed(p.getTeam(),true);
            return minor.getCapitalCity();
        }
    }
    return NULL;
}
extern "C" __declspec(dllexport) const char* Civ5CL7Lab(const char* name) {
    char enabled[80]; DWORD length=GetEnvironmentVariableA("CIV5_CL7_LAB_CASE",enabled,sizeof enabled);
    if(!name || !length || length>=sizeof enabled || strcmp(name,enabled)) return "CL7 lab requires matching explicit environment flag";
    CvGame& game=GC.getGame(); CvPlayer& p=GET_PLAYER((PlayerTypes)0); CvCity* capital=p.getCapitalCity();
    if(game.getGameTurn()!=139 || game.getActivePlayer()!=0 || !p.isHuman() || !capital) return "CL7 lab requires owner T139 copy";
    std::string test(name);
    if(test=="city_management") {
        capital->GetCityBuildings()->SetNumRealBuilding((BuildingTypes)GC.getInfoTypeForString("BUILDING_LIBRARY"),1);
    } else if(test=="gold_unit" || test=="gold_building") {
        p.GetTreasury()->SetGold(100000); capital->SetUnitPurchaseCooldown(false,0); capital->SetUnitPurchaseCooldown(true,0); capital->SetBuildingPurchaseCooldown(0);
    } else if(test=="faith_unit" || test=="faith_religious_unit" || test=="faith_building" || test=="religion_spread" || test=="religion_remove") {
        CvReligion* chosen=NULL;
        for(std::vector<CvReligion>::iterator r=game.GetGameReligions()->m_CurrentReligions.begin();r!=game.GetGameReligions()->m_CurrentReligions.end();++r) {
            if(r->m_eReligion<=RELIGION_PANTHEON) continue;
            bool building=false;
            for(int b=0;b<GC.getNumBuildingInfos();++b) if(GC.getBuildingInfo((BuildingTypes)b)->GetFaithCost()>0
                && r->m_Beliefs.IsBuildingClassEnabled((BuildingClassTypes)GC.getBuildingInfo((BuildingTypes)b)->GetBuildingClassType(),(PlayerTypes)0,capital)) { building=true; break; }
            bool military=r->m_Beliefs.IsFaithBuyingEnabled(p.GetCurrentEra(),(PlayerTypes)0,capital);
            if((test!="faith_building" || building) && (test!="faith_unit" || military)) { chosen=&*r; break; }
        }
        if(!chosen && (test=="faith_unit" || test=="faith_building")) {
            for(std::vector<CvReligion>::iterator r=game.GetGameReligions()->m_CurrentReligions.begin();r!=game.GetGameReligions()->m_CurrentReligions.end();++r) if(r->m_eReligion>RELIGION_PANTHEON) {
                const char* belief=test=="faith_unit"?"BELIEF_HEATHEN_CONVERSION":"BELIEF_CATHEDRALS";
                r->m_Beliefs.AddBelief((BeliefTypes)GC.getInfoTypeForString(belief),r->m_eFounder,false);
                printf("CL7 loaded-copy lab: added %s to existing religion %d in memory\n",belief,(int)r->m_eReligion);
                chosen=&*r; break;
            }
        }
        if(!chosen) { printf("CL7 lab: no existing full religion; native candidates will be measured unchanged\n"); return NULL; }
        p.SetFaithTimes100(10000000); capital->GetCityReligions()->AdoptReligionFully(chosen->m_eReligion);
        capital->SetUnitFaithPurchaseCooldown(false,0); capital->SetUnitFaithPurchaseCooldown(true,0); capital->SetBuildingPurchaseCooldown(0);
        if(test=="religion_spread" || test=="religion_remove") {
            CvUnit* unit=cl7LabUnit(p,test=="religion_spread"?"UNIT_MISSIONARY":"UNIT_INQUISITOR",capital->plot());
            if(!unit) return "CL7 religious unit creation failed";
            unit->GetReligionDataMutable()->SetFullStrength((PlayerTypes)0,unit->getUnitInfo(),chosen->m_eReligion);
            ReligionTypes other=NO_RELIGION;
            for(std::vector<CvReligion>::iterator r=game.GetGameReligions()->m_CurrentReligions.begin();r!=game.GetGameReligions()->m_CurrentReligions.end();++r)
                if(r->m_eReligion>RELIGION_PANTHEON && r->m_eReligion!=chosen->m_eReligion) { other=r->m_eReligion; break; }
            if(other==NO_RELIGION) return "CL7 lab requires two existing full religions";
            capital->GetCityReligions()->AdoptReligionFully(other);
        }
    } else if(test=="great_work" || test=="golden_age" || test=="discover" || test=="hurry") {
        const char* type=test=="great_work"?"UNIT_WRITER":test=="golden_age"?"UNIT_ARTIST":test=="discover"?"UNIT_SCIENTIST":"UNIT_ENGINEER";
        if(!cl7LabUnit(p,type,capital->plot())) return "CL7 great person creation failed";
        if(test=="hurry") {
            for(int b=0;b<GC.getNumBuildingInfos();++b) if(capital->canConstruct((BuildingTypes)b)) {
                CvDllNetMessageHandler net; net.ResponseCityPushOrder((PlayerTypes)0,capital->GetID(),ORDER_CONSTRUCT,b,false,false,true);
                capital->setProduction(0); break;
            }
        }
    } else if(test=="academy" || test=="customs_house" || test=="manufactory" || test=="holy_site" || test=="citadel") {
        const char* type=test=="academy"?"UNIT_SCIENTIST":test=="customs_house"?"UNIT_MERCHANT":test=="manufactory"?"UNIT_ENGINEER":test=="holy_site"?"UNIT_PROPHET":"UNIT_GREAT_GENERAL";
        const char* build=test=="academy"?"BUILD_ACADEMY":test=="customs_house"?"BUILD_CUSTOMS_HOUSE":test=="manufactory"?"BUILD_MANUFACTORY":test=="holy_site"?"BUILD_HOLY_SITE":"BUILD_CITADEL";
        CvUnit* unit=cl7LabUnit(p,type,capital->plot()); if(!unit) return "CL7 builder creation failed";
        for(int i=0;i<GC.getMap().numPlots();++i) {
            CvPlot* plot=GC.getMap().plotByIndex(i);
            if(plot->getOwner()==0 && plot->isVisible(p.getTeam()) && unit->canBuild(plot,(BuildTypes)GC.getInfoTypeForString(build))) {
                unit->setXY(plot->getX(),plot->getY()); unit->restoreFullMoves(); break;
            }
        }
    } else if(test=="trade_land" || test=="trade_sea" || test=="trade_home") {
        GET_TEAM(p.getTeam()).GetTeamTechs()->SetHasTech((TechTypes)GC.getInfoTypeForString("TECH_HORSEBACK_RIDING"),true);
        GET_TEAM(p.getTeam()).GetTeamTechs()->SetHasTech((TechTypes)GC.getInfoTypeForString("TECH_OPTICS"),true);
        p.changeTradeRouteFromBuildings(5); game.GetGameTrade()->InvalidateTradePathTeamCache(p.getTeam());
        CvCity* origin=capital;
        if(test=="trade_sea") { int i=0; for(CvCity* city=p.firstCity(&i);city;city=p.nextCity(&i)) if(city->isCoastal()) { origin=city; break; } }
        if(!cl7LabUnit(p,test=="trade_sea"?"UNIT_CARGO_SHIP":"UNIT_CARAVAN",origin->plot())) return "CL7 trade unit creation failed";
    } else if(test=="city_annex" || test=="city_puppet" || test=="city_raze" || test=="city_liberate") {
        CvCity* target=NULL;
        for(int other=1;other<MAX_MAJOR_CIVS && !target;++other) if(GET_PLAYER((PlayerTypes)other).isAlive() && !GET_TEAM(p.getTeam()).isAtWar(GET_PLAYER((PlayerTypes)other).getTeam())) {
            int i=0; for(CvCity* city=GET_PLAYER((PlayerTypes)other).firstCity(&i);city;city=GET_PLAYER((PlayerTypes)other).nextCity(&i))
                if(!city->isCapital() && !city->IsOriginalCapital()) { target=city; break; }
        }
        if(!target || !p.acquireCity(target,true,false,false)) return "CL7 lab cannot acquire a noncapital copy city";
    } else if(test=="trade_mission" || test=="minor_gift_unit" || test=="minor_gift_gold" || test=="minor_bully_gold" || test=="minor_bully_unit") {
        CvCity* minor=cl7LabMinor(p); if(!minor) return "CL7 lab requires a living peaceful minor";
        if(test=="trade_mission") cl7LabUnit(p,"UNIT_MERCHANT",minor->plot());
        else if(test=="minor_gift_unit") cl7LabUnit(p,"UNIT_WARRIOR",capital->plot());
        else if(test=="minor_gift_gold") p.GetTreasury()->SetGold(100000);
        else {
            for(int i=1;i<RING_PLOTS[2];++i) {
                CvPlot* plot=iterateRingPlots(minor->plot(),i);
                if(plot && !plot->isWater() && !plot->isMountain() && !plot->isCity()) cl7LabUnit(p,"UNIT_MODERN_ARMOR",plot);
            }
            Cl7LabPlayer::updateMight(p);
        }
    } else if(test=="espionage") {
        p.GetEspionage()->CreateSpy();
        for(int other=1;other<MAX_MAJOR_CIVS;++other) if(GET_PLAYER((PlayerTypes)other).isAlive() && GET_PLAYER((PlayerTypes)other).getCapitalCity()) {
            bool initialized=game.isFinalInitialized(); game.setFinalInitialized(false);
            GET_TEAM(p.getTeam()).meet(GET_PLAYER((PlayerTypes)other).getTeam(),false); game.setFinalInitialized(initialized);
            GET_PLAYER((PlayerTypes)other).getCapitalCity()->plot()->setRevealed(p.getTeam(),true);
        }
    } else if(test!="tile_purchase" && test!="culture_bomb") return "unknown CL7 lab case";
    p.GetNotifications()->Update(); game.updateTestEndTurn(); return NULL;
}
