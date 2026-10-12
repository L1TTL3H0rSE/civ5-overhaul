// Host-owned player commands linked into the open DLL; VP sources stay unchanged.
#include "CvCityCitizens.h"
#include "CvMinorCivAI.h"
#include "CvTraitClasses.h"

static MissionTypes cl7Mission(const std::string& type) {
    return type=="great_work"?CvTypes::getMISSION_GREAT_WORK():type=="golden_age"?CvTypes::getMISSION_GOLDEN_AGE():
        type=="discover"?CvTypes::getMISSION_DISCOVER():type=="hurry"?CvTypes::getMISSION_HURRY():
        type=="culture_bomb"?CvTypes::getMISSION_CULTURE_BOMB():type=="trade_mission"?CvTypes::getMISSION_TRADE():
        type=="religion_spread"?CvTypes::getMISSION_SPREAD_RELIGION():type=="religion_remove"?CvTypes::getMISSION_REMOVE_HERESY():NO_MISSION;
}
static bool cl7KnownCity(const CvPlayer& p, CvCity* city) {
    return city && city->plot()->isRevealed(p.getTeam());
}
extern "C" __declspec(dllexport) const char* Civ5CL7Command(int player,int entity,const char* command,int x,int y,const char* symbol,int execute) {
    if(!command || !symbol || player<0 || player>=MAX_PLAYERS || (execute!=0 && execute!=1)) return "invalid CL7 envelope";
    CvGame& game=GC.getGame(); CvPlayer& p=GET_PLAYER((PlayerTypes)player);
    if(!game.isFinalInitialized() || game.getActivePlayer()!=player || !p.isHuman() || !p.isTurnActive()) return "CL7 requires active human control";
    std::string type(command); CvDllNetMessageHandler net;
    MissionTypes mission=cl7Mission(type);
    if(mission!=NO_MISSION || type=="trade_route" || type=="trade_home") {
        CvUnit* unit=p.getUnit(entity);
        if(!unit || unit->isDelayedDeath() || unit->IsBusy() || unit->getMoves()<=0) return "owned ready mission unit required";
        int data1=-1,data2=-1;
        if(type=="trade_route" || type=="trade_home") {
            if(x<0 || y<0 || x>=GC.getMap().getGridWidth() || y>=GC.getMap().getGridHeight()) return "trade destination outside map";
            CvPlot* target=GC.getMap().plot(x,y);
            if(!target || !cl7KnownCity(p,target->getPlotCity())) return "trade destination must be a known city";
            if(type=="trade_route") {
                const char* routes[]={"INTERNATIONAL","FOOD","PRODUCTION","WONDER_RESOURCE","INTERNAL_GOLD"};
                for(int i=0;i<NUM_TRADE_CONNECTION_TYPES;++i) if(i<int(sizeof(routes)/sizeof(*routes)) && !strcmp(symbol,routes[i])) data2=i;
                if(data2<0 || !unit->canMakeTradeRouteAt(unit->plot(),x,y,(TradeConnectionType)data2)) return "native trade route target/type refused";
                mission=CvTypes::getMISSION_ESTABLISH_TRADE_ROUTE(); data1=target->GetPlotIndex();
            } else {
                if(strcmp(symbol,"-") || !unit->canChangeTradeUnitHomeCityAt(unit->plot(),x,y)) return "native trade home refused";
                mission=CvTypes::getMISSION_CHANGE_TRADE_UNIT_HOME_CITY(); data1=x; data2=y;
            }
        } else if(x!=-1 || y!=-1 || strcmp(symbol,"-")) return "current-plot mission requires empty arguments";
        if(!unit->CanStartMission(mission,data1,data2)) return "native CanStartMission refuses action";
        if(execute) net.ResponsePushMission((PlayerTypes)player,entity,mission,data1,data2,0,false);
    } else if(type=="city_purchase") {
        CvCity* city=p.getCity(entity);
        if(!city || x<0 || x>1 || (y!=YIELD_GOLD && y!=YIELD_FAITH)) return "invalid owned purchase city/order/yield";
        int id=GC.getInfoTypeForString(symbol,true);
        if(id<0 || (x==0 ? id>=GC.getNumUnitInfos() || !cl5Symbol(GC.getUnitInfo((UnitTypes)id),symbol)
            : id>=GC.getNumBuildingInfos() || !cl5Symbol(GC.getBuildingInfo((BuildingTypes)id),symbol))) return "unknown purchase symbol";
        UnitTypes unit=x==0?(UnitTypes)id:NO_UNIT; BuildingTypes building=x==1?(BuildingTypes)id:NO_BUILDING;
        if(!city->IsCanPurchase(true,true,unit,building,NO_PROJECT,(YieldTypes)y)) return "native IsCanPurchase refuses cost, capacity or prerequisites";
        if(execute) net.ResponseCityPurchase((PlayerTypes)player,entity,unit,building,NO_PROJECT,y);
    } else if(type=="tile_purchase") {
        if(x<0 || y<0 || x>=GC.getMap().getGridWidth() || y>=GC.getMap().getGridHeight()) return "purchase plot outside map";
        CvCity* city=p.getCity(entity); CvPlot* plot=GC.getMap().plot(x,y);
        if(!city || !plot || strcmp(symbol,"-") || !plot->isRevealed(p.getTeam()) || !city->CanBuyPlot(x,y)) return "native CanBuyPlot refuses owned city/plot/cost";
        if(execute) net.ResponseCityBuyPlot((PlayerTypes)player,entity,x,y);
    } else if(type=="city_focus" || type=="city_avoid_growth" || type=="specialist_add" || type=="specialist_remove" || type=="specialist_auto" || type=="worked_tile") {
        CvCity* city=p.getCity(entity);
        if(!city || city->IsPuppet() || y!=-1) return "owned non-puppet city and valid management tuple required";
        CvCityCitizens* citizens=city->GetCityCitizens();
        if(type=="city_focus") {
            if(x<NO_CITY_AI_FOCUS_TYPE || x>=NUM_CITY_AI_FOCUS_TYPES || strcmp(symbol,"-") || citizens->GetFocusType()==x) return "invalid or unchanged city focus";
            if(execute) net.ResponseSetCityAIFocus((PlayerTypes)player,entity,(CityAIFocusTypes)x);
        } else if(type=="city_avoid_growth" || type=="specialist_auto") {
            if(x<0 || x>1 || strcmp(symbol,"-") || (type=="city_avoid_growth"?citizens->IsForcedAvoidGrowth()==(x!=0):citizens->IsNoAutoAssignSpecialists()==(x==0))) return "invalid or unchanged city management boolean";
            if(execute) {
                if(type=="city_avoid_growth") net.ResponseSetCityAvoidGrowth((PlayerTypes)player,entity,x!=0);
                else net.ResponseCityDoTask((PlayerTypes)player,entity,TASK_NO_AUTO_ASSIGN_SPECIALISTS,-1,-1,x==0,false,false,false);
            }
        } else if(type=="worked_tile") {
            if(x<0 || x>=city->GetNumWorkablePlots() || strcmp(symbol,"-")) return "invalid city plot index";
            CvPlot* plot=citizens->GetCityPlotFromIndex(x);
            if(!plot || (x!=0 && (!citizens->IsCanWork(plot) || plot->getOwner()!=player))) return "native citizen cannot work plot";
            if(execute) net.ResponseCityDoTask((PlayerTypes)player,entity,TASK_CHANGE_WORKING_PLOT,x,-1,false,false,false,false);
        } else {
            int id=GC.getInfoTypeForString(symbol,true);
            if(x!=-1 || id<0 || id>=GC.getNumBuildingInfos() || !cl5Symbol(GC.getBuildingInfo((BuildingTypes)id),symbol) || city->GetCityBuildings()->GetNumBuilding((BuildingTypes)id)<=0) return "specialist building absent";
            if(type=="specialist_add" ? !citizens->IsCanAddSpecialistToBuilding((BuildingTypes)id) : citizens->GetNumSpecialistsInBuilding((BuildingTypes)id)<=0) return "native specialist capacity/count refuses operation";
            if(execute) net.ResponseCityDoTask((PlayerTypes)player,entity,type=="specialist_add"?TASK_ADD_SPECIALIST:TASK_REMOVE_SPECIALIST,-1,id,false,false,false,false);
        }
    } else if(type=="city_annex" || type=="city_puppet" || type=="city_raze" || type=="city_liberate") {
        CvCity* city=p.getCity(entity);
        if(!city || y!=-1 || strcmp(symbol,"-")) return "invalid owned capture city/tuple";
        std::vector<int> capture=city->getCaptureDataInt();
        bool pending=city->IsIgnoreCityForHappiness() && capture.size()==5 && capture[0]==entity;
        if(type=="city_liberate") {
            if(!pending || x<0 || x>=MAX_PLAYERS || x==player || p.GetPlayerToLiberate(city)!=x || !p.CanLiberatePlayerCity((PlayerTypes)x)) return "native capture liberation target refused";
            if(execute) net.ResponseLiberatePlayer((PlayerTypes)player,(PlayerTypes)x,entity);
        } else {
            if(x!=-1) return "capture choice requires empty arguments";
            if(type=="city_annex" && ((!pending && !city->IsPuppet()) || p.GetPlayerTraits()->IsNoAnnexing())) return "native annex conditions refused";
            if(type=="city_puppet" && (!pending || city->IsPuppet())) return "city has no pending puppet choice";
            if(type=="city_raze" && (city->IsRazing() || !p.canRaze(city))) return "native canRaze refuses city";
            if(execute) net.ResponseCityDoTask((PlayerTypes)player,entity,type=="city_annex"?TASK_ANNEX_PUPPET:type=="city_puppet"?TASK_CREATE_PUPPET:TASK_RAZE,-1,-1,false,false,false,false);
        }
    } else if(type=="minor_bully_gold" || type=="minor_bully_unit" || type=="minor_gift_gold" || type=="minor_gift_unit") {
        if(x<0 || x>=MAX_PLAYERS || !GET_PLAYER((PlayerTypes)x).isMinorCiv() || !GET_PLAYER((PlayerTypes)x).isAlive() || !GET_TEAM(p.getTeam()).isHasMet(GET_PLAYER((PlayerTypes)x).getTeam()) || GET_TEAM(p.getTeam()).isAtWar(GET_PLAYER((PlayerTypes)x).getTeam())) return "living met peaceful city-state required";
        CvMinorCivAI* minor=GET_PLAYER((PlayerTypes)x).GetMinorCivAI();
        if(type=="minor_gift_unit") {
            CvUnit* unit=p.getUnit(entity);
            if(!unit || y!=-1 || strcmp(symbol,"-") || unit->isDelayedDeath() || unit->IsBusy() || !unit->CanDistanceGift((PlayerTypes)x)) return "native distance gift refuses unit";
            if(execute) net.ResponseGiftUnit((PlayerTypes)player,(PlayerTypes)x,entity);
        } else if(type=="minor_gift_gold") {
            if(entity!=-1 || y<=0 || strcmp(symbol,"-") || p.GetTreasury()->GetGold()<y) return "gold gift requires positive affordable amount";
            if(execute) net.ResponseMinorCivGiftGold((PlayerTypes)player,(PlayerTypes)x,y);
        } else if(type=="minor_bully_gold") {
            if(entity!=-1 || strcmp(symbol,"-") || y!=minor->GetBullyGoldAmount((PlayerTypes)player) || !minor->CanMajorBullyGold((PlayerTypes)player)) return "native gold tribute amount/eligibility refused";
            if(execute) net.ResponseMinorCivBullyGold((PlayerTypes)player,(PlayerTypes)x,y);
        } else {
            int id=GC.getInfoTypeForString(symbol,true);
            UnitTypes expected=(UnitTypes)GET_PLAYER((PlayerTypes)x).getCivilizationInfo().getCivilizationUnits(minor->GetBullyUnit());
            if(entity!=-1 || y!=-1 || id<0 || id!=expected || !cl5Symbol(GC.getUnitInfo((UnitTypes)id),symbol) || !minor->CanMajorBullyUnit((PlayerTypes)player)) return "native unit tribute type/eligibility refused";
            if(execute) net.ResponseMinorCivBullyUnit((PlayerTypes)player,(PlayerTypes)x,(UnitTypes)id);
        }
    } else if(type=="spy_move" || type=="spy_recall") {
        CvPlayerEspionage* espionage=p.GetEspionage();
        if(entity<0 || entity>=espionage->GetNumSpies()) return "spy index absent";
        CvEspionageSpy* spy=espionage->GetSpyByID(entity);
        if(spy->GetSpyState()==SPY_STATE_DEAD || spy->GetSpyState()==SPY_STATE_TERMINATED) return "spy dead or terminated";
        if(type=="spy_recall") {
            if(x!=-1 || y!=-1 || strcmp(symbol,"-") || !espionage->IsSpyInCity(entity) || !espionage->CanMoveSpyTo(NULL,entity,false)) return "native spy recall refused";
            if(execute) net.ResponseMoveSpy((PlayerTypes)player,entity,-1,-1,false);
        } else {
            bool diplomat=strcmp(symbol,"DIPLOMAT")==0;
            if(x<0 || x>=MAX_PLAYERS || y<0 || (!diplomat && strcmp(symbol,"SPY"))) return "invalid spy destination/mode";
            CvCity* city=GET_PLAYER((PlayerTypes)x).getCity(y);
            if(!cl7KnownCity(p,city) || !espionage->CanMoveSpyTo(city,entity,diplomat)) return "native spy placement refused";
            if(execute) net.ResponseMoveSpy((PlayerTypes)player,entity,x,y,diplomat);
        }
    } else return "unknown CL7 command";
    return NULL;
}

