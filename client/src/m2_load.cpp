#include "lua_host.h"
namespace c3 {
Node *UI::loadM2Context(const std::string &instance, Node *parent, const Xml *declaration) {
    std::string request = declaration ? declaration->get("FileName") : instance;
    std::string key = basename(request);
    if (key.size() > 4 && (key.substr(key.size()-4) == ".xml" || key.substr(key.size()-4) == ".lua")) {
        request.resize(request.size()-4); key.resize(key.size()-4);
    }
    J row = J::object(); row["ordinal"] = (int)contextLoads.a.size(); row["instance"] = instance;
    row["parent"] = parent ? J((parent->isContext() ? parent : parent->owner)->instance) : J();
    row["request"] = request; row["status"] = "ATTEMPTED";
    size_t index = contextLoads.a.size(); contextLoads.add(row);
    const J &declared = vfs.profile["context_manifest"]["contexts"];
    const J *record = NULL;
    for (size_t i = 0; i < declared.a.size(); ++i)
        if (basename(declared[i]["request"].str()) == key) { record = &declared[i]; break; }
    try {
        if (key == "vpui_loader" && parent && parent->instance == "ToolTips") {
            Xml xml; xml.tag = "LuaContext"; xml.attr["ID"] = "VPUI_loader";
            Node *n = create(xml, parent, parent, instance);
            contextLoads[index]["status"] = "CONSTRUCTED";
            contextLoads[index]["source_absent_support"] = true;
            contextLoads[index]["error"] = "missing VPUI_loader.lua; context/environment retained (C4-PROFILE-06)";
            issue("M2 paired Lua", contextLoads[index]["error"].str(), n);
            return n;
        }
        require(record != NULL, "M2 context outside declared source envelope: " + request);
        contextLoads[index]["manifest_id"] = (*record)["id"];
        contextLoads[index]["manifest_route"] = (*record)["route"];
        contextLoads[index]["manifest_phase"] = (*record)["phase"];
        contextLoads[index]["xml_candidates"] = (*record)["xml"];
        contextLoads[index]["lua_candidates"] = (*record)["lua"];
        contextLoads[index]["source_hashes"] = (*record)["source_hashes"];
        if (declaration && flag(declaration->get("DeferLoad"))) {
            Node *n = create(*declaration, parent, parent->isContext() ? parent : parent->owner, instance);
            contextLoads[index]["status"] = "DEFERRED"; return n;
        }
        Xml xml; xml.tag = "Context";
        std::string source;
        if (!(*record)["xml"].a.empty()) {
            source = vfs.resolve(request + ".xml");
            bool candidate = false;
            for (size_t i = 0; i < (*record)["xml"].a.size(); ++i) candidate |= source == (*record)["xml"][i].str();
            require(candidate, "selected XML outside C4a candidates: " + source);
            xml = vfs.xml(source);
            contextLoads[index]["xml"] = source;
            contextLoads[index]["xml_sha256"] = hash(vfs.read(source));
        }
        if (declaration) {
            xml.attr["ID"] = declaration->get("ID", xml.get("ID"));
            xml.attr["Hidden"] = declaration->get("Hidden", "0");
        }
        Node *n = create(xml, parent, parent ? (parent->isContext() ? parent : parent->owner) : NULL, instance);
        n->source = source;
        if (!(*record)["lua"].a.empty()) {
            try {
                n->luaSource = vfs.resolve(request + ".lua");
                bool candidate = false;
                for (size_t i = 0; i < (*record)["lua"].a.size(); ++i) candidate |= n->luaSource == (*record)["lua"][i].str();
                require(candidate, "selected Lua outside C4a candidates: " + n->luaSource);
                contextLoads[index]["lua"] = n->luaSource;
                contextLoads[index]["lua_sha256"] = hash(vfs.read(n->luaSource));
            } catch (const std::exception &e) {
                n->luaFailed = true;
                contextLoads[index]["status"] = "LUA SOURCE FAILED";
                contextLoads[index]["error"] = e.what(); issue("M2 paired Lua", e.what(), n); return n;
            }
        }
        contextLoads[index]["status"] = "CONSTRUCTED";
        return n;
    } catch (const std::exception &e) {
        contextLoads[index]["status"] = "SOURCE FAILED";
        contextLoads[index]["error"] = e.what();
        throw;
    }
}
}
