#include "tests.h"
namespace c3 {
static Rect rectangle(const J &a) {
    require(a.a.size() == 4, "expected rectangle"); return Rect(a[0].num(), a[1].num(), a[2].num(), a[3].num());
}
static Node *drawNode(const J &input, Node *parent) {
    Node *n = new Node(input["type"].str("Container")); n->parent = parent;
    if (parent) parent->children.push_back(n);
    n->id = input["id"].str(); n->hidden = input["Hidden"].boolean(); n->noClip = input["NoClip"].boolean();
    n->vertical = input["Vertical"].boolean(); n->xml.attr["FullClip"] = input["FullClip"].boolean() ? "1" : "0";
    n->rect = input.has("rect") ? rectangle(input["rect"]) : Rect(0, 0, 10, 10); n->size = Vec(n->rect.w, n->rect.h);
    std::vector<std::string> side = tokens(input["AnchorSide"].str("I,I"));
    require(side.size() == 2, "expected AnchorSide pair"); n->outsideX = side[0] == "O"; n->outsideY = side[1] == "O";
    return n;
}
static J clipVector(Vfs &v, const J &in) {
    UI ui(v, in["viewport"][0].num(), in["viewport"][1].num(), in["scale"].num(), false);
    Node *caller = NULL;
    if (in["caller_dispatch"].str() == "generic") caller = new Node("Container");
    Node *receiver = drawNode(in["receiver"], caller), *child = drawNode(in["child"], receiver);
    ui.root = caller ? caller : receiver;
    Rect clip; const Rect *incoming = NULL;
    if (in["incoming_clip"].type != J::Null) { clip = rectangle(in["incoming_clip"]); incoming = &clip; }
    std::vector<DrawItem> items; ui.collectDraw(ui.root, items, incoming);
    J out = J::object(); out["child_path_clip"] = child->renderObservation["incoming_clip"];
    Rect visible = intersect(child->rect, Rect(0, 0, ui.screen.x, ui.screen.y));
    if (out["child_path_clip"].type != J::Null) visible = intersect(visible, rectangle(out["child_path_clip"]));
    out["visible_rect"] = visible.w > 0 && visible.h > 0 ? visible.json() : J();
    if (receiver->type == "ScrollPanel") out["child_uses_scrolling_origin"] = scrollsWithParent(child);
    return out;
}
static J orderVector(Vfs &v, const J &in) {
    UI ui(v, in["viewport"][0].num(), in["viewport"][1].num(), in["scale"].num(), false);
    J source = J::object(); source["type"] = in["receiver_type"]; source["id"] = in["receiver_id"];
    ui.root = drawNode(source, NULL); ui.root->assigned = in["built_in_caption"].type != J::Null;
    for (size_t i = 0; i < in["children"].a.size(); ++i) drawNode(in["children"][i], ui.root);
    std::vector<DrawItem> items; ui.collectDraw(ui.root, items);
    J out = J::object(); out["primitive_order"] = J::array();
    for (size_t i = 0; i < items.size(); ++i) {
        Node *n = items[i].node;
        if (items[i].caption) out["primitive_order"].add(in["built_in_caption"]);
        else if (n->type == "GridButton") out["primitive_order"].add(n->id + ".grid");
        else if (n->type == "Grid" || n->type == "Image") out["primitive_order"].add(n->id + ".primitive");
    }
    return out;
}
static void sourceFacts(const Xml &x, J &out) {
    if (x.tag == "Grid" && x.get("Style").find("Grid9Detail") == 0) out["main_grid_style"] = x.get("Style");
    if (x.tag == "Image" && basename(x.get("Texture")) == "topframe_mainmenu_detail.dds") out["detail_image_declared"] = true;
    for (size_t i = 0; i < x.children.size(); ++i) sourceFacts(x.children[i], out);
}
J c2eVector(Vfs &v, const std::string &family, const J &in) {
    J out = J::object(); std::string kind = in["case"].str();
    if (kind == "clip_support" || kind == "scroll_clip_support") return clipVector(v, in);
    if (kind == "draw_order") return orderVector(v, in);
    if (kind == "skin_set_filter") {
        out["retained_skin_ids"] = J::array();
        for (size_t i = 0; i < in["registered_skins"].a.size(); ++i) {
            const J &skin = in["registered_skins"][i];
            if (eligibleSkin(skin["attributes"], in["selected_set"].str(), in["current_platform"].str(), in["criteria"]))
                out["retained_skin_ids"].add(skin["id"]);
        }
    } else if (kind == "menu_source_selection") {
        // C2-LOAD-25/26: use descriptor attributes and the ordinary mount resolver.
        J root = J::array(), registered = J::array(), profile = J::object();
        profile["selected_ui_set"] = in["selected_set"]; profile["current_platform"] = in["current_platform"];
        for (size_t i = 0; i < in["known_mainmenu_candidates"].a.size(); ++i) {
            std::string path = in["known_mainmenu_candidates"][i].str();
            if (path.find("game/Assets/UI/") == 0) root.add(path);
            else {
                size_t end = path.find("/UI/"); require(end != std::string::npos, "candidate has no UI root");
                bool found = false;
                for (size_t j = 0; j < v.profile["packages"].a.size(); ++j) {
                    const J &pkg = v.profile["packages"][j]; std::string descriptor = pkg["descriptor"].str();
                    if (descriptor.substr(0, descriptor.find_last_of('/')) != path.substr(0, end)) continue;
                    Xml doc = v.xml(descriptor);
                    for (size_t k = 0; k < doc.children.size(); ++k) if (doc.children[k].tag == "UISkin") {
                        J mount = J::object(); mount["name"] = descriptor; mount["skin"] = J::object();
                        for (std::map<std::string,std::string>::const_iterator a = doc.children[k].attr.begin(); a != doc.children[k].attr.end(); ++a)
                            mount["skin"][a->first] = a->second;
                        mount["ui_priority"] = pkg["priority"]; mount["entries"] = J::array(); mount["entries"].add(path);
                        registered.add(mount); found = true;
                    }
                }
                require(found, "candidate package unavailable");
            }
        }
        if (!in["overriding_imports"].a.empty()) {
            J imports = J::object(); imports["name"] = "Modding"; imports["entries"] = in["overriding_imports"]; registered.add(imports);
        }
        J selected = resolveMounted(orderMounts(eligibleMounts(registered, profile)), root, "MainMenu.xml");
        require(selected.has("path"), "no selected menu"); out["selected_xml"] = selected["path"];
        out["detail_image_declared"] = false; sourceFacts(v.xml(selected["path"].str()), out);
    } else throw std::runtime_error("C2e stimulus not yet implemented: " + family + "/" + kind);
    return out;
}
}
