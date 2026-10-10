#include "tests.h"
namespace c3 {
static void sourceFacts(const Xml &x, J &out) {
    if (x.tag == "Grid" && x.get("Style").find("Grid9Detail") == 0) out["main_grid_style"] = x.get("Style");
    if (x.tag == "Image" && basename(x.get("Texture")) == "topframe_mainmenu_detail.dds") out["detail_image_declared"] = true;
    for (size_t i = 0; i < x.children.size(); ++i) sourceFacts(x.children[i], out);
}
J c2eVector(Vfs &v, const std::string &family, const J &in) {
    J out = J::object(); std::string kind = in["case"].str();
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
