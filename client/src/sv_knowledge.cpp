#include "sv_knowledge.h"
namespace c3 {
static bool id(const J &value,int minimum,int maximum=0x7fffffff) {
    return value.type==J::Number && value.num()>=minimum && value.num()<=maximum && floor(value.num())==value.num();
}
std::string svKnowledgeGap(const J &p,const std::string &layer) {
    if(!p["revealed"].boolean()) return "unexplored";
    if(!p["visible"].boolean()) return "revealed-hidden";
    bool terrain=id(p["terrain"],0),feature=id(p["feature"],-1);
    bool known=false;
    if(layer=="terrain") known=terrain;
    else if(layer=="ordinary-feature" || layer=="natural-wonder") known=feature;
    else if(layer=="relief") known=terrain && feature && id(p["plot_type"],0,3);
    else if(layer=="resource") known=id(p["resource"],-1);
    else if(layer=="river") known=p["river"]["ne"].type==J::Bool && p["river"]["w"].type==J::Bool && p["river"]["nw"].type==J::Bool;
    else throw std::runtime_error("uncontracted knowledge layer: "+layer);
    return known ? "" : "visible-current-facts-unavailable";
}
J svKnowledgeVector(const J &in) {
    std::string gap=svKnowledgeGap(in["plot"],in["layer"].str());J out=J::object();
    out["qualified_current_facts"]=gap.empty();out["omission_reason"]=gap;return out;
}
}
