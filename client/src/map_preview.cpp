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
    if (providerState["map_header_fixtures"].has(file)) header = providerState["map_header_fixtures"][file];
    else {
        std::string source = file;
        if (file.size() > 2 && file[1] == ':') {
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
            require(found, "map preview outside declared DATA roots");
        }
        effects["map_reads"][index]["source"] = source;
        std::string physical = ui.vfs.physical(source); WIN32_FILE_ATTRIBUTE_DATA attrs;
        if (!GetFileAttributesExW(wide(physical).c_str(), GetFileExInfoStandard, &attrs)) return J();
        require(!(attrs.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) && !attrs.nFileSizeHigh && attrs.nFileSizeLow <= 16*1024*1024,
                "unsupported Civ5Map file size/structure");
        Bytes bytes;
        try { bytes = ui.vfs.read(source); }
        catch (const std::exception &e) {
            if (std::string(e.what()).find("cannot read ") == 0 || std::string(e.what()).find("short read ") == 0) return J();
            throw;
        }
        effects["map_reads"][index]["sha256"] = hash(bytes); effects["map_reads"][index]["bytes"] = (int)bytes.size();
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
}
