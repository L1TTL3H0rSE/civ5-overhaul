#include "vector_probe.h"
namespace c3 {
void c4pSelfTest(UI &base) {
    UI ui(base.vfs, 1920, 1060, 2, false); MenuProbe p(ui);
    p.lua.providerState["native_surface"] = true;
    p.context = ui.create(parseXml("<Context ID='C4p'><Button ID='Button'/></Context>"), NULL, NULL, "C4p"); p.start();
    require(p.run("GetHotKeyDescription('KB_F10',true,{},0)").dump() ==
        "[{\"type\":\"string\",\"value\":\"F10\"}]", "C4o exact F10, ignored modifiers");
    require(p.run("GetHotKeyDescription()").a.empty() && p.run("GetHotKeyDescription('')").a.empty() &&
        p.run("GetHotKeyDescription('KB_F1')").a.empty() && p.run("GetHotKeyDescription('kb_f10')").a.empty(),
        "C4o unknown/missing hotkey returns zero results");
    require(!p.run("pcall(GetHotKeyDescription,false)")[0]["value"].boolean(), "C4o hotkey checked-string error");
    require(p.run("Controls.Button:SetColor({x=1.25,y=.7,z=-.25,w=1})").a.empty(), "C4o Button color setter arity");
    Node *button = p.context->controls["Button"];
    require(button->color.r == 1.25 && button->color.g == (float).7 && button->color.b == -.25 && button->color.a == 1,
        "C4o Button stores float RGBA without clamping");
    require(!p.run("pcall(function() Controls.Button:SetColor({x=1,y=0/0,z=1,w=1}) end)")[0]["value"].boolean(),
        "C4o Button rejects nonfinite color components");
}
}
