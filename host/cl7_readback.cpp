// Owned state needed to verify CL7 effects; no other player's hidden world is exposed.
extern "C" __declspec(dllexport) const char* Civ5CL7Readback(int player) {
    static std::string result;
    if(player<0 || player>=MAX_PLAYERS || GC.getGame().getActivePlayer()!=player) return NULL;
    CvPlayer& p=GET_PLAYER((PlayerTypes)player); std::ostringstream out; out.imbue(std::locale::classic());
    out << "{\"version\":1,\"player\":" << player << ",\"turn\":" << GC.getGame().getGameTurn()
        << ",\"no_city_razing\":" << GC.getGame().isOption(GAMEOPTION_NO_CITY_RAZING)
        << ",\"one_city_challenge\":" << GC.getGame().isOption(GAMEOPTION_ONE_CITY_CHALLENGE)
        << ",\"gold_times100\":" << p.GetTreasury()->GetGoldTimes100() << ",\"faith_times100\":" << p.GetFaithTimes100()
        << ",\"golden_age_turns\":" << p.getGoldenAgeTurns() << ",\"golden_age_progress_times100\":" << p.GetGoldenAgeProgressMeterTimes100()
        << ",\"great_works\":" << p.GetCulture()->GetNumGreatWorks()
        << ",\"free_great_people\":" << p.GetNumFreeGreatPeople() << ",\"faith_great_people\":" << p.GetNumFaithGreatPeople()
        << ",\"overflow_research_times100\":" << p.getOverflowResearchTimes100() << ",\"technologies\":[";
    CvTeamTechs* techs=GET_TEAM(p.getTeam()).GetTeamTechs();
    for(int t=0;t<GC.getNumTechInfos();++t) out << (t?",":"") << '[' << t << ',' << techs->HasTech((TechTypes)t) << ',' << techs->GetResearchProgressTimes100((TechTypes)t) << ']';
    out << "],\"cities\":[";
    bool first=true; int it=0;
    for(CvCity* city=p.firstCity(&it);city;city=p.nextCity(&it)) {
        CvCityCitizens* citizens=city->GetCityCitizens();
        out << (first?"":",") << "{\"id\":" << city->GetID() << ",\"x\":" << city->getX() << ",\"y\":" << city->getY()
            << ",\"focus\":" << citizens->GetFocusType() << ",\"avoid_growth\":" << citizens->IsForcedAvoidGrowth()
            << ",\"no_auto_specialists\":" << citizens->IsNoAutoAssignSpecialists() << ",\"puppet\":" << city->IsPuppet()
            << ",\"razing\":" << city->IsRazing() << ",\"capture_pending\":" << city->IsIgnoreCityForHappiness()
            << ",\"original_owner\":" << city->getOriginalOwner() << ",\"original_capital\":" << city->IsOriginalCapital()
            << ",\"holy_city\":" << city->GetCityReligions()->IsHolyCityAnyReligion()
            << ",\"capture_data\":" << cl5Array(city->getCaptureDataInt()) << ",\"buildings\":[";
        first=false; bool fb=true;
        for(int b=0;b<GC.getNumBuildingInfos();++b) {
            int count=city->GetCityBuildings()->GetNumBuilding((BuildingTypes)b);
            if(count>0) { out << (fb?"":",") << '[' << b << ',' << count << ',' << citizens->GetNumSpecialistsInBuilding((BuildingTypes)b) << ',' << citizens->GetNumForcedSpecialistsInBuilding((BuildingTypes)b) << ']'; fb=false; }
        }
        out << "],\"building_investments\":["; bool fi=true;
        for(int b=0;b<GC.getNumBuildingClassInfos();++b) if(city->IsBuildingInvestment((BuildingClassTypes)b)) { out << (fi?"":",") << b; fi=false; }
        out << "],\"plots\":["; bool fp=true;
        for(int i=0;i<city->GetNumWorkablePlots();++i) {
            CvPlot* plot=citizens->GetCityPlotFromIndex(i);
            if(plot && plot->isRevealed(p.getTeam())) {
                out << (fp?"":",") << '[' << i << ',' << plot->getX() << ',' << plot->getY() << ',' << plot->getRevealedOwner(p.getTeam(),false)
                    << ',' << citizens->IsWorkingPlot(i) << ',' << citizens->IsForcedWorkingPlot(i) << ']'; fp=false;
            }
        }
        out << "],\"religions\":[";
        for(int r=0;r<GC.getNumReligionInfos();++r) out << (r?",":"") << '[' << r << ',' << city->GetCityReligions()->GetNumFollowers((ReligionTypes)r) << ',' << city->GetCityReligions()->GetPressureAccumulated((ReligionTypes)r) << ']';
        out << "],\"purchase_cooldowns\":[" << city->GetUnitPurchaseCooldown(false) << ',' << city->GetUnitPurchaseCooldown(true)
            << ',' << city->GetUnitFaithPurchaseCooldown(false) << ',' << city->GetUnitFaithPurchaseCooldown(true) << ',' << city->GetBuildingPurchaseCooldown() << "]}";
    }
    out << "],\"units\":["; first=true; it=0;
    for(CvUnit* u=p.firstUnit(&it);u;u=p.nextUnit(&it)) {
        const CvUnitReligion* religion=u->GetReligionData();
        out << (first?"":",") << "{\"id\":" << u->GetID() << ",\"type\":" << u->getUnitType() << ",\"x\":" << u->getX() << ",\"y\":" << u->getY()
            << ",\"dead\":" << u->isDelayedDeath() << ",\"religion\":" << religion->GetReligion() << ",\"spreads\":" << religion->GetSpreadsLeft(u)
            << ",\"religious_strength\":" << religion->GetReligiousStrength() << ",\"great_work\":" << u->GetGreatWork() << '}'; first=false;
    }
    out << "],\"routes\":["; first=true; CvGameTrade* trade=GC.getGame().GetGameTrade();
    for(size_t i=0;i<trade->GetNumTradeConnections();++i) {
        const TradeConnection& route=trade->GetTradeConnection(i);
        if(route.isValid() && route.m_eOriginOwner==player) {
            out << (first?"":",") << "{\"id\":" << route.m_iID << ",\"unit\":" << route.m_unitID
                << ",\"origin\":[" << route.m_iOriginX << ',' << route.m_iOriginY << "],\"target\":[" << route.m_iDestX << ',' << route.m_iDestY
                << "],\"type\":" << route.m_eConnectionType << ",\"domain\":" << route.m_eDomain << '}'; first=false;
        }
    }
    out << "],\"spies\":[";
    for(int i=0;i<p.GetEspionage()->GetNumSpies();++i) {
        CvEspionageSpy* spy=p.GetEspionage()->GetSpyByID(i);
        out << (i?",":"") << "{\"id\":" << i << ",\"state\":" << spy->GetSpyState() << ",\"x\":" << spy->m_iCityX << ",\"y\":" << spy->m_iCityY
            << ",\"diplomat\":" << spy->m_bIsDiplomat << ",\"vassal_diplomat\":" << spy->GetVassalDiplomatPlayer() << '}';
    }
    out << "],\"minors\":["; first=true;
    for(int target=0;target<MAX_PLAYERS;++target) if(GET_PLAYER((PlayerTypes)target).isMinorCiv() && GET_PLAYER((PlayerTypes)target).isAlive()
        && GET_TEAM(p.getTeam()).isHasMet(GET_PLAYER((PlayerTypes)target).getTeam())) {
        CvMinorCivAI* minor=GET_PLAYER((PlayerTypes)target).GetMinorCivAI();
        out << (first?"":",") << "{\"id\":" << target << ",\"friendship_times100\":" << minor->GetBaseFriendshipWithMajorTimes100((PlayerTypes)player)
            << ",\"incoming_unit\":" << minor->getIncomingUnitGift((PlayerTypes)player).getUnitType()
            << ",\"bully_gold\":" << minor->CanMajorBullyGold((PlayerTypes)player) << ",\"bully_unit\":" << minor->CanMajorBullyUnit((PlayerTypes)player) << '}'; first=false;
    }
    out << "]}"; result=out.str(); return result.c_str();
}
