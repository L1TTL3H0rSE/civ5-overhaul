#include "m4.h"
#include "sv_session.h"
#include "../../host/core/civ5core64.h"
namespace c3 {
void m4HumanReturn(LuaHost &lua) {
    if(!lua.coreHandle || !lua.coreFailure.empty() || lua.providerState["m3_pending"].boolean()) return;
    std::string root=m4Root(lua.ui.vfs.profile);
    auto take=(decltype(&civ5core_take_autosave_requests))GetProcAddress(GetModuleHandleA("civ5core64.dll"),"civ5core_take_autosave_requests");
    auto error=(decltype(&civ5core_last_error))GetProcAddress(GetModuleHandleA("civ5core64.dll"),"civ5core_last_error");
    require(take && error,"CL9 autosave request service missing");
    const char *raw=take(lua.coreHandle);if(!raw) throw std::runtime_error(error());J delivery=parseJson(std::string(raw));
    require(delivery["save_permitted"].boolean() && delivery["requests"].type==J::Array,"CL9 healthy autosave delivery required");
    const J &requests=delivery["requests"];
    J &policy=lua.effects["m4_autosave"];
    policy["last_delivery"]=delivery;
    if(!policy.has("native_requests")) policy["native_requests"]=J::array();
    for(size_t i=0;i<requests.a.size();++i) policy["native_requests"].add(requests[i]);
    policy["healthy_checks"]=policy["healthy_checks"].num()+1;
    policy["owner_interval"]=lua.providerState["current_options"]["GetTurnsBetweenAutosave"];
    policy["owner_retention"]=lua.providerState["current_options"]["GetNumAutosavesKept"];
    require(policy["owner_interval"].num()==2 && policy["owner_retention"].num()==20,"C7d owner autosave options differ from 2/20");
    policy["private_policy"]="M4-P1: completed healthy rounds 2/4/6/8/10 from H130; retain 20 after successful publication";
    J state=svRoot(lua,"return {turn=Game.GetGameTurn(),active=Game.GetActivePlayer(),human=Players[Game.GetActivePlayer()]:IsHuman(),active_turn=Players[Game.GetActivePlayer()]:IsTurnActive()}");
    int round=(int)state["turn"].num()-130;
    bool due=state["human"].boolean() && state["active_turn"].boolean() && round>=2 && round<=10 && round%2==0;
    // C5z play: the owner's interval on every turn (named by turn), the same retention.
    bool play=lua.providerState["c5z_play"].boolean();
    if(play) { due=lua.providerState["c5z_autosave_armed"].boolean() && state["human"].boolean() && state["active_turn"].boolean() && (int)state["turn"].num()%2==0;policy["private_policy"]="C5z play: every 2nd turn, retain 20"; }
    policy["checkpoint"]=state;policy["due"]=due;
    if(due) {
        std::string name=play?"AutoSave T"+J((int)state["turn"].num()).dump():"M4-P1 round "+J(round).dump();J rows=m4List(root,true);bool exists=false;
        for(size_t i=0;i<rows.a.size();++i) exists|=rows[i]["name"].str()==name;
        if(!exists) {
            policy["published"]=m4Save(lua,name,"auto",false);
            rows=m4List(root,true);
            while(rows.a.size()>20) { m4Delete(root,rows[0]["path"].str());rows.a.erase(rows.a.begin()); }
        }
    }
    writeText("client/out/m4-autosave.json",policy.dump()+"\n");
}
}
