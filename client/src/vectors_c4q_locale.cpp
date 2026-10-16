#include "vector_probe.h"
namespace c3 {
J c4qLocaleVector(Vfs &v, const J &in) {
    UI ui(v,3834,2120,2,true); MenuProbe p(ui); p.lua.providerState["native_surface"]=true;
    p.context=ui.create(parseXml("<Context ID='C4qLocale'/>"),NULL,NULL,"C4qLocale"); p.start();
    J out=J::object(), arguments=J::array();
    if(in.has("wars")) {
        p.global("wars",in["wars"]);
        p.run("(function() local convert=Locale.ConvertTextKey; Locale.ConvertTextKey=function(...) captured={...}; return convert(...) end end)()");
        J result=p.run("Locale.ConvertTextKey('TXT_KEY_AT_WAR_WITH', table.concat(wars, ', '))");
        require(result.a.size()==1 && result[0]["type"].str()=="string" && result[0]["value"].str().empty(),"client missing-argument result");
        out["call"]="Locale.ConvertTextKey"; out["arguments"]=p.run("captured")[0]["value"];
        out["argument_count_after_key"]=(int)out["arguments"].a.size()-1;
    } else {
        std::string key=in.has("resolved_template")?in["resolved_template"].str():in["key"].str();
        arguments.add(key); for(size_t i=0;i<in["arguments"].a.size();++i) arguments.add(in["arguments"][i]);
        J result=p.call("Locale.ConvertTextKey",arguments);
        out["return_values"]=J::array(); for(size_t i=0;i<result.a.size();++i) out["return_values"].add(result[i]["value"]);
        require(result.a.size()==1 && result[0]["type"].str()=="string","client localization must return one string");
        out["utf8_length"]=(int)result[0]["value"].str().size();
        if(in.has("key")) {
            require(in["language"].str()=="en_US" && ui.locale.has(key),"loaded locale template missing");
            const J &snapshot=v.profile["localization"]; requireOutputPath(snapshot["file"].str());
            require(hash(readFile(snapshot["file"].str()))==snapshot["sha256"].str(),"locale fixture identity changed");
            Database db(snapshot["file"].str()); J parameters=J::array(), rows; parameters.add(key);
            try { rows=db.query("SELECT Text FROM Language_en_US WHERE Tag=?",parameters); }
            catch(const std::runtime_error &) { parameters.add("en_US"); rows=db.query("SELECT Text FROM LocalizedText WHERE Tag=? AND Language=?",parameters); }
            require(rows.a.size()==1 && rows[0]["Text"].type==J::String,"unique loaded template required");
            std::string format=rows[0]["Text"].str(); out["loaded_template"]=format;
            out["required_positions"]=J::array(); out["supplied_positions"]=J::array();
            for(size_t i=0;i<in["arguments"].a.size();++i) out["supplied_positions"].add((int)i+1);
            std::set<int> positions;
            for(size_t start=format.find('{');start!=std::string::npos;start=format.find('{',start+1)) {
                size_t end=format.find('}',start); require(end!=std::string::npos,"fixture template delimiter");
                std::string selector=format.substr(start+1,end-start-1); int position=atoi(selector.c_str());
                if(position>0) positions.insert(position);
                if(position>(int)in["arguments"].a.size() && !out.has("missing_position")) {
                    out["missing_position"]=position; out["missing_selector"]=selector;
                }
            }
            for(auto i=positions.begin();i!=positions.end();++i) out["required_positions"].add(*i);
            require(ui.locale.diagnostic=="missing positional argument "+out["missing_position"].dump(),"loaded template diagnostic");
        }
    }
    out["missing_argument_diagnostic"]=!ui.locale.diagnostic.empty() && !ui.missing.a.empty() &&
        ui.missing.a.back()["status"].str()=="DIAGNOSTIC";
    require(out["missing_argument_diagnostic"].boolean(),"missing-argument diagnostic absent");
    return out;
}
}
