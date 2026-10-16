// Marked copies only. Explicit notifications exercise the same native blocker as a popup.
extern "C" __declspec(dllexport) const char* Civ5CL9Lab(const char* name) {
    CvGame& game=GC.getGame();CvPlayer& p=GET_PLAYER((PlayerTypes)0);
    if(game.getGameTurn()!=139 || game.getActivePlayer()!=0 || !p.isHuman()) return "CL9 lab requires owner T139 copy";
    std::string test(name);NotificationTypes notification=NO_NOTIFICATION_TYPE;int data=-1;
    if(test=="great_person") p.ChangeNumFreeGreatPeople(1);
    else if(test=="faith_great_person") p.ChangeNumFaithGreatPeople(1);
    else if(test=="research") {p.clearResearchQueue();notification=NOTIFICATION_TECH;}
    else if(test=="production") {p.getCapitalCity()->clearOrderQueue();notification=NOTIFICATION_PRODUCTION;}
    else if(test=="event_choice" || test=="city_event_choice") {
        bool found=false;
        if(test=="event_choice") {
            for(int i=0;i<GC.getNumEventInfos();++i) if(p.IsEventValid((EventTypes)i)) {p.DoStartEvent((EventTypes)i,true);found=true;break;}
        } else {
            CvCity* city=p.getCapitalCity();
            // Explicitly marked prerequisites for the ordinary Nomads chooser:
            // five residents and a granary. Its self-link disallows prior Nomads
            // in ANY owned city, so reset that history in every owned city of
            // the marked copy. All native event/choice predicates stay.
            int selected=GC.getInfoTypeForString("CITY_EVENT_NOMADS",true);
            int granary=GC.getInfoTypeForString("BUILDING_GRANARY",true);
            if(selected<0 || granary<0) return "CL9 Nomads registry prerequisites absent";
            city->setPopulation(5);
            city->GetCityBuildings()->SetNumRealBuilding((BuildingTypes)granary,1);
            int iterator=0;
            for(CvCity* owned=p.firstCity(&iterator);owned;owned=p.nextCity(&iterator)) {
                owned->SetEventFired((CityEventTypes)selected,false);
                owned->ChangeEventCooldown((CityEventTypes)selected,-owned->GetEventCooldown((CityEventTypes)selected));
            }
            CvModCityEventInfo* event=GC.getCityEventInfo((CityEventTypes)selected);
            if(event && event->getNumChoices()>1 && !event->isEspionageSetup()
                && city->IsCityEventValid((CityEventTypes)selected)) {
                for(int c=0;c<GC.getNumCityEventChoiceInfos();++c)
                    if(city->IsCityEventChoiceValid((CityEventChoiceTypes)c,(CityEventTypes)selected,true)) {
                        city->DoStartEvent((CityEventTypes)selected,true);found=true;break;
                    }
            }
        }
        if(!found && test=="city_event_choice") {
            static std::string diagnostic;CvCity* city=p.getCapitalCity();
            CityEventTypes event=(CityEventTypes)GC.getInfoTypeForString("CITY_EVENT_NOMADS",true);
            int valid=0;for(int c=0;c<GC.getNumCityEventChoiceInfos();++c)
                if(city->IsCityEventChoiceValid((CityEventChoiceTypes)c,event,true)) ++valid;
            std::ostringstream out;out<<"CL9 Nomads prerequisites: era="<<p.GetCurrentEra()
                <<" population="<<city->getPopulation()<<" event_valid="<<city->IsCityEventValid(event)
                <<" valid_choices="<<valid;diagnostic=out.str();return diagnostic.c_str();
        }
        if(!found) return "CL9 marked copy has no native-valid event";
    }
    else {
        const char* error=Civ5CL5Lab(test=="tenet"?"ideology":name);if(error) return error;
        if(test=="research_free") notification=NOTIFICATION_FREE_TECH;
        else if(test=="research_steal") {notification=NOTIFICATION_SPY_STOLE_TECH;data=1;}
        else if(test=="policy" || test=="policy_branch") notification=NOTIFICATION_FREE_POLICY;
        else if(test=="pantheon") notification=NOTIFICATION_FOUND_PANTHEON;
        else if(test=="religion_found") notification=NOTIFICATION_FOUND_RELIGION;
        else if(test=="religion_enhance") notification=NOTIFICATION_ENHANCE_RELIGION;
        else if(test=="reformation") notification=NOTIFICATION_ADD_REFORMATION_BELIEF;
        else if(test=="tenet") {
            for(int i=0;i<GC.getNumPolicyBranchInfos();++i) if(GC.getPolicyBranchInfo((PolicyBranchTypes)i)->IsPurchaseByLevel()) {
                CvDllNetMessageHandler net;net.ResponseIdeologyChoice((PlayerTypes)0,(PolicyBranchTypes)i);break;
            }
            p.SetNumFreeTenets(1,true);notification=NOTIFICATION_FREE_POLICY;
        } else if(test.find("league_")==0) {
            notification=(test=="league_proposal" || test=="league_proposal_repeal")?NOTIFICATION_LEAGUE_CALL_FOR_PROPOSALS:NOTIFICATION_LEAGUE_CALL_FOR_VOTES;
            data=game.GetGameLeagues()->GetActiveLeague()->GetID();
        }
    }
    if(notification!=NO_NOTIFICATION_TYPE) {
        CvCity* city=p.getCapitalCity();
        p.GetNotifications()->Add(notification,"CL9 MARKED loaded-copy choice","CL9 MARKED loaded-copy choice",city->getX(),city->getY(),data);
    }
    p.GetNotifications()->Update();game.updateTestEndTurn();return NULL;
}
