#include "vector_probe.h"
namespace c3 {
static J plain(const J &typed) {
    J out = J::array(); for (size_t i = 0; i < typed.a.size(); ++i) out.add(typed[i]["value"]); return out;
}
static J state(Node *n) {
    J out = J::object(); out["progress"] = n->animationProgress; out["alpha"] = n->alpha;
    out["pause"] = n->animationPause; out["reverse"] = n->animationReverse; out["stopped"] = n->animationStopped; return out;
}
J c4eAnimationVector(Vfs &v, const J &in) {
    UI ui(v, 3834, 2120, 2, false); MenuProbe p(ui);
    p.context = ui.create(parseXml("<Context ID='AnimationProbe'/>"), NULL, NULL, "C4e-animation-fixture");
    Node *n = ui.create(parseXml(in.has("children") ? "<Container ID='anim'/>" : "<AlphaAnim ID='anim'/>"), p.context, p.context);
    n->hidden = in["receiver_hidden"].boolean(); n->animationReady = true;
    n->animationProgress = (float)in["progress"].num(); n->animationStopped = in["stopped"].boolean();
    n->animationReverse = in["reverse"].boolean(); n->animationPause = (float)in["pause"].num();
    n->animationStartPause = (float)in["start_pause"].num(); n->animationSpeed = (float)in["speed"].num(1);
    n->alphaStart = (float)in["alpha_start"].num(); n->alphaEnd = (float)in["alpha_end"].num(1);
    n->animationCycle = in["cycle"].str("Once"); n->alpha = in["alpha"].num(in["previous_alpha"].num(1));
    for (size_t i = 0; i < in["children"].a.size(); ++i) {
        const J &input = in["children"][i]; Xml x; x.tag = input["type"].str(); x.attr["ID"] = input["id"].str();
        Node *child = ui.create(x, n, p.context); child->hidden = input["hidden"].boolean();
        child->hoverOnly = input["hover_suppressed"].boolean(); child->animationReady = true;
        child->animationProgress = (float)in["initial_progress"].num(); child->animationReverse = in["initial_reverse"].boolean();
        child->animationStartPause = (float)in["start_pause"].num();
    }
    Node *child = NULL;
    if (in.has("child_progress") || in.has("delta")) {
        child = ui.create(parseXml("<AlphaAnim ID='child'/>"), n, p.context);
        child->animationProgress = (float)in["child_progress"].num();
    }
    p.start();
    p.lua.evaluate(p.context, "invocations={}; function a(...) invocations[#invocations+1]='a' end; "
        "function b(...) invocations[#invocations+1]='b' end; "
        "function cb(control,progress) invocations[#invocations+1]={['function']='cb',args={control==Controls.anim and 'handle-to:anim' or 'different',progress}} end; return nil");
    if (in.has("delta")) p.run("Controls.child:SetUpdate(function(delta) child_delta=delta end)");
    if (in["previous_callback"].type == J::String) p.run("Controls.anim:RegisterAnimCallback(" + in["previous_callback"].str() + ")");
    if (in.has("callback")) p.run("Controls.anim:RegisterAnimCallback(" + in["callback"].str() + ")");
    J before = state(n), out = J::object();
    if (in.has("delta")) ui.tick(n, in["delta"].num());
    else if (in.has("calls")) {
        out["returns"] = J::array();
        for (size_t i = 0; i < in["calls"].a.size(); ++i) out["returns"].add(plain(p.run("Controls." + in["calls"][i].str())));
    } else {
        std::string call = in["call"].str();
        if (in.has("new_callback")) call = "anim:RegisterAnimCallback(" + in["new_callback"].str() + ")";
        if (in.has("children")) call = "anim:BranchResetAnimation()";
        if (in.has("p")) p.global("p", in["p"]);
        out["returns"] = plain(p.run("Controls." + call));
    }
    J after = state(n); for (auto i = after.o.begin(); i != after.o.end(); ++i) out[i->first] = i->second;
    out["animation_failure"] = n->animationFailure;
    std::vector<DrawItem> draws; ui.collectDraw(n, draws); out["draw_items"] = (int)draws.size();
    out["state_changed"] = before.dump() != after.dump();
    out["callbacks"] = out["callback_calls"] = out["invocations"] = p.run("invocations")[0]["value"];
    if (child) { out["child_progress"] = child->animationProgress; out["child_delta"] = p.lua.evaluate(p.context, "return child_delta"); }
    if (in.has("new_callback")) {
        lua_State *L = p.lua.contexts[p.context].thread;
        lua_rawgeti(L, LUA_REGISTRYINDEX, n->handlers["animation"]); lua_setglobal(L, "stored");
        out["callback"] = p.lua.evaluate(p.context, "return stored==a and 'a' or stored==b and 'b' or 'different'");
    }
    if (in.has("children")) {
        out["reset_order"] = J::array();
        for (size_t i = 0; i < ui.animationEvents.a.size(); ++i) {
            out["reset_order"].add(ui.animationEvents[i]["control"]);
            Node *reset = p.context->controls[ui.animationEvents[i]["control"].str()];
            out["reset_progress"] = reset->animationProgress; out["reset_reverse"] = reset->animationReverse;
            out["reset_stopped"] = reset->animationStopped; out["reset_pause"] = reset->animationPause;
        }
    }
    return out;
}
}
