#include "lua_host.h"
#include <float.h>
namespace c3 {
float animationInterpolation(const Node &n, float progress) {
    float t = n.animationReverse ? 1-progress : progress;
    std::string function = n.xml.get("Function", "Linear"); char kind = function.empty() ? 'L' : (char)toupper(function[0]);
    if (kind == 'S' || kind == 'R') {
        float power = (float)atof(n.xml.get("FunctionPower", "2").c_str());
        require(_finite(power) && power > 0 && t >= 0 && t <= 1, "MEASURE-C4G-MOTION: power/progress outside bounded easing");
        t = (float)pow(t, kind == 'S' ? power : 1/power);
    }
    return t;
}
void UI::applyAnimation(Node *n, float t) {
    require(n->animated() && _finite(t), "finite concrete animation interpolation required");
    n->animationApplied = t;
    if (n->type == "AlphaAnim") n->alpha = (float)((1-t)*n->alphaStart + t*n->alphaEnd);
    else if (n->type == "SlideAnim") setControlOffset(n, Vec((float)((1-t)*(float)n->animationBegin.x + t*(float)n->animationEnd.x),
        (float)((1-t)*(float)n->animationBegin.y + t*(float)n->animationEnd.y)));
    else if (n->type == "ScrollAnim") { n->animationScroll = n->textureOffset = Vec(0, t); n->textureNormalized = false; }
    else {
        float value = (float)n->flipLast*t; double rounded = floor(value); unsigned mode = _controlfp(0, 0) & _MCW_RC;
        if (mode == _RC_UP) rounded = ceil(value);
        else if (mode == _RC_CHOP) rounded = value < 0 ? ceil(value) : floor(value);
        else if (mode == _RC_NEAR) {
            double fraction = value-rounded; if (fraction > .5 || (fraction == .5 && fmod(rounded, 2) != 0)) ++rounded;
        }
        setFrame(n, (int)rounded); normalizeTexture(n); n->explicitFlipFrame = true;
    }
}
void UI::resetAnimation(Node *n, bool branch) {
    if (n->animated()) {
        n->animationPause = n->animationStartPause; n->animationReverse = false; n->animationProgress = 0;
        applyAnimation(n, 0); n->animationStopped = !branch; n->animationReady = true;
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
    require(n->animationProgress + n->animationSpeed * delta < 1 || n->animationCycle == "Once" ||
            n->animationCycle == "Loop" || n->animationCycle == "Bounce",
            "MEASURE-C4G-MOTION: unsupported animation cycle " + n->animationCycle);
    n->animationProgress += n->animationSpeed * delta;
    bool boundary = n->animationProgress >= 1;
    float t = boundary ? 1 : n->animationProgress;
    t = animationInterpolation(*n, t); applyAnimation(n, t);
    if (!boundary) return;
    if (n->animationCycle == "Once") { n->animationProgress = 1; n->animationReverse = false; n->animationStopped = true; }
    else {
        require(n->animationCycle == "Loop" || n->animationCycle == "Bounce", "UNKNOWN animation cycle " + n->animationCycle);
        n->animationProgress = 0;
        if (n->animationCycle == "Bounce") n->animationReverse = !n->animationReverse;
    }
    J row = J::object(); row["operation"] = n->type + " boundary"; row["context"] = n->instance; row["control"] = n->id;
    row["delta"] = delta; row["progress"] = n->animationProgress; row["alpha"] = n->alpha;
    row["reverse"] = n->animationReverse; row["stopped"] = n->animationStopped; animationEvents.add(row);
    if (hooks && n->handlers.count("animation")) {
        J args = J::array(), control = J::object(); control["control"] = n->id;
        args.add(control); args.add(n->animationProgress); hooks->invoke(n, n->handlers["animation"], args);
    }
}
int animationControl(LuaHost &host, lua_State *L, Node *n, const std::string &method) {
    if (host.nativeEnabled() && (method == "SetBeginVal" || method == "SetEndVal") && n->type == "SlideAnim") {
        Vec value((float)luaL_checknumber(L, 2), (float)luaL_checknumber(L, 3));
        if (method == "SetBeginVal") n->animationBegin = value; else n->animationEnd = value; return 0;
    }
    if (host.nativeEnabled() && (method == "SetPauseTime" || method == "IncrementPause")) {
        require(n->animated(), "Anim receiver required"); float value = (float)luaL_checknumber(L, 2); require(_finite(value), "finite animation pause");
        n->animationStartPause = method == "SetPauseTime" ? value : n->animationStartPause + value; n->animationPause = n->animationStartPause; return 0;
    }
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
