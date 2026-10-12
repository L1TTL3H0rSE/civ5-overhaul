#pragma once
static bool cl7Action(const std::string& type) {
    const char* names[]={"trade_route","trade_home","great_work","golden_age","discover","hurry","culture_bomb","trade_mission",
        "religion_spread","religion_remove","city_purchase","tile_purchase","city_focus","city_avoid_growth",
        "specialist_add","specialist_remove","specialist_auto","worked_tile","city_annex","city_puppet","city_raze","city_liberate",
        "minor_bully_gold","minor_bully_unit","minor_gift_gold","minor_gift_unit","spy_move","spy_recall"};
    for(size_t i=0;i<sizeof(names)/sizeof(*names);++i) if(type==names[i]) return true;
    return false;
}
static bool cl7Command(const Action& action, bool execute, std::string& error) {
    typedef const char* (*Command)(int,int,const char*,int,int,const char*,int);
    Command command=(Command)GetProcAddress(GetModuleHandleA("CvGameCore_Expansion2.dll"),"Civ5CL7Command");
    if(!command) { error="CL7 native command export unavailable"; return false; }
    const char* reason=command(action.player,action.unit,action.type.c_str(),action.x,action.y,action.checkpoint.c_str(),execute?1:0);
    if(reason) { error=reason; return false; }
    return true;
}
