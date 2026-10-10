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
static void separatorRects(Node *n, J &out) {
    if (n->type == "Image" && basename(n->texture) == "bar300x2.dds" && n->visible()) out.add(n->rect.json());
    for (size_t i = 0; i < n->children.size(); ++i) separatorRects(n->children[i], out);
}
static J geometryVector(Vfs &v, const J &in) {
    // C2-LAYOUT-15: isolate the unchanged declared Grid from its provider contexts.
    Bytes data = v.read(in["xml_source"].str());
    require(hash(data) == in["xml_sha256"].str(), "menu geometry DATA hash mismatch");
    Xml source = parseXml(std::string(data.begin(), data.end())), context;
    context.tag = source.tag; context.attr = source.attr;
    for (size_t i = 0; i < source.children.size(); ++i)
        if (source.children[i].tag == "Grid" && source.children[i].get("Style").find("Grid9Detail") == 0)
            context.children.push_back(source.children[i]);
    require(context.children.size() == 1, "source must declare one main Grid");
    UI ui(v, in["viewport"][0].num(), in["viewport"][1].num(), in["scale"].num());
    ui.create(context); Node *grid = ui.root->children[0], *stack = ui.lookup(ui.root, "MainStack"), *exit = ui.lookup(ui.root, "ExitButton");
    require(stack && exit && exit->parent == grid, "menu stack/Exit ownership");
    ui.calculate(stack); ui.layout(ui.root);
    J out = J::object(); out["logical_screen"] = ui.screen.json(); out["grid_rect"] = grid->rect.json(); out["stack_rect"] = stack->rect.json();
    out["button_rects"] = J::object(); out["separator_rects"] = J::array();
    for (size_t i = 0; i < stack->children.size(); ++i) {
        Node *button = stack->children[i]; out["button_rects"][button->id] = button->rect.json();
        separatorRects(button, out["separator_rects"]);
    }
    out["button_rects"][exit->id] = exit->rect.json(); separatorRects(exit, out["separator_rects"]);
    if (in.has("query")) {
        Node *n = ui.lookup(ui.root, in["query"].str()); require(n != NULL, "menu geometry query absent"); out["rect"] = n->rect.json();
    }
    require(ui.missing.a.empty(), "menu geometry fixture emitted a diagnostic"); return out;
}
static J captionVector(Vfs &v, const J &in) {
    Node button("GridButton"); button.id = in["button_id"].str(); button.rect = rectangle(in["button_rect"]);
    button.size = Vec(button.rect.w, button.rect.h); button.textOffset = Vec(in["TextOffset"][0].num(), in["TextOffset"][1].num());
    if (in.has("resolved_text")) button.run = measure(v.font(in["font"].str()), in["resolved_text"].str());
    else { button.run.size = Vec(in["measured_label_size"][0].num(), in["measured_label_size"][1].num()); button.run.baseline = (int)in["baseline"].num(); }
    Rect caption = captionRect(button); J out = J::object();
    out["caption_parent"] = button.id; out["caption_anchor"] = "C,C";
    out["text_origin"] = numbers(caption.x, caption.y); out["text_size"] = button.run.size.json();
    out["baseline_from_origin"] = button.run.baseline; out["absolute_baseline_y"] = caption.y + button.run.baseline;
    return out;
}
static std::string xmlPair(const J &value) {
    require(value.a.size() == 2, "expected XML pair"); return value[0].dump() + "," + value[1].dump();
}
static J extentVector(Vfs &v, const J &in) {
    bool grid = in["case"].str() == "nine_slice_center";
    UI ui(v, in["viewport"][0].num(), in["viewport"][1].num(), in["scale"].num(), grid);
    Xml x; x.tag = grid ? "Grid" : "Image"; x.attr["Size"] = xmlPair(in["control_size"]);
    if (grid) x.attr["Style"] = in["style"].str();
    else {
        x.attr["TextureOffset"] = xmlPair(in["TextureOffset"]);
        if (in["StretchMode"].type != J::Null) x.attr["StretchMode"] = in["StretchMode"].str();
        if (in["TextureSize"].type != J::Null) x.attr["TextureSize"] = xmlPair(in["TextureSize"]);
    }
    Node *n = ui.create(x); J out = J::object();
    if (grid) {
        ImageRegions center = nineRegions(n->grid, n->size, ui.screen)["C"];
        out["source_rect"] = center.source.json(); out["destination_rect"] = center.dest.json();
    } else {
        Vec texture(in["logical_texture_size"][0].num(), in["logical_texture_size"][1].num());
        ImageRegions region = imageRegions(n->size, texture, n->textureOffset, n->stretch);
        out["source_rect"] = region.source.json(); out["destination_extent"] = numbers(region.dest.w, region.dest.h);
        out["uv_rect"] = numbers(region.source.x / texture.x, region.source.y / texture.y,
                                  region.source.w / texture.x, region.source.h / texture.y);
    }
    require(ui.missing.a.empty(), "extent fixture emitted a diagnostic"); return out;
}
J c2eVector(Vfs &v, const std::string &family, const J &in) {
    J out = J::object(); std::string kind = in["case"].str();
    if (kind == "clip_support" || kind == "scroll_clip_support") return clipVector(v, in);
    if (kind == "draw_order") return orderVector(v, in);
    if (kind == "menu_geometry" || kind == "menu_geometry_all") return geometryVector(v, in);
    if (kind == "gridbutton_caption") return captionVector(v, in);
    if (kind == "image_extent" || kind == "nine_slice_center") return extentVector(v, in);
    if (kind == "bc1_reference_decode") {
        require(in["decoder_profile"].str() == "D3D11-public-UNORM8-truncate", "unsupported BC1 reference profile");
        std::string hex = in["block_hex"].str(); require(hex.size() == 16, "BC1 block hex length"); Bytes block;
        for (size_t i = 0; i < hex.size(); i += 2) {
            require(isxdigit((unsigned char)hex[i]) && isxdigit((unsigned char)hex[i+1]), "invalid BC1 hex");
            block.push_back((Byte)strtoul(hex.substr(i, 2).c_str(), NULL, 16));
        }
        return bc1Reference(block);
    }
    if (kind == "smooth_lookup_math") {
        int group = (int)in["shader_group"].num();
        require(in["smooth"].num() == 1 && (group == 0 || group == 2 || group == 4 || group == 7 || group == 9 || group == 10), "unsupported smooth shader group");
        return smoothLookupReference(Vec(in["uv"][0].num(), in["uv"][1].num()),
            Vec(in["logical_texture_extent"][0].num(), in["logical_texture_extent"][1].num()), in["taps_rgba"]);
    }
    if (kind == "screen_and_sample") {
        UI ui(v, in["viewport"][0].num(), in["viewport"][1].num(), in["scale"].num(), false);
        Vec physical(in["pixel_index"][0].num() + .5, in["pixel_index"][1].num() + .5);
        out["logical_screen"] = ui.screen.json(); out["physical_sample_center"] = physical.json();
        out["logical_sample_position"] = numbers(physical.x / ui.scale, physical.y / ui.scale); out["projection_scale"] = ui.scale; return out;
    }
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
