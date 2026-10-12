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
}
