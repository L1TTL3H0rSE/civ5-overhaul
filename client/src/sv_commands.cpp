#include "sv_commands.h"
namespace c3 {
static const J *unitPlot(const J &snapshot,int owner,int unit) {
    for (size_t i=0;i<snapshot["plots"].a.size();++i) {
        const J &p=snapshot["plots"][i];
        for (size_t j=0;j<p["units"].a.size();++j)
            if (p["units"][j]["owner"].num()==owner && p["units"][j]["id"].num()==unit) return &p;
    }
    return NULL;
}
void svCheckCommands(SvSession &s) {
    J out=J::object();out["scope"]="separate disposable command experiment; no base-frame capture; explicit owned identity, native C4 selection bridge NOT RUN";
    const char *types[]={"move","attack","ranged_attack"};
    int player=(int)s.legal["player"].num(),turn=(int)s.legal["turn"].num();
    for (int t=0;t<3;++t) {
        J candidate;
        const J &commands=s.legal["commands"];
        for (size_t i=0;i<commands.a.size();++i) {
            const J &c=commands[i];if (c["type"].str()!=types[t]) continue;
            if (t==0) {
                int index=(int)(c["x"].num()+c["y"].num()*s.plots["width"].num());
                require(index>=0 && (size_t)index<s.plots["plots"].a.size(),"legal grid target out of snapshot");
                const J &p=s.plots["plots"][index];const J *from=unitPlot(s.plots,player,(int)c["unit"].num());
                if (!from || !p["visible"].boolean() || !p["units"].a.empty() || p["plot_type"].num(-1)==3 || (*from)["plot_type"].num(-1)==3) continue;
            }
            candidate=c;break;
        }
        J row=J::object();
        if (candidate.type==J::Null) {
            row["status"]="NOT RUN";row["reason"]="no naturally available bounded legal target at this human checkpoint";
            out[types[t]]=row;continue;
        }
        if (t==0) {
            bool rejected=false;
            try { s.command(player,(int)candidate["unit"].num(),turn+1,"move",(int)candidate["x"].num(),(int)candidate["y"].num()); }
            catch (const std::exception &e) { if (std::string(e.what())!="stale C6 selection/turn/phase") throw;rejected=true; }
            require(rejected,"stale-turn intent accepted");s.verifyReadOnly();
            out["stale_turn_refusal"]="PASS: client preflight refusal; no submit or request ID consumed";
        }
        row["candidate"]=candidate;
        row["reply"]=s.command(player,(int)candidate["unit"].num(),turn,types[t],(int)candidate["x"].num(),(int)candidate["y"].num());
        row["status"]=row["reply"]["status"].str()=="ok" ? "PASS" : "REFUSED";
        if (row["reply"]["status"].str()=="ok" && t==0) {
            const J *after=unitPlot(s.plots,player,(int)candidate["unit"].num());
            require(after && (*after)["x"].num()==candidate["x"].num() && (*after)["y"].num()==candidate["y"].num(),"accepted move had no observed destination effect");
            row["effect"]=numbers((*after)["x"].num(),(*after)["y"].num());
        }
        out[types[t]]=row;
    }
    out["native_input_equivalence"]="NOT VERIFIED: C4 selection and WorldView interception await CL4/C4c";
    writeText("client/out/sv-commands.json",out.dump()+"\n");
}
}
