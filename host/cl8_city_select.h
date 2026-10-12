// The source UI entry point and stdio client share one audited player_v1 action.
static bool cl8CitySelect(ICvGameContext1* ctx,Engine& engine,const Action& action,bool execute,std::string& error) {
    CvInterfacePtr<ICvGame1> game(ctx->GetGame());
    CvInterfacePtr<ICvPlayer1> player(game->GetPlayer((PlayerTypes)action.player));
    CvInterfacePtr<ICvCity1> city(player->GetCity(action.unit));
    if(!city || city->GetOwner()!=action.player || city->GetX()!=action.x || city->GetY()!=action.y) {
        error="city_select requires an owned city at the requested plot"; return false;
    }
    typedef const char* (*Select)(int,int,int,int*);
    Select select=(Select)GetProcAddress(GetModuleHandleA("CvGameCore_Expansion2.dll"),"Civ5CL8SelectCity");
    if(!select) { error="CL8 native city selection export unavailable"; return false; }
    int production=0;
    const char* reason=select(action.player,action.unit,execute?1:0,&production);
    if(reason) { error=reason; return false; }
    if(execute) {
        engine.ui.selectCityFromCommand(city.get());
        g.tradeResult="{\"status\":\"selected\",\"city\":"+num(action.unit)+",\"production_requested\":"+(production?"true":"false")+"}";
    }
    return true;
}
