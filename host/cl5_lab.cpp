// Explicit loaded-copy fixtures. Never called unless CIV5_CL5_LAB_CASE is set.
extern "C" __declspec(dllexport) const char* Civ5CL5Lab(const char* name) {
    CvGame& game=GC.getGame(); CvPlayer& p=GET_PLAYER((PlayerTypes)0);
    if(game.getGameTurn()!=139 || game.getActivePlayer()!=0 || !p.isHuman()) return "CL5 lab requires owner T139 copy";
    std::string test(name); CvGameReligions* religions=game.GetGameReligions();
    if(test=="research_free") p.SetNumFreeTechs(1);
    else if(test=="research_steal") {
        for(int t=0;t<GC.getNumTechInfos();++t) if(p.GetPlayerTechs()->CanResearch((TechTypes)t)) {
            GET_TEAM(GET_PLAYER((PlayerTypes)1).getTeam()).GetTeamTechs()->SetHasTech((TechTypes)t,true);
            p.GetEspionage()->m_aiNumTechsToStealList[1]=1;
            p.GetEspionage()->m_aaPlayerStealableTechList[1].clear();
            p.GetEspionage()->m_aaPlayerStealableTechList[1].push_back((TechTypes)t); break;
        }
    } else if(test=="policy" || test=="policy_branch") p.SetNumFreePolicies(1);
    else if(test=="promotion") { p.getUnit(1002)->setExperienceTimes100(10000); p.getUnit(1002)->setPromotionReady(true); }
    else if(test=="ideology" || test=="ideology_switch") {
        GET_TEAM(p.getTeam()).SetCurrentEra((EraTypes)(GC.getNumEraInfos()-1));
        p.GetNotifications()->Add(NOTIFICATION_CHOOSE_IDEOLOGY,"CL5 loaded-copy ideology","CL5 loaded-copy ideology",-1,-1,-1);
        if(test=="ideology_switch") {
            PolicyBranchTypes first=NO_POLICY_BRANCH_TYPE,second=NO_POLICY_BRANCH_TYPE;
            for(int b=0;b<GC.getNumPolicyBranchInfos();++b) if(GC.getPolicyBranchInfo((PolicyBranchTypes)b)->IsPurchaseByLevel()) {
                if(first==NO_POLICY_BRANCH_TYPE) first=(PolicyBranchTypes)b; else { second=(PolicyBranchTypes)b; break; }
            }
            CvDllNetMessageHandler net; net.ResponseIdeologyChoice((PlayerTypes)0,first);
            p.GetCulture()->m_ePreferredIdeology=second; p.GetCulture()->m_iOpinionUnhappiness=10;
        }
    } else if(test=="pantheon") {
        // The owner already has a pantheon. This validation fixture removes its registry entry only;
        // it is not a historical/economic baseline or an organic second pantheon.
        for(std::vector<CvReligion>::iterator r=religions->m_CurrentReligions.begin();r!=religions->m_CurrentReligions.end();)
            if(r->m_eFounder==0 && r->m_eReligion==RELIGION_PANTHEON) r=religions->m_CurrentReligions.erase(r); else ++r;
        p.SetFaithTimes100(10000000);
    } else if(test=="religion_found" || test=="religion_enhance" || test=="reformation") {
        p.GetReligions()->SetFoundingReligion(true);
        if(test!="religion_found") {
            std::vector<BeliefTypes> founders=religions->GetAvailableFounderBeliefs((PlayerTypes)0);
            std::vector<BeliefTypes> followers=religions->GetAvailableFollowerBeliefs((PlayerTypes)0);
            if(founders.empty() || followers.empty()) return "lab native founding beliefs empty";
            bool found=false;
            for(int r=1;r<GC.getNumReligionInfos();++r)
                if(religions->CanFoundReligion((PlayerTypes)0,(ReligionTypes)r,NULL,founders[0],followers[0],NO_BELIEF,NO_BELIEF,p.getCapitalCity())==CvGameReligions::FOUNDING_OK) {
                    religions->FoundReligion((PlayerTypes)0,(ReligionTypes)r,NULL,founders[0],followers[0],NO_BELIEF,NO_BELIEF,p.getCapitalCity()); found=true; break;
                }
            if(!found) return "lab no legal religion founding tuple";
            p.GetReligions()->SetFoundingReligion(true); p.SetReformation(test=="reformation");
        }
    } else if(test=="league_proposal" || test=="league_vote" || test=="league_repeal" || test=="league_proposal_repeal") {
        // Founding a Congress on this ancient copy requires contacts without synthetic introductions.
        game.setFinalInitialized(false);
        for(int player=1;player<MAX_MAJOR_CIVS;++player) if(GET_PLAYER((PlayerTypes)player).isAlive())
            GET_TEAM(p.getTeam()).meet(GET_PLAYER((PlayerTypes)player).getTeam(),false);
        game.setFinalInitialized(true);
        game.GetGameLeagues()->FoundLeague((PlayerTypes)0);
        CvLeague* league=game.GetGameLeagues()->GetActiveLeague();
        if(!league) return "lab native FoundLeague failed";
        league->SetHostMember((PlayerTypes)0); league->SetHostProposing(true); league->SetInSession(false);
        for(CvLeague::MemberList::iterator m=league->m_vMembers.begin();m!=league->m_vMembers.end();++m) {
            m->bMayPropose=m->ePlayer==0; m->iProposals=m->ePlayer==0?2:0; m->iVotes=5;
        }
        if(test!="league_proposal") {
            bool found=false;
            for(int r=0;r<GC.getNumResolutionInfos() && !found;++r) {
                std::vector<int> choices=league->GetChoicesForDecision(GC.getResolutionInfo((ResolutionTypes)r)->GetProposerDecision(),(PlayerTypes)0);
                for(size_t i=0;i<choices.size() && !found;++i) if(league->CanProposeEnact((ResolutionTypes)r,(PlayerTypes)0,choices[i])) {
                    league->DoProposeEnact((ResolutionTypes)r,(PlayerTypes)0,choices[i]); found=true;
                }
            }
            if(!found) return "lab native Congress proposals empty";
            if(test=="league_repeal" || test=="league_proposal_repeal") {
                CvEnactProposal proposal=league->m_vEnactProposals.front();
                league->DoEnactResolutionPublic(&proposal); league->m_vEnactProposals.clear();
                if(league->GetActiveResolutions().empty()) return "lab enact produced no active resolution";
                if(test=="league_repeal") league->DoProposeRepeal(league->GetActiveResolutions().front().GetID(),(PlayerTypes)0);
            }
            league->SetInSession(test!="league_proposal_repeal");
        }
    } else if(test=="units" || test=="group_move_to") {
        if(test=="group_move_to") {
            // Only this run's copied database changes; the owner's registry has LINKED_MOVEMENT=0.
            if(!DB.Execute("UPDATE CustomModOptions SET Value=1 WHERE Name='LINKED_MOVEMENT'")) return "group fixture option update failed";
            gCustomMods.reloadCache();
        }
        int it=0; for(CvUnit* unit=p.firstUnit(&it);unit;unit=p.nextUnit(&it)) { unit->restoreFullMoves(); unit->SetActivityType(ACTIVITY_AWAKE); }
        CvUnit* worker=p.getUnit(1628); CvUnit* warrior=p.getUnit(1002);
        warrior->setXY(worker->getX(),worker->getY());
    } else return "unknown CL5 loaded-copy fixture";
    p.GetNotifications()->Update(); game.updateTestEndTurn();
    return NULL;
}
