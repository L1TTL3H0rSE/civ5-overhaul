#include "lua_host.h"
#include <limits.h>
namespace c3 {
static Node *eventContext(LuaHost &host,lua_State *L) {
    for(auto it=host.contexts.begin();it!=host.contexts.end();++it) {
        lua_rawgeti(L,LUA_REGISTRYINDEX,it->second.environment);lua_pushvalue(L,LUA_GLOBALSINDEX);
        bool same=lua_rawequal(L,-1,-2)!=0;lua_pop(L,2);if(same) return it->first;
    }return NULL;
}
static int gameEventMethod(lua_State *L) {
    LuaHost &host=*(LuaHost *)lua_touserdata(L,lua_upvalueindex(1));
    const int local=lua_upvalueindex(2),collection=lua_upvalueindex(3);std::string method=lua_tostring(L,lua_upvalueindex(4));
    Node *node=(Node *)lua_touserdata(L,lua_upvalueindex(5));int top=lua_gettop(L),length=(int)lua_objlen(L,local);
    if(method=="Add") {
        if(top==0) return luaL_error(L,"GameEvents.Add requires its last argument");
        lua_pushvalue(L,top);lua_rawseti(L,local,length+1);
        if(host.coreHandle && !host.providerState["synchronous_gameevents_bridge"].boolean())
            host.ui.issue("GameEvents.Add","CL-C4G-GAMECORE-SURFACE: UI callback registered; pinned CL6 synchronous script-state bridge unavailable",node);
        lua_pushvalue(L,top);return 1;
    }
    if(method=="Count") { lua_pushinteger(L,length);return 1; }
    if(method=="RemoveAll") { for(int i=1;i<=length;++i) { lua_pushnil(L);lua_rawseti(L,local,i); }return 0; }
    if(method=="Remove") {
        if(top==0) return luaL_error(L,"GameEvents.Remove requires its last argument");
        for(int i=1;i<=length;++i) {
            lua_rawgeti(L,local,i);bool same=lua_rawequal(L,top,-1)!=0;lua_pop(L,1);
            if(same) { for(int j=i;j<=length;++j) { lua_rawgeti(L,local,j+1);lua_rawseti(L,local,j); }--length; }
        }return 0;
    }
    bool all=method=="TestAll",any=method=="TestAny",call=method=="Call",floating=method=="Accumulate",integral=method=="AccumulateINT";
    if(!all && !any && !call && !floating && !integral) return luaL_error(L,"unsupported GameEvents aggregation");
    bool seen=false,truth=all;float sum=0;int integerSum=0;
    lua_pushvalue(L,collection);int arrays=lua_gettop(L);lua_pushnil(L);
    while(lua_next(L,arrays)) {
        int array=lua_gettop(L),count=(int)lua_objlen(L,array);seen|=count>0;if(call) truth=count>0;
        for(int i=1;i<=count;++i) {
            lua_State *thread=lua_newthread(L);lua_rawgeti(L,array,i);
            if(lua_isfunction(L,-1)) { lua_getfenv(L,-1);lua_xmove(L,thread,1);lua_replace(thread,LUA_GLOBALSINDEX); }
            lua_xmove(L,thread,1);
            for(int a=1;a<=top;++a) { lua_pushvalue(L,a);lua_xmove(L,thread,1); }
            int rc=lua_pcall(thread,top,1,0);
            if(rc) {
                const char *message=lua_tostring(thread,-1);host.ui.issue("GameEvents.callback",message ? message : "nonstring protected callback error",node);
            } else if(floating) { volatile float next=(float)(sum+lua_tonumber(thread,-1));sum=next; }
            else if(integral) {
                double next=(double)integerSum+lua_tointeger(thread,-1);
                if(next<INT_MIN || next>INT_MAX) { lua_pop(L,1);return luaL_error(L,"GameEvents integer accumulator overflow outside bounded contract"); }
                integerSum=(int)next;
            } else if(any) truth=truth || lua_toboolean(thread,-1)!=0;
            else truth=truth && lua_toboolean(thread,-1)!=0;
            lua_pop(L,1); // Release the fresh thread after its single result/error is consumed.
        }
        lua_pop(L,1);
    }
    lua_pop(L,1);
    if(!seen) lua_pushnil(L);else if(floating) lua_pushnumber(L,sum);else if(integral) lua_pushinteger(L,integerSum);else lua_pushboolean(L,truth);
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
        lua_pushcclosure(L,gameEventMethod,5);lua_setfield(L,wrapper,methods[i]);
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
