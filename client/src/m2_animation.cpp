#include "lua_host.h"
#include <float.h>
namespace c3 {
void UI::resetAnimation(Node *n, bool branch) {
    if (n->animated()) {
        require(n->type == "AlphaAnim", "UNKNOWN reset drawable application for " + n->type);
        n->animationPause = n->animationStartPause; n->animationReverse = false; n->animationProgress = 0;
        n->alpha = n->alphaStart; n->animationStopped = !branch; n->animationReady = true;
        J row = J::object(); row["operation"] = branch ? "BranchResetAnimation" : "SetToBeginning";
        row["context"] = n->instance; row["control"] = n->id; animationEvents.add(row);
    }
    if (branch) for (size_t i = 0; i < n->children.size(); ++i) {
        Node *child = n->children[i];
        if (child->alive && !child->hidden && (!child->hoverOnly || n->hover)) resetAnimation(child, true);
    }
}
void UI::stepAnimation(Node *n, float delta) {
    require(n->animationReady && _finite(delta) && delta > 0, "animation requires established state and positive driver delta");
    if (n->animationStopped) return;
    if (n->animationPause > 0) { n->animationPause -= delta; return; }
    require(n->type == "AlphaAnim" && n->xml.get("Function", "Linear") == "Linear", "UNKNOWN non-linear/non-Alpha animation step");
    n->animationProgress += n->animationSpeed * delta;
    bool boundary = n->animationProgress >= 1;
    float t = boundary ? 1 : n->animationProgress;
    if (n->animationReverse) t = 1-t;
    n->alpha = (float)((1-t)*n->alphaStart + t*n->alphaEnd);
    if (!boundary) return;
    if (n->animationCycle == "Once") { n->animationProgress = 1; n->animationReverse = false; n->animationStopped = true; }
    else {
        require(n->animationCycle == "Loop" || n->animationCycle == "Bounce", "UNKNOWN animation cycle " + n->animationCycle);
        n->animationProgress = 0;
        if (n->animationCycle == "Bounce") n->animationReverse = !n->animationReverse;
    }
    J row = J::object(); row["operation"] = "AlphaAnim boundary"; row["context"] = n->instance; row["control"] = n->id;
    row["delta"] = delta; row["progress"] = n->animationProgress; row["alpha"] = n->alpha;
    row["reverse"] = n->animationReverse; row["stopped"] = n->animationStopped; animationEvents.add(row);
    if (hooks && n->handlers.count("animation")) {
        J args = J::array(), control = J::object(); control["control"] = n->id;
        args.add(control); args.add(n->animationProgress); hooks->invoke(n, n->handlers["animation"], args);
    }
}
int animationControl(LuaHost &host, lua_State *L, Node *n, const std::string &method) {
    if (method == "BranchResetAnimation") {
        require(lua_gettop(L) == 1, "BranchResetAnimation arity"); host.ui.resetAnimation(n, true); return 0;
    }
    if (method != "RegisterAnimCallback" && method != "SetToBeginning" && method != "Play" && method != "Reverse" &&
        method != "IsStopped" && method != "IsReversing" && method != "GetProgress" && method != "SetProgress") return -1;
    require(n->animated(), "animation receiver required");
    require(lua_gettop(L) == (method == "RegisterAnimCallback" || method == "SetProgress" ? 2 : 1), "animation operation arity");
    if (method == "RegisterAnimCallback") {
        require(lua_isfunction(L, 2), "animation callback must be function");
        if (n->handlers.count("animation")) luaL_unref(L, LUA_REGISTRYINDEX, n->handlers["animation"]);
        lua_pushvalue(L, 2); n->handlers["animation"] = luaL_ref(L, LUA_REGISTRYINDEX); return 0;
    }
    if (method == "SetToBeginning") { host.ui.resetAnimation(n, false); return 0; }
    if (method == "SetProgress") {
        double progress = luaL_checknumber(L, 2); require(_finite(progress), "finite animation progress required");
        n->animationProgress = (float)progress; return 0;
    }
    require(n->animationReady, "UNKNOWN native initial animation state; explicit reset/provider required");
    if (method == "Play") n->animationStopped = false;
    else if (method == "Reverse") { n->animationReverse = !n->animationReverse; n->animationProgress = 1-n->animationProgress; n->animationStopped = false; }
    else {
        if (method == "GetProgress") lua_pushnumber(L, n->animationProgress);
        else lua_pushboolean(L, method == "IsStopped" ? n->animationStopped : n->animationReverse);
        return 1;
    }
    return 0;
}
}
