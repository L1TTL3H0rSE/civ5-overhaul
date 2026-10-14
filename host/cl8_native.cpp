// Linked only into our open x64 DLL; no VP source edits.
extern "C" __declspec(dllexport) const char* Civ5CL8SelectCity(int player,int cityID,int execute,int* production) {
    if(player<0 || player>=MAX_PLAYERS || !production || (execute!=0 && execute!=1)) return "invalid city selection envelope";
    CvPlayer& owner=GET_PLAYER((PlayerTypes)player);
    CvCity* city=owner.getCity(cityID);
    if(!owner.isHuman() || !owner.isTurnActive() || GC.getGame().getActivePlayer()!=player || !city)
        return "city_select requires an active human-owned city";
    if(GC.getGame().IsCityScreenBlocked()) return "native city screen is blocked";
    *production=!city->isProduction() && !city->IsPuppet() && !city->IsRazing();
    if(execute && *production) city->chooseProduction();
    return NULL;
}
