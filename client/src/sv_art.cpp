#include "sv_art.h"
namespace c3 {
static std::string table(const std::string &category) {
    const char *categories[] = {"Terrain","Feature","Resource","Improvement","Unit"};
    const char *tables[] = {"Terrains","Features","Resources","Improvements","Units"};
    for (int i=0;i<5;++i) if (category == categories[i]) return tables[i];
    throw std::runtime_error("no strategic category table: " + category);
}
J svArtLookup(Database &db, const std::string &category, const J &key) {
    J args = J::array(); args.add(category); args.add(key);
    return db.query("SELECT b.Type,b.ID,b." + std::string(category == "Unit" ? "UnitArtInfo" : "ArtDefineTag") +
        " AS tag,s.Asset FROM " + table(category) + " b LEFT JOIN ArtDefine_StrategicView s ON s.TileType=? AND s.StrategicViewType=b." +
        (category == "Unit" ? "UnitArtInfo" : "ArtDefineTag") + " WHERE b." + (key.type == J::String ? "Type" : "ID") + "=? ORDER BY s.Asset",args);
}
std::string svReliefArt(const std::string &relief, const std::string &terrain) {
    require(relief == "hills" || relief == "mountains","eligible relief branch required");
    std::string base = relief == "hills" ? "SV_Hills" : "SV_Mountains";
    if (terrain == "TERRAIN_SNOW") base += "_on_snow";
    else if (relief == "hills" && terrain == "TERRAIN_TUNDRA") base += "_on_tundra";
    return base + ".dds";
}
J svMipPlan(unsigned width,unsigned height,unsigned mips,bool hd) {
    require(width && height && mips,"nonempty DDS mip chain");
    unsigned skip = !hd && mips>1 ? 1 : 0;
    J out = J::object(); out["first_original_mip"] = skip; out["upload_mips"] = mips-skip;
    out["upload_size"] = numbers(skip ? std::max(1u,width/2) : width,skip ? std::max(1u,height/2) : height);
    return out;
}
SvArt::SvArt(Vfs &v) : vfs(v), envelope(jsonFile("client/spec/sv-assets.json")), reads(J::array()), qualifications(J::array()) {}
void SvArt::qualify(const J &coreRow,const std::string &category) {
    std::string name=coreRow["Asset"].str();
    for (size_t i=0;i<envelope["requests"].a.size();++i)
        if (lower(envelope["requests"][i]["name"].str())==lower(name)) return;
    require(vfs.profile["sv"].boolean() && !name.empty(),"CL3 DATA profile required");
    J paths=J::array();std::set<std::string> unique;
    for (size_t i=0;i<=vfs.mounts.a.size();++i) {
        const J &entries=i==vfs.mounts.a.size() ? vfs.rootEntries : vfs.mounts[i]["entries"];
        for (size_t j=0;j<entries.a.size();++j) {
            std::string path=entries[j].type==J::String ? entries[j].str() : entries[j]["path"].str();
            if (basename(path)==lower(name) && unique.insert(path).second) paths.add(path);
        }
    }
    require(!paths.a.empty(),"CL3 resource asset absent from eligible mounts: "+name);
    J files=J::array(),containersToAdd=J::array();std::string digest;
    for (size_t i=0;i<paths.a.size();++i) {
        std::string path=paths[i].str();Bytes bytes=vfs.read(path);Texture t=decodeDds(bytes,false);
        std::string current=hash(bytes);
        require(i==0 || current==digest,"UNKNOWN CL3 resource mount winner: "+name);digest=current;
        J file=J::object();file["path"]=path;file["bytes"]=(double)bytes.size();file["sha256"]=digest;file["kind"]="texture";
        file["dds"]["width"]=t.w;file["dds"]["height"]=t.h;file["dds"]["format"]=t.format;file["dds"]["mip_count"]=t.header["mip_count"];
        size_t separator=path.find("::");
        if (separator!=std::string::npos) {
            std::string container=path.substr(0,separator);Bytes packed=vfs.read(container);
            file["container"]=container;J identity=J::object();identity["path"]=container;
            identity["sha256"]=hash(packed);identity["bytes"]=(double)packed.size();containersToAdd.add(identity);
        }
        file["qualification"]="CL3 DATA extension; installed bytes through own VFS/DDS loader; native capture profile NOT VERIFIED";
        files.add(file);
    }
    J request=J::object();request["name"]=name;request["candidates"]=paths;envelope["requests"].add(request);
    for (size_t i=0;i<files.a.size();++i) envelope["files"].add(files[i]);
    for (size_t i=0;i<containersToAdd.a.size();++i) envelope["containers"].add(containersToAdd[i]);
    J record=J::object();record["core_row"]=coreRow;record["category"]=category;record["database"]=vfs.profile["core"]["database"];
    record["files"]=files;record["containers"]=containersToAdd;qualifications.add(record);
}
static void put32(Bytes &bytes,size_t offset,unsigned value) {
    for (int i=0;i<4;++i) bytes[offset+i] = (Byte)(value>>(8*i));
}
Texture &SvArt::texture(const std::string &name,bool hd) {
    std::string key = lower(name)+(hd ? ":HD" : ":SD");
    if (textures.count(key)) return textures[key][0];
    const J *request = NULL;
    for (size_t i=0;i<envelope["requests"].a.size();++i)
        if (lower(envelope["requests"][i]["name"].str())==lower(name)) request=&envelope["requests"][i];
    require(request && !(*request)["candidates"].a.empty(),"asset outside pinned C6 envelope: "+name);
    const J *file = NULL; std::string digest;
    for (size_t c=0;c<(*request)["candidates"].a.size();++c) {
        std::string path=(*request)["candidates"][c].str(); const J *candidate=NULL;
        for (size_t i=0;i<envelope["files"].a.size();++i)
            if (envelope["files"][i]["path"].str()==path) candidate=&envelope["files"][i];
        require(candidate != NULL,"candidate identity missing");
        if (file) require(digest==(*candidate)["sha256"].str(),"UNKNOWN strategic asset mount winner: "+name);
        else { file=candidate; digest=(*file)["sha256"].str(); }
    }
    std::string container=(*file)["container"].str();
    if (!container.empty() && !containers.count(container)) {
        const J *identity=NULL;
        for (size_t i=0;i<envelope["containers"].a.size();++i)
            if (envelope["containers"][i]["path"].str()==container) identity=&envelope["containers"][i];
        require(identity && hash(vfs.read(container))==(*identity)["sha256"].str(),"strategic FPK identity mismatch");
        containers.insert(container);
    }
    Bytes bytes=vfs.read((*file)["path"].str());
    require(hash(bytes)==digest && bytes.size()==(*file)["bytes"].num(),"strategic DDS identity mismatch");
    Texture header=decodeDds(bytes,false);
    require(header.w==(*file)["dds"]["width"].num() && header.h==(*file)["dds"]["height"].num() &&
        header.format==(*file)["dds"]["format"].str() && header.header["mip_count"].num()==(*file)["dds"]["mip_count"].num(),"DDS envelope changed");
    unsigned mips=std::max(1u,(unsigned)header.header["mip_count"].num()), w=header.w,h=header.h;
    J plan=svMipPlan(w,h,mips,hd); size_t offset=128;
    std::vector<Texture> levels;
    for (unsigned i=0;i<mips;++i) {
        size_t size=header.format=="BGRA8" ? size_t(w)*h*4 : size_t((w+3)/4)*((h+3)/4)*(header.format=="DXT1" ? 8 : 16);
        require(size<=bytes.size()-offset,"DDS mip payload truncated");
        if (i >= plan["first_original_mip"].num()) {
            Bytes mip(bytes.begin(),bytes.begin()+128); put32(mip,12,h); put32(mip,16,w); put32(mip,28,1);
            mip.insert(mip.end(),bytes.begin()+offset,bytes.begin()+offset+size); levels.push_back(decodeDds(mip));
        }
        offset+=size; w=std::max(1u,w/2);h=std::max(1u,h/2);
    }
    J row=*file; row["requested_name"]=name; row["mip_plan"]=plan;
    row["decoded_levels"]=(int)levels.size();
    row["renderer_limit"]="C6d normal pass uploads every selected mip; inherited resource sprite uses first selected mip; native target NOT VERIFIED";
    reads.add(row);textures[key]=levels; return textures[key][0];
}
const std::vector<Texture> &SvArt::mips(const std::string &name,bool hd) {
    texture(name,hd);return textures[lower(name)+(hd ? ":HD" : ":SD")];
}
J svArtVector(Vfs &v,LuaHost &lua,const J &in) {
    J out=J::object(); Database &db=lua.dataView();
    if (in.has("asset")) {
        Bytes bytes=v.read(in["asset"].str());Texture t=decodeDds(bytes);
        out["bytes"]=(double)bytes.size();out["sha256"]=hash(bytes);
        out["dds"]["width"]=t.w;out["dds"]["height"]=t.h;out["dds"]["format"]=t.format;out["dds"]["mip_count"]=t.header["mip_count"];
    } else if (in.has("dds_size")) out=svMipPlan((unsigned)in["dds_size"][0].num(),(unsigned)in["dds_size"][1].num(),(unsigned)in["mips"].num(),in["HD"].boolean());
    else if (in.has("eligible_relief")) out["asset"]=svReliefArt(in["eligible_relief"].str(),in["terrain"].str());
    else if (in.has("table") || in.has("terrain")) {
        std::string category=in.has("terrain") ? "Terrain" : in["tile_type"].str();
        J rows=svArtLookup(db,category,in.has("terrain") ? in["terrain"] : in["type"]); out["asset_candidates"]=J::array();
        for (size_t i=0;i<rows.a.size();++i) {
            if (in.has("art_tag")) require(rows[i]["tag"].str()==in["art_tag"].str(),"DATA ArtDefineTag mismatch");
            if (rows[i]["Asset"].type==J::String) out["asset_candidates"].add(rows[i]["Asset"]);
        }
    } else if (in.has("tile_type")) {
        J args=J::array();args.add(in["tile_type"]);
        out["row_count"]=db.query("SELECT COUNT(*) AS n FROM ArtDefine_StrategicView WHERE TileType=?",args)[0]["n"];
    } else if (in.has("unit_type")) {
        J args=J::array();args.add(in["unit_type"]);
        J row=db.query("SELECT UnitArtInfo,UnitFlagAtlas,UnitFlagIconOffset FROM Units WHERE Type=?",args)[0];
        out["unit_art_info"]=row["UnitArtInfo"];out["flag_atlas"]=row["UnitFlagAtlas"];out["flag_icon_offset"]=row["UnitFlagIconOffset"];
        out["renderer_override_resolved"]=false;
    } else if (in["layer"].str()=="city-base") out["asset"]="SV_Ancient_Africa_Large_City.dds";
    else if (in["request"].str()=="movement-texture-list") {
        const char *names[]={"SV_MovementNodeOneTurn.dds","SV_MovementNodeTwoTurns.dds","SV_MovementNodeThreeTurns.dds",
            "SV_MovementNodeInaccessible.dds","SV_MovementNodeEmbark.dds","SV_MovementNodeAttack.dds","SV_swappingNode.dds",
            "SV_MovementNodeAttack_GLOW.dds","SV_MovementNodeEmbark_GLOW.dds","SV_swappingGLOW.dds"};
        out["ordered_assets"]=J::array();for (int i=0;i<10;++i) out["ordered_assets"].add(names[i]);
    } else out["not_run"]="No qualified strategic asset operation";
    return out;
}
}
namespace c3 {
double svArtTextureBytes(const std::map<std::string, std::vector<Texture> > &textures);
double SvArt::textureBytes() const { return svArtTextureBytes(textures); }
}
