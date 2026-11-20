#include "m2.h"
namespace c3 {
std::string m2Ownership(Node *node) {
    for (Node *n = node; n; n = n->parent)
        if (n->type == "WorldAnchor") return "map-world-anchor";
    Node *context = node->isContext() ? node : node->owner;
    if (!context) return "unresolved";
    std::string source = basename(context->source);
    if (source == "minimappanel.xml") {
        for (Node *n = node; n && n != context; n = n->parent) if (n->id == "Minimap") return "map-content";
    }
    if (source == "ige_window.xml") {
        for (Node *n = node->parent; n && n != context; n = n->parent)
            if (n->id == "Container") return "conditional-editor-screen";
    }
    const char *screen[] = {"actioninfopanel.xml", "infocorner.xml", "newturn.xml", "turnprocessing.xml",
        "mpturnpanel.xml", "enemyunitpanel.xml", "minimappanel.xml", "techpanel.xml", "toppanel.xml",
        "diplocorner.xml", "notificationpanel.xml", "unitpanel.xml", "ige_window.xml", "cityview.xml", "productionpopup.xml",
        "leaderheadroot.xml", "discussiondialog.xml", "diplotrade.xml", "discussleader.xml",
        // C5u (C5t Q5): the M4 choosers; without them the opened TechTree/EventChoicePopupCity are never drawn or clickable
        "techtree.xml", "eventchoicepopupcity.xml",
        // C5x: the informational splashes queued since the full PopupPriority table (the M4 driver closes them)
        "techawardpopup.xml", "wonderpopup.xml", "newerapopup.xml", "goldenagepopup.xml", "naturalwonderpopup.xml",
        "greatpersonrewardpopup.xml", "goodyhutpopup.xml", "barbariancamppopup.xml", "textpopup.xml"};
    for (int i = 0; i < sizeof(screen)/sizeof(*screen); ++i) if (source == screen[i]) return "screen-hud";
    const char *menus[] = {"gamemenu.xml", "savemenu.xml", "loadmenu.xml", "loadscreen.xml"};
    for (int i = 0; i < sizeof(menus)/sizeof(*menus); ++i) if (source == menus[i]) return "screen-menu";
    const char *world[] = {"citybannermanager.xml", "unitflagmanager.xml", "yieldiconmanager.xml",
        "resourcemanager.xml", "plothelpmanager.xml", "plotpopup.xml"};
    for (int i = 0; i < sizeof(world)/sizeof(*world); ++i) if (source == world[i]) return "map-world";
    return "unresolved";
}
bool m2DrawIncluded(Node *node) {
    std::string ownership=m2Ownership(node);
    if (ownership == "screen-hud" || ownership == "screen-menu") return true;
    for (Node *n = node; n; n = n->parent) if (n->type == "WorldAnchor")
        return n->worldAnchor["qualified"].boolean() && !n->worldAnchor["culled"].boolean() && !n->worldAnchor["render_in_world"].boolean();
    return false;
}
bool m2DrawIncluded(UI &ui,Node *node) {
    if(ui.vfs.profile["play"].boolean() && ui.tipContent && ui.tipRoot && ui.tipRoot->visible())
        for(Node *n=node;n;n=n->parent) if(n==ui.tooltipContext) return true;
    if(!ui.vfs.profile["m2"].boolean() || m2DrawIncluded(node)) return true;
    if(!ui.vfs.profile["play"].boolean() || m2Ownership(node)!="unresolved") return false;
    // A queued original screen owns its descendants; unknown non-screen contexts retain their exclusion.
    for(Node *n=node;n;n=n->parent) {
        if(!ui.popups.empty() && n==ui.popups[0].first) return true;
        for(size_t i=0;i<ui.modals.size();++i) if(n==ui.modals[i]) return true;
    }
    return false;
}
void m2DrawPolicySelfTest() {
    Vfs v("","","client/spec");v.profile["m2"]=true;v.profile["play"]=true;
    UI ui(v,1920,1080,1,false);Node *root=ui.create(parseXml("<Context ID='Unknown'/>"),NULL,NULL);root->source="unknown.xml";
    Node *button=ui.create(parseXml("<Button ID='Test' Size='100,100'/>"),root,root);button->rect=Rect(0,0,100,100);
    require(!m2DrawIncluded(ui,button) && !ui.mouse(root,WM_LBUTTONDOWN,Vec(5,5),Rect(0,0,1920,1080)),"excluded play control must not swallow clicks");
    ui.popups.push_back(std::make_pair(root,1));
    require(m2DrawIncluded(ui,button) && ui.mouse(root,WM_LBUTTONDOWN,Vec(5,5),Rect(0,0,1920,1080)),"active play screen owns drawing and mouse input");
    v.profile["play"]=false;require(!m2DrawIncluded(ui,button),"M2 comparison membership unchanged");v.profile["play"]=true;
    Node *anchor=ui.create(parseXml("<WorldAnchor ID='UnknownWorld'/>"),root,root);
    require(!m2DrawIncluded(ui,anchor),"active screen cannot qualify a world anchor");
}
J m2DrawManifest(UI &ui) {
    std::vector<DrawItem> items; ui.collectDraw(ui.root, items, NULL, 1, false, false);
    J rows = J::array();
    for (size_t i = 0; i < items.size(); ++i) {
        Node *n = items[i].node;
        std::string texture = n->type == "Grid" || n->type == "GridButton" ? n->grid.get("Texture", n->texture) : n->texture;
        bool primitive = items[i].caption || !texture.empty() || ((n->type == "Box" || n->type == "ColorBox" || n->type == "BoxButton") && !flag(n->xml.get("HideBox"))) ||
                         n->type == "Bar" || n->type == "TextureBar" || n->type == "Meter";
        if (!primitive) continue;
        J row = J::object(); row["ordinal"] = (int)i; row["context"] = n->instance;
        row["id"] = n->id; row["type"] = n->type; row["caption"] = items[i].caption;
        row["ownership"] = m2Ownership(n); row["included"] = m2DrawIncluded(ui,n);
        const char *part = items[i].caption ? "caption" : "geometry";
        row["draw_status"] = row["included"].boolean() ? n->renderObservation["draw_status"][part] : J("EXCLUDED by ownership");
        row["draw_error"] = n->renderObservation["draw_error"][part];
        row["rect"] = n->rect.json(); row["physical_rect"] = numbers(n->rect.x*ui.scale, n->rect.y*ui.scale, n->rect.w*ui.scale, n->rect.h*ui.scale);
        row["clip"] = items[i].clip.json(); row["text"] = n->assigned ? J(n->text) : J();
        const Rect &clip=items[i].clip;row["physical_clip"]=numbers(clip.x*ui.scale,clip.y*ui.scale,clip.w*ui.scale,clip.h*ui.scale);
        row["effective_alpha"]=items[i].caption ? n->renderObservation["text_draw_alpha"].num() : items[i].opacity*n->color.a;
        row["display_text"]=n->assigned ? J(n->run.visible) : J();
        J drawn=items[i].caption ? n->renderObservation["text_draw_bounds"] : n->rect.json();
        if (n->type == "TextureBar") {
            const J &pieces=n->renderObservation["texturebar_submission"]["pieces"];
            double alpha=0;Rect bounds(n->rect.x,n->rect.y,0,0);
            for(size_t p=0;p<pieces.a.size();++p) {
                const J &piece=pieces[p], &d=piece["destination"];
                double a=piece["rgba"][3].num()*piece["branch_opacity"].num();
                if(d[2].num()<=0 || d[3].num()<=0 || a<=0) continue;
                if(alpha==0) bounds=Rect(d[0].num(),d[1].num(),d[2].num(),d[3].num());
                else {
                    double left=std::min(bounds.x,d[0].num()),top=std::min(bounds.y,d[1].num());
                    bounds=Rect(left,top,std::max(bounds.x+bounds.w,d[0].num()+d[2].num())-left,
                        std::max(bounds.y+bounds.h,d[1].num()+d[3].num())-top);
                }
                alpha=std::max(alpha,a);
            }
            drawn=bounds.json();row["effective_alpha"]=alpha;
        }
        row["physical_draw_rect"]=J();
        if(drawn.type!=J::Null) {
            require(drawn.a.size()==4,"observed draw rectangle");
            row["physical_draw_rect"]=numbers(drawn[0].num()*ui.scale,drawn[1].num()*ui.scale,drawn[2].num()*ui.scale,drawn[3].num()*ui.scale);
        }
        row["xml_line"] = (int)n->xml.sourceLine; row["xml_offset"] = (double)n->xml.sourceOffset;
        row["percent"] = n->percentAssigned ? J(n->percent) : J();
        row["next_percent"] = n->nextPercentAssigned ? J(n->nextPercent) : J();
        if (n->type == "TextureBar") row["texturebar"] = n->renderObservation["texturebar_submission"];
        row["checked"] = n->checked; row["value"] = n->value;
        row["texture"] = texture; row["state"] = "candidate controls; expected region geometry NOT SEALED";
        rows.add(row);
    }
    return rows;
}
}
