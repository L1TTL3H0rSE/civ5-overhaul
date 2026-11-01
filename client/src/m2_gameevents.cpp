#include "lua_host.h"
#include <limits.h>
#include <float.h>
namespace c3 {
static const int queryRowLimit=524288;
static Node *eventContext(LuaHost &host,lua_State *L) {
    for(auto it=host.contexts.begin();it!=host.contexts.end();++it) {
        lua_rawgeti(L,LUA_REGISTRYINDEX,it->second.environment);lua_pushvalue(L,LUA_GLOBALSINDEX);
        bool same=lua_rawequal(L,-1,-2)!=0;lua_pop(L,2);if(same) return it->first;
    }return NULL;
}
static const char *queryNames[]={"PlayerCanEverResearch","PlayerCanResearch","PlayerCanMaintain","CityCanMaintain",
    "PlayerCanTrain","CityCanTrain","PlayerCanConstruct","CityCanConstruct","CanHavePromotion"};
static bool queryObserved(const LuaHost &host,const char *name=NULL) {
    if(!host.providerState["c4l_query_observation"].boolean()) return false;
    if(!name) return true;
    for(const char *candidate:queryNames) if(!strcmp(candidate,name)) return true;
    return false;
}
void c4lQueryObservationStart(LuaHost &host) {
    host.providerState["c4l_query_observation"]=true;
    J &report=host.effects["c4l_query_observation"];report=J::object();
    report["rows"]=J::array();report["limit"]=queryRowLimit;report["overflow"]=false;report["dropped"]=0;
    report["phase"]="providers-before-contexts";report["dispatches"]=0;
    report["identity_scope"]="process-local pointers plus actual callback source/environment; no retained Lua references";
}
static bool queryRoom(LuaHost &host) {
    J &report=host.effects["c4l_query_observation"];
    if(report["rows"].a.size()<(size_t)queryRowLimit) return true;
    report["overflow"]=true;report["dropped"]=report["dropped"].num()+1;return false;
}
static void queryRow(LuaHost &host,J row) {
    if(!queryRoom(host)) return;
    J &report=host.effects["c4l_query_observation"];
    row["sequence"]=(double)report["rows"].a.size();row["phase"]=report["phase"];report["rows"].add(row);
}
static std::string queryPointer(const void *p) { std::ostringstream s;s<<p;return s.str(); }
static J queryValue(LuaHost &host,lua_State *L,int index) {
    J value=J::object();int type=lua_type(L,index);value["type"]=lua_typename(L,type);
    if(type==LUA_TBOOLEAN) value["value"]=lua_toboolean(L,index)!=0;
    else if(type==LUA_TNUMBER) {
        double number=lua_tonumber(L,index);
        if(_finite(number)) value["value"]=number;else value["nonfinite"]=true;
    } else if(type==LUA_TSTRING) {
        size_t size=0;const char *text=lua_tolstring(L,index,&size);value["value"]=std::string(text,std::min(size,(size_t)1024));
        if(size>1024) {value["truncated"]=true;host.effects["c4l_query_observation"]["overflow"]=true;}
    } else if(type!=LUA_TNIL && type!=LUA_TNONE) value["identity"]=queryPointer(lua_topointer(L,index));
    return value;
}
static J queryCallback(LuaHost &host,lua_State *L,int index) {
    if(index<0) index=lua_gettop(L)+index+1;
    J value=queryValue(host,L,index);value["identity"]=queryPointer(lua_topointer(L,index));
    if(lua_isfunction(L,index)) {
        lua_getfenv(L,index);value["environment"]=queryPointer(lua_topointer(L,-1));
        for(auto it=host.contexts.begin();it!=host.contexts.end();++it) {
            lua_rawgeti(L,LUA_REGISTRYINDEX,it->second.environment);bool same=lua_rawequal(L,-1,-2)!=0;lua_pop(L,1);
            if(same) {value["context"]=it->first->instance;value["context_source"]=it->first->luaSource;break;}
        }
        lua_pop(L,1);lua_Debug info;lua_pushvalue(L,index);
        if(lua_getinfo(L,">S",&info)) {
            std::string source=info.source ? info.source : "";value["source"]=source.substr(0,1024);
            value["line_defined"]=info.linedefined;value["last_line_defined"]=info.lastlinedefined;
            if(source.size()>1024) {value["truncated"]=true;host.effects["c4l_query_observation"]["overflow"]=true;}
        }
    }return value;
}
static void queryCensus(LuaHost &host,lua_State *L,const char *name,int collection,const char *reason) {
    if(!queryRoom(host)) return;
    J row=J::object();row["kind"]="census";row["event"]=name;row["reason"]=reason;
    row["present"]=collection!=0;row["listeners"]=J::array();int count=0,arrays=0;
    if(collection) {
        lua_pushvalue(L,collection);collection=lua_gettop(L);
        lua_pushnil(L);
        while(lua_next(L,collection)) {
            ++arrays;int array=lua_gettop(L),length=(int)lua_objlen(L,array);count+=length;
            for(int i=1;i<=length && row["listeners"].a.size()<256;++i) {
                lua_rawgeti(L,array,i);J callback=queryCallback(host,L,-1);lua_pop(L,1);
                callback["array"]=queryPointer(lua_topointer(L,array));callback["slot"]=i;row["listeners"].add(callback);
            }
            lua_pop(L,1);
        }
        lua_pop(L,1);
    }
    row["count"]=count;row["arrays"]=arrays;
    if(count>(int)row["listeners"].a.size()) {row["truncated"]=true;host.effects["c4l_query_observation"]["overflow"]=true;}
    queryRow(host,row);
}
void c4lQueryCensus(LuaHost &host,const std::string &phase) {
    if(!queryObserved(host)) return;
    host.effects["c4l_query_observation"]["phase"]=phase;
    lua_State *L=host.state;int top=lua_gettop(L);std::set<std::string> found;
    auto bus=host.services.find("C4l.GameEvents.bus");
    if(bus!=host.services.end()) {
        lua_rawgeti(L,LUA_REGISTRYINDEX,bus->second);int table=lua_gettop(L);lua_pushnil(L);
        while(lua_next(L,table)) {
            if(lua_type(L,-2)==LUA_TSTRING) {
                const char *name=lua_tostring(L,-2);
                if(queryObserved(host,name)) {found.insert(name);queryCensus(host,L,name,lua_gettop(L),"boundary");}
            }
            lua_pop(L,1);
        }
    }
    lua_settop(L,top);
    for(const char *name:queryNames) if(!found.count(name)) queryCensus(host,L,name,0,"boundary");
}
static int gameEventMethod(lua_State *L) {
    LuaHost &host=*(LuaHost *)lua_touserdata(L,lua_upvalueindex(1));
    const int local=lua_upvalueindex(2),collection=lua_upvalueindex(3);std::string method=lua_tostring(L,lua_upvalueindex(4));
    Node *node=(Node *)lua_touserdata(L,lua_upvalueindex(5));int top=lua_gettop(L),length=(int)lua_objlen(L,local);
    const char *queryName=lua_tostring(L,lua_upvalueindex(6));bool observe=queryObserved(host,queryName) && queryName;
    if(method=="Add") {
        if(top==0) return luaL_error(L,"GameEvents.Add requires its last argument");
        lua_pushvalue(L,top);lua_rawseti(L,local,length+1);
        if(host.coreHandle && !host.providerState["synchronous_gameevents_bridge"].boolean())
            host.ui.issue("GameEvents.Add","CL-C4G-GAMECORE-SURFACE: UI callback registered; pinned CL6 synchronous script-state bridge unavailable",node);
        if(observe) queryCensus(host,L,queryName,collection,"Add");
        lua_pushvalue(L,top);return 1;
    }
    if(method=="Count") { lua_pushinteger(L,length);return 1; }
    if(method=="RemoveAll") { for(int i=1;i<=length;++i) { lua_pushnil(L);lua_rawseti(L,local,i); }if(observe) queryCensus(host,L,queryName,collection,"RemoveAll");return 0; }
    if(method=="Remove") {
        if(top==0) return luaL_error(L,"GameEvents.Remove requires its last argument");
        for(int i=1;i<=length;++i) {
            lua_rawgeti(L,local,i);bool same=lua_rawequal(L,top,-1)!=0;lua_pop(L,1);
            if(same) { for(int j=i;j<=length;++j) { lua_rawgeti(L,local,j+1);lua_rawseti(L,local,j); }--length; }
        }if(observe) queryCensus(host,L,queryName,collection,"Remove");return 0;
    }
    bool all=method=="TestAll",any=method=="TestAny",call=method=="Call",floating=method=="Accumulate",integral=method=="AccumulateINT";
    if(!all && !any && !call && !floating && !integral) return luaL_error(L,"unsupported GameEvents aggregation");
    double dispatch=0;int order=0;
    if(observe) {
        J &report=host.effects["c4l_query_observation"];dispatch=report["dispatches"].num()+1;report["dispatches"]=dispatch;
        if(queryRoom(host)) {
            J row=J::object();row["kind"]="dispatch";row["event"]=queryName;row["method"]=method;row["dispatch"]=dispatch;
            row["arguments"]=J::array();for(int i=1;i<=top && i<=16;++i) row["arguments"].add(queryValue(host,L,i));
            row["argument_count"]=top;if(top>16) {row["truncated"]=true;report["overflow"]=true;}queryRow(host,row);
        }
    }
    bool seen=false,truth=all;float sum=0;int integerSum=0;
    lua_pushvalue(L,collection);int arrays=lua_gettop(L);lua_pushnil(L);
    while(lua_next(L,arrays)) {
        int array=lua_gettop(L),count=(int)lua_objlen(L,array);seen|=count>0;if(call) truth=count>0;
        for(int i=1;i<=count;++i) {
            lua_State *thread=lua_newthread(L);lua_rawgeti(L,array,i);
            bool capture=observe && queryRoom(host);J listener;
            if(capture) {
                listener=J::object();listener["kind"]="listener";listener["event"]=queryName;listener["method"]=method;
                listener["dispatch"]=dispatch;listener["order"]=order;listener["array"]=queryPointer(lua_topointer(L,array));
                listener["slot"]=i;listener["callback"]=queryCallback(host,L,-1);
                J entry=listener;entry["kind"]="listener_enter";queryRow(host,entry);
            }
            ++order;
            if(lua_isfunction(L,-1)) { lua_getfenv(L,-1);lua_xmove(L,thread,1);lua_replace(thread,LUA_GLOBALSINDEX); }
            lua_xmove(L,thread,1);
            for(int a=1;a<=top;++a) { lua_pushvalue(L,a);lua_xmove(L,thread,1); }
            int rc=lua_pcall(thread,top,1,0);
            if(capture) {
                listener["pcall_status"]=rc;listener[rc ? "error" : "returned"]=queryValue(host,thread,-1);
                if(!rc && !floating && !integral) {
                    bool used=any ? !truth : truth;listener["boolean_evaluated"]=used;
                    listener["truthy"]=lua_toboolean(thread,-1)!=0;
                    if(used) listener["boolean_used"]=lua_toboolean(thread,-1)!=0;
                }
            }
            if(rc) {
                const char *message=lua_tostring(thread,-1);host.ui.issue("GameEvents.callback",message ? message : "nonstring protected callback error",node);
            } else if(floating) { volatile float next=(float)(sum+lua_tonumber(thread,-1));sum=next; }
            else if(integral) {
                double next=(double)integerSum+lua_tointeger(thread,-1);
                if(next<INT_MIN || next>INT_MAX) { lua_pop(L,1);return luaL_error(L,"GameEvents integer accumulator overflow outside bounded contract"); }
                integerSum=(int)next;
            } else if(any) truth=truth || lua_toboolean(thread,-1)!=0;
            else truth=truth && lua_toboolean(thread,-1)!=0;
            if(capture) {listener["aggregate_boolean_after"]=truth;queryRow(host,listener);}
            lua_pop(L,1); // Release the fresh thread after its single result/error is consumed.
        }
        lua_pop(L,1);
    }
    lua_pop(L,1);
    if(!seen) lua_pushnil(L);else if(floating) lua_pushnumber(L,sum);else if(integral) lua_pushinteger(L,integerSum);else lua_pushboolean(L,truth);
    if(observe && queryRoom(host)) {
        J row=J::object();row["kind"]="aggregate";row["event"]=queryName;row["method"]=method;row["dispatch"]=dispatch;
        row["listener_calls"]=order;row["handled"]=seen;row["returned"]=queryValue(host,L,-1);queryRow(host,row);
    }
    return 1;
}
static int gameEventLookup(lua_State *L) {
    LuaHost &host=*(LuaHost *)lua_touserdata(L,lua_upvalueindex(1));const char *name=luaL_checkstring(L,2);
    lua_rawgeti(L,LUA_REGISTRYINDEX,host.services["C4l.GameEvents.bus"]);int bus=lua_gettop(L);
    lua_getfield(L,bus,name);
    if(lua_isnil(L,-1)) {
        lua_pop(L,1);lua_newtable(L);lua_newtable(L);lua_pushliteral(L,"v");lua_setfield(L,-2,"__mode");lua_setmetatable(L,-2);
        lua_pushvalue(L,-1);lua_setfield(L,bus,name);
    }
    int collection=lua_gettop(L);lua_newtable(L);int local=lua_gettop(L);
    lua_pushvalue(L,local);lua_rawseti(L,collection,(int)lua_objlen(L,collection)+1);
    lua_newtable(L);int wrapper=lua_gettop(L);Node *node=eventContext(host,L);
    const char *methods[]={"Add","Count","Remove","RemoveAll","Call","TestAll","TestAny","Accumulate","AccumulateINT"};
    for(int i=0;i<9;++i) {
        lua_pushlightuserdata(L,&host);lua_pushvalue(L,local);lua_pushvalue(L,collection);lua_pushstring(L,methods[i]);lua_pushlightuserdata(L,node);
        int upvalues=5;if(queryObserved(host,name)) {lua_pushstring(L,name);++upvalues;}
        lua_pushcclosure(L,gameEventMethod,upvalues);lua_setfield(L,wrapper,methods[i]);
    }
    lua_newtable(L);lua_newtable(L);lua_setfield(L,-2,"__metatable");lua_setmetatable(L,wrapper);
    lua_pushvalue(L,wrapper);lua_setfield(L,1,name);return 1;
}
void c4lGameEventsNamespace(LuaHost &host,lua_State *L) {
    if(!host.services.count("C4l.GameEvents.factory")) {
        lua_newtable(L);host.services["C4l.GameEvents.bus"]=luaL_ref(L,LUA_REGISTRYINDEX);
        lua_newtable(L);lua_pushlightuserdata(L,&host);lua_pushcclosure(L,gameEventLookup,1);lua_setfield(L,-2,"__index");
        host.services["C4l.GameEvents.factory"]=luaL_ref(L,LUA_REGISTRYINDEX);
    }
    lua_newtable(L);lua_rawgeti(L,LUA_REGISTRYINDEX,host.services["C4l.GameEvents.factory"]);lua_setmetatable(L,-2);
}
}
