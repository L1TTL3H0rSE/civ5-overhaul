#include "sv_path.h"
namespace c3 {
J svReadPath(LuaHost &lua,int player,int unit,int x,int y,int maxTurns) {
    require(player>=0 && unit>=0 && x>=0 && y>=0 && maxTurns>=0,"path query input bounds");
    std::string code="local active=Game.GetActivePlayer(); assert(active=="+J(player).dump()+"); "
        "local u=assert(Players[active]:GetUnitByID("+J(unit).dump()+")); assert(not u:IsDelayedDeath()); "
        "local p=assert(Map.GetPlot("+J(x).dump()+","+J(y).dump()+")); assert(p:IsRevealed(Players[active]:GetTeam(),false)); "
        "local function pack(...) return {count=select('#',...),values={...}} end; "
        "return {generated=pack(u:GeneratePath(p,"+J(maxTurns).dump()+")),active=pack(u:GetActivePath())}";
    J result=svRoot(lua,code);
    const char *names[]={"generated","active"};
    for (int i=0;i<2;++i) {
        J &call=result[names[i]];
        require(call["count"].num()==0 || call["count"].num()==1,"path return arity");
        if (call["count"].num()==0) call["values"]=J::array();
        else {
            require(call["values"].a.size()==1,"path returns one table");
            J &nodes=call["values"][0];if (nodes.type==J::Object && nodes.o.empty()) nodes=J::array();
            require(nodes.type==J::Array,"path rows");
            for (size_t j=0;j<nodes.a.size();++j) {
                const J &n=nodes[j];
                require(n["X"].type==J::Number && n["Y"].type==J::Number && n["Turn"].type==J::Number &&
                    n["RemainingMovement"].type==J::Number && n["Flags"].num(-1)==0 &&
                    n["Invisible"].type==J::Bool && n["AdjInvisible"].type==J::Bool,"native path node contract");
            }
        }
    }
    result["presentation"]="private read receipt; native preview scheduling, hidden-blocker disclosure and movement texture mapping NOT VERIFIED";
    return result;
}
void svCheckReads(SvSession &session,LuaHost &lua) {
    J before=session.plots;
    J report=J::object();report["path_status"]="NOT RUN: no legal move target";
    const J &commands=session.legal["commands"];
    for (size_t i=0;i<commands.a.size();++i) {
        const J &c=commands[i];if (c["type"].str()!="move") continue;
        report["query"]=c;report["path"]=svReadPath(lua,(int)session.legal["player"].num(),(int)c["unit"].num(),(int)c["x"].num(),(int)c["y"].num(),3);
        report["path_status"]="EXECUTED: native core read, no order";break;
    }
    J after=svPlotSnapshot(lua);
    require(before.dump()==after.dump(),"read-only path query changed active-team plot facts");
    report["plot_snapshot_unchanged"]=true;
    writeText("client/out/sv-path.json",report.dump()+"\n");
}
}
