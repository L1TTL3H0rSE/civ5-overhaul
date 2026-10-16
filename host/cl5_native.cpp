// Host-owned thunks linked into the open DLL. Preflight never changes gameplay.
#include "CvGameCoreDLLPCH.h"
#include "CvDllNetMessageHandler.h"
#include "CvNotifications.h"
#include "CvTechClasses.h"
#include "CvEspionageClasses.h"
#include "CvPolicyClasses.h"
#include "CvReligionClasses.h"
#include "CvBeliefClasses.h"
#include "CvVotingClasses.h"
#include "CvCultureClasses.h"
#include "CvTypes.h"
#include "CvTradeClasses.h"
#include <sstream>

struct Cl5NetDispatch {
    bool previous;
    Cl5NetDispatch():previous(CvUnit::dispatchingNetMessage()) { CvUnit::dispatchingNetMessage(true); }
    ~Cl5NetDispatch() { CvUnit::dispatchingNetMessage(previous); }
};

extern "C" __declspec(dllexport) void Civ5CL5AutoMoves(int player) {
    if(player>=0 && player<MAX_PLAYERS) GET_PLAYER((PlayerTypes)player).setAutoMoves(true);
}

static bool cl5Integers(const char* text, std::vector<int>& values) {
    std::istringstream in(text); int n; char separator;
    while (in >> n) {
        values.push_back(n);
        if (in.eof()) return true;
        if (!(in >> separator) || separator != ':' || values.size() >= 8) return false;
    }
    return false;
}
static bool cl5Notification(CvNotifications* notifications, int id) {
    for (int i = 0; i < notifications->GetNumNotifications(); ++i)
        if (notifications->GetNotificationID(i) == id && !notifications->IsNotificationDismissed(i)) return true;
    return false;
}
template<class T> static bool cl5Symbol(T* entry, const char* symbol) {
    return entry && strcmp(entry->GetType(), symbol) == 0;
}
static bool cl5Belief(const std::vector<BeliefTypes>& values,int belief) {
    return std::find(values.begin(),values.end(),(BeliefTypes)belief)!=values.end();
}

