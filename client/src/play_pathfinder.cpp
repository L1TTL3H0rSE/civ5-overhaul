#include "play_pathfinder.h"
#include "../../host/core/civ5core64.h"
#include <limits.h>
namespace c3 {
bool playPathfinderProvider(const LuaHost &host, const std::string &name) {
    return name == "UI.SendPathfinderUpdate" && host.ui.vfs.profile["play"].boolean() &&
        host.ui.vfs.profile["m2"].boolean() && !host.ui.vfs.profile["private_saves"]["root"].str().empty();
}
void playPublishPathfinderUpdate(LuaHost &host, const J &path) {
    require(path.type == J::Array && path.a.size() <= 2, "PLAY native direct path rows required");
    const char *fields[] = {"x", "y", "turn"};
    for (const J &row : path.a) {
        require(row.type == J::Object && row.o.size() == 3, "PLAY native path row fields required");
        for (const char *key : fields) {
            const J &value = row[key];
            require(value.type == J::Number && value.num() >= INT_MIN && value.num() <= INT_MAX && floor(value.num()) == value.num(),
                "PLAY native path integer required");
            if (key[0] != 't') require(value.num() >= 0, "PLAY native path coordinate required");
        }
    }
    PendingEvent event; event.name = "Events.UIPathFinderUpdate"; event.args = J::array(); event.args.add(path);
    host.pending.push_back(event);
    host.effects["play_pathfinder_update"] = path;
}
int playSendPathfinderUpdate(LuaHost &host, lua_State *L) {
    require(playPathfinderProvider(host,"UI.SendPathfinderUpdate") && host.coreHandle, "UI.SendPathfinderUpdate requires own loaded PLAY");
    require(lua_gettop(L) == 0, "UI.SendPathfinderUpdate takes no arguments");
    const J &grid = host.providerState["sv"]["mouse_grid"];
    require(grid.type == J::Array && grid.a.size() == 2, "PLAY current mouse hex required");
    for (const J &value : grid.a) require(value.type == J::Number && value.num() >= INT_MIN && value.num() <= INT_MAX && floor(value.num()) == value.num(),
        "PLAY mouse hex integer required");
    HMODULE library = GetModuleHandleA("civ5core64.dll");
    auto read = (decltype(&civ5core_ui_pathfinder_updates))GetProcAddress(library, "civ5core_ui_pathfinder_updates");
    auto error = (decltype(&civ5core_last_error))GetProcAddress(library, "civ5core_last_error");
    require(read && error, "PLAY qualified native pathfinder export required");
    const char *raw = read(host.coreHandle, (int)grid[0].num(), (int)grid[1].num());
    if (!raw) { const char *why = error(); throw std::runtime_error(std::string("PLAY native pathfinder failed: ") + (why ? why : "missing error")); }
    playPublishPathfinderUpdate(host, parseJson(raw));
    return 0;
}
void playPathfinderSelfTest(LuaHost &host, Node *context) {
    size_t pending = host.pending.size();
    J profile = host.ui.vfs.profile;
    J coldFrontend = host.providerState["cold_frontend"];
    require(!host.coreHandle && host.nativeEnabled(), "pathfinder availability fixture requires a native surface without a core");
    host.providerState["cold_frontend"] = false;
    host.ui.vfs.profile["m2"] = true; host.ui.vfs.profile["play"] = true;
    host.ui.vfs.profile["private_saves"]["root"] = "lookup-only-fixture";
    require(playPathfinderProvider(host,"UI.SendPathfinderUpdate") &&
        host.evaluate(context,"PathfinderCaptured=UI.SendPathfinderUpdate;return type(PathfinderCaptured)=='function'").boolean(),"own private PLAY exposes pathfinder provider");
    require(host.evaluate(context,"local ok,why=pcall(PathfinderCaptured);return not ok and string.find(why,'UI.SendPathfinderUpdate requires own loaded PLAY',1,true)~=nil").boolean(),
        "own PLAY dispatch reaches the real provider and refuses an absent loaded core");
    J previousPath = host.effects["play_pathfinder_update"];
    const char *flags[] = {"play", "m2", "private_saves"};
    for (const char *flag : flags) {
        J saved = host.ui.vfs.profile[flag]; host.ui.vfs.profile[flag] = J();
        // C4-NATIVEUI-10 already registers the name; registration does not supply its provider.
        require(!playPathfinderProvider(host,"UI.SendPathfinderUpdate") && host.nativeEnabled() &&
            host.evaluate(context,"local function refused(f) local ok,why=pcall(f);return not ok and string.find(why,'provider unavailable for UI.SendPathfinderUpdate (C4-NATIVEUI-10)',1,true)~=nil end;"
                "return type(UI.SendPathfinderUpdate)=='function' and refused(UI.SendPathfinderUpdate) and refused(PathfinderCaptured)").boolean() &&
            host.pending.size() == pending && host.effects["play_pathfinder_update"].dump() == previousPath.dump(),
            "out-of-scope native registration and captured closure retain the original provider refusal without queuing a preview");
        host.ui.vfs.profile[flag] = saved;
    }
    J nativeSurface = host.providerState["native_surface"];
    host.providerState["native_surface"] = false; host.ui.vfs.profile["m2"] = false;
    require(!host.nativeEnabled() && !playPathfinderProvider(host,"UI.SendPathfinderUpdate") &&
        host.evaluate(context,"local ok,why=pcall(function() return UI.SendPathfinderUpdate end);return not ok and string.find(why,'UNKNOWN provider member UI.SendPathfinderUpdate',1,true)~=nil").boolean(),
        "a context without native registration or own PLAY retains the absent-member failure");
    host.providerState["native_surface"] = nativeSurface;
    host.ui.vfs.profile = profile;
    host.providerState["cold_frontend"] = coldFrontend;
    host.evaluate(context,"PathfinderCaptured=nil;return nil");
    host.evaluate(context, "PathfinderFixture={};PathfinderFixtureHandler=function(rows) PathfinderFixture[#PathfinderFixture+1]=rows end;Events.UIPathFinderUpdate.Add(PathfinderFixtureHandler);return nil");
    const char *paths[] = {"[{\"x\":67,\"y\":31,\"turn\":22},{\"x\":68,\"y\":31,\"turn\":-121}]", "[{\"x\":67,\"y\":31,\"turn\":600},{\"x\":68,\"y\":31,\"turn\":660}]", "[]"};
    for (const char *path : paths) {
        playPublishPathfinderUpdate(host, parseJson(path));
        PendingEvent event = host.pending.back(); host.pending.pop_back();
        require(event.args.a.size() == 1 && event.args[0].dump() == parseJson(path).dump(), "native path payload has one unmodified row array");
        host.dispatchEvent(event.name, event.args);
    }
    require(host.evaluate(context,"return #PathfinderFixture==3 and PathfinderFixture[1][2].turn==-121 and PathfinderFixture[2][2].turn==660 and #PathfinderFixture[3]==0").boolean(),
        "loaded Lua callbacks preserve signed/precise path values and clear on empty path");
    const char *invalid[] = {"{}", "[{\"x\":1,\"y\":2,\"turn\":1.5}]", "[{\"x\":-1,\"y\":2,\"turn\":0}]", "[{\"x\":1,\"y\":2}]"};
    for (const char *bad : invalid) {
        bool refused = false; try { playPublishPathfinderUpdate(host, parseJson(bad)); } catch (const std::exception &) { refused = true; }
        require(refused && host.pending.size() == pending, "malformed native path refuses before queuing");
    }
    host.evaluate(context,"Events.UIPathFinderUpdate.Remove(PathfinderFixtureHandler);PathfinderFixtureHandler=nil;PathfinderFixture=nil;return nil");
}
}
