#include "vector_probe.h"
namespace c3 {
void c4pSelfTest(UI &base) {
    bool assets = !base.vfs.install.empty();
    UI ui(base.vfs, 1920, 1060, 2, assets); MenuProbe p(ui);
    p.lua.providerState["native_surface"] = true;
    p.context = ui.create(parseXml(assets ? "<Context ID='C4p' ColorSet='Beige_Black_Alpha'><Button ID='Button'/>"
        "<Label ID='Name' String='Name'/>"
        "<Container ID='Bounds' Size='200,80'><TextButton ID='Extent' Anchor='R,C' Font='TwCenMT16'/></Container>"
        "<Stack ID='Values' StackGrowth='Right' Padding='10'><TextButton ID='ValueA' Font='TwCenMT16'/>"
        "<TextButton ID='ValueB' Font='TwCenMT16'/></Stack><Box ID='Bar' Size='1,2'/></Context>"
        : "<Context ID='C4p'><Button ID='Button'/></Context>"), NULL, NULL, "C4p"); p.start();
    require(p.run("Locale.GetHotKeyDescription('KB_F10',true,{},0)").dump() ==
        "[{\"type\":\"string\",\"value\":\"F10\"}]", "C4o exact F10, ignored modifiers");
    require(p.run("Locale.GetHotKeyDescription()").a.empty() && p.run("Locale.GetHotKeyDescription('')").a.empty() &&
        p.run("Locale.GetHotKeyDescription('KB_F1')").a.empty() && p.run("Locale.GetHotKeyDescription('kb_f10')").a.empty(),
        "C4o unknown/missing hotkey returns zero results");
    require(!p.run("pcall(Locale.GetHotKeyDescription,false)")[0]["value"].boolean(), "C4o hotkey checked-string error");
    require(p.run("Controls.Button:SetColor({x=1.25,y=.7,z=-.25,w=1})").a.empty(), "C4o Button color setter arity");
    Node *button = p.context->controls["Button"];
    require(button->color.r == 1.25 && button->color.g == (float).7 && button->color.b == -.25 && button->color.a == 1,
        "C4o Button stores float RGBA without clamping");
    require(!p.run("pcall(function() Controls.Button:SetColor({x=1,y=0/0,z=1,w=1}) end)")[0]["value"].boolean(),
        "C4o Button rejects nonfinite color components");
    if (!assets) return;
    p.run("(function() Controls.Extent:SetText('Turn: 128'); Controls.ValueA:SetText('+16'); Controls.ValueB:SetText('800 BC'); "
        "Controls.Values:CalculateSize(); Controls.Values:ReprocessAnchoring(); Controls.Bar:SetSizeX(Controls.Values:GetSizeX()+15) end)()");
    Node *extent = p.context->controls["Extent"], *a = p.context->controls["ValueA"], *b = p.context->controls["ValueB"];
    require(extent->size.json().dump() == extent->run.size.json().dump() && extent->size.x > 0 && extent->size.y > 0,
        "C7-MTAIL-01 TextButton copies measured extent into bounds");
    require(extent->rect.x == extent->parent->rect.x + 200 - extent->size.x &&
        extent->rect.y == extent->parent->rect.y + floor((80 - extent->size.y)/2 + .5), "C7-MTAIL-01 setter reanchors");
    require(b->rect.x == a->rect.x + a->size.x + 10 && p.context->controls["Bar"]->size.x == a->size.x + b->size.x + 25,
        "C7-MTAIL-02 source stack/reanchor/bar sequence uses current text extents");
    const char *names[] = {"White", "COLOR_NEGATIVE_TEXT", "Green_Chat", "White"};
    Node *label = p.context->controls["Name"];
    for (int i = 0; i < 4; ++i) {
        require(p.run(std::string("Controls.Name:SetColorByName('")+names[i]+"')").a.empty(), "C4o palette setter arity");
        for (int c = 0; c < 4; ++c) {
            Color expected = i == 2 ? ui.palettes["Green_Chat"][c] : p.context->palette[c];
            require(label->palette[c].json().dump() == expected.json().dump(), "C4o complete palette/default copied");
        }
    }
}
}