extern "C" __declspec(dllexport) const char* Civ5CL5Command(int player, int entity, const char* command,
    int x, int y, const char* symbol, int execute) {
    if (!command || !symbol || player < 0 || player >= MAX_PLAYERS || (execute != 0 && execute != 1)) return "invalid CL5 command envelope";
    CvGame& game = GC.getGame(); CvPlayer& p = GET_PLAYER((PlayerTypes)player);
    if (!game.isFinalInitialized() || game.getActivePlayer() != player || !p.isHuman() || !p.isTurnActive()) return "CL5 command requires active human control";
    std::string type(command);
    CvDllNetMessageHandler net;
    int id = strcmp(symbol, "-") && !strchr(symbol, ':') ? GC.getInfoTypeForString(symbol, true) : -1;
    if (type == "notification_activate" || type == "notification_dismiss") {
        CvNotifications* n = p.GetNotifications();
        if (entity != -1 || x < 0 || y != -1 || strcmp(symbol,"-") || !n || !cl5Notification(n,x)) return "notification lookup ID absent or dismissed";
        if (type == "notification_dismiss" && !n->MayUserDismiss(x)) return "native MayUserDismiss refuses mandatory notification";
        if (execute) { if (type == "notification_activate") n->Activate(x); else n->Dismiss(x,true); }
    } else if(type=="great_person_choice" || type=="faith_great_person_choice") {
        bool faith=type=="faith_great_person_choice";
        CvUnitEntry* unit=id>=0 && id<GC.getNumUnitInfos()?GC.getUnitInfo((UnitTypes)id):NULL;
        if(entity!=-1 || x!=-1 || y!=-1 || !cl5Symbol(unit,symbol)
            || unit->GetSpecialUnitType()!=GC.getInfoTypeForString("SPECIALUNIT_PEOPLE")
            || (faith?p.GetNumFaithGreatPeople():p.GetNumFreeGreatPeople())<=0
            || !p.canTrainUnit((UnitTypes)id,true,true,true,false)) return "great-person choice counter, unit or native eligibility refused";
        // GetGreatPersonSpawnCity may populate city rank caches. Its capital fallback
        // proves a spawn city exists without invoking that state-writing query in preflight.
        if(!p.getCapitalCity() || p.getCapitalCity()->getOwner()!=player) return "great-person choice has no owned spawn capital";
        if(unit->IsFoundReligion() && (!p.GetReligions()->HasCreatedPantheon()
            || (faith && !p.GetReligions()->HasCreatedReligion() && game.GetGameReligions()->GetNumReligionsStillToFound()==0)))
            return "prophet choice religion prerequisites absent";
        if(faith) {
            const char* units[]={"UNIT_MERCHANT","UNIT_SCIENTIST","UNIT_WRITER","UNIT_ARTIST","UNIT_MUSICIAN","UNIT_GREAT_GENERAL","UNIT_GREAT_ADMIRAL","UNIT_ENGINEER"};
            const char* branches[]={"POLICY_BRANCH_COMMERCE","POLICY_BRANCH_RATIONALISM","POLICY_BRANCH_AESTHETICS","POLICY_BRANCH_AESTHETICS","POLICY_BRANCH_AESTHETICS","POLICY_BRANCH_HONOR","POLICY_BRANCH_EXPLORATION","POLICY_BRANCH_TRADITION"};
            for(unsigned i=0;i<sizeof units/sizeof *units;++i) if(!strcmp(symbol,units[i])) {
                int branch=GC.getInfoTypeForString(branches[i],true);
                if(branch<0 || !p.GetPlayerPolicies()->IsPolicyBranchFinished((PolicyBranchTypes)branch))
                    return "faith great-person source policy prerequisite absent";
            }
        }
        if(execute) {
            int beforeUnits=p.getNumUnits(),beforeRewards=faith?p.GetNumFaithGreatPeople():p.GetNumFreeGreatPeople();
            if(faith) net.ResponseFaithGreatPersonChoice((PlayerTypes)player,(UnitTypes)id);
            else net.ResponseGreatPersonChoice((PlayerTypes)player,(UnitTypes)id);
            if(p.getNumUnits()!=beforeUnits+1 || (faith?p.GetNumFaithGreatPeople():p.GetNumFreeGreatPeople())!=beforeRewards-1)
                return "great-person response did not spawn one unit and consume one reward";
        }
    } else if (type == "research_choice") {
        if (entity < 0 || entity > 1 || x < 0 || y < -1 || y >= MAX_MAJOR_CIVS || (x > 0 && y != -1)) return "invalid research discover/steal/shift tuple";
        bool clear = strcmp(symbol,"NO_TECH") == 0;
        if (clear && (x || y != -1)) return "NO_TECH is only a research queue clear";
        if (!clear && (id < 0 || id >= GC.getNumTechInfos() || !cl5Symbol(GC.getTechInfo((TechTypes)id),symbol))) return "unknown research technology";
        if (x > 0) {
            if (x != p.GetNumFreeTechs() || !p.GetPlayerTechs()->CanResearchForFree((TechTypes)id)) return "free research requires exact pending count and CanResearchForFree";
        } else if (y >= 0) {
            if (y == player || !GET_PLAYER((PlayerTypes)y).isAlive() || p.GetEspionage()->GetNumTechsToSteal((PlayerTypes)y) <= 0
                || !p.GetPlayerTechs()->CanResearch((TechTypes)id)
                || !GET_TEAM(GET_PLAYER((PlayerTypes)y).getTeam()).GetTeamTechs()->HasTech((TechTypes)id)) return "stolen research requires pending victim and native stealable technology";
            const std::vector<TechTypes>& stealable = p.GetEspionage()->m_aaPlayerStealableTechList[y];
            if (std::find(stealable.begin(),stealable.end(),(TechTypes)id)==stealable.end()) return "technology absent from native stealable list";
        } else if (!clear && !p.GetPlayerTechs()->CanEverResearch((TechTypes)id)) return "native CanEverResearch refuses technology";
        if (execute) {
            net.ResponseResearch((PlayerTypes)player,(TechTypes)id,x,(PlayerTypes)y,entity!=0);
            // Awarding a sailing/range technology must invalidate the native per-turn route cache.
            if(x>0 || y>=0) game.GetGameTrade()->InvalidateTradePathTeamCache(p.getTeam());
        }
    } else if (type == "production_push" || type == "production_pop" || type == "production_swap") {
        CvCity* city = p.getCity(entity);
        if (!city || city->getOwner()!=player) return "production city missing or foreign";
        if (type == "production_push") {
            if (x < ORDER_TRAIN || x > ORDER_MAINTAIN || y < 0 || y > 7 || id < 0) return "invalid production order/flags/symbol";
            bool allowed = x==ORDER_TRAIN ? id<GC.getNumUnitInfos() && cl5Symbol(GC.getUnitInfo((UnitTypes)id),symbol) && city->canTrain((UnitTypes)id)
                : x==ORDER_CONSTRUCT ? id<GC.getNumBuildingInfos() && cl5Symbol(GC.getBuildingInfo((BuildingTypes)id),symbol) && city->canConstruct((BuildingTypes)id)
                : x==ORDER_CREATE ? id<GC.getNumProjectInfos() && cl5Symbol(GC.getProjectInfo((ProjectTypes)id),symbol) && city->canCreate((ProjectTypes)id)
                : id<GC.getNumProcessInfos() && cl5Symbol(GC.getProcessInfo((ProcessTypes)id),symbol) && city->canMaintain((ProcessTypes)id);
            if (!allowed) return "native production applicability refuses order";
            if (execute) net.ResponseCityPushOrder((PlayerTypes)player,entity,(OrderTypes)x,id,(y&1)!=0,(y&2)!=0,(y&4)!=0);
        } else {
            if (x<0 || y!=-1 || strcmp(symbol,"-") || !city->getOrderFromQueue(x)
                || (type=="production_swap" && !city->getOrderFromQueue(x+1))) return "production queue index absent";
            if (execute) { if(type=="production_pop") net.ResponseCityPopOrder((PlayerTypes)player,entity,x); else net.ResponseCitySwapOrder((PlayerTypes)player,entity,x); }
        }
    } else if (type == "automate" || type == "automation_stop" || type == "mission_cancel" || type == "mission_cancel_all") {
        CvUnit* unit = p.getUnit(entity);
        if (!unit || unit->isDelayedDeath() || unit->IsBusy() || x!=-1 || y!=-1) return "unit absent, busy or invalid automation tuple";
        CommandTypes cmd = type=="automate" ? COMMAND_AUTOMATE : type=="automation_stop" ? COMMAND_STOP_AUTOMATION : type=="mission_cancel" ? COMMAND_CANCEL : COMMAND_CANCEL_ALL;
        if (type=="automate" ? (strcmp(symbol,"AUTOMATE_BUILD") && strcmp(symbol,"AUTOMATE_EXPLORE")) : strcmp(symbol,"-")) return "unsupported automation/queue command symbol";
        if (!unit->canDoCommand(cmd,id,-1,false)) return "native CanDoCommand refuses automation/queue command";
        if (execute) net.ResponseDoCommand((PlayerTypes)player,entity,cmd,id,-1,false);
    } else if(type=="build_append" || type=="skip_append") {
        CvUnit* unit=p.getUnit(entity);
        if(!unit || unit->isDelayedDeath() || unit->IsBusy() || x!=-1 || y!=-1) return "invalid appended mission unit/tuple";
        MissionTypes mission=type=="build_append"?CvTypes::getMISSION_BUILD():CvTypes::getMISSION_SKIP();
        if(type=="build_append" ? id<0 || id>=GC.getNumBuildInfos() || !cl5Symbol(GC.getBuildInfo((BuildTypes)id),symbol) : strcmp(symbol,"-")) return "invalid appended mission symbol";
        if(!unit->CanStartMission(mission,id,-1)) return "native CanStartMission refuses appended mission at current plot";
        if(execute) net.ResponsePushMission((PlayerTypes)player,entity,mission,id,-1,0,true);
    } else if(type=="group_move_to") {
        CvUnit* unit=p.getUnit(entity); CvPlot* target=GC.getMap().plot(x,y);
        if(!MOD_LINKED_MOVEMENT || !unit || !target || unit->IsBusy() || unit->IsCivilianUnit() || strcmp(symbol,"-") || !unit->ReadyToSelect()
            || !target->isVisible(p.getTeam()) || !unit->CanStartMission(CvTypes::getMISSION_MOVE_TO(),x,y)) return "native group movement identity/applicability refused";
        // Native formation fallback examines two rings; qualify only fully visible destinations.
        for(int i=0;i<RING_PLOTS[2];++i) { CvPlot* plot=iterateRingPlots(target,i); if(!plot || !plot->isVisible(p.getTeam())) return "group movement fallback contains an absent or unseen plot"; }
        if(execute) { Cl5NetDispatch dispatch; unit->DoGroupMovement(target); }
    } else if (type == "unit_link" || type == "unit_unlink") {
        CvUnit* unit=p.getUnit(entity);
        if (!unit || unit->isDelayedDeath() || unit->IsBusy() || x!=-1 || y!=-1 || strcmp(symbol,"-")) return "invalid linked-unit identity/tuple";
        if (type=="unit_link" ? !unit->CanLinkUnits() : !unit->IsLinked()) return "native linked-unit applicability refused";
        if (execute) { Cl5NetDispatch dispatch; if(type=="unit_link") unit->LinkUnits(); else unit->UnlinkUnits(); }
    } else if (type == "end_ready_units") {
        if (entity!=-1 || x<0 || x>1 || y!=-1 || strcmp(symbol,"-")) return "invalid EndTurnsForReadyUnits linked-only flag";
        bool found=false; int it=0;
        for(CvUnit* unit=p.firstUnit(&it);unit;unit=p.nextUnit(&it))
            found |= x ? MOD_LINKED_MOVEMENT && unit->IsLinked() && !unit->IsLinkedLeader()
                : unit->ReadyToMove() && !unit->isDelayedDeath() && !unit->TurnProcessed();
        if(!found) return "no native units eligible for EndTurnsForReadyUnits";
        if(execute) { Cl5NetDispatch dispatch; p.EndTurnsForReadyUnits(true,x!=0); }
    } else if (type == "unit_cycle") {
        if(entity!=-1 || x<0 || x>1 || y<0 || y>1 || strcmp(symbol,"-")) return "invalid unit-cycle forward/workers tuple";
        if(!p.getNumUnits()) return "no units to cycle";
        if(execute) game.cycleUnits(true,x!=0,y!=0);
    } else if (type == "ideology_choice") {
        if (entity!=-1 || x!=-1 || y!=-1 || id<0 || id>=GC.getNumPolicyBranchInfos()
            || !cl5Symbol(GC.getPolicyBranchInfo((PolicyBranchTypes)id),symbol)
            || !GC.getPolicyBranchInfo((PolicyBranchTypes)id)->IsPurchaseByLevel()
            || p.GetPlayerPolicies()->GetLateGamePolicyTree()!=NO_POLICY_BRANCH_TYPE
            || p.GetEndTurnBlockingType()!=ENDTURN_BLOCKING_CHOOSE_IDEOLOGY
            || !p.GetPlayerPolicies()->CanAdoptIdeology((PolicyBranchTypes)id)) return "native ideology choice not pending or disallowed";
        if(execute) net.ResponseIdeologyChoice((PlayerTypes)player,(PolicyBranchTypes)id);
    } else if (type == "ideology_switch") {
        PolicyBranchTypes preferred=p.GetCulture()->GetPublicOpinionPreferredIdeology();
        if(entity!=-1 || x!=-1 || y!=-1 || strcmp(symbol,"-") || preferred==NO_POLICY_BRANCH_TYPE
            || p.GetPlayerPolicies()->GetLateGamePolicyTree()==NO_POLICY_BRANCH_TYPE || preferred==p.GetPlayerPolicies()->GetLateGamePolicyTree()
            || p.IsAnarchy() || p.GetCulture()->GetPublicOpinionUnhappiness()<=0) return "native ideology switch prerequisites absent";
        if(execute) net.ResponseChangeIdeology((PlayerTypes)player);
    } else if (type == "pantheon" || type == "reformation") {
        CvGameReligions* religions=game.GetGameReligions();
        if(entity!=-1 || x!=-1 || y!=-1 || id<0 || id>=GC.GetGameBeliefs()->GetNumBeliefs()
            || !cl5Symbol(GC.GetGameBeliefs()->GetEntry(id),symbol)) return "invalid belief identity/tuple";
        if(type=="pantheon") {
            if(!GC.GetGameBeliefs()->GetEntry(id)->IsPantheonBelief() || religions->CanCreatePantheon((PlayerTypes)player,true)!=CvGameReligions::FOUNDING_OK
                || !religions->IsPantheonBeliefAvailable((BeliefTypes)id,(PlayerTypes)player)) return "native pantheon applicability refused";
        } else {
            std::vector<BeliefTypes> choices=religions->GetAvailableReformationBeliefs((PlayerTypes)player,p.GetReligions()->GetOwnedReligion());
            if(!p.GetReligions()->OwnsReligion() || religions->HasAddedReformationBelief((PlayerTypes)player)
                || !(p.IsReformation() || p.GetPlayerPolicies()->HasPolicyGrantingReformationBelief())
                || std::find(choices.begin(),choices.end(),(BeliefTypes)id)==choices.end()) return "native reformation applicability refused";
        }
        if(execute) net.ResponseFoundPantheon((PlayerTypes)player,(BeliefTypes)id);
    } else if (type == "religion_found" || type == "religion_enhance") {
        std::vector<int> beliefs;
        std::string tuple(symbol),customName; size_t nameAt=tuple.find('@');
        if(nameAt!=std::string::npos) {
            if(type!="religion_found") return "religion enhancement has no custom name";
            std::string hex=tuple.substr(nameAt+1); tuple.resize(nameAt);
            if(hex.empty() || hex.size()>254 || hex.size()%2) return "religion name must be 1..127 UTF-8 bytes encoded as hex";
            for(size_t i=0;i<hex.size();i+=2) {
                const char* digits="0123456789ABCDEF"; const char* high=strchr(digits,hex[i]); const char* low=strchr(digits,hex[i+1]);
                if(!high || !low) return "invalid religion name hex";
                int byte=int(high-digits)*16+int(low-digits);
                if(byte<32 || byte==127) return "religion name contains control bytes";
                customName+=char(byte);
            }
            if(!MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,customName.c_str(),(int)customName.size(),NULL,0)) return "religion name is not valid UTF-8";
        }
        const char* name=customName.empty()?NULL:customName.c_str();
        CvPlot* plot=GC.getMap().plot(x,y); CvCity* city=plot?plot->getPlotCity():NULL;
        if(!city || city->getOwner()!=player || entity<=RELIGION_PANTHEON || entity>=GC.getNumReligionInfos()
            || !p.GetReligions()->IsFoundingReligion() || !cl5Integers(tuple.c_str(),beliefs)
            || beliefs.size()!=(type=="religion_found"?4:2)) return "invalid pending religion/city/belief tuple";
        for(size_t i=0;i<beliefs.size();++i) if(beliefs[i]<-1 || beliefs[i]>=GC.GetGameBeliefs()->GetNumBeliefs()) return "belief ID outside loaded registry";
        CvGameReligions* religions=game.GetGameReligions();
        if(type=="religion_found") {
            if(!cl5Belief(religions->GetAvailableFounderBeliefs((PlayerTypes)player),beliefs[0])
                || !cl5Belief(religions->GetAvailableFollowerBeliefs((PlayerTypes)player),beliefs[1])
                || (p.GetReligions()->HasCreatedPantheon() ? beliefs[2]!=NO_BELIEF : !cl5Belief(religions->GetAvailablePantheonBeliefs((PlayerTypes)player),beliefs[2]))
                || (p.GetPlayerTraits()->IsBonusReligiousBelief() ? !cl5Belief(religions->GetAvailableBonusBeliefs((PlayerTypes)player),beliefs[3]) : beliefs[3]!=NO_BELIEF)) return "native founding belief slot/domain refuses tuple";
            for(size_t i=0;i<beliefs.size();++i) for(size_t j=0;j<i;++j) if(beliefs[i]>=0 && beliefs[i]==beliefs[j]) return "duplicate founding belief";
            if(religions->CanFoundReligion((PlayerTypes)player,(ReligionTypes)entity,name,(BeliefTypes)beliefs[0],(BeliefTypes)beliefs[1],(BeliefTypes)beliefs[2],(BeliefTypes)beliefs[3],city)!=CvGameReligions::FOUNDING_OK) return "native CanFoundReligion refuses tuple";
            if(execute) net.ResponseFoundReligion((PlayerTypes)player,(ReligionTypes)entity,name,(BeliefTypes)beliefs[0],(BeliefTypes)beliefs[1],(BeliefTypes)beliefs[2],(BeliefTypes)beliefs[3],x,y);
        } else {
            if(p.GetReligions()->GetOwnedReligion()!=entity || !cl5Belief(religions->GetAvailableFollowerBeliefs((PlayerTypes)player,(ReligionTypes)entity),beliefs[0])
                || !cl5Belief(religions->GetAvailableEnhancerBeliefs((PlayerTypes)player,(ReligionTypes)entity),beliefs[1]) || beliefs[0]==beliefs[1]) return "native enhancement belief slot/domain refuses tuple";
            if(religions->CanEnhanceReligion((PlayerTypes)player,(ReligionTypes)entity,(BeliefTypes)beliefs[0],(BeliefTypes)beliefs[1])!=CvGameReligions::FOUNDING_OK) return "native CanEnhanceReligion refuses tuple";
            if(execute) net.ResponseEnhanceReligion((PlayerTypes)player,(ReligionTypes)entity,NULL,(BeliefTypes)beliefs[0],(BeliefTypes)beliefs[1],x,y);
        }
    } else if(type=="city_event_choice") {
        CvCity* city=p.getCity(entity);
        if(!city || x<0 || x>=GC.getNumCityEventInfos() || y<0 || y>=GC.getNumCityEventChoiceInfos() || strcmp(symbol,"-")
            || !city->IsEventActive((CityEventTypes)x) || !city->IsCityEventChoiceValid((CityEventChoiceTypes)y,(CityEventTypes)x)) return "native city event/choice identity or applicability refused";
        if(execute) city->DoEventChoice((CityEventChoiceTypes)y,(CityEventTypes)x);
    } else if(type=="league_vote_enact" || type=="league_vote_repeal" || type=="league_vote_abstain") {
        CvLeague* league=game.GetGameLeagues()->GetLeague((LeagueTypes)entity);
        std::vector<int> tuple;
        if(!league || !league->IsMember((PlayerTypes)player) || !league->CanVote((PlayerTypes)player) || y<=0
            || y>league->GetRemainingVotesForMember((PlayerTypes)player)) return "native Congress vote budget/session refuses request";
        if(type=="league_vote_abstain") {
            if(x!=-1 || strcmp(symbol,"-")) return "invalid abstention tuple";
            if(execute) net.ResponseLeagueVoteAbstain((LeagueTypes)entity,(PlayerTypes)player,y);
        } else {
            if(!cl5Integers(symbol,tuple) || tuple.size()!=1) return "vote choice must be one integer";
            CvVoterDecision* decision=NULL;
            if(type=="league_vote_enact") { CvEnactProposal* proposal=league->GetEnactProposal(x); if(proposal) decision=proposal->GetVoterDecision(); }
            else { CvRepealProposal* proposal=league->GetRepealProposal(x); if(proposal) decision=proposal->GetRepealDecision(); }
            if(!decision) return "Congress proposal not present";
            std::vector<int> choices=league->GetChoicesForDecision(decision->GetType(),(PlayerTypes)player);
            if(std::find(choices.begin(),choices.end(),tuple[0])==choices.end()) return "native Congress vote choice absent";
            if(execute) { if(type=="league_vote_enact") net.ResponseLeagueVoteEnact((LeagueTypes)entity,x,(PlayerTypes)player,y,tuple[0]); else net.ResponseLeagueVoteRepeal((LeagueTypes)entity,x,(PlayerTypes)player,y,tuple[0]); }
        }
    } else return "unknown CL5 native command";
    return NULL;
}

