#include "vector_probe.h"
#include "m2_artdata.h"
namespace c3 {
J c4jVector(Vfs &,const std::string &,const J &);
J c4lArtLabelsVector(Vfs &v,const J &in) {
    if(in.has("eras") || in.has("prepared_art")) return c4jVector(v,"C4-ARTREG",in);
    J out=J::object();
    if(in.has("states")) {
        out["state_keys"]=J::array();for(size_t i=0;i<in["states"].a.size();++i) out["state_keys"].add(artState(in["states"][i].str()));return out;
    }
    if(in.has("state_keys")) {
        out["state_names"]=J::array();
        for(size_t i=0;i<in["state_keys"].a.size();++i) {
            J row=J::object(),registry=J::object();row["improvement_index"]=0;row["ImprovementType"]="I";row["resource_index"]=0;row["ResourceType"]="R";
            row["era"]=row["era_index"]=0;row["state"]=row["state_index"]=in["state_keys"][i];registry["improvements"]=J::array();registry["improvements"].add(row);
            out["state_names"].add(artRegistryProjection(registry)["Improvements"]["0"]["ResourceTypes"]["0"]["Eras"]["0"]["States"][in["state_keys"][i].dump()]["StateName"]);
        }return out;
    }
    throw std::runtime_error("NOT RUN: C4l art-label stimulus unavailable");
}
}
