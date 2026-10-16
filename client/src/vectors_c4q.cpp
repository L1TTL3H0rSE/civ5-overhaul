#include "vector_probe.h"
namespace c3 {
J c4qTextureVector(Vfs &v, const J &in);
J c4qLocaleVector(Vfs &v, const J &in);
J singlePlayerNetworkSession(int gameType);
static Vec qvec(const J &v) { return v.type == J::Array ? Vec(v[0].num(), v[1].num()) : Vec(); }
static std::string qpair(Vec v) { return J(v.x).dump()+","+J(v.y).dump(); }
static Node *qchild(UI &ui, Node *parent, const J &row, int index) {
    Xml x; x.tag="Box"; x.attr["ID"]=row["id"].str("child"+J(index).dump());
    x.attr["Size"]=qpair(qvec(row["size"]));
    x.attr["Offset"]=qpair(qvec(row.has("offset") ? row["offset"] : row["authored_offset"]));
    return ui.create(x,parent,parent->owner,parent->instance);
}
static const Xml *qfind(const Xml &x, const std::string &id) {
    if (x.get("ID")==id) return &x;
    for(size_t i=0;i<x.children.size();++i) { const Xml *found=qfind(x.children[i],id); if(found) return found; }
    return NULL;
}
J c4qVector(Vfs &v, const std::string &family, const J &in) {
    if(family=="C4-QTEXTURE") return c4qTextureVector(v,in);
    if(family=="C4-QLOCALE") return c4qLocaleVector(v,in);
    UI ui(v,3834,2120,2,true); MenuProbe p(ui); p.lua.providerState["native_surface"]=true;
    p.context=ui.create(parseXml("<Context ID='C4q'/>"),NULL,NULL,"C4q");
    J out=J::object();
    if(family=="C4-QNETWORK") {
        J session;
        if(in.has("phase")) {
            require(in["game_type"].str()=="GAME_SINGLE_PLAYER","network fixture mode");
            session=singlePlayerNetworkSession(0); out["members"]=session["members"];
        } else {
            session=singlePlayerNetworkSession(0);
            const char *fields[]={"backend","session","members","transport_mode","pending","joining"};
            for(int i=0;i<6;++i) if(in.has(fields[i])) session[fields[i]]=in[fields[i]];
        }
        if(in.has("connected")) {
            session["members"]=J::array(); if(in["connected"].boolean()) session["members"].add(0);
        }
        p.lua.providerState["c4q_network_session"]=session; p.start();
        if(in.has("connected")) {
            p.global("human",in["human"]); p.global("observer",in["observer"]);
            out["can_show_player"]=p.run("Network.IsPlayerConnected(0) or (human and not observer)")[0]["value"];
        } else {
            J args=J::array(); args.add(in["player"]);
            std::string method=in.has("pending")?"Network.IsPlayerHotJoining":in.has("transport_mode")?"Network.GetPingTime":"Network.IsPlayerConnected";
            J result=p.call(method,args); out["return_values"]=J::array();
            for(size_t i=0;i<result.a.size();++i) out["return_values"].add(result[i]["value"]);
        }
        return out;
    }
    if(family=="C4-QSCROLL") {
        double viewport=in["viewport_height"].num(), content=in.has("child_extent") ? in["child_extent"].num() : in["content_height"].num();
        if(in.has("ratio") || in.has("calculated_ratio")) { content=100; viewport=content*(in.has("ratio")?in["ratio"].num():in["calculated_ratio"].num()); }
        Xml x=parseXml("<ScrollPanel ID='Scroll' Vertical='1'><ScrollBar ID='ScrollBar' Size='10,0' Vertical='1'><Shuttle Size='10,0'/></ScrollBar>"
            "<UpButton ID='Up' Size='10,0'/><DownButton ID='Down' Size='10,0'/><Box ID='Content'/></ScrollPanel>");
        x.attr["Size"]=qpair(Vec(80,viewport)); x.attr["AutoScrollBar"]=in.has("automatic") && !in["automatic"].boolean()?"0":"1";
        Node *n=ui.create(x,p.context,p.context,"C4q"); Node *child=p.context->controls["Content"]; child->size=Vec(80,content);
        p.start();
        if(in.has("explicit_visible")) p.run(std::string("(function() Controls.Up:SetHide(")+(in["explicit_visible"].boolean()?"false":"true")+
            "); Controls.Down:SetHide("+(in["explicit_visible"].boolean()?"false":"true")+"); Controls.ScrollBar:SetHide("+(in["explicit_visible"].boolean()?"false":"true")+") end)()");
        if(in.has("value")) { J args=J::array(); args.add(in["value"]); p.call("Controls.Scroll:SetScrollValue",args); }
        if(in.has("geometry_sequence")) {
            out["ratios"]=J::array(); out["translations"]=J::array(); out["stored_values"]=J::array();
            for(size_t i=0;i<in["geometry_sequence"].a.size();++i) {
                p.global("geometry",in["geometry_sequence"][i]);
                p.run("(function() Controls.Scroll:SetSizeY(geometry[1]); Controls.Content:SetSizeY(geometry[2]); Controls.Scroll:CalculateInternalSize() end)()");
                out["ratios"].add(p.run("Controls.Scroll:GetRatio()")[0]["value"]);
                out["translations"].add(n->translation.y); out["stored_values"].add(p.run("Controls.Scroll:GetScrollValue()")[0]["value"]);
            } return out;
        }
        p.run("Controls.Scroll:CalculateInternalSize()");
        out["content_height"]=n->internal.y; out["ratio"]=p.run("Controls.Scroll:GetRatio()")[0]["value"];
        out["stored_value"]=p.run("Controls.Scroll:GetScrollValue()")[0]["value"]; out["translation"]=n->translation.y;
        out["chrome_visible"]=!n->bar->hidden && !n->up->hidden && !n->down->hidden; out["scroll_disabled"]=n->bar->disabled;
        if(in.has("calculated_ratio")) {
            p.run("(function() local ratio=Controls.Scroll:GetRatio(); if ratio<1 then Controls.Scroll:SetOffsetX(18) else Controls.Scroll:SetOffsetX(0) end end)()");
            out["offset_x"]=n->offset.x; out["callback_continues"]=true;
        }
        return out;
    }
    if(family=="C4-QTEXT") {
        Xml x; x.tag="TextButton"; x.attr["ID"]="Text"; x.attr["Font"]=in["font"].str("TwCenMT16");
        x.attr["Size"]=in.has("old_size") ? qpair(qvec(in["old_size"])) : "0,0"; x.attr["Anchor"]="R,T";
        Node *n=ui.create(x,p.context,p.context,"C4q");
        J args=J::array(); args.add(in.has("glyph") ? J("A") : in.has("new_text") ? in["new_text"] : in["text"]);
        p.start(); p.call("Controls.Text:SetText",args);
        if(in.has("glyph")) {
            const Font &font=*n->run.glyphs[0].font; const Glyph &glyph=*n->run.glyphs[0].glyph;
            out["advance"]=glyph.advance(); out["quad"]=inlineGlyphQuad(glyph,font.spacing,0,font.baseline(),qvec(in["pen"])).json(); return out;
        }
        if(in.has("new_text")) { out["control_size"]=n->size.json(); out["reanchor"]=n->rect.x==ui.screen.x-n->size.x; }
        else out["size"]=n->size.json();
        return out;
    }
    if(family=="C4-QSTACK") {
        if(in.has("source_stack")) {
            Xml source=v.xml(v.resolve("TopPanel.xml")); const Xml *x=qfind(source,in["source_stack"].str());
            require(x!=NULL,"selected source Stack missing"); Xml plain=*x; plain.children.clear();
            Node *n=ui.create(plain,p.context,p.context,"C4q");
            out["growth"]=n->growth; out["padding"]=n->padding; out["offset"]=n->offset.json();
            out["anchor"]=J::array(); out["anchor"].add(std::string(1,n->anchorX)); out["anchor"].add(std::string(1,n->anchorY)); return out;
        }
        Xml stack; stack.tag="Stack"; stack.attr["ID"]="Stack"; stack.attr["StackGrowth"]=in["growth"].str("Right");
        stack.attr["Padding"]=in["padding"].dump();
        if(in.has("anchored_origin")) stack.attr["Offset"]=qpair(qvec(in["anchored_origin"]));
        if(in.has("scenario")) { stack.attr["Offset"]="0,6"; if(in["growth"].str()=="Left") stack.attr["Anchor"]="R,T"; else stack.attr["Offset"]="4,6"; }
        Node *n=ui.create(stack,p.context,p.context,"C4q");
        if(in.has("child_anchor")) {
            Xml x; x.tag="Box"; x.attr["ID"]="Child"; x.attr["Size"]="20,8";
            x.attr["Anchor"]=in["child_anchor"][0].str()+","+in["child_anchor"][1].str();
            x.attr["Offset"]=qpair(qvec(in["offset"]));
            bool vertical=n->growth=="Bottom" || n->growth=="Top";
            x.attr["AnchorSide"]=in["outside_growth_axis"].boolean() ? (vertical ? "I,O" : "O,I") : "I,I";
            Node *c=ui.create(x,n,p.context,"C4q"); out["anchor"]=J::array();
            out["anchor"].add(std::string(1,c->anchorX)); out["anchor"].add(std::string(1,c->anchorY));
            out["offset"]=c->offset.json(); out["order_preserved"]=n->children[0]==c; return out;
        }
        if(in.has("initial_children")) {
            for(size_t i=0;i<in["initial_children"].a.size();++i) { Xml x; x.tag="Box"; x.attr["ID"]=in["initial_children"][i].str(); ui.create(x,n,p.context,"C4q"); }
            Xml row; row.tag="Box"; row.attr["ID"]="Inserted"; p.context->templates["Row"]=row;
            p.start();
            for(size_t i=0;i<in["insertions_at_8"].a.size();++i) {
                p.run("ContextPtr:BuildInstanceForControlAtIndex('Row',{},Controls.Stack,8)");
                n->children[8]->id=in["insertions_at_8"][i].str();
            }
            out["children"]=J::array(); for(size_t i=0;i<n->children.size();++i) out["children"].add(n->children[i]->id); return out;
        }
        if(in.has("calculated_stack_widths")) {
            ui.create(parseXml("<Box ID='Bar'/>"),p.context,p.context,"C4q"); out["source_bar_widths"]=J::array();
            p.start();
            for(size_t i=0;i<in["calculated_stack_widths"].a.size();++i) {
                n->size.x=in["calculated_stack_widths"][i].num();
                p.run("(function() Controls.Bar:SetSizeX(Controls.Stack:GetSizeX()+15) end)()"); out["source_bar_widths"].add(p.context->controls["Bar"]->size.x);
            } return out;
        }
        if(in.has("child_kind")) {
            Node *c=qchild(ui,n,in,0); std::string kind=in["child_kind"].str(); c->hidden=kind=="hidden"; c->outsideX=kind=="outside-x";
            p.start();
            p.run("(function() Controls.Stack:CalculateSize(); Controls.Stack:ReprocessAnchoring() end)()");
            std::vector<DrawItem> items; ui.collectDraw(n,items); bool drawn=false; for(size_t i=0;i<items.size();++i) if(items[i].node==c) drawn=true;
            out["size_contribution"]=n->size.json(); out["drawn"]=drawn;
            Node *sentinel=ui.create(parseXml("<Box Size='1,1'/>"),n,p.context,"C4q"); ui.layout(n);
            out["flow_advance"]=Vec(sentinel->rect.x-n->rect.x,sentinel->rect.y-n->rect.y).json(); return out;
        }
        for(size_t i=0;i<in["children"].a.size();++i) qchild(ui,n,in["children"][i],(int)i);
        ui.create(parseXml("<Box ID='Bar'/>"),p.context,p.context,"C4q"); p.start();
        p.run("(function() Controls.Stack:CalculateSize(); Controls.Stack:ReprocessAnchoring() end)()");
        Vec origin(n->rect.x+(n->growth=="Left"?n->size.x:0),n->rect.y+(n->growth=="Top"?n->size.y:0));
        out["size"]=n->size.json(); out["stack_rect"]=n->rect.json(); out["flow_origin"]=origin.json();
        out["flows"]=J::array(); out["child_rects"]=J::array();
        for(size_t i=0;i<n->children.size();++i) { Node *c=n->children[i]; out["child_rects"].add(c->rect.json()); out["flows"].add(Vec(c->rect.x-origin.x-c->offset.x,c->rect.y-origin.y-c->offset.y).json()); }
        if(in.has("retained_control")) { Node *c=ui.lookup(n,in["retained_control"].str()); require(c!=NULL,"retained control missing"); out["rect"]=c->rect.json(); }
        p.run("(function() Controls.Bar:SetSizeX(Controls.Stack:GetSizeX()+15) end)()"); out["background_width"]=p.context->controls["Bar"]->size.x;
        return out;
    }
    if(family=="C4-QBAR") {
        if(in.has("group")) {
            Xml source=v.xml(v.resolve("TopPanel.xml")); const Xml *group=qfind(source,in["group"].str()+"Box");
            require(group!=NULL,"original progress group absent"); Node *n=ui.create(*group,p.context,p.context,"C4q");
            out["order"]=J::array(); out["fg_alpha_bytes"]=J::array();
            for(size_t i=0;i<n->children.size();++i) {
                Node *c=n->children[i];
                if(c->type=="Bar") {
                    out["size"]=c->size.json(); out["direction"]=c->progressDirection;
                    out["background_enabled"]=!c->chrome[1]->hidden; out["order"].add(c->id);
                    out["fg_alpha_bytes"].add((int)floor(c->chrome[0]->color.a*255+.5));
                } else out["order"].add(c->color.r+c->color.g+c->color.b==0 ? "dark-box" : "light-box");
            } return out;
        }
        Xml x; x.tag="Bar"; x.attr["ID"]="Bar"; x.attr["Direction"]="Up"; x.attr["Size"]=in.has("size")?qpair(qvec(in["size"])):"4,30";
        x.attr["FGColor"]="255,255,255,255"; if(in["background_enabled"].boolean()) x.attr["BGColor"]="0,0,0,255";
        Node *n=ui.create(x,p.context,p.context,"C4q"); n->alpha=in.has("branch_alpha")?in["branch_alpha"].num():1;
        p.context->alpha=in.has("inherited_alpha")?in["inherited_alpha"].num():1;
        for(size_t i=0;i<in["children"].a.size();++i) { Xml child; child.tag="Box"; child.attr["ID"]=in["children"][i].str(); ui.create(child,n,p.context,"C4q"); }
        J args=J::array(); args.add(in.has("percent")?in["percent"]:J(.5)); p.start(); p.call("Controls.Bar:SetPercent",args); ui.layout(n);
        out["stored_percent"]=n->percent; out["foreground_rect"]=n->chrome[0]->rect.json(); out["background_rect"]=n->chrome[1]->rect.json();
        std::vector<DrawItem> items; ui.collectDraw(n,items); out["draw_order"]=J::array(); bool texture=false;
        for(size_t i=0;i<items.size();++i) { Node *c=items[i].node; if(c==n) continue; out["draw_order"].add(c==n->chrome[0]?"foreground-box":c==n->chrome[1]?"background-box":c->id); texture=texture || !c->texture.empty(); }
        out["texture_required"]=texture; return out;
    }
    throw std::runtime_error("NOT RUN: C4q family not yet implemented");
}
}