extern "C" __declspec(dllexport) const char* Civ5CL5CandidateTuples(int player) {
    static std::string result; std::ostringstream out;
    CvPlayer& owner=GET_PLAYER((PlayerTypes)player);
    int iterator=0;
    for(CvCity* city=owner.firstCity(&iterator);city;city=owner.nextCity(&iterator))
        for(int e=0;e<GC.getNumCityEventInfos();++e) if(city->IsEventActive((CityEventTypes)e))
            for(int c=0;c<GC.getNumCityEventChoiceInfos();++c) if(city->IsCityEventChoiceValid((CityEventChoiceTypes)c,(CityEventTypes)e))
                out << "city_event_choice " << city->GetID() << ' ' << e << ' ' << c << " -\n";
    CvGameReligions* religions=GC.getGame().GetGameReligions();
    if(owner.GetReligions()->IsFoundingReligion() && owner.getCapitalCity()) {
        CvCity* city=owner.getCapitalCity();
        bool found=!owner.GetReligions()->OwnsReligion();
        ReligionTypes owned=owner.GetReligions()->GetOwnedReligion();
        std::vector<BeliefTypes> first=found?religions->GetAvailableFounderBeliefs((PlayerTypes)player):religions->GetAvailableFollowerBeliefs((PlayerTypes)player,owned);
        std::vector<BeliefTypes> second=found?religions->GetAvailableFollowerBeliefs((PlayerTypes)player):religions->GetAvailableEnhancerBeliefs((PlayerTypes)player,owned);
        if(!first.empty() && !second.empty()) for(int religion=1;religion<GC.getNumReligionInfos();++religion) {
            if(!found && religion!=owned) continue;
            std::ostringstream beliefs; beliefs << first[0] << ':' << second[0];
            if(found) beliefs << ":-1:-1";
            out << (found?"religion_found":"religion_enhance") << ' ' << religion << ' ' << city->getX() << ' ' << city->getY() << ' ' << beliefs.str() << '\n';
        }
    }
    CvLeague* league=GC.getGame().GetGameLeagues()->GetActiveLeague();
    if(league && league->IsMember((PlayerTypes)player) && league->CanVote((PlayerTypes)player)) {
        int votes=league->GetRemainingVotesForMember((PlayerTypes)player);
        out << "league_vote_abstain " << league->GetID() << " -1 " << votes << " -\n";
        EnactProposalList enact=league->GetEnactProposals();
        for(EnactProposalList::iterator p=enact.begin();p!=enact.end();++p) {
            std::vector<int> choices=league->GetChoicesForDecision(p->GetVoterDecision()->GetType(),(PlayerTypes)player);
            for(size_t c=0;c<choices.size();++c) {
                out << "league_vote_enact " << league->GetID() << ' ' << p->GetID() << " 1 " << choices[c] << '\n';
                if(votes>1) out << "league_vote_enact " << league->GetID() << ' ' << p->GetID() << ' ' << votes << ' ' << choices[c] << '\n';
            }
        }
        RepealProposalList repeal=league->GetRepealProposals();
        for(RepealProposalList::iterator p=repeal.begin();p!=repeal.end();++p) {
            std::vector<int> choices=league->GetChoicesForDecision(p->GetRepealDecision()->GetType(),(PlayerTypes)player);
            for(size_t c=0;c<choices.size();++c) out << "league_vote_repeal " << league->GetID() << ' ' << p->GetTargetResolutionID() << " 1 " << choices[c] << '\n';
        }
    }
    result=out.str(); return result.c_str();
}
