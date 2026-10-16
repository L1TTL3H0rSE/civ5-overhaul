#include "lua_host.h"
#include "m2_surface.h"
#include "m3.h"
#include <float.h>
namespace c3 {
J singlePlayerNetworkSession(int gameType) {
    require(gameType == 0, "C4-QNETWORK: only ordinary single-player startup is qualified");
    J session=J::object(); session["backend"]=session["session"]=true;
    session["transport_mode"]="local"; session["members"]=J::array(); session["members"].add(0);
    session["pending"]=session["joining"]=J::array();
    return session;
}
static bool networkMember(const J &members, int player) {
    for(size_t i=0;i<members.a.size();++i) if(members[i].num()==player) return true;
    return false;
}
int LuaHost::nativeSessionCall(lua_State *L, const std::string &name) {
    if (!nativeEnabled()) return -1;
    if(name=="Network.IsPlayerConnected" || name=="Network.GetPingTime" || name=="Network.IsPlayerHotJoining") {
        double value=luaL_checknumber(L,1);
        require(_finite(value) && value==floor(value) && value>=INT_MIN && value<=INT_MAX,
                "C4-QNETWORK: integral player ID required");
        int player=(int)value; const J &session=providerState["c4q_network_session"];
        if(coreHandle && session["session"].boolean()) {
            std::ostringstream generation; generation<<coreHandle;
            require(session["generation"].str()==generation.str(),"C4-QNETWORK: stale session generation");
        }
        bool present=session["backend"].boolean() && session["session"].boolean();
        J result;
        if(name=="Network.GetPingTime") {
            require(!present || session["transport_mode"].str()=="local", "C4-QNETWORK: network latency provider unqualified");
            result=-1;
        } else if(name=="Network.IsPlayerConnected") result=present && networkMember(session["members"],player);
        else result=present && (networkMember(session["pending"],player) || networkMember(session["joining"],player));
        J read=J::object(); read["name"]=name; read["player"]=player; read["value"]=result;
        if(!effects.has("c4q_network_reads")) effects["c4q_network_reads"]=J::array();
        effects["c4q_network_reads"].add(read);
        push(L,result); return 1;
    }
    if (coreHandle && (name == "UI.WaitingForRemotePlayers" || name == "Network.IsPlayerKicked")) {
        const J &session = providerState["c5b_session"];
        std::ostringstream generation; generation << coreHandle;
        require(session["generation"].str() == generation.str() && session["waiting"].type == J::Bool &&
            session["kicked"].a.size() == 64, "C4l explicit SP session is not initialized for this core");
        int player = (int)lua_tointeger(L, 1);
        lua_pushboolean(L, name == "UI.WaitingForRemotePlayers" ? session["waiting"].boolean() :
            m3IsPlayerKicked(session, player)); return 1;
    }
    if (name == "Steam.GetCloudSaveFileName") {
        lua_pushfstring(L, "CloudSave %d.Civ5Save", (int)luaL_checkinteger(L, 1)); return 1;
    }
    if (name == "Network.GetPlayerTurnSliceInfo" || name == "Network.GetLocalTurnSliceInfo") {
        int player = (int)lua_tointeger(L, 1); const J &row = providerState["session_provider"]["turn_slices"][J(player).dump()];
        effects["turn_slice_player"] = player;
        require(row["Shortest"].type == J::Number && row["Longest"].type == J::Number && row["Average"].type == J::Number, "CL-C4G-SESSION: turn-slice provider unavailable");
        J value = J::object(); const char *keys[] = {"Shortest", "Longest", "Average"};
        for (int i = 0; i < 3; ++i) value[keys[i]] = (int)row[keys[i]].num(); push(L, value); return 1;
    }
    if (name == "Network.SetPlayerDesiredSlot" || name == "Matchmaking.JoinIPAddress") {
        require(lua_gettop(L) >= (name == "Network.SetPlayerDesiredSlot" ? 1 : 2), "MEASURE-C4G-BINDING: unsafe existing-stack result count");
        J request = J::object(); request["operation"] = name;
        if (name == "Network.SetPlayerDesiredSlot") request["value"] = (int)lua_tointeger(L, 1);
        else { const char *address = lua_tostring(L, 1); require(address != NULL, "MEASURE-C4G-SERVICE: null connection address"); request["value"] = std::string(address); }
        effects["session_request"] = request;
        require(providerState["session_provider"]["request_sink"].boolean(), "CL-C4G-SESSION: request provider unavailable; no external operation performed");
        return name == "Network.SetPlayerDesiredSlot" ? 1 : 2;
    }
    if (name.substr(0, 12) != "Matchmaking.") return -1;
    const J &provider = providerState["session_provider"]; std::string method = name.substr(12);
    if (method == "GetFriendList") {
        require(provider.has("friends_service_present"), "CL-C4G-SESSION: friend-service state unavailable");
        if (!provider["friends_service_present"].boolean()) return 0;
        const J &friends = provider["friends"]; require(friends.type == J::Array, "CL-C4G-SESSION: friend enumeration unavailable");
        if (friends.a.empty()) return 0; J result = J::array();
        for (size_t i = 0; i < friends.a.size(); ++i) {
            J row = J::object(); row["playerName"] = friends[i]["playerName"]; row["steamID"] = friends[i]["steamID"];
            row["isOnline"] = friends[i]["state"].num() == 1; result.add(row);
        }
        push(L, result); return 1;
    }
    if (method.substr(0, 4) == "Host" || method == "JoinMultiplayerGame") {
        const J &entry = nativeEntry(name); J tuple = J::array();
        for (size_t i = 0; i < entry["arguments"].a.size(); ++i) {
            const J &argument = entry["arguments"][i]; int at = (int)argument["stack_position"].num(); std::string conversion = argument["conversion"].str();
            if (conversion == "lua_tointeger") tuple.add((int)lua_tointeger(L, at));
            else if (conversion == "lua_toboolean") tuple.add(lua_toboolean(L, at) != 0);
            else { const char *value = lua_tostring(L, at); require(value != NULL, "MEASURE-C4G-SERVICE: null session name"); tuple.add(value); }
        }
        effects["session_request"]["operation"] = name; effects["session_request"]["tuple"] = tuple;
        require(provider["status"].type == J::Number && provider["request_sink"].boolean(), "CL-C4G-SESSION: operation provider absent; no host/join attempted");
        int status = (int)provider["status"].num(); lua_pushboolean(L, status == 1 || status == 2); lua_pushboolean(L, status == 2); return 2;
    }
    if (method == "GetCurrentGameName" || method == "GetHostID" || method == "GetLocalID" || method == "GetPlayerCount" || method == "GetMultiplayerGameCount" || method == "GetMultiplayerGameList" || method == "GetMultiplayerGameListType") {
        require(provider["session_present"].type == J::Bool, "CL-C4G-SESSION: session presence provider unavailable");
        if (!provider["session_present"].boolean()) {
            if (method == "GetMultiplayerGameList") return 0;
            if (method == "GetCurrentGameName") { lua_pushliteral(L, ""); return 1; }
            if (method == "GetHostID" || method == "GetLocalID") { lua_pushinteger(L, -1); return 1; }
            if (method == "GetPlayerCount" || method == "GetMultiplayerGameCount") { lua_pushinteger(L, 0); return 1; }
        }
        const J &value = provider[method]; require(value.type != J::Null, "CL-C4G-SESSION: current session value unavailable: " + method);
        if (method == "GetMultiplayerGameListType") { require(value.a.size() == 2, "game-list type pair required"); push(L, value[0]); push(L, value[1]); return 2; }
        push(L, value); return 1;
    }
    return -1;
}
}
