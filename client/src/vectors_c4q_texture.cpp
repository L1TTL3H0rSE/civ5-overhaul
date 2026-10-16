#include "vector_probe.h"
namespace c3 {
static J textureProbe(Vfs &v, const std::string &name, const J &in) {
    UI ui(v,3834,2120,2,false); MenuProbe p(ui); p.lua.providerState["native_surface"]=true;
    p.context=ui.create(parseXml("<Context ID='C4qTexture'><Image ID='Image'/></Context>"),NULL,NULL,"C4qTexture");
    p.start(); J args=J::array(); args.add(name);
    J results=p.call("Controls.Image:SetTextureAndResize",args);
    require(results.a.size()==1 && results[0]["value"].boolean(),"Lua texture load failed");
    Texture &texture=v.texture(name); J out=J::object();
    out["size"]=out["logical_size"]=p.context->controls["Image"]->size.json();
    out["paired"]=texture.header["paired"]; out["marker_tile"]=texture.tile;
    // This client has one decoded image, not the original two GPU handles.
    out["companion_handle"]=texture.header["paired"].boolean()?"index":"base";
    out["base_failure_diagnostic"]=!ui.missing.a.empty();
    out["source"]=v.resolve(name); out["companion_request"]=texture.header["companion_request"];
    std::string companion=texture.header["companion_source"].str();
    if(!companion.empty()) {
        size_t start=companion.find('/')+1, end=companion.find('/',start);
        out["lookup_source"]=companion.substr(start,end-start);
        bool namedLookup=false;
        for(size_t i=0;i<v.selections.a.size();++i)
            if(v.selections[i]["request"].str()==texture.header["companion_request"].str()) namedLookup=true;
        out["same_source_required"]=!namedLookup;
    }
    if(in.has("cached_resource")) {
        size_t lookups=v.selections.a.size(); v.mounts=J::array(); v.rootEntries=J::array();
        Texture &again=v.texture(name);
        out["resource"]=&again==&texture?in["cached_resource"]:J("different resource");
        out["new_lookup"]=v.selections.a.size()!=lookups;
    }
    return out;
}
J c4qTextureVector(Vfs &base, const J &in) {
    if(in.has("prepared_sources")) {
        const J &fixture=in["prepared_sources"]; requireOutputPath(fixture["root"].str());
        J profile=J::object(); profile["m2"]=true; profile["root_entries"]=J::array();
        for(auto i=fixture["identities"].o.begin();i!=fixture["identities"].o.end();++i) {
            profile["root_entries"].add("user/"+i->first); profile["source_hashes"]["user/"+i->first]=i->second;
        }
        Vfs v(base.install,base.mods,"client/spec",profile); v.user=fixture["root"].str();
        return textureProbe(v,fixture["name"].str(),in);
    }
    if(in.has("selected_source")) {
        Bytes bytes=base.read(in["selected_source"].str()); Texture texture=decodeDds(bytes);
        J out=J::object(); out["bytes"]=(int)bytes.size(); out["rgba"]=J::array();
        for(size_t i=0;i<texture.rgba.size();++i) out["rgba"].add(texture.rgba[i]);
        out["marker"]=std::string(bytes.begin()+116,bytes.begin()+121); return out;
    }
    if(in["request"].str()=="Blank.dds") return textureProbe(base,in["request"].str(),in);
    if(in.has("base_load_success"))
        throw std::runtime_error("NOT RUN: manager fallback descriptor/pixels remain unqualified; no success resource synthesized");
    throw std::runtime_error("NOT RUN: full 147-package inventory is analyst DATA evidence, not this Lua control test");
}
}
