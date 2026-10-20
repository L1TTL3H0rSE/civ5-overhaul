#include "c5t_world.h"
#include "c6_world.h"
#include "sv_click.h"
#include "sv_layers.h"
#include "sv_geometry.h"
#include "lua_host.h"
#include "../../host/core/civ5core64.h"
namespace c3 {
std::string m2Ownership(Node *node);
// C5t stage 3: the C6b-C6f strategic view as the world of the live M3/M4 session. One scene per process
// (the M2 one); the camera is the declared C6c test camera (no restored native camera is claimed).
static SvScene *worldScene = NULL;
static J worldCamera, worldSnapshot;
static double worldKey = -1;
template<class T> static T bridge(const char *name) {
    T fn = (T)GetProcAddress(GetModuleHandleA("civ5core64.dll"), name); require(fn != NULL, std::string("C5t core export missing: ") + name); return fn;
}
static J core(LuaHost &lua, const char *name) {
    typedef const char *(__cdecl *Read)(civ5core_handle);
    const char *raw = bridge<Read>(name)(lua.coreHandle); require(raw != NULL, std::string("C5t core read failed: ") + name); return parseJson(raw);
}
J c5tStrategicProjection(const J &basis, const J &camera, int height) {
    // C6-CAMERA-04: componentwise scale/offset from two paired (artwork, world) samples. The pairing (plot centres (0,0)
    // and (1,1): C6 artwork centre with the C6h world XY of the same plot) is the client's; native B6 pairing is UNKNOWN.
    Vec art[2] = {svCenter(0, 0, height), svCenter(1, 1, height)};
    J world[2] = {c6WorldXY(basis, c6Cube(0, 0)), c6WorldXY(basis, c6Cube(1, 1))};
    J p = J::object(), &cal = p["calibration"];
    double scale[2] = {(world[0][0].num()-world[1][0].num())/(art[0].x-art[1].x), (world[0][1].num()-world[1][1].num())/(art[0].y-art[1].y)};
    cal["scale"] = numbers(scale[0], scale[1]);
    cal["offset"] = numbers(world[0][0].num()-scale[0]*art[0].x, world[0][1].num()-scale[1]*art[0].y);
    cal["samples"] = J::array();
    for (int i = 0; i < 2; ++i) { J s = J::object(); s["art"] = art[i].json(); s["world"] = numbers(world[i][0].num(), world[i][1].num()); cal["samples"].add(s); }
    p["wrap_art_translations"] = J::array(); p["wrap_art_translations"].add(numbers(0, 0));
    p["viewport"] = camera["renderer_viewport"]; p["pan"] = camera["pan"]; p["zoom"] = camera["zoom"];
    p["extents"] = numbers(0, 0, 0, 0); p["render_in_world"] = false;
    p["provenance"] = "C5t: C6-CAMERA-04 formula, client-paired plot samples (0,0)/(1,1); C4l strategic branch ignores world Z; native B6 pairing UNKNOWN, not pixel-exact";
    return p;
}
void c5tWorldBind(SvScene *scene, const J &camera) { worldScene = scene; worldCamera = camera; worldKey = -1; worldSnapshot = J(); }
bool c5tWorldActive() { return worldScene != NULL; }
// Anchors keep their stored world position; the strategic branch is re-projected every frame (the camera owns it).
static void anchors(LuaHost &lua, Node *n, J &counts) {
    if (n->type == "WorldAnchor" && n->worldAnchor["world_position"].a.size() == 3 && n->worldAnchor["world_position"][0].type == J::Number &&
        n->worldAnchor["world_position"][1].type == J::Number) {
        J position = n->worldAnchor["world_position"]; bool z = position[2].type != J::Number;
        J projected = c6StrategicAnchor(position, lua.providerState["world_anchor_projection"]);
        projected["qualified"] = true; projected["world_position"] = position; projected["render_in_world"] = false;
        if (z) projected["z_unresolved_ignored_in_strategic"] = true;
        n->worldAnchor = projected;
        std::string owner = n->owner ? basename(n->owner->source) : "";
        J &row = counts[owner.empty() ? "unowned" : owner];
        row["anchors"] = row["anchors"].num() + 1;
        if (!projected["culled"].boolean() && n->visible()) row["on_screen_visible"] = row["on_screen_visible"].num() + 1;
        if (z) row["z_unresolved"] = row["z_unresolved"].num() + 1;
    }
    for (size_t i = 0; i < n->children.size(); ++i) anchors(lua, n->children[i], counts);
}
J c5tWorldUpdate(UI &ui, LuaHost &lua) {
    if (!worldScene) return J();
    J row = J::object();
    bool pending = lua.providerState["m3_pending"].boolean();
    // C5u: CONTRACT row 58 (bundle CL25+) admits the snapshot's reads inside a returned decision; there the snapshot is
    // re-read once on entering the decision. Older bundles refuse them (CL8): the last snapshot is drawn, named stale.
    const std::string abi = ui.vfs.profile["core"]["abi"].str();
    bool decisionReads = abi.compare(0, 2, "CL") == 0 && atoi(abi.c_str() + 2) >= 25;
    double key = 2.0 * lua.effects["cl5_commands"].a.size() + (pending && decisionReads ? 1 : 0);
    if ((!pending || decisionReads) && lua.coreFailure.empty() && key != worldKey) {
        try { worldSnapshot = svPlotSnapshot(lua); worldKey = key; worldScene->prepare(ui, worldSnapshot, worldCamera); }
        catch (const std::exception &e) { row["snapshot_error"] = e.what(); }
    }
    row["snapshot_turn"] = worldSnapshot["turn"]; row["snapshot_commands"] = worldKey; row["stale_in_decision"] = pending && !decisionReads && worldKey >= 0; row["decision_reads"] = decisionReads;
    row["snapshot_counts"] = worldSnapshot["counts"]; row["layers"] = worldScene->report["layers"];
    row["render_mode"] = lua.providerState["loaded_state"]["render_mode"];
    if (lua.providerState["loaded_state"]["render_mode"].num() == 2 && lua.providerState.has("world_anchor_projection")) {
        J counts = J::object(); anchors(lua, ui.root, counts); row["anchors"] = counts;
    }
    return row;
}
void c5tWorldDraw(Renderer &renderer) { if (worldScene && worldKey >= 0) worldScene->draw(renderer); }
// Drawn banners after layout: CityBannerManager anchors on screen whose subtree drew at least one item.
J c5tBannersDrawn(UI &ui) {
    std::vector<DrawItem> items; ui.collectDraw(ui.root, items, NULL, 1, false, false);
    std::set<Node *> drawn; J names = J::array();
    for (size_t i = 0; i < items.size(); ++i)
        for (Node *n = items[i].node; n; n = n->parent)
            if (n->type == "WorldAnchor") {
                if (n->owner && basename(n->owner->source) == "citybannermanager.xml" && drawn.insert(n).second && names.a.size() < 64) {
                    J b = J::object(); b["instance"] = n->instance; b["screen"] = n->worldAnchor["screen_position"]; names.add(b);
                }
                break;
            }
    J out = J::object(); out["count"] = (int)drawn.size(); out["banners"] = names; return out;
}
// UI.LocationSelect (exe-native UI; no contract): only the C6f map selection rule is served — exactly one visible own
// unit on the plot is selected through the CL4 native selection; every other case changes nothing and is recorded.
int c5tLocationSelect(LuaHost &lua, lua_State *L) {
    J row = J::object(); int x = -1, y = -1;
    if (lua_istable(L, 1) || lua_isuserdata(L, 1)) {
        lua_getfield(L, 1, "GetX"); lua_pushvalue(L, 1); lua_call(L, 1, 1); x = (int)lua_tointeger(L, -1); lua_pop(L, 1);
        lua_getfield(L, 1, "GetY"); lua_pushvalue(L, 1); lua_call(L, 1, 1); y = (int)lua_tointeger(L, -1); lua_pop(L, 1);
    }
    row["plot"] = numbers(x, y); row["modifiers"] = numbers(lua_toboolean(L, 2), lua_toboolean(L, 3), lua_toboolean(L, 4));
    J &log = lua.effects["c5t_location_select"]; if (log.type != J::Array) log = J::array();
    if (x < 0 || lua_toboolean(L, 2) || lua_toboolean(L, 3) || lua_toboolean(L, 4)) { row["result"] = "refused: plot/modifier case UNKNOWN"; log.add(row); return 0; }
    J units = svRoot(lua, "local p=Map.GetPlot(" + J(x).dump() + "," + J(y).dump() + "); local a=Game.GetActivePlayer(); local t=Players[a]:GetTeam(); "
        "local own={}; if p:IsVisible(t,false) then for i=0,p:GetNumUnits()-1 do local u=p:GetUnit(i); if u:GetOwner()==a then own[#own+1]=u:GetID() end end end; "
        "return {player=a,own=own,city=p:IsCity()}");
    row["own_units"] = units["own"]; row["city"] = units["city"];
    if (units["own"].a.size() != 1) { row["result"] = units["own"].a.empty() ? "no visible own unit" : "stack selection priority UNKNOWN"; log.add(row); return 0; }
    int ok = bridge<decltype(&civ5core_ui_select_unit)>("civ5core_ui_select_unit")(lua.coreHandle, (int)units["player"].num(), (int)units["own"][0].num());
    if (!ok) { const char *e = bridge<decltype(&civ5core_last_error)>("civ5core_last_error")(); row["result"] = std::string("CL4 selection failed: ") + (e ? e : ""); log.add(row); return 0; }
    row["result"] = "selected"; row["unit"] = units["own"][0]; log.add(row); return 0;
}
// Map click on the live session: own HWND messages -> HUD hit test (UI::mouse) -> if not consumed, the contexts' input
// handlers (CP InGame.lua InputHandler: SELECTION LButtonUp = ClickSelect -> UI.LocationSelect). A right button release
// the Lua leaves unhandled is the engine's selection-list move: the one current legal "move" offer of the head unit to
// the hovered plot, submitted like every HUD command (LuaHost::coreCommand).
// A mouse message no control consumed (UI::mouse decided by hit area) goes to the contexts' input handlers in the
// UI::input order; ConsumeMouse already acted in the hit test, so here it does not end the delivery (it does for keys).
static Node *inputHandlers(UI &ui, Node *n, unsigned msg, int wp, int lp, bool &handled) {
    if (!n->visible()) return NULL;
    for (size_t i = n->children.size(); i > 0; --i) { Node *h = inputHandlers(ui, n->children[i - 1], msg, wp, lp, handled); if (handled) return h; }
    if (ui.hooks && n->handlers.count("input")) {
        J a = J::array(); a.add(msg); a.add(wp); a.add(lp);
        if (ui.hooks->invoke(n, n->handlers["input"], a).boolean()) { handled = true; return n; }
    }
    return NULL;
}
class MapClick {
    UI &ui; LuaHost &lua; Renderer &renderer; J report;
    Vec screen(int x, int y) { return svScreen(svCenter(x, y, (int)worldSnapshot["height"].num()), Vec(renderer.width, renderer.height), svPair(worldCamera["pan"]), worldCamera["zoom"].num()); }
    J hover(Vec point) {
        J input = J::object(); input["screen"] = point.json(); input["viewport"] = numbers(renderer.width, renderer.height); input["pan"] = worldCamera["pan"]; input["zoom"] = worldCamera["zoom"];
        input["map_size"] = numbers(worldSnapshot["width"].num(), worldSnapshot["height"].num()); input["wrap_x"] = worldSnapshot["wrap_x"];
        J hit = svPick(input); svHover(lua, hit["raw_plot"], true);
        lua.providerState["loaded_state"]["mouse_over_hex"] = lua.providerState["sv"]["mouse_grid"];
        lua.pump(); return hit;
    }
    J press(const std::string &name, Vec point, bool right) {
        J row = J::object(); row["step"] = name; row["screen"] = point.json(); row["button"] = right ? "right" : "left";
        size_t calls = lua.calls.a.size(), commands = lua.effects["cl5_commands"].a.size(), selects = lua.effects["c5t_location_select"].a.size();
        row["pick"] = hover(point);
        lua.providerState["sv"]["click_consumed"] = false;
        J &input = lua.providerState["native_ui"]; Vec logical = mousePoint(point, ui.scale);
        input["mouse_pos"] = logical.json(); input["num_pointers"] = 1;
        Node *receiver = ui.popups.empty() ? ui.root : ui.popups[0].first; row["receiver"] = receiver->instance;
        unsigned down = right ? WM_RBUTTONDOWN : WM_LBUTTONDOWN, up = right ? WM_RBUTTONUP : WM_LBUTTONUP;
        LPARAM l = MAKELPARAM((int)point.x, (int)point.y);
        bool hud = !right && ui.mouse(receiver, down, logical, Rect(0, 0, ui.screen.x, ui.screen.y));
        hud = (!right && ui.mouse(receiver, up, logical, Rect(0, 0, ui.screen.x, ui.screen.y))) || hud;
        row["hud_consumed"] = hud; bool handled = false;
        if (!hud) {
            bool any = false; Node *first = inputHandlers(ui, receiver, down, 0, (int)l, any);
            row["down_handler"] = first ? J(first->instance) : J();
            Node *h = inputHandlers(ui, receiver, up, 0, (int)l, handled); row["up_handler"] = h ? J(h->instance) : J();
        }
        lua.pump(); row["lua_handled"] = handled;
        row["callbacks"] = J::array();
        for (size_t i = calls; i < lua.calls.a.size(); ++i) if (lua.calls[i]["api"].str() == "Lua.callback" && row["callbacks"].a.size() < 16) row["callbacks"].add(lua.calls[i]);
        row["location_select"] = J::array();
        for (size_t i = selects; i < lua.effects["c5t_location_select"].a.size(); ++i) row["location_select"].add(lua.effects["c5t_location_select"][i]);
        if (right && !hud && !handled) {
            // Engine default for an unhandled right release: the head unit's single legal move to the hovered plot.
            J head = svRoot(lua, "local u=UI.GetHeadSelectedUnit(); return {id=u and u:GetID() or -1}");
            J legal = core(lua, "civ5core_legal_commands"), &grid = row["pick"]["plot"]; std::string offer, type; int count = 0;
            // The engine's selection-list move pushes MISSION_MOVE_TO (the "move_to" offer); a single-step "move" offer is
            // used only when no move_to is offered for that plot.
            const char *types[] = {"move_to", "move"};
            for (int t = 0; t < 2 && !count; ++t)
                for (size_t i = 0; i < legal["commands"].a.size(); ++i) {
                    const J &c = legal["commands"][i];
                    if (c["type"].str() == types[t] && c["unit"].num() == head["id"].num() && c["x"].dump() == grid[0].dump() && c["y"].dump() == grid[1].dump()) { offer = c["request"].str(); type = types[t]; ++count; }
                }
            row["head"] = head["id"]; row["offers"] = count; row["offer"] = offer;
            require(row["pick"]["accepted"].boolean() && count == 1, "C5t map move: no single current legal move offer for the head unit to the hovered plot");
            std::string symbol = offer.substr(offer.rfind(' ') + 1);
            lua.providerState["command_origin"] = "C5t map right-click (engine selection-list move of the head unit)";
            lua.coreCommand(type, (int)head["id"].num(), (int)grid[0].num(), (int)grid[1].num(), symbol);
            lua.providerState.o.erase("command_origin");
        }
        row["commands"] = J::array();
        for (size_t i = commands; i < lua.effects["cl5_commands"].a.size(); ++i) row["commands"].add(lua.effects["cl5_commands"][i]);
        lua.pumpCoreCallbacks(true); lua.pump(); ui.tick(ui.root, 0); lua.pump();
        row["selection_after"] = svRoot(lua, "local u=UI.GetHeadSelectedUnit(); return {id=u and u:GetID() or -1,x=u and u:GetX() or -1,y=u and u:GetY() or -1}");
        report["clicks"].add(row); return row;
    }
    // The original UnitPanel action button (UnitActionButton, void1 = action id) clicked at its centre through UI::mouse.
    J hudAction(const std::string &name, const std::string &mission) {
        J row = J::object(); row["step"] = name; row["mission"] = mission;
        int action = (int)svRoot(lua, "local a; for id,v in pairs(GameInfoActions) do if v.Type=='" + mission + "' then assert(not a); a=id end end; return assert(a)").num();
        lua.pump(); ui.tick(ui.root, 0); lua.pump(); ui.layout(ui.root);
        std::vector<DrawItem> items; ui.collectDraw(ui.root, items, NULL, 1, false, false); Node *button = NULL; int matches = 0;
        row["action"] = action; row["seen"] = J::array();
        for (size_t i = 0; i < items.size(); ++i) {
            Node *n = items[i].node;
            if (!n->owner || basename(n->owner->source) != "unitpanel.xml" || n->id != "UnitActionButton") continue;
            if (row["seen"].a.size() < 40) { J s = J::object(); s["void1"] = n->void1; s["disabled"] = n->disabled; s["visible"] = n->visible(); s["callback"] = n->callbacks.count(0) != 0; row["seen"].add(s); }
            if (n->void1 != action) continue;
            if (n->disabled || !n->visible() || !n->callbacks.count(0) || m2Ownership(n) != "screen-hud") continue;
            if (button != n) { button = n; ++matches; }
        }
        row["matches"] = matches;
        if (matches != 1) { report["clicks"].add(row); throw std::runtime_error("C5t: original UnitPanel " + mission + " button not exactly once"); }
        size_t commands = lua.effects["cl5_commands"].a.size();
        Vec centre(button->rect.x + button->rect.w/2, button->rect.y + button->rect.h/2);
        Node *receiver = ui.popups.empty() ? ui.root : ui.popups[0].first; Rect all(0, 0, ui.screen.x, ui.screen.y);
        J &input = lua.providerState["native_ui"]; input["mouse_pos"] = centre.json(); input["num_pointers"] = 1;
        lua.syncCoreInput();
        bool down = ui.mouse(receiver, WM_LBUTTONDOWN, centre, all), up = ui.mouse(receiver, WM_LBUTTONUP, centre, all);
        row["consumed"] = down && up; lua.pump();
        row["commands"] = J::array();
        for (size_t i = commands; i < lua.effects["cl5_commands"].a.size(); ++i) row["commands"].add(lua.effects["cl5_commands"][i]);
        lua.pumpCoreCallbacks(true); lua.pump(); ui.tick(ui.root, 0); lua.pump();
        report["clicks"].add(row); return row;
    }
    void frame(const std::string &name) {
        J world = c5tWorldUpdate(ui, lua); ui.layout(ui.root);
        renderer.begin(); c5tWorldDraw(renderer); ui.draw(renderer, ui.root);
        std::string path = "client/out/c5t-map-" + name + ".png"; renderer.screenshot(path); renderer.present();
        J row = J::object(); row["path"] = path; row["sha256"] = hash(readFile(path)); row["world"] = world; row["banners"] = c5tBannersDrawn(ui);
        report["frames"][name] = row;
    }
  public:
    MapClick(UI &u, LuaHost &l, Renderer &r) : ui(u), lua(l), renderer(r), report(J::object()) { report["clicks"] = J::array(); report["frames"] = J::object(); }
    J run() {
        try {
            require(worldScene && !lua.providerState["m3_pending"].boolean() && lua.coreFailure.empty(), "C5t map click needs the idle live world");
            frame("before");
            J legal = core(lua, "civ5core_legal_commands"); report["turn"] = legal["turn"];
            // The core offers moves for the head-selected unit only, so each candidate (an own unit alone on a visible,
            // on-screen, non-city plot, snapshot order) is selected by a map click first; the first one whose fresh offers
            // include an on-screen move target is moved. Adjacent targets (a single-step "move" offer exists) come first.
            int player = (int)worldSnapshot["active_player"].num(), unit = -1, ux = 0, uy = 0, tx = 0, ty = 0;
            J considered = J::array();
            for (size_t i = 0; i < worldSnapshot["plots"].a.size() && unit < 0; ++i) {
                const J &p = worldSnapshot["plots"][i]; int own = 0, id = -1;
                for (size_t u = 0; u < p["units"].a.size(); ++u) if (p["units"][u]["owner"].num() == player) { ++own; id = (int)p["units"][u]["id"].num(); }
                if (!own) continue;
                int x = (int)p["x"].num(), y = (int)p["y"].num(); Vec from = screen(x, y);
                J c = J::object(); c["unit"] = id; c["own"] = own; c["plot"] = numbers(x, y); c["city"] = p.has("city"); c["screen"] = from.json();
                if (own != 1 || !p["visible"].boolean() || p.has("city") || from.x < 0 || from.y < 0 || from.x >= renderer.width || from.y >= renderer.height) {
                    c["skipped"] = "not a single visible own unit on screen outside a city"; considered.add(c); continue;
                }
                J select = press("select-" + J(id).dump(), from, false);
                c["hud_consumed"] = select["hud_consumed"]; c["selected"] = select["selection_after"]["id"].num() == id;
                if (!c["selected"].boolean()) { c["skipped"] = "map click did not select it"; considered.add(c); continue; }
                J fresh = core(lua, "civ5core_legal_commands"); std::set<std::string> adjacent; J chosen;
                // A fortified/sleeping head gets no move offer from the core, only "wake" (open question Q4); the player's
                // original route is the UnitPanel Wake button, then the map move.
                bool moves = false, wake = false;
                for (size_t k = 0; k < fresh["commands"].a.size(); ++k) {
                    const J &o = fresh["commands"][k]; if (o["unit"].num() != id) continue;
                    moves |= o["type"].str() == "move" || o["type"].str() == "move_to"; wake |= o["type"].str() == "wake";
                }
                c["moves_before_wake"] = moves; c["wake_offered"] = wake;
                if (!moves && wake) {
                    try { J w = hudAction("wake-" + J(id).dump(), "COMMAND_WAKE"); c["wake_commands"] = (int)w["commands"].a.size(); }
                    catch (const std::exception &e) { c["wake_error"] = e.what(); considered.add(c); continue; }
                    fresh = core(lua, "civ5core_legal_commands");
                }
                for (size_t k = 0; k < fresh["commands"].a.size(); ++k) {
                    const J &o = fresh["commands"][k];
                    if (o["type"].str() == "move" && o["unit"].num() == id) adjacent.insert(o["x"].dump() + "," + o["y"].dump());
                }
                int offers = 0;
                for (int pass = 0; pass < 2 && chosen.type == J::Null; ++pass)
                    for (size_t k = 0; k < fresh["commands"].a.size(); ++k) {
                        const J &o = fresh["commands"][k];
                        if ((o["type"].str() != "move_to" && o["type"].str() != "move") || o["unit"].num() != id) continue;
                        if (!pass) ++offers;
                        if (!pass && !adjacent.count(o["x"].dump() + "," + o["y"].dump())) continue;
                        Vec to = screen((int)o["x"].num(), (int)o["y"].num());
                        if (to.x < 0 || to.y < 0 || to.x >= renderer.width || to.y >= renderer.height) continue;
                        chosen = o; break;
                    }
                c["move_offers"] = offers; considered.add(c);
                if (chosen.type == J::Null) continue;
                unit = id; ux = x; uy = y; tx = (int)chosen["x"].num(); ty = (int)chosen["y"].num();
            }
            report["considered"] = considered;
            require(unit >= 0, "C5t map click: no own unit selectable on the map with an on-screen legal move");
            report["unit"] = unit; report["from"] = numbers(ux, uy); report["to"] = numbers(tx, ty);
            frame("selected");
            J move = press("move", screen(tx, ty), true);
            require(move["commands"].a.size() == 1 && move["commands"][0]["outcome"].str() == "ok", "C5t map move command not accepted");
            frame("moved");
            J after = svRoot(lua, "local u=Players[Game.GetActivePlayer()]:GetUnitByID(" + J(unit).dump() + "); return {x=u:GetX(),y=u:GetY()}");
            report["after"] = after;
            require(after["x"].num() == tx && after["y"].num() == ty, "C5t map move: the unit is not on the target plot");
            report["status"] = "PASS";
        } catch (const std::exception &e) { report["status"] = "FAIL"; report["reason"] = e.what(); }
        writeText("client/out/c5t-map-click.json", report.dump() + "\n"); return report;
    }
};
J c5tMapClick(UI &ui, LuaHost &lua, Renderer &renderer) { return MapClick(ui, lua, renderer).run(); }
}
