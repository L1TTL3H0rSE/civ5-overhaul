// Read-only native persistence projection; clocks are kept separate from saved state.
#include <iomanip>
#include <locale>
#include "CvUnitCycler.h"

struct Cl5GameTimerRead : CvGame {
    static int semaphore(const CvGame& game) { return game.*&Cl5GameTimerRead::m_endTurnTimerSemaphore; }
    static float pauseDelta(const CvGame& game) { return game.*&Cl5GameTimerRead::m_fCurrentTurnTimerPauseDelta; }
};
struct Cl5NotificationRead : CvNotifications {
    static const Notification& at(const CvNotifications& notifications,int logical) {
        int begin=notifications.*&Cl5NotificationRead::m_iNotificationsBeginIndex;
        return (notifications.*&Cl5NotificationRead::m_aNotifications)[(begin+logical)%MaxNotifications];
    }
};

static std::string cl5JsonString(const char* value) {
    std::ostringstream out; out << '"';
    for(const unsigned char* p=(const unsigned char*)value;*p;++p) {
        if(*p=='"' || *p=='\\') out << '\\' << *p;
        else if(*p<32) out << "\\u" << std::hex << std::setw(4) << std::setfill('0') << (int)*p << std::dec;
        else out << *p;
    }
    out << '"'; return out.str();
}
template<class T> static std::string cl5Array(const std::vector<T>& values) {
    std::ostringstream out; out << '[';
    for(size_t i=0;i<values.size();++i) out << (i?",":"") << values[i];
    out << ']'; return out.str();
}
extern "C" __declspec(dllexport) const char* Civ5CL5Readback(int player) {
    static std::string result;
    if(player<0 || player>=MAX_PLAYERS || GC.getGame().getActivePlayer()!=player) return NULL;
    CvPlayer& p=GET_PLAYER((PlayerTypes)player); CvGame& game=GC.getGame();
    std::ostringstream out; out.imbue(std::locale::classic());
    out << "{\"version\":1,\"turn\":" << game.getGameTurn() << ",\"player\":" << player << ",\"units\":[";
    int it=0; bool first=true;
    for(CvUnit* u=p.firstUnit(&it);u;u=p.nextUnit(&it)) {
        out << (first?"":",") << "{\"id\":" << u->GetID() << ",\"activity\":" << u->GetActivityType()
            << ",\"automation\":" << u->GetAutomateType() << ",\"moves\":" << u->getMoves()
            << ",\"ready\":" << u->ReadyToSelect() << ",\"busy\":" << u->IsBusy()
            << ",\"mission_timer\":" << u->GetMissionTimer() << ",\"fortified\":" << u->IsFortified()
            << ",\"linked\":" << u->IsLinked() << ",\"linked_leader\":" << u->GetLinkedLeaderID()
            << ",\"grouped\":" << u->IsGrouped() << ",\"queue\":[";
        first=false;
        for(int i=0;i<u->GetLengthMissionQueue();++i) {
            const MissionData* m=u->GetMissionData(i);
            out << (i?",":"") << '[' << m->eMissionType << ',' << m->iData1 << ',' << m->iData2 << ',' << m->iFlags << ',' << m->iPushTurn << ']';
        }
        out << "],\"promotions\":["; bool fp=true;
        for(int i=0;i<GC.getNumPromotionInfos();++i) if(u->isHasPromotion((PromotionTypes)i)) { out << (fp?"":",") << i; fp=false; }
        out << "]}";
    }
    out << "],\"unit_cycle\":["; first=true;
    for(const CvUnitCycler::Node* n=p.GetUnitCycler().HeadNode();n;n=p.GetUnitCycler().NextNode(n)) { out << (first?"":",") << n->m_data; first=false; }
    out << "],\"cities\":["; first=true; it=0;
    for(CvCity* city=p.firstCity(&it);city;city=p.nextCity(&it)) {
        out << (first?"":",") << "{\"id\":" << city->GetID() << ",\"production_times100\":" << city->getProductionTimes100() << ",\"queue\":[";
        first=false;
        for(int i=0;i<city->getOrderQueueLength();++i) {
            const OrderData* order=city->getOrderFromQueue(i);
            out << (i?",":"") << '[' << order->eOrderType << ',' << order->iData1 << ',' << order->iData2 << ',' << order->bSave << ',' << order->bRush << ']';
        }
        out << "],\"active_events\":["; bool fe=true;
        for(int e=0;e<GC.getNumCityEventInfos();++e) if(city->IsEventActive((CityEventTypes)e)) { out << (fe?"":",") << e; fe=false; }
        out << "]}";
    }
    out << "],\"research_queue\":["; first=true;
    for(const CLLNode<TechTypes>* n=p.headResearchQueueNode();n;n=p.nextResearchQueueNode(n)) { out << (first?"":",") << n->m_data; first=false; }
    out << "],\"free_techs\":" << p.GetNumFreeTechs() << ",\"policies\":["; first=true;
    for(int i=0;i<GC.getNumPolicyInfos();++i) if(p.GetPlayerPolicies()->HasPolicy((PolicyTypes)i)) { out << (first?"":",") << i; first=false; }
    out << "],\"branches\":["; first=true;
    for(int i=0;i<GC.getNumPolicyBranchInfos();++i) if(p.GetPlayerPolicies()->IsPolicyBranchUnlocked((PolicyBranchTypes)i)) { out << (first?"":",") << '[' << i << ',' << p.GetPlayerPolicies()->IsPolicyBranchBlocked((PolicyBranchTypes)i) << ']'; first=false; }
    out << "],\"ideology\":" << p.GetPlayerPolicies()->GetLateGamePolicyTree() << ",\"blocking_type\":" << p.GetEndTurnBlockingType()
        << ",\"blocking_notification\":" << p.GetEndTurnBlockingNotificationIndex() << ",\"religion\":{\"owned\":" << p.GetReligions()->GetOwnedReligion()
        << ",\"founding\":" << p.GetReligions()->IsFoundingReligion() << ",\"beliefs\":[";
    const CvReligion* religion=game.GetGameReligions()->GetReligion(p.GetReligions()->GetOwnedReligion(),(PlayerTypes)player);
    if(!religion) religion=game.GetGameReligions()->GetReligion(RELIGION_PANTHEON,(PlayerTypes)player);
    if(religion) for(int i=0;i<religion->m_Beliefs.GetNumBeliefs();++i) out << (i?",":"") << religion->m_Beliefs.GetBelief(i);
    CvGameReligions* religions=game.GetGameReligions();
    out << "],\"custom_name\":" << (religion?cl5JsonString(religion->m_szCustomName):"null")
        << ",\"founder_domain\":" << cl5Array(religions->GetAvailableFounderBeliefs((PlayerTypes)player))
        << ",\"follower_domain\":" << cl5Array(religions->GetAvailableFollowerBeliefs((PlayerTypes)player,p.GetReligions()->GetOwnedReligion()))
        << ",\"enhancer_domain\":" << cl5Array(religions->GetAvailableEnhancerBeliefs((PlayerTypes)player,p.GetReligions()->GetOwnedReligion()))
        << ",\"pantheon_domain\":" << cl5Array(religions->GetAvailablePantheonBeliefs((PlayerTypes)player))
        << ",\"bonus_domain\":" << cl5Array(religions->GetAvailableBonusBeliefs((PlayerTypes)player)) << "},\"notifications\":[";
    CvNotifications* notifications=p.GetNotifications(); first=true;
    if(notifications) for(int i=0;i<notifications->GetNumNotifications();++i) {
        int id=notifications->GetNotificationID(i);
        const CvNotifications::Notification& entry=Cl5NotificationRead::at(*notifications,i);
        out << (first?"":",") << "{\"id\":" << id << ",\"turn\":" << notifications->GetNotificationTurn(i)
            << ",\"dismissed\":" << notifications->IsNotificationDismissed(i) << ",\"may_dismiss\":" << notifications->MayUserDismiss(id)
            << ",\"text\":" << cl5JsonString(notifications->GetNotificationStr(i).c_str()) << ",\"summary\":" << cl5JsonString(notifications->GetNotificationSummary(i).c_str())
            << ",\"type\":" << entry.m_eNotificationType << ",\"player\":" << entry.m_ePlayerID << ",\"x\":" << entry.m_iX << ",\"y\":" << entry.m_iY
            << ",\"data\":" << entry.m_iGameDataIndex << ",\"extra\":" << entry.m_iExtraGameData << ",\"wait_extra_turn\":" << entry.m_bWaitExtraTurn << '}';
        first=false;
    }
    out << "],\"congress\":";
    CvLeague* league=game.GetGameLeagues()->GetActiveLeague();
    if(!league || !league->IsMember((PlayerTypes)player)) out << "null";
    else out << "{\"id\":" << league->GetID() << ",\"remaining_votes\":" << league->GetRemainingVotesForMember((PlayerTypes)player)
        << ",\"spent_votes\":" << league->GetSpentVotesForMember((PlayerTypes)player) << ",\"remaining_proposals\":" << league->GetRemainingProposalsForMember((PlayerTypes)player)
        << ",\"can_vote\":" << league->CanVote((PlayerTypes)player) << ",\"can_propose\":" << league->CanPropose((PlayerTypes)player) << '}';
    out << '}';
    result=out.str(); return result.c_str();
}
extern "C" __declspec(dllexport) const char* Civ5CL5Timer() {
    static std::string result;
    float current=0,start=0; GC.getGame().GetTurnTimerData(current,start);
    if(cl5TimerHeld) { current=cl5HeldCurrent; start=cl5HeldStart; }
    std::ostringstream out; out.imbue(std::locale::classic()); out << std::setprecision(9);
    out << "{\"enabled\":" << (GC.getGame().isOption(GAMEOPTION_END_TURN_TIMER_ENABLED)?"true":"false")
        << ",\"max_turn_seconds\":" << GC.getGame().getMaxTurnLen() << ",\"current_turn_seconds\":" << current
        << ",\"since_turn_start_seconds\":" << start << ",\"owner\":\"DLL\",\"semaphore\":" << Cl5GameTimerRead::semaphore(GC.getGame())
        << ",\"pause_delta_seconds\":" << Cl5GameTimerRead::pauseDelta(GC.getGame())
        << ",\"held_for_human\":" << (cl5TimerHeld?"true":"false") << '}';
    result=out.str(); return result.c_str();
}