struct Cl7Candidates {
    int player; std::ostringstream out;
    Cl7Candidates(int p):player(p) {}
    void add(const char* type,int entity=-1,int x=-1,int y=-1,const char* symbol="-") {
        if(!Civ5CL7Command(player,entity,type,x,y,symbol,0)) out << type << ' ' << entity << ' ' << x << ' ' << y << ' ' << symbol << '\n';
    }
};
extern "C" __declspec(dllexport) const char* Civ5CL7CandidateTuples(int player) {
    static std::string result;
    if(player<0 || player>=MAX_PLAYERS || GC.getGame().getActivePlayer()!=player) return NULL;
    CvPlayer& p=GET_PLAYER((PlayerTypes)player); Cl7Candidates rows(player); int it=0;
    const char* missions[]={"great_work","golden_age","discover","hurry","culture_bomb","trade_mission","religion_spread","religion_remove"};
    const char* routes[]={"INTERNATIONAL","FOOD","PRODUCTION","WONDER_RESOURCE","INTERNAL_GOLD"};
    for(CvUnit* u=p.firstUnit(&it);u;u=p.nextUnit(&it)) {
        for(size_t m=0;m<sizeof(missions)/sizeof(*missions);++m) rows.add(missions[m],u->GetID());
        if(u->isTrade()) for(int target=0;target<MAX_PLAYERS;++target) {
            int ci=0; for(CvCity* c=GET_PLAYER((PlayerTypes)target).firstCity(&ci);c;c=GET_PLAYER((PlayerTypes)target).nextCity(&ci)) if(cl7KnownCity(p,c)) {
                rows.add("trade_home",u->GetID(),c->getX(),c->getY());
                for(size_t r=0;r<sizeof(routes)/sizeof(*routes);++r) rows.add("trade_route",u->GetID(),c->getX(),c->getY(),routes[r]);
            }
        }
    }
    it=0;
    for(CvCity* c=p.firstCity(&it);c;c=p.nextCity(&it)) {
        int id=c->GetID();
        for(int yield=0;yield<2;++yield) {
            int currency=yield?YIELD_FAITH:YIELD_GOLD;
            for(int u=0;u<GC.getNumUnitInfos();++u) if(GC.getUnitInfo((UnitTypes)u)) rows.add("city_purchase",id,0,currency,GC.getUnitInfo((UnitTypes)u)->GetType());
            for(int b=0;b<GC.getNumBuildingInfos();++b) if(GC.getBuildingInfo((BuildingTypes)b)) rows.add("city_purchase",id,1,currency,GC.getBuildingInfo((BuildingTypes)b)->GetType());
        }
        for(int f=NO_CITY_AI_FOCUS_TYPE;f<NUM_CITY_AI_FOCUS_TYPES;++f) rows.add("city_focus",id,f);
        for(int b=0;b<2;++b) { rows.add("city_avoid_growth",id,b); rows.add("specialist_auto",id,b); }
        for(int b=0;b<GC.getNumBuildingInfos();++b) if(c->GetCityBuildings()->GetNumBuilding((BuildingTypes)b)>0) {
            rows.add("specialist_add",id,-1,-1,GC.getBuildingInfo((BuildingTypes)b)->GetType());
            rows.add("specialist_remove",id,-1,-1,GC.getBuildingInfo((BuildingTypes)b)->GetType());
        }
        for(int i=0;i<c->GetNumWorkablePlots();++i) {
            rows.add("worked_tile",id,i);
            CvPlot* plot=c->GetCityCitizens()->GetCityPlotFromIndex(i);
            if(plot) rows.add("tile_purchase",id,plot->getX(),plot->getY());
        }
        rows.add("city_annex",id); rows.add("city_puppet",id); rows.add("city_raze",id);
        rows.add("city_liberate",id,p.GetPlayerToLiberate(c));
    }
    for(int target=0;target<MAX_PLAYERS;++target) if(GET_PLAYER((PlayerTypes)target).isAlive()) {
        if(GET_PLAYER((PlayerTypes)target).isMinorCiv()) {
            CvMinorCivAI* minor=GET_PLAYER((PlayerTypes)target).GetMinorCivAI();
            rows.add("minor_gift_gold",-1,target,1); rows.add("minor_gift_gold",-1,target,100);
            rows.add("minor_bully_gold",-1,target,minor->GetBullyGoldAmount((PlayerTypes)player));
            int id=GET_PLAYER((PlayerTypes)target).getCivilizationInfo().getCivilizationUnits(minor->GetBullyUnit());
            if(id>=0 && id<GC.getNumUnitInfos() && GC.getUnitInfo((UnitTypes)id)) rows.add("minor_bully_unit",-1,target,-1,GC.getUnitInfo((UnitTypes)id)->GetType());
            it=0; for(CvUnit* u=p.firstUnit(&it);u;u=p.nextUnit(&it)) rows.add("minor_gift_unit",u->GetID(),target);
        }
        for(int spy=0;spy<p.GetEspionage()->GetNumSpies();++spy) {
            int ci=0; for(CvCity* c=GET_PLAYER((PlayerTypes)target).firstCity(&ci);c;c=GET_PLAYER((PlayerTypes)target).nextCity(&ci)) if(cl7KnownCity(p,c)) {
                rows.add("spy_move",spy,target,c->GetID(),"SPY"); rows.add("spy_move",spy,target,c->GetID(),"DIPLOMAT");
            }
        }
    }
    for(int spy=0;spy<p.GetEspionage()->GetNumSpies();++spy) rows.add("spy_recall",spy);
    result=rows.out.str(); return result.c_str();
}
