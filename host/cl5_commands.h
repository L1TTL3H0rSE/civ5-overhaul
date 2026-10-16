#pragma once
static bool cl5Action(const std::string& type) {
    const char* names[]={"notification_activate","notification_dismiss","research_choice","production_push","production_pop","production_swap",
        "automate","automation_stop","mission_cancel","mission_cancel_all","unit_link","unit_unlink","end_ready_units","unit_cycle",
        "ideology_choice","ideology_switch","pantheon","reformation","religion_found","religion_enhance",
        "league_vote_enact","league_vote_repeal","league_vote_abstain","city_event_choice","group_move_to","build_append","skip_append",
        "great_person_choice","faith_great_person_choice"};
    for(size_t i=0;i<sizeof(names)/sizeof(*names);++i) if(type==names[i]) return true;
    return false;
}
static bool cl5Command(const Action& action, bool execute, std::string& error) {
    typedef const char* (*Command)(int,int,const char*,int,int,const char*,int);
    Command command=(Command)GetProcAddress(GetModuleHandleA("CvGameCore_Expansion2.dll"),"Civ5CL5Command");
    if(!command) { error="CL5 native command export unavailable"; return false; }
    const char* reason=command(action.player,action.unit,action.type.c_str(),action.x,action.y,action.checkpoint.c_str(),execute?1:0);
    if(reason) { error=reason; return false; }
    return true;
}
