#include "vector_probe.h"
namespace c3 {
void c4lGameEventsNamespace(LuaHost &,lua_State *);
static J eventValues(const J &values) { J a=J::array();for(size_t i=0;i<values.a.size();++i) a.add(values[i]["value"]);return a; }
static J array(J value) { if(value.type==J::Object && value.o.empty()) return J::array();return value; }
static void space(MenuProbe &p,const char *name) {
    lua_State *L=p.lua.contexts[p.context].thread;c4lGameEventsNamespace(p.lua,L);lua_setglobal(L,name);
}
static J callbackList(MenuProbe &p,const char *event) {
    lua_State *L=p.lua.contexts[p.context].thread;lua_getglobal(L,event);lua_getfield(L,-1,"Count");
    require(lua_getupvalue(L,-1,2)!=NULL,"C4l callback-list observation");
    lua_setglobal(L,"__observed_callbacks");lua_pop(L,2);
    return array(p.lua.evaluate(p.context,"local r={};for i,v in ipairs(__observed_callbacks) do r[i]=__names[v] or v end;return r"));
}
J c4lEventsVector(Vfs &v,const J &in) {
    if(in.has("native_method") || in.has("native_entry"))
        throw std::runtime_error("NOT RUN: pinned CL6 has no synchronous attached-client GameEvents worker/ownership bridge");
    v.profile["provider_state"]["native_surface"]=true;UI ui(v,1920,1080,1,false);MenuProbe p(ui);
    p.context=ui.create(parseXml("<Context/>"),NULL,NULL,"C4l-events");p.start();space(p,"G");space(p,"Other");p.global("__input",in);
    p.lua.evaluate(p.context,"__names={};__functions={};__trace={};__errors={};e=G.E;o=Other.E;return nil");J out=J::object();
    if(in.has("lookup_sequence")) {
        J result=p.lua.evaluate(p.context,"local a=G[__input.lookup_sequence[1]];local b=G[__input.lookup_sequence[2]];local methods={'Add','Count','Remove','RemoveAll','Call','TestAll','TestAny','Accumulate','AccumulateINT'};local found={};for i,k in ipairs(methods) do if type(a[k])=='function' then found[#found+1]=k end end;return {same_wrapper_on_repeat=a==b,method_names=found,local_count=a.Count(),callable_as_function=pcall(a),protected_metatable=getmetatable(a)}");
        return result;
    }
    if(in.has("namespaces")) {
        // The third namespace is supplied adapter state; no live engine attachment is inferred.
        space(p,"Registry");out=p.lua.evaluate(p.context,"local a=G.PlayerDoTurn;local b=Other.PlayerDoTurn;local c=Registry.PlayerDoTurn;a.Add(function() return 1 end);local shared=b.AccumulateINT()==1;a.RemoveAll();return {namespace_tables_distinct=G~=Other and Other~=Registry and G~=Registry,event_wrappers_distinct=a~=b and b~=c and a~=c,shared_name_bus=shared,initial_local_counts={a.Count(),b.Count(),c.Count()}} ");return out;
    }
    if(in.has("local_callbacks")) {
        p.lua.evaluate(p.context,"function identity(id) if type(id)~='string' then return id end;local f=__functions[id];if not f then f=function() end;__functions[id]=f;__names[f]=id end;return f end;for _,id in ipairs(__input.local_callbacks) do e.Add(identity(id)) end;for i=1,(__input.other_wrapper_count or 0) do o.Add(function() end) end;for _,id in ipairs(__input.other_wrapper_callbacks or {}) do o.Add(identity(id)) end;return nil");
        std::string method=in["method"].str("Add");J typed=p.run(method=="RemoveAll" ? "e.RemoveAll()" : "e."+method+"(identity(__input.last_argument))");
        out["returns"]=J::array();if(method=="Add") out["returns"].add(p.lua.evaluate(p.context,"return __names[__last] or __last"));
        else require(typed.a.empty(),"C4l removal return arity");
        out["local_callbacks"]=callbackList(p,"e");out["Count"]=p.lua.evaluate(p.context,"return e.Count()");
        out["other_wrapper_count"]=p.lua.evaluate(p.context,"return o.Count()");out["other_wrapper_callbacks"]=callbackList(p,"o");return out;
    }
    if(in.has("wrappers")) {
        // Only the supplied live wrapper order is instantiated; production traversal remains lua_next.
        p.lua.evaluate(p.context,"wrappers={};return nil");
        for(size_t w=0;w<in["wrapper_order"].a.size();++w) {
            int index=(int)in["wrapper_order"][w].num();space(p,"NextSpace");p.lua.evaluate(p.context,"wrappers[#wrappers+1]=NextSpace.DispatchProbe;current=wrappers[#wrappers];return nil");
            const J &callbacks=in["wrappers"][index];
            for(size_t i=0;i<callbacks.a.size();++i) {
                p.global("__callback",callbacks[i]);p.global("__return_count",(int)callbacks[i]["returns"].a.size());
                p.lua.evaluate(p.context,"local row=__callback;local count=__return_count;current.Add(function(...) __trace[#__trace+1]=row.id;if row.error then __errors[#__errors+1]=row.id;error(row.error) end;return unpack(row.returns,1,count) end);return nil");
            }
        }
        out["returns"]=eventValues(p.call("wrappers[1]."+in["method"].str(),in["arguments"]));
        out["trace"]=array(p.lua.evaluate(p.context,"return __trace"));out["error_callbacks"]=array(p.lua.evaluate(p.context,"return __errors"));
        require(out["error_callbacks"].a.size()==ui.missing.a.size(),"C4l callback errors observed and protected");return out;
    }
    throw std::runtime_error("NOT RUN: C4l dynamic-event stimulus unavailable");
}
static const J &lastQueryCensus(const LuaHost &host,const std::string &phase,const std::string &name) {
    const J &rows=host.effects["c4l_query_observation"]["rows"];
    for(size_t i=rows.a.size();i>0;--i)
        if(rows[i-1]["kind"].str()=="census" && rows[i-1]["phase"].str()==phase && rows[i-1]["event"].str()==name) return rows[i-1];
    throw std::runtime_error("missing explicit shared GameEvents census");
}
void c4lQueryObservationSelfTest(LuaHost &host,Node *context) {
    lua_State *L=host.contexts[context].thread;int top=lua_gettop(L),rootTop=lua_gettop(host.state);
    c4lGameEventsNamespace(host,L);lua_setglobal(L,"_qOff");
    require(!host.evaluate(context,"_qOff.PlayerCanResearch.Add(function() return false end);return _qOff.PlayerCanResearch.TestAll(0,3)").boolean(),
            "GameEvents default aggregation changed");
    require(!host.effects.has("c4l_query_observation"),"GameEvents observation must default off");
    host.evaluate(context,"_qOff=nil;collectgarbage('collect');collectgarbage('collect');return nil");
    c4lQueryObservationStart(host);c4lQueryCensus(host,"empty");
    require(lastQueryCensus(host,"empty","PlayerCanResearch")["count"].num()==0 &&
            !lastQueryCensus(host,"empty","CanHavePromotion")["present"].boolean(),"shared census must report collected/absent zero lists");
    c4lGameEventsNamespace(host,L);lua_setglobal(L,"_qA");
    c4lGameEventsNamespace(host,L);lua_setglobal(L,"_qB");
    host.evaluate(context,
        "_qCalls=0;_qStringify=0;_qFalse=function(...) _qCalls=_qCalls+1;return false end;"
        "_qA.PlayerCanResearch.Add(_qFalse);"
        "_qA.PlayerCanResearch.Add(function(...) _qCalls=_qCalls+1;error(setmetatable({}, {__tostring=function() _qStringify=_qStringify+1;return 'wrong' end})) end);"
        "_qB.PlayerCanResearch.Add(function(...) _qCalls=_qCalls+1;return 0 end);return nil");
    c4lQueryCensus(host,"registered");
    require(lastQueryCensus(host,"registered","PlayerCanResearch")["count"].num()==3 &&
            host.evaluate(context,"return _qB.PlayerCanResearch.Count()").num()==1,"census confused local Count with shared bus");
    size_t errors=host.ui.missing.a.size();
    require(!host.evaluate(context,"return _qA.PlayerCanResearch.TestAll(0,3)").boolean(),"observed TestAll changed false aggregation");
    require(host.evaluate(context,"return _qCalls").num()==3 && host.evaluate(context,"return _qStringify").num()==0 &&
            host.ui.missing.a.size()==errors+1,"query observation repeated callbacks/stringified errors/changed protection");
    const J &rows=host.effects["c4l_query_observation"]["rows"];int callbacks=0,enters=0,aggregates=0;
    bool falseResult=false,zeroResult=false,errorResult=false;
    for(size_t i=0;i<rows.a.size();++i) {
        const J &row=rows[i];if(row["dispatch"].num()!=1) continue;
        if(row["kind"].str()=="dispatch") require(row["arguments"].a.size()==2 && row["arguments"][1]["value"].num()==3,"query arguments missing");
        if(row["kind"].str()=="listener_enter") ++enters;
        if(row["kind"].str()=="listener") {
            require(row["order"].num()==callbacks++ && row["callback"]["context"].str()==context->instance,"listener order/context changed");
            falseResult|=row["returned"]["type"].str()=="boolean" && !row["returned"]["value"].boolean();
            zeroResult|=row["returned"]["type"].str()=="number" && row["returned"]["value"].num()==0 && row["truthy"].boolean();
            errorResult|=row["pcall_status"].num()!=0 && row["error"]["type"].str()=="table";
        }
        if(row["kind"].str()=="aggregate") {++aggregates;require(row["handled"].boolean() && !row["returned"]["value"].boolean(),"aggregate proof changed");}
    }
    require(callbacks==3 && enters==3 && aggregates==1 && falseResult && zeroResult && errorResult,"query result proof incomplete");
    host.evaluate(context,"_qA.PlayerCanResearch.Remove(_qFalse);return nil");c4lQueryCensus(host,"removed");
    require(lastQueryCensus(host,"removed","PlayerCanResearch")["count"].num()==2,"Remove census stale");
    host.evaluate(context,"_qA.PlayerCanResearch.RemoveAll();_qB=nil;collectgarbage('collect');collectgarbage('collect');return nil");
    c4lQueryCensus(host,"collected");
    require(lastQueryCensus(host,"collected","PlayerCanResearch")["count"].num()==0,"observation retained weak wrapper/callback");
    require(host.evaluate(context,"return _qA.PlayerCanResearch.TestAll(0,3)").type==J::Null,"empty observed query must stay unhandled/nil");
    J &report=host.effects["c4l_query_observation"];size_t limit=(size_t)report["limit"].num();
    require(limit>report["rows"].a.size(),"query observation limit does not fit the cold trace");
    report["rows"].a.resize(limit-1);
    host.evaluate(context,"_qA.PlayerCanResearch.Add(function() _qCalls=_qCalls+1;return true end);return nil");
    require(report["rows"].a.size()==limit && !report["overflow"].boolean() && report["dropped"].num()==0 &&
            report["rows"][limit-1]["kind"].str()=="census" && report["rows"][limit-1]["reason"].str()=="Add" &&
            report["rows"][limit-1]["count"].num()==1 && host.evaluate(context,"return _qCalls").num()==3,
            "last observation slot was lost or registration invoked the callback");
    require(host.evaluate(context,"return _qA.PlayerCanResearch.TestAll(0,3)").boolean() &&
            host.evaluate(context,"return _qCalls").num()==4 && report["overflow"].boolean() && report["dropped"].num()>0 &&
            report["rows"].a.size()==limit,"overflow changed dispatch or hid truncation");
    require(lua_gettop(L)==top && lua_gettop(host.state)==rootTop,"query observation leaked Lua stack");
    host.evaluate(context,"_qA=nil;_qB=nil;_qFalse=nil;_qCalls=nil;_qStringify=nil;collectgarbage('collect');return nil");
    host.providerState.o.erase("c4l_query_observation");host.effects.o.erase("c4l_query_observation");
}

}
