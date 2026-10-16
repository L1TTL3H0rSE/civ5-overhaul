namespace {
const char* cl8Localized(const char* key,const civ5core_text_argument* args,unsigned count,bool caseMode=false) {
    typedef const char* (*Localize)(const char*,const civ5core_text_argument*,uint32_t,int);
    Localize localize=(Localize)GetProcAddress(core->module,"Civ5CL10Localize");
    requireCore(localize!=NULL,"native localization export unavailable");
    const char* result=localize(key,args,count,1);
    requireCore(result!=NULL,caseMode?"case conversion requires valid UTF-8 without NUL and a bounded result":"native localization argument refused"); return result;
}
bool cl8NumberPattern(const std::string& pattern) {
    if(pattern.empty() || pattern.size()>64 || pattern.find_first_not_of("#0,.")!=std::string::npos) return false;
    size_t dot=pattern.find('.');
    if(dot==0 || (dot!=std::string::npos && (pattern.find('.',dot+1)!=std::string::npos || pattern.size()-dot-1>9))) return false;
    std::string whole=pattern.substr(0,dot),fraction=dot==std::string::npos?"":pattern.substr(dot+1);
    size_t comma=whole.rfind(',');
    return whole.find_first_of("#0")!=std::string::npos && fraction.find(',')==std::string::npos
        && (comma==std::string::npos || whole.size()-comma-1==3);
}
int cl8Locale(lua_State* L) {
    bool failed=false;
    try {
        checkClientLua(bridgeHandle(L),L,true);
        int mode=(int)lua_tointeger(L,lua_upvalueindex(2));
        civ5core_text_argument args[32]; memset(args,0,sizeof args);
        std::string key;
        int count=lua_gettop(L)-1;
        if(mode>=2) {
            requireCore(lua_gettop(L)==1 && lua_isstring(L,1),"case conversion requires one checked string");
            size_t bytes=0;const char* text=lua_tolstring(L,1,&bytes);
            requireCore(bytes<=1048576 && !memchr(text,0,bytes),"case string is too long or contains NUL");
            args[0].type=4;args[0].text=text;count=1;
            key=mode==2?"{1: upper}":"{1: lower}";
        } else if(mode==1) {
            requireCore((lua_gettop(L)==1 || lua_gettop(L)==2) && lua_type(L,1)==LUA_TNUMBER,"ToNumber requires a number and optional pattern");
            requireCore(lua_gettop(L)==1 || lua_type(L,2)==LUA_TSTRING,"ToNumber pattern must be a string");
            std::string pattern=lua_gettop(L)==1?"#,##0.###":lua_tostring(L,2);
            requireCore(cl8NumberPattern(pattern),"unsupported ToNumber pattern; expected #/0/comma/decimal grammar");
            args[0].type=3; args[0].decimal=lua_tonumber(L,1); count=1;
            key="{1:number "+pattern+"}";
        } else {
            requireCore(lua_type(L,1)==LUA_TSTRING && count>=0 && count<=32,"ConvertTextKey requires a key and at most 32 arguments");
            size_t bytes=0;const char* text=lua_tolstring(L,1,&bytes);
            requireCore(bytes<=1048576 && !memchr(text,0,bytes),"text key too long or contains NUL");key.assign(text,bytes);
            for(int i=0;i<count;++i) {
                if(lua_type(L,i+2)==LUA_TNUMBER) { args[i].type=3; args[i].decimal=lua_tonumber(L,i+2); }
                else if(lua_type(L,i+2)==LUA_TSTRING) {
                    size_t length=0;const char* value=lua_tolstring(L,i+2,&length);
                    requireCore(length<=1048576 && !memchr(value,0,length),"text argument too long or contains NUL");
                    args[i].type=4;args[i].text=value;
                }
                else throw std::runtime_error("text arguments must be numbers or strings");
            }
        }
        lua_pushstring(L,cl8Localized(key.c_str(),args,count,mode>=2));
    } catch(const std::exception& error) { coreError=error.what(); failed=true; }
    if(failed) return luaL_error(L,"%s",coreError.c_str());
    return 1;
}
int cl8InstallLocale(lua_State* L) {
    lua_getglobal(L,"Locale");
    if(lua_isnil(L,-1)) { lua_pop(L,1); lua_newtable(L); lua_pushvalue(L,-1); lua_setglobal(L,"Locale"); }
    if(!lua_istable(L,-1)) return luaL_error(L,"Locale root must be a table or absent");
    const char* names[]={"ConvertTextKey","ToNumber","ToUpper","ToLower"};
    for(int i=0;i<4;++i) {
        civ5core_handle* id=(civ5core_handle*)lua_newuserdata(L,sizeof *id); *id=core->id;
        lua_pushinteger(L,i); lua_pushcclosure(L,cl8Locale,2); lua_setfield(L,-2,names[i]);
    }
    return 0;
}
}
extern "C" int civ5core_lua_install_locale(civ5core_handle id,lua_State* L) {
    coreError.clear();
    try {
        checkClientLua(id,L); requireCore(core->attached==L,"install Locale on the attached root");
        if(lua_cpcall(L,cl8InstallLocale,NULL)) {
            coreError=lua_tostring(L,-1)?lua_tostring(L,-1):"Locale registration failed"; lua_pop(L,1); return 0;
        }
        return 1;
    } catch(const std::exception& error) { coreError=error.what(); return 0; }
}
