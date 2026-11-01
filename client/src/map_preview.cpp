#include "lua_host.h"
namespace c3 {
struct MapReader {
    const Bytes &bytes;
    size_t pos;
    explicit MapReader(const Bytes &b) : bytes(b), pos(0) {}
    void skip(size_t n) { require(n <= bytes.size()-pos, "unsupported/truncated Civ5Map section"); pos += n; }
    unsigned byte() { size_t start = pos; skip(1); return bytes[start]; }
    unsigned number() { size_t start = pos; skip(4); return u32(bytes, start); }
    std::string text(size_t n) {
        size_t start = pos; skip(n); if (!n) return "";
        size_t end = start; while (end < pos && bytes[end]) ++end;
        require(end < pos, "unsupported Civ5Map unterminated string");
        std::string value(bytes.begin()+start, bytes.begin()+end); wide(value); return value;
    }
};
J decodeMapHeader(const Bytes &bytes) {
    MapReader r(bytes); J h = J::object();
    unsigned flags = r.byte(), version = flags & 127;
    require(version == 7 || version == 11 || version == 12, "unsupported Civ5Map version");
    h["version"] = version; h["scenario_present"] = (flags & 128) != 0;
    unsigned w = r.number(), height = r.number();
    require(w && height && w <= 32768 && height <= 32768 && size_t(w)*height <= 32768, "Civ5Map plot limit");
    size_t plots = size_t(w)*height;
    h["width"] = w; h["height"] = height; h["leading_player_marker"] = r.byte(); h["flags"] = r.number();
    unsigned lengths[7]; size_t total = 0;
    for (int i = 0; i < 7; ++i) { lengths[i] = r.number(); total += lengths[i]; }
    require(total >= 1 && total <= 1048576, "Civ5Map metadata limit");
    for (int i = 0; i < 5; ++i) r.skip(lengths[i]);
    h["name"] = r.text(lengths[5]); h["description"] = r.text(lengths[6]); h["world_type"] = "";
    if (version >= 11) { unsigned length = r.number(); require(length <= 64, "Civ5Map world-type limit"); h["world_type"] = r.text(length); }
    r.skip(plots*8);
    h["default_speed"] = ""; h["max_turns"] = 0; h["player_count"] = 0; h["city_state_count"] = 0; h["players"] = J::array();
    if (flags & 128) {
        h["default_speed"] = r.text(64); h["starting_turn"] = r.number(); h["max_turns"] = r.number();
        h["target_score"] = r.number(); h["start_year"] = (int)r.number();
        unsigned majors = r.byte(), minors = r.byte(), teams = r.byte(); r.skip(1);
        h["player_count"] = majors; h["city_state_count"] = minors; h["team_count"] = teams;
        total = 0; for (int i = 0; i < (version == 7 ? 9 : 11); ++i) total += r.number();
        require(total <= 8388608, "Civ5Map scenario payload limit"); r.skip(total);
        size_t pairs = teams ? size_t(teams)*(teams-1)/2 : 0;
        r.skip(5*((pairs+7)/8)); r.skip((size_t(teams)*plots+7)/8);
        if (version >= 11) r.skip(size_t(majors)*256);
        r.skip(size_t(teams)*64);
        for (unsigned i = 0; i < majors; ++i) {
            r.skip(32); if (version >= 11) r.skip(128);
            J player = J::object(); player["civilization"] = r.text(64); r.skip(64); player["era"] = r.text(64);
            r.skip((version == 7 ? 60 : 64)+16); player["team"] = r.byte(); player["playable"] = r.byte() != 0; r.skip(2);
            h["players"].add(player);
        }
        r.skip(size_t(minors)*(version == 7 ? 304 : 436)); r.skip(plots*8);
    }
    require(r.pos == bytes.size(), "unsupported trailing Civ5Map structure"); return h;
}
J mapPreviewFromHeader(const J &h, const J &info) {
    const char *arrays[] = {"world_rows", "game_speed_slots", "era_slots", "victory_slots"};
    for (int i = 0; i < 4; ++i) require(info[arrays[i]].type == J::Array, "missing initialized map info: " + std::string(arrays[i]));
    require(info["standard_gamespeed"].type == J::Number, "missing STANDARD_GAMESPEED");
    const char *numeric[] = {"width", "height", "player_count", "city_state_count", "max_turns"};
    const char *strings[] = {"world_type", "name", "description", "default_speed"};
    for (int i = 0; i < 5; ++i) require(h[numeric[i]].type == J::Number, "map header numeric field missing");
    for (int i = 0; i < 4; ++i) require(h[strings[i]].type == J::String, "map header string field missing");
    require(h["players"].type == J::Array, "map header players missing");
    J out = J::object(); out["MapSize"] = -1; double best = 64000;
    const J &worlds = info["world_rows"];
    for (size_t i = 0; i < worlds.a.size(); ++i) {
        const J &world = worlds[i];
        require(world["ID"].type == J::Number && world["Type"].type == J::String &&
            world["GridWidth"].type == J::Number && world["GridHeight"].type == J::Number, "incomplete Worlds row");
        if (world["Type"].str() == h["world_type"].str()) { out["MapSize"] = world["ID"]; break; }
        double distance = fabs(h["width"].num()*h["height"].num()-world["GridWidth"].num()*world["GridHeight"].num());
        if (distance < best) { best = distance; out["MapSize"] = world["ID"]; }
    }
    out["Name"] = h["name"]; out["Description"] = h["description"]; out["PlayerCount"] = h["player_count"];
    out["CityStateCount"] = h["city_state_count"]; out["MaxTurns"] = h["max_turns"];
    out["DefaultSpeed"] = info["standard_gamespeed"];
    for (size_t i = 0; i < info["game_speed_slots"].a.size(); ++i)
        if (info["game_speed_slots"][i].type == J::String && info["game_speed_slots"][i].str() == h["default_speed"].str()) {
            out["DefaultSpeed"] = (int)i; break;
        }
    out["StartEra"] = ""; bool found = false;
    for (size_t i = 0; i < h["players"].a.size() && !found; ++i) if (h["players"][i]["playable"].boolean())
        for (size_t k = 0; k < info["era_slots"].a.size(); ++k) {
            const J &era = info["era_slots"][k];
            if (era["Type"].type == J::String && era["Type"].str() == h["players"][i]["era"].str()) {
                require(era["Text"].type == J::String, "missing initialized era text"); out["StartEra"] = era["Text"]; found = true; break;
            }
        }
    out["VictoryTypes"] = J::array();
    for (size_t i = 0; i < info["victory_slots"].a.size(); ++i) {
        const J &slot = info["victory_slots"][i]; require(slot.type == J::String || slot.type == J::Null, "invalid victory slot");
        out["VictoryTypes"].add(slot.str());
    }
    return out;
}
static J typeSlots(Database &db, const char *table) {
    J rows = db.query(std::string("SELECT ID, Type FROM ")+table+" ORDER BY ID"), slots = J::array();
    for (size_t i = 0; i < rows.a.size(); ++i) {
        double id = rows[i]["ID"].num(-1); require(id >= 0 && id <= 4096 && floor(id) == id, "invalid initialized info slot");
        while (slots.a.size() <= (size_t)id) slots.add(J());
        require(rows[i]["Type"].type == J::String, "missing initialized info type"); slots[(size_t)id] = rows[i]["Type"];
    }
    return slots;
}
J LuaHost::mapPreview(const std::string &file) {
    if (!effects.has("map_reads")) effects["map_reads"] = J::array();
    J record = J::object(); record["file"] = file; record["decoded_header"] = J();
    size_t index = effects["map_reads"].a.size(); effects["map_reads"].add(record);
    J header;
    if (providerState["map_header_fixtures"].has(file)) {
        require(!providerState["map_source_bindings"].has(file), "map source binding cannot use a header fixture");
        header = providerState["map_header_fixtures"][file];
    }
    else {
        std::string source = file; J binding;
        if ((file.size() > 2 && file[1] == ':') || file.substr(0,2) == "\\\\" || file.substr(0,2) == "//") {
            std::replace(source.begin(), source.end(), '\\', '/');
            require(source.find("..") == std::string::npos, "map preview parent path forbidden");
            const std::string roots[] = {ui.vfs.install, ui.vfs.mods, ui.vfs.user};
            const char *names[] = {"game/", "mods/", "user/"}; bool found = false;
            for (int i = 0; i < 3 && !found; ++i) {
                std::string root = roots[i]; std::replace(root.begin(), root.end(), '\\', '/');
                if (root.empty()) continue;
                if (root[root.size()-1] != '/') root += '/';
                if (lower(source).find(lower(root)) == 0) { source = names[i] + source.substr(root.size()); found = true; }
            }
            if (!found) {
                const J &bindings = providerState["map_source_bindings"];
                require(bindings.type == J::Object && bindings.has(file), "map preview outside declared DATA roots: exact binding absent");
                bool absolute = source.substr(0,2) == "//" || (source.size() > 2 && source[1] == ':' && source[2] == '/' &&
                    ((source[0] >= 'A' && source[0] <= 'Z') || (source[0] >= 'a' && source[0] <= 'z')));
                require(absolute, "map source binding requires an absolute saved identifier");
                binding = bindings[file];
                require(binding.type == J::Object && binding.o.size() == 3 && binding["path"].type == J::String &&
                    binding["bytes"].type == J::Number && binding["bytes"].num() > 0 && binding["bytes"].num() <= 16*1024*1024 &&
                    floor(binding["bytes"].num()) == binding["bytes"].num() && binding["sha256"].type == J::String &&
                    binding["sha256"].s.size() == 64 && binding["sha256"].s.find_first_not_of("0123456789abcdef") == std::string::npos,
                    "malformed map source binding");
                source = binding["path"].str();
                bool declared = false;
                for (int i = 0; i < 3; ++i) if (source.substr(0,5) == names[i] && !roots[i].empty()) declared = true;
                require(declared && source.size() > 5 && source.find("..") == std::string::npos &&
                    source.find_first_of("\\:") == std::string::npos, "invalid map source binding DATA target");
                size_t start = 5;
                for (size_t i = 5; i <= source.size(); ++i) {
                    if (i < source.size()) require((unsigned char)source[i] >= 32, "invalid map source binding DATA target");
                    if (i == source.size() || source[i] == '/') {
                        require(i > start && source[i-1] != '.' && source[i-1] != ' ', "invalid map source binding DATA target");
                        start = i+1;
                    }
                }
            }
        }
        effects["map_reads"][index]["source"] = source;
        std::string physical = ui.vfs.physical(source); WIN32_FILE_ATTRIBUTE_DATA attrs;
        if (!GetFileAttributesExW(wide(physical).c_str(), GetFileExInfoStandard, &attrs)) {
            require(binding.type == J::Null, "bound map source unavailable"); return J();
        }
        require(!(attrs.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) && !attrs.nFileSizeHigh && attrs.nFileSizeLow <= 16*1024*1024,
                "unsupported Civ5Map file size/structure");
        if (binding.type != J::Null) require(attrs.nFileSizeLow == binding["bytes"].num(), "bound map source byte count differs");
        Bytes bytes;
        try { bytes = ui.vfs.read(source); }
        catch (const std::exception &e) {
            if (binding.type == J::Null && (std::string(e.what()).find("cannot read ") == 0 || std::string(e.what()).find("short read ") == 0)) return J();
            throw;
        }
        effects["map_reads"][index]["sha256"] = hash(bytes); effects["map_reads"][index]["bytes"] = (int)bytes.size();
        if (binding.type != J::Null) require(bytes.size() == binding["bytes"].num() && hash(bytes) == binding["sha256"].str(), "bound map source identity differs");
        header = decodeMapHeader(bytes);
    }
    effects["map_reads"][index]["decoded_header"] = header;
    if (!providerState.has("map_info")) {
        J info = J::object(); Database &db = dataView();
        info["world_rows"] = db.query("SELECT ID, Type, GridWidth, GridHeight FROM Worlds");
        info["game_speed_slots"] = typeSlots(db, "GameSpeeds"); info["standard_gamespeed"] = define("STANDARD_GAMESPEED");
        info["victory_slots"] = typeSlots(db, "Victories"); info["era_slots"] = db.query("SELECT * FROM Eras ORDER BY ID");
        for (size_t i = 0; i < info["era_slots"].a.size(); ++i) {
            J &era = info["era_slots"][i]; std::string key = era["Text"].str();
            if (key.empty()) key = era["Description"].str(); era["Text"] = ui.localize(key, J::array());
        }
        providerState["map_info"] = info;
    }
    return mapPreviewFromHeader(header, providerState["map_info"]);
}
void mapPreviewSelfTest(LuaHost &lua, Node *context) {
    // Exercise the real file loader and decoder; only initialized info rows are synthetic.
    struct Fixture {
        LuaHost &lua; std::string roots[3],directory,file; J saved;
        Fixture(LuaHost &host) : lua(host),saved(J::object()) {
            roots[0]=lua.ui.vfs.install;roots[1]=lua.ui.vfs.mods;roots[2]=lua.ui.vfs.user;
            const char *fields[]={"map_header_fixtures","map_source_bindings","map_info"};
            for(int i=0;i<3;++i) if(lua.providerState.has(fields[i])) saved[fields[i]]=lua.providerState[fields[i]];
            std::string relative="client/out/map-preview-selftest-"+J((double)GetCurrentProcessId()).dump()+"-"+J((double)GetTickCount64()).dump();
            wchar_t absolute[MAX_PATH];DWORD n=GetFullPathNameW(wide(relative).c_str(),MAX_PATH,absolute,NULL);
            require(n && n<MAX_PATH,"map self-test path");directory=utf8(absolute);
            require(CreateDirectoryW(absolute,NULL)!=0,"fresh map self-test directory");file=directory+"/fixture.Civ5Map";
            lua.ui.vfs.install=lua.ui.vfs.mods=lua.ui.vfs.user=directory;
            lua.providerState["map_header_fixtures"]=J::object();lua.providerState["map_source_bindings"]=J::object();
        }
        ~Fixture() {
            lua.ui.vfs.install=roots[0];lua.ui.vfs.mods=roots[1];lua.ui.vfs.user=roots[2];
            const char *fields[]={"map_header_fixtures","map_source_bindings","map_info"};
            for(int i=0;i<3;++i) { if(saved.has(fields[i])) lua.providerState[fields[i]]=saved[fields[i]];else lua.providerState.o.erase(fields[i]); }
            DeleteFileW(wide(file).c_str());RemoveDirectoryW(wide(directory).c_str());
        }
    } fixture(lua);
    Bytes bytes(42,0);bytes[0]=7;bytes[1]=2;bytes[5]=1;bytes[34]=2;bytes[38]=2;
    bytes.push_back('N');bytes.push_back(0);bytes.push_back('D');bytes.push_back(0);bytes.resize(bytes.size()+16,0);
    writeFile(fixture.file,bytes);
    lua.providerState["map_info"]=parseJson("{\"world_rows\":[{\"ID\":0,\"Type\":\"WORLDSIZE_DUEL\",\"GridWidth\":2,\"GridHeight\":1}],\"standard_gamespeed\":2,\"game_speed_slots\":[],\"era_slots\":[],\"victory_slots\":[\"VICTORY_TIME\"]}");
    const std::string key="game/fixture.Civ5Map",saved="R:\\Civ5MapRelocationSelfTest\\saved.Civ5Map";
    J binding=J::object();binding["path"]=key;binding["bytes"]=(int)bytes.size();binding["sha256"]=hash(bytes);
    J expected=mapPreviewFromHeader(decodeMapHeader(bytes),lua.providerState["map_info"]);
    J &bindings=lua.providerState["map_source_bindings"];bindings[saved]=binding;
    require(lua.mapPreview(key).dump()==expected.dump() && lua.mapPreview(fixture.file).dump()==expected.dump(),"map original relative/in-root loader");
    require(lua.evaluate(context,"return UI.GetMapPreview("+J(saved).dump()+")").dump()==expected.dump(),"map relocated real decoder through Lua consumer");
    const J &record=lua.effects["map_reads"].a.back();
    require(record["file"].str()==saved && record["source"].str()==key && record["sha256"].str()==hash(bytes) &&
        record["decoded_header"]["width"].num()==2 && record["decoded_header"]["name"].str()=="N","map relocation receipt/decoded header");
    bindings[saved]["path"]="mods/fixture.Civ5Map";require(lua.mapPreview(saved).dump()==expected.dump(),"map declared mods binding");
    bindings[saved]["path"]="user/fixture.Civ5Map";require(lua.mapPreview(saved).dump()==expected.dump(),"map declared user binding");
    bindings[saved]=binding;
    bindings[key]=J::object();bindings[fixture.file]=J::object();
    require(lua.mapPreview(key).dump()==expected.dump() && lua.mapPreview(fixture.file).dump()==expected.dump(),"map bindings do not replace relative/in-root reads");
    const char *targets[]={"game/../fixture.Civ5Map","C:/fixture.Civ5Map","mods//fixture.Civ5Map","user/./fixture.Civ5Map","game/fixture.Civ5Map:stream","game/fixture.Civ5Map.","game/fixture.Civ5Map ","game/","game/\\fixture.Civ5Map","game//server/file.Civ5Map"};
    for(int test=0;test<22;++test) {
        J bad=binding;std::string request=saved;
        if(test<10) bad["path"]=targets[test];
        if(test==10) request=saved+".unknown";
        if(test==11) bad["bytes"]=(int)bytes.size()+1;
        if(test==12) bad["sha256"]=std::string(64,'0');
        if(test==13) bad["path"]="game/missing.Civ5Map";
        if(test==14) bad["bytes"]="62";
        if(test==15) bad["sha256"]="bad";
        if(test==16) bad=J::array();
        if(test==17) bad["path"]="undeclared/fixture.Civ5Map";
        if(test==18) { bad["bytes"]=1.5; }
        if(test==19) { request=saved;std::replace(request.begin(),request.end(),'\\','/'); }
        if(test==20) request=lower(saved);
        if(test==21) bad["unexpected"]=true;
        bindings[saved]=bad;bool rejected=false;
        try { lua.mapPreview(request); } catch(const std::exception &) { rejected=true; }
        require(rejected && lua.effects["map_reads"].a.back()["decoded_header"].type==J::Null,"map binding refusal before decoder");
    }
    bindings[saved]=binding;
    bindings=J::array();bool malformed=false;
    try { lua.mapPreview(saved); } catch(const std::exception &) { malformed=true; }
    require(malformed,"malformed map binding table refused");bindings=J::object();bindings[saved]=binding;
    lua.providerState["map_header_fixtures"][saved]=decodeMapHeader(bytes);malformed=false;
    try { lua.mapPreview(saved); } catch(const std::exception &) { malformed=true; }
    require(malformed,"bound map cannot use a header fixture");lua.providerState["map_header_fixtures"]=J::object();
    size_t reads=lua.effects["map_reads"].a.size();
    require(lua.evaluate(context,"return select('#',UI.GetMapPreview('R:/Civ5MapRelocationSelfTest/missing.LuA'))").num()==0 &&
        lua.effects["map_reads"].a.size()==reads,"map Lua suffix stays zero-result before loader");
    require(lua.evaluate(context,"return select('#',UI.GetMapPreview('game/missing.Civ5Map'))==1 and UI.GetMapPreview('game/missing.Civ5Map')==nil").boolean(),"ordinary missing map stays one nil");
    bytes[0]=6;writeFile(fixture.file,bytes);bindings[saved]["sha256"]=hash(bytes);bool rejected=false;
    try { lua.mapPreview(saved); } catch(const std::exception &e) { rejected=std::string(e.what())=="unsupported Civ5Map version"; }
    require(rejected,"bound verified bytes still require real decoder");
    puts("PASS map preview relocation: real loader/decoder, exact keys, identities, refusals and original nil/zero-result paths");
}
}
