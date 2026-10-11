#include "vector_probe.h"
namespace c3 {
static Vec vec(const J &v) { return Vec(v[0].num(), v[1].num()); }
J c4gMotionVector(MenuProbe &p, const std::string &id, const J &in) {
    int rule = atoi(id.substr(id.find(".r") + 2).c_str()); J out = J::object(); Xml x;
    x.tag = rule <= 2 ? "SlideAnim" : rule == 3 ? "ScrollAnim" : rule == 4 ? "FlipAnim" : rule == 7 ? in["receiver"].str() : "AlphaAnim";
    x.attr["ID"] = "anim";
    if (rule == 4) { x.attr["FrameCount"] = in["frame_count"].dump(); x.attr["Columns"] = in["columns"].dump(); x.attr["StepSize"] = in["step"][0].dump() + "," + in["step"][1].dump(); }
    Node *n = p.ui.create(x, p.context, p.context); lua_State *L = p.lua.contexts[p.context].thread; p.lua.control(L, n); lua_setglobal(L, "anim");
    p.lua.evaluate(p.context, "anim:RegisterAnimCallback(function() __handler_calls=__handler_calls+1 end); return nil");
    if (rule == 1) {
        n->animationBegin = vec(in["old_begin"]); n->animationEnd = vec(in["old_end"]); Vec offset = n->offset;
        p.call("anim:" + in["setter"].str(), in["value"]); out["begin"] = n->animationBegin.json(); out["end"] = n->animationEnd.json();
        out["frame_applied"] = n->offset.json().dump() != offset.json().dump(); out["callback_calls"] = p.handlers();
    } else if (rule >= 2 && rule <= 4) {
        if (rule == 2) { n->animationBegin = vec(in["begin"]); n->animationEnd = vec(in["end"]); }
        p.ui.applyAnimation(n, (float)in["t"].num());
        if (rule == 2) out["offset"] = n->offset.json();
        else if (rule == 3) { out["scroll_pair"] = n->animationScroll.json(); out["texture_offset"] = n->textureOffset.json(); out["uv_normalized"] = n->textureNormalized; }
        else { out["index"] = n->flipFrame; out["texture_offset"] = n->textureOffset.json(); }
    } else if (rule == 5) {
        n->animationProgress = (float)in["progress"].num(); n->animationReverse = in["reverse"].boolean();
        n->xml.attr["Function"] = in["function"].str(); n->xml.attr["FunctionPower"] = in["power"].dump();
        out["interpolation"] = animationInterpolation(*n, n->animationProgress); out["stored_progress"] = n->animationProgress;
    } else if (rule == 6) {
        n->animationStartPause = (float)in["configured_pause"].num(); n->animationPause = (float)in["remaining_pause"].num();
        J args = J::array(); args.add(in["value"]); p.call("anim:" + in["call"].str(), args);
        out["configured_pause"] = n->animationStartPause; out["remaining_pause"] = n->animationPause; out["callback_calls"] = p.handlers();
    } else {
        p.run("anim:" + in["call"].str() + "()"); out["applied_t"] = n->animationApplied; out["stopped"] = n->animationStopped; out["callback_calls"] = p.handlers();
    }
    return out;
}
}
