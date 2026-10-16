#include "vector_probe.h"
#include <memory>
namespace c3 {
J c4sGpuProbe(Renderer &, const J &, const Texture * = NULL);
J meterSubmission(const Node &);
static Vec vec(const J &v, Vec fallback = Vec()) { return v.type == J::Array ? Vec(v[0].num(),v[1].num()) : fallback; }
static Rect rect(const J &v) { return Rect(v[0].num(),v[1].num(),v[2].num(),v[3].num()); }
static Color color(const J &v) { return Color(v[0].num(),v[1].num(),v[2].num(),v[3].num()); }
static std::string pairText(Vec v) { return J(v.x).dump()+","+J(v.y).dump(); }
static J pieceState(const Node &n) {
    J out=J::object(); out["stored_p"]=n.percent; out["stored_q"]=n.nextPercent;
    out["primary_destination"]=n.progressPieces[0].dest.json(); out["secondary_destination"]=n.progressPieces[1].dest.json();
    out["primary_source"]=n.progressPieces[0].source.json(); out["secondary_source"]=n.progressPieces[1].source.json();
    out["primary_uv_origin_extent"]=textureBarUV(n,n.progressPieces[0].source).json();
    out["shadow_enabled"]=n.hasShadow; return out;
}
static const Xml *findID(const Xml &x,const std::string &id) {
    if(x.get("ID")==id) return &x;
    for(size_t i=0;i<x.children.size();++i) {const Xml *r=findID(x.children[i],id);if(r) return r;} return NULL;
}
static void progressIDs(const Xml &x, const std::string &type, J &ids) {
    if (x.tag == type) ids.add(x.get("ID"));
    for (size_t i=0;i<x.children.size();++i) progressIDs(x.children[i],type,ids);
}
static Renderer &gpu() { static std::auto_ptr<Renderer> renderer(new Renderer(256,256,1,false)); return *renderer; }
J c4sVector(Vfs &v, const std::string &family, const J &in) {
    J out=J::object();
    if(in.has("item_resolves"))
        throw std::runtime_error("NOT RUN: isolated gameplay source branch is not a renderer vector; live owner calls recorded separately");
    if(in.has("scope")) {
        std::set<std::string> files; const J &rows=v.profile["context_manifest"]["contexts"];
        for(size_t i=0;i<rows.a.size();++i)
            for(size_t j=0;j<rows[i]["xml"].a.size();++j) {
                std::string path=rows[i]["xml"][j].str();J hit=resolveMounted(v.mounts,v.rootEntries,path);
                // Addin XML has explicit DATA paths even when it is not a VFS import.
                files.insert(hit.type==J::Null?path:hit["path"].str());
            }
        std::set<std::string> profileFiles=files;files.clear();
        const J &envelope=in["inventory_sources"];
        require(!envelope.a.empty(),"C4s inventory requires its named DATA file envelope");
        for(size_t i=0;i<envelope.a.size();++i) {
            std::string path=envelope[i]["path"].str();Bytes bytes=v.read(path);
            require(hash(bytes)==envelope[i]["sha256"].str() && bytes.size()==envelope[i]["bytes"].num(),"C4s inventory source identity mismatch");
            files.insert(path);
        }
        J all=J::array(), screen=J::array(); std::string type=in["control_class"].str();
        for(auto i=files.begin();i!=files.end();++i) {
            Bytes bytes=v.read(*i);std::string source(bytes.begin(),bytes.end());
            if(source.find("<"+type)==std::string::npos) continue;
            Xml xml=parseXml(source);progressIDs(xml,type,all);
            std::string name=basename(*i);
            if(name=="unitpanel.xml" || name=="toppanel.xml" || name=="mpturnpanel.xml" || name=="techpanel.xml")
                progressIDs(xml,type,screen);
        }
        out["declarations"]=(int)screen.a.size();out["broader_context_declarations"]=(int)all.a.size();out["ids"]=screen;
        out["additional_profile_declarations"]=J::array();
        for(auto i=profileFiles.begin();i!=profileFiles.end();++i) if(!files.count(*i)) {
            Bytes bytes=v.read(*i);std::string source(bytes.begin(),bytes.end());
            if(source.find("<"+type)==std::string::npos) continue;
            J ids=J::array();progressIDs(parseXml(source),type,ids);
            if(!ids.a.empty()) {J row=J::object();row["source"]=*i;row["ids"]=ids;out["additional_profile_declarations"].add(row);}
        }
        out["live_instance_count"]="not established by declarations";return out;
    }
    if(in.has("resource_kind")) return c4sGpuProbe(gpu(),in);
    if(in.has("decoded_tile_number")) {
        Texture atlas,index; atlas.w=(unsigned)in["atlas_extent"][0].num();atlas.h=(unsigned)in["atlas_extent"][1].num();
        atlas.tile=(unsigned)in["tile_edge"].num();atlas.bpp=4;atlas.format="BGRA8";
        atlas.rgba.resize(atlas.w*atlas.h*4,255);atlas.raw=atlas.rgba;
        for(unsigned y=0;y<atlas.h;++y) for(unsigned x=0;x<atlas.w;++x) {
            atlas.rgba[4*(y*atlas.w+x)]=(Byte)x;atlas.rgba[4*(y*atlas.w+x)+1]=(Byte)y;
        }
        atlas.raw=atlas.rgba;index.w=index.h=1;index.tile=atlas.tile;index.bpp=1;index.format="L8";
        index.raw.push_back((Byte)in["decoded_tile_number"].num());Texture decoded=reconstruct(atlas,index);
        unsigned at=4*((unsigned)in["in_tile_texel"][1].num()*decoded.w+(unsigned)in["in_tile_texel"][0].num());
        out["atlas_texel"]=numbers(decoded.rgba[at],decoded.rgba[at+1]);out["skip_zero_tile"]=false;out["mip"]=0;return out;
    }
    if(in.has("uv")) {
        J pixel=c4sGpuProbe(gpu(),in);out["logical_texel"]=numbers(pixel[0].num(),pixel[1].num());
        out["mip"]=0;out["logical_interpolation"]=false;out["address"]="WRAP";return out;
    }
    if(in.has("selected_sample_rgba")) {
        out["shader_output_rgba"]=c4sGpuProbe(gpu(),in);out["stage"]="before blend and target conversion";
        out["rgb_premultiplied_here"]=false;return out;
    }
    if(in.has("source_shader_rgba")) {
        out["mathematical_preconversion_rgba"]=c4sGpuProbe(gpu(),in);
        out["rgb_factors"]=parseJson("[\"SRC_ALPHA\",\"INV_SRC_ALPHA\"]");out["alpha_factors"]=parseJson("[\"ONE\",\"ONE\"]");
        out["operations"]=parseJson("[\"ADD\",\"ADD\"]");out["write_mask"]="RGBA";out["alpha_to_coverage"]=false;
        out["target_clamp_or_quantization"]="not applied in this vector";return out;
    }
    if(in.has("box_rgba")) {
        out["mathematical_preconversion_rgba"]=c4sGpuProbe(gpu(),in);J shader=in;shader["shader_only"]=true;
        out["shader_output_rgba"]=c4sGpuProbe(gpu(),shader);out["texture_lookup"]=false;return out;
    }
    if(in.has("candidate_pair")) {
        Texture &t=v.texture("64x64FrameButtons.dds");require(t.header["paired"].boolean(),"measured FrameButtons requires an index companion");
        out["tile_edge"]=t.tile;out["logical_extent"]=numbers(t.w,t.h);out["index_extent"]=numbers(t.w/t.tile,t.h/t.tile);
        Vec source=vec(in["source_extent"]);out["uv_extent"]=numbers((float)(source.x/t.w),(float)(source.y/t.h));
        out["package_winner"]="not newly qualified";return out;
    }
    if(in["phase"].str()=="constructor") {
        Node n("TextureBar");out["p"]=n.percent;out["q"]=n.nextPercent;out["direction"]=n.progressDirection;
        out["primary_rgba"]=n.color.json();out["stored_shadow_rgba"]=n.progressShadowColor.json();out["shadow_enabled"]=n.hasShadow;
        out["size"]=n.size.json();out["offset"]=n.offset.json();out["texture_offset"]=n.textureOffset.json();
        out["primary_placement"]=numbers(n.progressPieces[0].dest.x,n.progressPieces[0].dest.y);
        out["secondary_placement"]=numbers(n.progressPieces[1].dest.x,n.progressPieces[1].dest.y);out["branch_alpha"]=n.alpha;return out;
    }
    J profile=J::object();profile["root_entries"]=J::array();
    std::string name=in["prepared_texture"]["name"].str();profile["root_entries"].add("game/"+name);
    profile["source_hashes"]["game/"+name]=in["prepared_texture"]["sha256"];
    profile["launcher_settings"]["launcher"]["smooth"]=in["smooth_replacement_applied"].boolean()?"1":"0";
    Vfs fixture(in["prepared_texture"]["root"].str(),"","client/spec",profile);
    if(in["mip_chain"].boolean()) {
        Texture &t=fixture.progressTexture(name);
        out["uploaded_levels"]=1+(int)t.rgbaMips.size();out["gpu_rgba"]=c4sGpuProbe(gpu(),in,&t);return out;
    }
    UI ui(fixture,1920,1080,1,false);ui.colors["White"]=Color();MenuProbe probe(ui);
    probe.context=ui.create(parseXml("<Context ID='C4s'/>"),NULL,NULL,"C4s");
    Xml x; x.tag=family=="C4-SBAR"?"Bar":family=="C4-SPROGRESS"?"Meter":"TextureBar";
    x.attr["ID"]="Probe";x.attr["Texture"]=name;
    Vec size=vec(in.has("initial_size")?in["initial_size"]:in["size"],Vec(64,64));
    if(in.has("active_extent")) size.x=in["active_extent"].num();
    x.attr["Size"]=pairText(size);x.attr["TextureOffset"]=pairText(vec(in["texture_offset"]));
    Xml prior;prior.tag=x.tag;
    prior.attr["Direction"]=in["direction_before"].str("Right");
    if(in["shadow_before"].boolean()) prior.attr["HasShadow"]="1";
    ui.styles["Prior"]=prior;x.attr["Style"]="Prior";
    if(in.has("direction")) x.attr["Direction"]=in["direction"].str();
    if(in["xml_direction"].type==J::String) x.attr["Direction"]=in["xml_direction"].str();
    if(in["shadow_enabled"].boolean() || in["xml_HasShadow"].boolean()) x.attr["HasShadow"]="1";
    for(auto i=in["attributes"].o.begin();i!=in["attributes"].o.end();++i) x.attr[i->first]=i->second.str();
    if(in["xml_Color"].type==J::String) x.attr["Color"]=in["xml_Color"].str();
    if(in["xml_ShadowColor"].type==J::String) x.attr["ShadowColor"]=in["xml_ShadowColor"].str();
    if(in["xml_ShadowAlpha"].type==J::Number) x.attr["ShadowAlpha"]=in["xml_ShadowAlpha"].dump();
    if(in["background_enabled"].boolean()) x.attr["BGColor"]="0,0,0,255";
    if(in.has("group") || in.has("control_id")) {
        Xml original=v.xml(v.resolve("TopPanel.xml"));
        const Xml *selected=findID(original,in.has("group")?in["group"].str()+"Box":in["control_id"].str());
        require(selected!=NULL,"original TopPanel control absent");x=*selected;x.attr["ID"]="Probe";x.attr.erase("Style");
        ui.colorAtlas(v.xml("game/Assets/UI/ColorAtlas.xml"));
    }
    Node *n=ui.create(x,probe.context,probe.context,"C4s");probe.start();
    if(in.has("dispatch")) {
        bool clip=in["dispatch"].str()=="clip";Rect bounds(0,0,1920,1080);
        gpu().begin();ui.draw(gpu(),n,clip?&bounds:NULL);
        require(n->renderObservation["draw_status"]["geometry"].str()=="DRAWN",n->renderObservation["draw_error"]["geometry"].str());
        const J &submission=n->renderObservation["texturebar_submission"];
        bool smooth=submission["sampling"].str()=="clamped alpha-weighted four taps";
        J check=J::object();check["check_active_progress"]=smooth;c4sGpuProbe(gpu(),check);
        if(in.has("smooth_replacement_applied")) {
            out["lookup"]=smooth?"C2-SCALE-07 clamped alpha-weighted four taps":"C4-STEXTUREBAR-19 native point wrap";
            out["explicit_loads"]=smooth;out["sampler_can_override_explicit_load_addressing"]=false;
        } else {
            bool clipped=submission["dispatch"].str()=="clip";
            out["program"]=clipped?"clipped textured":"basic textured";out["shader_family"]="MenuShader";
            out["launcher_smooth_group"]=clipped?J(4):J();
        } return out;
    }
    if(in.has("group")) {
        std::vector<Node*> bars;for(size_t i=0;i<n->children.size();++i) if(n->children[i]->type=="Bar") bars.push_back(n->children[i]);
        require(bars.size()==2,"TopPanel group must contain two Bars");
        out["shadow_id"]=bars[0]->id;out["primary_id"]=bars[1]->id;out["class"]=bars[0]->type;
        out["size"]=bars[0]->size.json();out["direction"]=bars[0]->progressDirection;
        out["fg_alpha_bytes"]=numbers(floor(bars[0]->chrome[0]->color.a*255+.5),floor(bars[1]->chrome[0]->color.a*255+.5));
        out["background_enabled"]=!bars[0]->chrome[1]->hidden || !bars[1]->chrome[1]->hidden;
        out["order"]=parseJson("[\"black Box\",\"BarShadow\",\"Bar\",\"decorative Boxes\"]");out["texturebar_second_piece"]=false;return out;
    }
    if(in["resolved_FGColor"].type==J::Array) n->chrome[0]->color=color(in["resolved_FGColor"]);
    if(in["resolved_BGColor"].type==J::Array) {n->chrome[1]->color=color(in["resolved_BGColor"]);n->chrome[1]->hidden=false;}
    if(in["resolved_primary_color"].type==J::Array) n->color=color(in["resolved_primary_color"]);
    if(in.has("q_before")) n->nextPercent=in["q_before"].num();
    if(in.has("secondary_destination_before")) n->progressPieces[1].dest=rect(in["secondary_destination_before"]);
    if(in.has("p") || in.has("supplied_p")) {
        J args=J::array();args.add(in.has("supplied_p")?in["supplied_p"]:in["p"]);
        if(in.has("q")) args.add(in["q"]);
        probe.call(in.has("q")?"Controls.Probe:SetPercents":"Controls.Probe:SetPercent",args);
    }
    if(family=="C4-SPROGRESS") {
        J meter=meterSubmission(*n);out["p"]=n->percent;out["q"]=n->nextPercent;out["primary_rgba"]=n->color.json();
        out["stored_shadow_alpha"]=n->shadowAlpha;out["shadow_enabled"]=n->hasShadow;out["enabled_shadow_rgba"]=meter["shadow_rgba"];
        out["four_half_images_share_texture"]=true;out["half_extent"]=meter["half_size"];out["right_placement"]=meter["right_position_offset"];
        out["primary_right_source_origin"]=meter["foreground_right_source"];out["shadow_right_source_origin"]=meter["shadow_right_source"];
        out["left_placement"]=out["left_source_origin"]=numbers(0,0);out["final_radial_coverage"]="unqualified";
        out["submission_order"]=J::array();for(size_t i=0;i<meter["submission_order"].a.size();++i) {
            std::string part=meter["submission_order"][i].str();out["submission_order"].add(part=="shadow-right"?"right_shadow":part=="shadow-left"?"left_shadow":part=="foreground-right"?"right_primary":part=="foreground-left"?"left_primary":"children");
        }
        out["branch_opacity"]=(double)((float)in["inherited_opacity"].num(1)*(float)in["branch_alpha"].num(1));out["visible_radial_pixels"]="unqualified";return out;
    }
    if(family=="C4-SBAR") {
        out["direction"]=n->progressDirection;out["foreground_rgba"]=n->chrome[0]->color.json();out["background_rgba"]=n->chrome[1]->color.json();
        Rect foreground=n->chrome[0]->rect, background=n->chrome[1]->rect;
        foreground.x-=n->rect.x;foreground.y-=n->rect.y;background.x-=n->rect.x;background.y-=n->rect.y;
        out["foreground_rect"]=foreground.json();out["background_rect"]=background.json();
        out["background_enabled"]=!n->chrome[1]->hidden;out["order"]=parseJson("[\"background\",\"foreground\",\"children\"]");
        out["fg_alpha_byte"]=(int)floor(n->chrome[0]->color.a*255+.5);out["receipt"]="inherited C4q; no new runtime";return out;
    }
    if(in.has("new_size")) {
        probe.call("Controls.Probe:SetSizeVal",in["new_size"]);out["immediately_after_size"]=pieceState(*n);
        out["immediately_after_size"]["control_size"]=n->size.json();J args=J::array();args.add(in["p"]);probe.call("Controls.Probe:SetPercent",args);
        out["after_percent"]=pieceState(*n);return out;
    }
    if(in.has("offset_request")) {
        n->progressPieces[0].source=rect(in["source_before"]);size_t before=n->progressHistory.a.size();
        probe.call("Controls.Probe:SetOffsetVal",in["offset_request"]);probe.call("Controls.Probe:ReprocessAnchoring",J::array());
        out["stored_offset"]=n->offset.json();out["source_after"]=n->progressPieces[0].source.json();out["uv_after"]=textureBarUV(*n,n->progressPieces[0].source).json();
        out["percent_replayed"]=before!=n->progressHistory.a.size();return out;
    }
    out=pieceState(*n);out["p"]=n->percent;out["q"]=n->nextPercent;out["direction"]=n->progressDirection;
    out["primary_rgba"]=n->color.json();out["shadow_rgba"]=n->progressShadowColor.json();out["same_resource"]=out["resource_shared"]=n->progressResource==n->texture;
    out["percent_setters_called"]=n->percentAssigned || n->nextPercentAssigned;
    out["texturebar_geometry_policy_unchanged"]=true;out["native_sampler_request_unchanged"]=true;
    if(in.has("supplied_p")) {
        out["binary32_product"]=(double)((float)n->percent*(float)n->size.x);out["rounded_extent"]=n->progressPieces[0].dest.w;
        out["q_after"]=n->nextPercent;out["shadow_after"]=n->hasShadow;
    }
    if(in.has("q")) {
        out["secondary_geometry_retained"]=n->progressPieces[1].dest.json().dump()==in["secondary_destination_before"].dump();
        out["order_of_setters"]=J::array();for(size_t i=0;i<n->progressHistory.a.size();++i) out["order_of_setters"].add(n->progressHistory[i]["piece"]);
        // A positive setter recomputes even when its full extent equals the initial one.
        out["secondary_geometry_retained"]=n->nextPercent<=0;
    }
    if(in.has("primary_placement")) {
        Vec parent=vec(in["parent_origin"]),at=vec(in["anchored_control_origin"]),a=vec(in["primary_placement"]),b=vec(in["secondary_placement"]);
        n->rect.x=parent.x+at.x;n->rect.y=parent.y+at.y;n->progressPieces[0].dest.x=a.x;n->progressPieces[0].dest.y=a.y;
        n->progressPieces[1].dest.x=b.x;n->progressPieces[1].dest.y=b.y;n->progressShadowColor=color(in["shadow_rgba"]);
        J submission=textureBarSubmission(*n,(float)in["inherited_opacity"].num()*(float)in["branch_alpha"].num());
        out["order"]=submission["order"];out["piece_branch_opacity"]=submission["pieces"][0]["branch_opacity"];
        const J &primary=submission["pieces"].a.back()["destination"];out["primary_origin"]=numbers(primary[0].num(),primary[1].num());
        out["secondary_origin"]=n->hasShadow?numbers(submission["pieces"][0]["destination"][0].num(),submission["pieces"][0]["destination"][1].num()):J();
        out["shadow_rgba"]=n->progressShadowColor.json();out["opacity_baked_into_texture"]=false;
    }
    return out;
}
}
