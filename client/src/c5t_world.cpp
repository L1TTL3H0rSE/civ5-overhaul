#include "c5w_memory.h"
#include "play3d.h"
#include "c5t_world.h"
#include "c6_world.h"
#include "sv_click.h"
#include "sv_layers.h"
#include "sv_geometry.h"
#include "sv_terrain.h"
#include "lua_host.h"
#include "../../host/core/civ5core64.h"
#include <float.h>
namespace c3 {
std::string m2Ownership(Node *node);
// C5t stage 3: the C6b-C6f strategic view as the world of the live M3/M4 session. One scene per process
// (the M2 one); the camera is the declared C6c test camera (no restored native camera is claimed).
static SvScene *worldScene = NULL;
static LuaHost *worldPlayOwner = NULL;
static J worldCamera, worldSnapshot, worldGeneration;
static double worldKey = -1;
static bool ordinary3d=false;
static J worldHoverPick(Vec point,Vec viewport) {
    J input=J::object();input["screen"]=point.json();input["viewport"]=viewport.json();input["pan"]=worldCamera["pan"];input["zoom"]=worldCamera["zoom"];
    input["map_size"]=numbers(worldSnapshot["width"].num(),worldSnapshot["height"].num());input["wrap_x"]=worldSnapshot["wrap_x"];
    return svPick(input);
}
template<class T> static T bridge(const char *name) {
    T fn = (T)GetProcAddress(GetModuleHandleA("civ5core64.dll"), name); require(fn != NULL, std::string("C5t core export missing: ") + name); return fn;
}
static J core(LuaHost &lua, const char *name) {
    typedef const char *(__cdecl *Read)(civ5core_handle);
    const char *raw = bridge<Read>(name)(lua.coreHandle); require(raw != NULL, std::string("C5t core read failed: ") + name); return parseJson(raw);
}
static std::string actionHotkeyQuery(const J &ids,bool includeType) {
    require(ids.type==J::Array,"hotkey action IDs must be a sequence");
    for(size_t i=0;i<ids.a.size();++i)
        require(ids[i].type==J::Number && ids[i].num()>=0 && ids[i].num()<=2147483647. && ids[i].num()==floor(ids[i].num()),
            "hotkey action ID must be a nonnegative integer");
    // Numeric JSON members are also Lua numbers; the sequence delimiters are different.
    std::string sequence=ids.dump();sequence[0]='{';sequence[sequence.size()-1]='}';
    return "local best,bp for _,id in ipairs("+sequence+") do local v=GameInfoActions[id] if Game.CanHandleAction(id) then "
        "local p=v.HotKeyPriority or 0 if not best or p>bp then best,bp=id,p end end end "
        "if best then Game.HandleAction(best) end return {id=best or -1"+
        (includeType?std::string(",type=best and GameInfoActions[best].Type or ''"):std::string())+"}";
}
void c5zHotkeySelfTest(LuaHost &lua,Node *context) {
    const std::string fixture="local calls={} local GameInfoActions={[0]={Type='ZERO',HotKeyPriority=1},"
        "[1]={Type='FIRST',HotKeyPriority=5},[2]={Type='TIED',HotKeyPriority=5},[3]={Type='REFUSED',HotKeyPriority=100}} "
        "local Game={CanHandleAction=function(id) return id~=3 end,HandleAction=function(id) calls[#calls+1]=id end} ";
    const char *cases[]={"[]","[0]","[0,1,2,3]","[3]"};const int expected[]={-1,0,1,-1};
    for(int i=0;i<4;++i) for(int detail=0;detail<2;++detail) {
        J result=lua.evaluate(context,fixture+"local function choose() "+actionHotkeyQuery(parseJson(cases[i]),detail!=0)+
            " end local selected=choose();return {id=selected.id,calls=calls,type=selected.type}");
        require(result["id"].num()==expected[i] && result["calls"].a.size()==(expected[i]<0?0:1),"hotkey query selection/count");
        if(expected[i]>=0) require(result["calls"][0].num()==expected[i],"hotkey query dispatch identity");
        if(detail && expected[i]==0) require(result["type"].str()=="ZERO","hotkey zero ID remains eligible");
    }
    bool failed=false;
    try { lua.evaluate(context,fixture+"Game.HandleAction=function() error('controlled action refusal') end "+actionHotkeyQuery(parseJson("[0]"),false)); }
    catch(const std::exception &) { failed=true; }
    require(failed,"hotkey action refusal must propagate");
    const char *invalid[]={"[\"0\"]","[-1]","[0.5]","{}"};
    for(int i=0;i<4;++i) { bool refused=false;try { actionHotkeyQuery(parseJson(invalid[i]),false); }catch(const std::exception &) { refused=true; }
        require(refused,"invalid hotkey action sequence refused"); }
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
void c5tWorldBind(SvScene *scene, const J &camera, LuaHost *playOwner) {
    worldScene=scene;worldPlayOwner=playOwner;worldCamera=camera;worldKey=-1;worldSnapshot=J();worldGeneration=J();
    if(scene) scene->invalidateResourceHit();
}
bool c5tResourceHit(LuaHost &lua,bool &value) {
    if(worldPlayOwner!=&lua || !worldScene || !lua.providerState["c5z_play"].boolean()) return false;
    value=false;UI &ui=lua.ui;const J &state=lua.providerState,&input=state["native_ui"];
    if(!state["loaded_state"]["game_view_present"].boolean() || state["loaded_state"]["render_mode"].num()!=2 ||
       !ui.popups.empty() || !ui.modals.empty() || worldKey<0 || worldSnapshot.type!=J::Object ||
       !worldScene->preparedFor(ui) || !worldScene->optionsCurrent(state["sv"]) ||
       !lua.coreFailure.empty() || state["m3_pending"].boolean() || state["command_inflight"].boolean() ||
       state["m3_response_inflight"].boolean() || state["m3_choice_inflight"].boolean() || state["command_input"].type!=J::Null ||
       input["num_pointers"].num()<=0 || input["mouse_pos"].a.size()!=2 ||
       input["mouse_pos"][0].type!=J::Number || input["mouse_pos"][1].type!=J::Number) return true;
    Vec logical=svPair(input["mouse_pos"]);
    if(!_finite(logical.x) || !_finite(logical.y) || ui.scale<=0) return true;
    // Read the same clipped HUD draw traversal; never deliver a synthetic mouse callback to test ownership.
    std::vector<DrawItem> items;ui.collectDraw(ui.root,items,NULL,1,false,false);
    for(size_t i=0;i<items.size();++i) {
        Node *n=items[i].node;std::string owner=m2Ownership(n);
        if(owner!="screen-hud" && owner!="screen-menu" && owner!="conditional-editor-screen") continue;
        bool primitive=items[i].caption || !n->texture.empty() || n->type=="Grid" || n->type=="Box" || n->button() || n->consumeButton;
        if(primitive && items[i].opacity>0 && hit(n->rect,logical,items[i].clip)) return true;
    }
    value=worldScene->resourceHit(Vec(logical.x*ui.scale,logical.y*ui.scale));return true;
}
bool c5tWorldActive() { return worldScene != NULL; }
void c5tResourceHitSelfTest(LuaHost &lua) {
    // Synthetic prepared icon pixels exercise the production scene sampler and actual Lua provider, with no GPU/core reads.
    UI &ui=lua.ui;J savedState=lua.providerState,savedCamera=worldCamera,savedSnapshot=worldSnapshot,savedGeneration=worldGeneration;
    std::string savedFailure=lua.coreFailure;lua.coreFailure.clear();
    SvScene *savedScene=worldScene;LuaHost *savedOwner=worldPlayOwner;double savedKey=worldKey,savedScale=ui.scale;Vec savedScreen=ui.screen;
    std::vector<bool> hidden;for(Node *n:ui.root->children) {hidden.push_back(n->hidden);n->hidden=true;}
    Node *context=ui.create(parseXml("<Context ID='ResourceHitTest'><Box ID='Hud' Size='20,20' Hidden='1'/></Context>"),ui.root,ui.root,"ResourceHitTest");
    context->source="unitpanel.xml";Node *hud=context->controls["Hud"];hud->rect=Rect(10,10,10,10);
    ui.scale=2;ui.screen=Vec(200,100);svInitialize(lua);lua.providerState["c5z_play"]=true;
    lua.providerState["loaded_state"]["render_mode"]=2;lua.providerState["native_ui"]["num_pointers"]=1;
    lua.providerState["m3_pending"]=false;lua.providerState["command_inflight"]=false;
    lua.providerState["m3_response_inflight"]=false;lua.providerState["m3_choice_inflight"]=false;lua.providerState["command_input"]=J();
    SvScene scene;scene.viewport=Vec(400,200);Texture icon;icon.w=icon.h=2;icon.rgba.assign(16,0);icon.rgba[3]=255;
    J camera=J::object();c5tWorldBind(&scene,camera,&lua);worldSnapshot=J::object();worldKey=0;
    auto point=[&](double x,double y) {lua.providerState["native_ui"]["mouse_pos"]=numbers(x/ui.scale,y/ui.scale);};
    auto query=[&]() {
        lua_State *L=lua.state;int top=lua_gettop(L);lua_newtable(L);lua.svEnvironment(L,context);
        lua_getfield(L,-1,"MouseOverStrategicViewResource");int result=lua_pcall(L,0,1,0);
        if(result || !lua_isboolean(L,-1)) {lua_settop(L,top);throw std::runtime_error("own strategic resource Lua provider failed");}
        bool value=lua_toboolean(L,-1)!=0;lua_settop(L,top);return value;
    };
    auto prepared=[&]() {scene.resourcesPrepared(ui,lua.providerState["sv"]);};
    point(25,25);require(!query(),"own resource unprepared scene is not a stale hit");
    scene.resourceIcon(Rect(20,20,20,20),icon);scene.resourceIcon(Rect(200,20,20,20),icon);prepared();
    require(query(),"actual resource provider converts logical pointer to physical icon");
    point(35,35);require(!query(),"transparent icon region is not a resource hit");
    point(30,30);require(query(),"same clamped bilinear alpha footprint as resource sprite");
    point(20,20);require(query(),"clamped alpha at icon boundary");
    point(40,25);require(!query(),"resource rectangle excludes its right edge");
    point(19,25);require(!query(),"off-icon point is not inferred from terrain resource facts");
    point(205,25);require(query(),"prepared wrapped resource copy is hit independently");
    point(400,25);require(!query(),"resource hit excludes outside viewport");
    point(25,25);hud->hidden=false;require(!query(),"visible clipped HUD excludes resource layer without mouse delivery");
    hud->hidden=true;ui.popups.push_back(std::make_pair(context,0));require(!query(),"modal popup excludes resource layer");ui.popups.pop_back();
    ui.modals.push_back(context);require(!query(),"modal stack excludes resource layer");ui.modals.pop_back();
    lua.providerState["sv"]["mouse_grid"]=numbers(99,99);require(query(),"hex-picker coordinates do not replace icon geometry");
    require(scene.optionsCurrent(lua.providerState["sv"]),"pointer changes do not invalidate scene options");
    lua.providerState["sv"]["icons"]["resources"]=false;require(!query(),"changed icon options cannot return stale true");
    scene.invalidateResourceHit();prepared();require(!query(),"resources-off scene has no prepared icon rows");
    lua.providerState["sv"]["icons"]["resources"]=true;scene.resourceIcon(Rect(20,20,20,20),icon);prepared();require(query(),"resources restored from newly prepared rows");
    lua.providerState["sv"]["icons"]["split"]=false;require(!query(),"changed split layout invalidates old footprint");
    scene.invalidateResourceHit();scene.resourceIcon(Rect(60,20,20,20),icon);prepared();require(!query(),"camera or split reprepare updates stationary-pointer result");
    point(65,25);require(query(),"new prepared placement is used");
    lua.providerState["loaded_state"]["render_mode"]=1;require(!query(),"return to own3D cannot retain strategic hit");
    lua.providerState["loaded_state"]["render_mode"]=2;require(query(),"return to strategic queries current prepared geometry");
    lua.providerState["m3_pending"]=true;require(!query(),"pending decision cannot reuse resource hit");lua.providerState["m3_pending"]=false;
    lua.providerState["command_inflight"]=true;require(!query(),"in-flight command cannot reuse resource hit");lua.providerState["command_inflight"]=false;
    lua.providerState["native_ui"]["num_pointers"]=0;require(!query(),"absent pointer cannot hit default coordinates");lua.providerState["native_ui"]["num_pointers"]=1;
    scene.invalidateResourceHit();prepared();require(!query(),"empty visible-resource set clears prior hit without any raw-plot fallback");
    scene.resourceIcon(Rect(60,20,20,20),icon);prepared();require(query(),"prepared visibility replacement restores only actual icon");
    c5tWorldBind(&scene,camera,&lua);require(!query(),"new host/session bind invalidates prior snapshot and footprint");
    c5tWorldBind(&scene,camera,NULL);lua.providerState["sv"]["resource_hit"]=true;require(query(),"unbound legacy qualified provider remains unchanged");
    lua.providerState["sv"].o.erase("resource_hit");bool refused=false;try {query();}catch(const std::exception &) {refused=true;}
    require(refused,"unbound legacy provider still refuses missing qualification");
    ui.destroy(context);for(size_t i=0;i<hidden.size();++i) ui.root->children[i]->hidden=hidden[i];
    ui.scale=savedScale;ui.screen=savedScreen;lua.providerState=savedState;lua.coreFailure=savedFailure;
    worldScene=savedScene;worldPlayOwner=savedOwner;worldCamera=savedCamera;worldSnapshot=savedSnapshot;worldGeneration=savedGeneration;worldKey=savedKey;
}
// Anchors keep their stored world position; the strategic branch is re-projected every frame (the camera owns it).
static void anchors(LuaHost &lua, Node *n, J &counts) {
    if (n->type == "WorldAnchor" && n->worldAnchor["world_position"].a.size() == 3 && n->worldAnchor["world_position"][0].type == J::Number &&
        n->worldAnchor["world_position"][1].type == J::Number) {
        J position = n->worldAnchor["world_position"]; bool z = position[2].type != J::Number;
        J projected = c6StrategicAnchor(position, lua.providerState["world_anchor_projection"]);
        projected["qualified"] = true; projected["world_position"] = position; projected["render_in_world"] = false;
        if (z) projected["z_unresolved_ignored_in_strategic"] = true;
        J ownHeight=n->worldAnchor["play3d_height"];n->worldAnchor = projected;
        if(ownHeight.type==J::Number) n->worldAnchor["play3d_height"]=ownHeight;
        std::string owner = n->owner ? basename(n->owner->source) : "";
        J &row = counts[owner.empty() ? "unowned" : owner];
        row["anchors"] = row["anchors"].num() + 1;
        if (!projected["culled"].boolean() && n->visible()) row["on_screen_visible"] = row["on_screen_visible"].num() + 1;
        if (z) row["z_unresolved"] = row["z_unresolved"].num() + 1;
    }
    for (size_t i = 0; i < n->children.size(); ++i) anchors(lua, n->children[i], counts);
}
// C5v: while a SerialEventCamera*Moving* request is active (m2_signals.cpp) the client pans its strategic camera by a
// declared constant per world update; the native pan speed/acceleration is UNKNOWN (C6-INPUT-08, C5u Q5). X wraps by
// C6-CAMERA-03; the anchor projection follows the same pan.
static const double C5V_PAN_PER_UPDATE = 96;  // artwork units at zoom 1 (DECLARED)
static J cameraTick(UI &ui, LuaHost &lua) {
    if(play3d() && lua.providerState["loaded_state"]["render_mode"].num()==1) {play3d()->tick(lua);return J();}
    const J &motion = lua.providerState["c5v_camera_motion"];
    if (motion.type != J::Object || worldSnapshot.type != J::Object) return J();
    double dx = (double)motion["Right"].boolean() - motion["Left"].boolean(), dy = (double)motion["Back"].boolean() - motion["Forward"].boolean();
    if (!dx && !dy) return J();
    Vec pan = svPair(worldCamera["pan"]); double step = C5V_PAN_PER_UPDATE / worldCamera["zoom"].num();
    pan = Vec(pan.x + dx * step, pan.y + dy * step);
    if (worldSnapshot["wrap_x"].boolean()) pan = svWrapPan(pan, (int)worldSnapshot["width"].num());
    worldCamera["pan"] = pan.json();
    if (lua.providerState.has("world_anchor_projection")) lua.providerState["world_anchor_projection"]["pan"] = worldCamera["pan"];
    worldScene->prepare(ui, worldSnapshot, worldCamera);
    J row = J::object(); row["pan"] = worldCamera["pan"]; row["direction"] = numbers(dx, dy); return row;
}
J c5tWorldUpdate(UI &ui, LuaHost &lua) {
    if (!worldScene) return J();
    ordinary3d=play3d() && lua.providerState["loaded_state"]["render_mode"].num()==1;
    J row = J::object();
    J moved = cameraTick(ui, lua);
    if (moved.type == J::Object) row["camera_moved"] = moved;
    bool pending = lua.providerState["m3_pending"].boolean();
    // C5u: CONTRACT row 58 (bundle CL25+) admits the snapshot's reads inside a returned decision; there the snapshot is
    // re-read once on entering the decision. Older bundles refuse them (CL8): the last snapshot is drawn, named stale.
    const std::string abi = ui.vfs.profile["core"]["abi"].str();
    bool decisionReads = abi.compare(0, 2, "CL") == 0 && atoi(abi.c_str() + 2) >= 25;
    double key = 2.0 * lua.effects["cl5_commands"].a.size() + (pending && decisionReads ? 1 : 0);
    J ownGeneration;
    bool ownReadable=!lua.providerState["command_inflight"].boolean() && !lua.providerState["m3_response_inflight"].boolean() &&
        !lua.providerState["m3_choice_inflight"].boolean() && lua.providerState["command_input"].type==J::Null;
    if(play3d() && ownReadable && lua.coreFailure.empty() && (!pending || decisionReads)) {
        try {
            J viewer=svRoot(lua,"local p=Game.GetActivePlayer(); return {player=p,team=Players[p]:GetTeam(),turn=Game.GetGameTurn()}");
            ownGeneration=play3dSnapshotGeneration(lua.effects,pending,viewer);
            if(ownGeneration.dump()!=worldGeneration.dump()) worldKey=-1;
        } catch(const std::exception &e) {row["viewer_error"]=e.what();ownReadable=false;}
    }
    if ((!pending || decisionReads) && lua.coreFailure.empty() && (!play3d() || ownReadable) && key != worldKey) {
        try {
            worldSnapshot = svPlotSnapshot(lua);worldScene->prepare(ui, worldSnapshot, worldCamera);
            if(play3d()) {play3d()->prepare(worldSnapshot,lua.providerState["world_basis"]);worldGeneration=ownGeneration;}worldKey = key;
        } catch (const std::exception &e) {
            row["snapshot_error"] = e.what();worldScene->invalidateResourceHit();if(play3d()) {play3d()->clear();worldKey=-1;}
        }
    }
    if(worldPlayOwner==&lua && worldScene->preparedFor(ui) && worldSnapshot.type==J::Object &&
       !worldScene->optionsCurrent(lua.providerState["sv"]))
        worldScene->prepare(ui,worldSnapshot,worldCamera); // UI-only options: refresh cached geometry, never read the core in a hover callback.
    if(play3d()) {
        if(!ownReadable || !lua.coreFailure.empty() || (pending && !decisionReads)) {play3d()->clear();worldKey=-1;}
        play3d()->publish(lua);row["play3d"]=play3d()->report;
        row["play3d"]["ready"]=play3d()->ready;
    }
    row["snapshot_turn"] = worldSnapshot["turn"]; row["snapshot_commands"] = worldKey; row["stale_in_decision"] = pending && !decisionReads && worldKey >= 0; row["decision_reads"] = decisionReads;
    row["snapshot_counts"] = worldSnapshot["counts"]; row["layers"] = worldScene->report["layers"];
    row["render_mode"] = lua.providerState["loaded_state"]["render_mode"];
    if (lua.providerState["loaded_state"]["render_mode"].num() == 2 && lua.providerState.has("world_anchor_projection") && (!play3d() || play3d()->ready)) {
        J counts = J::object(); anchors(lua, ui.root, counts); row["anchors"] = counts;
    }
    // The 3D publisher retries its picker; the strategic/fallback world must also retry without a new mouse message.
    const J &input=lua.providerState["native_ui"];
    if(!ordinary3d && lua.providerState["sv"]["hover_deferred"].boolean() && lua.backgroundCallbacksReady() &&
       worldScene->preparedFor(ui) && input["num_pointers"].num()>0 && input["mouse_pos"].a.size()==2) {
        J hit=worldHoverPick(Vec(input["mouse_pos"][0].num()*ui.scale,input["mouse_pos"][1].num()*ui.scale),svPair(worldCamera["renderer_viewport"]));
        svHover(lua,hit["raw_plot"],true);lua.providerState["loaded_state"]["mouse_over_hex"]=lua.providerState["sv"]["mouse_grid"];
    }
    return row;
}
// C5w: the strategic world's live J state for the memory journal (MB).
J c5tWorldMemory() {
    J row = J::object(); if (!worldScene) return row;
    row["snapshot"] = std::floor(c5wJBytes(worldSnapshot) / 104857.6) / 10; row["draws"] = std::floor(c5wJBytes(worldScene->drawList()) / 104857.6) / 10;
    row["scene_report"] = std::floor(c5wJBytes(worldScene->report) / 104857.6) / 10;
    if (worldScene->artCache()) row["art_textures"] = std::floor(worldScene->artCache()->textureBytes() / 104857.6) / 10;
    if(play3d()) {
        row["play3d_snapshot"]=std::floor(c5wJBytes(play3d()->snapshot)/104857.6)/10;
        row["play3d_mesh"]=std::floor((play3d()->mesh.capacity()*sizeof(Play3DVertex)+play3d()->heights.capacity()*sizeof(double))/104857.6)/10;
    }
    return row;
}
void c5tWorldDraw(Renderer &renderer) {
    if(play3d() && ordinary3d) play3d()->draw(renderer);
    else if(worldScene && worldKey>=0) worldScene->draw(renderer);
}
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
static Node *keyInput(UI &ui,LuaHost &lua,unsigned msg,int vk,int lp,bool allowPan,bool &handled) {
    const char *direction=vk==VK_LEFT?"Left":vk==VK_RIGHT?"Right":vk==VK_UP?"Forward":vk==VK_DOWN?"Back":NULL;
    const J &state=lua.providerState;
    bool moving=direction && state["c5v_camera_motion"][direction].boolean();
    Node *receiver=ui.popups.empty()?ui.root:ui.popups[0].first;
    Node *handler=inputHandlers(ui,receiver,msg,vk,0,handled);
    // A real arrow tap can start and stop between frames. Keep one own-camera step after Lua accepts its start.
    if(allowPan && ui.popups.empty() && play3d() && play3d()->ready &&
       lua.providerState["loaded_state"]["render_mode"].num()==1 && !lua.providerState["m3_pending"].boolean() &&
       lua.coreFailure.empty() && handled && direction && msg==WM_KEYDOWN && !(lp & (1<<30)) && !moving &&
       lua.providerState["c5v_camera_motion"][direction].boolean()) {
        double step=32/play3d()->zoom;
        play3d()->pan(Vec(vk==VK_RIGHT?step:vk==VK_LEFT?-step:0,vk==VK_UP?step:vk==VK_DOWN?-step:0));
    }
    return handler;
}
void c5zPanSelfTest(LuaHost &lua) {
    UI &ui=lua.ui;require(ui.popups.empty(),"pan fixture starts without popup");
    J savedProvider=lua.providerState;size_t pending=lua.pending.size();
    const J &effects=lua.effects;
    bool hadRequests=effects.has("native_event_requests");J savedRequests=effects["native_event_requests"];
    Play3D surface;surface.viewport=Vec(1280,720);
    J plots=parseJson("{\"width\":5,\"height\":5,\"wrap_x\":false,\"wrap_y\":false,\"team\":0,\"turn\":1,\"capital\":{\"x\":2,\"y\":2},\"type_ids\":{\"TERRAIN_GRASS\":0},\"plots\":[]}");
    for(int y=0;y<5;++y) for(int x=0;x<5;++x) {
        J p=J::object();p["index"]=y*5+x;p["x"]=x;p["y"]=y;p["visible"]=p["revealed"]=true;
        p["terrain"]=0;p["plot_type"]=2;p["units"]=J::array();plots["plots"].add(p);
    }
    surface.prepare(plots,c6WorldBasis(5,5,false));lua.providerState["loaded_state"]["render_mode"]=1;
    lua.providerState["m3_pending"]=false;lua.providerState["c5v_camera_motion"]=J::object();
    Node *context=ui.create(parseXml("<Context ID='PanKeys'/>"),ui.root,ui.root,"PanKeys");
    // Real Lua input callbacks and native event conversion, using WorldView's arrow start/stop requests.
    lua.evaluate(context,
        "ContextPtr:SetInputHandler(function(msg,key) "
        "local dirs={[37]={'Left','Right'},[39]={'Right','Left'},[38]={'Forward','Back'},[40]={'Back','Forward'}} "
        "local d=dirs[key];if not d then return false end "
        "if msg==256 then Events['SerialEventCameraStopMoving'..d[2]]();Events['SerialEventCameraStartMoving'..d[1]]();return true "
        "elseif msg==257 then Events['SerialEventCameraStopMoving'..d[1]]();return true end return false end);return nil");
    auto key=[&](unsigned msg,int vk,int lp=0,bool allow=true) {
        bool handled=false;Node *h=keyInput(ui,lua,msg,vk,lp,allow,handled);
        require(handled && h==context,"pan traverses actual registered Lua input handler");
    };
    require(effects.has("native_event_requests")==hadRequests &&
        (!hadRequests || effects["native_event_requests"].dump()==savedRequests.dump()),
        "pan fixture setup preserves native event journal presence and value");
    const int arrows[]={VK_LEFT,VK_RIGHT,VK_UP,VK_DOWN};const char *directions[]={"Left","Right","Forward","Back"};
    for(int i=0;i<4;++i) {
        surface.focusPlot(2,2);Vec before=surface.screen(2,2);size_t requests=effects["native_event_requests"].a.size();
        key(WM_KEYDOWN,arrows[i]);key(WM_KEYUP,arrows[i]);Vec after=surface.screen(2,2);
        require(fabs(after.x-before.x)+fabs(after.y-before.y)>20 && !lua.providerState["c5v_camera_motion"][directions[i]].boolean(),
                "pan down/up before any frame moves projection and preserves stop");
        const char *opposite[]={"Right","Left","Back","Forward"};
        require(lua.effects["native_event_requests"].a.size()==requests+3 &&
                lua.effects["native_event_requests"][requests]["event"].str()==std::string("Events.SerialEventCameraStopMoving")+opposite[i] &&
                lua.effects["native_event_requests"][requests+1]["event"].str()==std::string("Events.SerialEventCameraStartMoving")+directions[i] &&
                lua.effects["native_event_requests"][requests+2]["event"].str()==std::string("Events.SerialEventCameraStopMoving")+directions[i],
                "pan preserves original Lua camera request count/order");
    }
    surface.focusPlot(2,2);key(WM_KEYDOWN,VK_RIGHT);Vec held=surface.focus;
    key(WM_KEYDOWN,VK_RIGHT,1<<30);key(WM_KEYDOWN,VK_RIGHT);
    require(surface.focus.json().dump()==held.json().dump() && lua.providerState["c5v_camera_motion"]["Right"].boolean(),
            "held/repeated arrow retains motion without another initial step");
    key(WM_KEYUP,VK_RIGHT);surface.tick(lua);
    require(surface.focus.json().dump()==held.json().dump(),"released arrow cannot continue pan");
    key(WM_KEYDOWN,VK_RIGHT,1<<30);require(surface.focus.json().dump()==held.json().dump(),"repeat bit cannot introduce a new step");key(WM_KEYUP,VK_RIGHT);
    ui.popups.insert(ui.popups.begin(),std::make_pair(context,0));key(WM_KEYDOWN,VK_RIGHT);key(WM_KEYUP,VK_RIGHT);ui.popups.erase(ui.popups.begin());
    require(surface.focus.json().dump()==held.json().dump(),"popup retains Lua input without own world pan");
    key(WM_KEYDOWN,VK_RIGHT,0,false);key(WM_KEYUP,VK_RIGHT,0,false);
    lua.providerState["loaded_state"]["render_mode"]=2;key(WM_KEYDOWN,VK_RIGHT);key(WM_KEYUP,VK_RIGHT);
    require(surface.focus.json().dump()==held.json().dump(),"diagnostic and strategic routes gain no tap behavior");
    lua.providerState["loaded_state"]["render_mode"]=1;lua.providerState["m3_pending"]=true;
    key(WM_KEYDOWN,VK_RIGHT);key(WM_KEYUP,VK_RIGHT);
    require(surface.focus.json().dump()==held.json().dump(),"pending decision cannot gain own camera tap");
    lua.providerState["m3_pending"]=false;
    Node *consumer=ui.create(parseXml("<Context ID='PanConsumer'/>"),context,context,"PanConsumer");
    lua.evaluate(consumer,"ContextPtr:SetInputHandler(function() return true end);return nil");
    bool handled=false;Node *h=keyInput(ui,lua,WM_KEYDOWN,VK_RIGHT,0,true,handled);
    require(h==consumer && handled && surface.focus.json().dump()==held.json().dump(),"other Lua consumer cannot become a camera tap");
    ui.destroy(context);lua.providerState=savedProvider;lua.pending.resize(pending);
    if(hadRequests) lua.effects["native_event_requests"]=savedRequests;else lua.effects.o.erase("native_event_requests");
}
bool C5tMouseRoute::hud(UI &ui, unsigned message, Vec logical) {
    if (message==WM_CANCELMODE || message==WM_CAPTURECHANGED) {
        MSG cancelled={};cancelled.message=message;windowInput(ui,cancelled);
        rightHud=false;rightCancelled=true;return true;
    }
    bool right=message==WM_RBUTTONDOWN || message==WM_RBUTTONUP;
    bool down=message==WM_LBUTTONDOWN || message==WM_RBUTTONDOWN;
    if (right && down) rightCancelled=false;
    // A cancelled release must neither call a HUD callback nor become a map move.
    if (right && rightCancelled) {rightCancelled=false;return true;}
    Node *receiver=ui.popups.empty()?ui.root:ui.popups[0].first;
    bool consumed=ui.mouse(receiver,message,logical,Rect(0,0,ui.screen.x,ui.screen.y));
    bool &pressed=right?rightHud:leftHud;
    if (down) pressed=consumed;
    else {consumed=consumed || pressed;pressed=false;}
    return consumed;
}
bool C5tMouseRoute::input(UI &ui, const MSG &message, Vec logical, bool &hudConsumed, bool &handled, Node *&handler) {
    hudConsumed=hud(ui,message.message,logical);handled=false;handler=NULL;
    if (!hudConsumed) {
        Node *receiver=ui.popups.empty()?ui.root:ui.popups[0].first;
        handler=inputHandlers(ui,receiver,message.message,0,(int)message.lParam,handled);
    }
    return message.message==WM_RBUTTONUP && !hudConsumed && !handled;
}
class MapClick {
    UI &ui; LuaHost &lua; Renderer &renderer; J report;
    Vec screen(int x, int y) { if(play3d() && lua.providerState["loaded_state"]["render_mode"].num()==1) return play3d()->screen(x,y);return svScreen(svCenter(x, y, (int)worldSnapshot["height"].num()), Vec(renderer.width, renderer.height), svPair(worldCamera["pan"]), worldCamera["zoom"].num()); }
    J hover(Vec point) {
        J hit = play3d() && lua.providerState["loaded_state"]["render_mode"].num()==1 ? play3d()->pick(point) : worldHoverPick(point,Vec(renderer.width,renderer.height)); svHover(lua, hit["raw_plot"], true);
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
        C5tMouseRoute route;
        bool hud = route.hud(ui, down, logical);
        hud = route.hud(ui, up, logical) || hud;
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
        row["camera_pan"] = worldCamera["pan"];
        report["frames"][name] = row;
    }
    // C5v stage 3 (a): the original camera controls - CP InGame edge buttons (mouse move onto them -> eMouseEnter ->
    // SerialEventCameraStartMoving*, back to the centre -> eMouseExit -> Stop*) and VP WorldView arrow keys.
    template<class Start, class Stop> J hold(const std::string &name, Start start, Stop stop, int updates) {
        J row = J::object(); row["step"] = name; size_t events = lua.effects["native_event_requests"].a.size(), calls = lua.calls.a.size();
        Vec pan0 = svPair(worldCamera["pan"]); J banners0 = c5tBannersDrawn(ui);
        start(); lua.pump(); row["motion_after_start"] = lua.providerState["c5v_camera_motion"];
        for (int i = 0; i < updates; ++i) { c5tWorldUpdate(ui, lua); lua.pump(); }
        frame(name); stop(); lua.pump(); row["motion_after_stop"] = lua.providerState["c5v_camera_motion"];
        J again = c5tWorldUpdate(ui, lua); row["moved_after_stop"] = again.has("camera_moved");
        row["camera_events"] = J::array();
        for (size_t i = events; i < lua.effects["native_event_requests"].a.size(); ++i) {
            std::string e = lua.effects["native_event_requests"][i]["event"].str();
            if (e.find("SerialEventCamera") != std::string::npos) row["camera_events"].add(e);
        }
        Vec pan1 = svPair(report["frames"][name]["camera_pan"]); row["pan_before"] = pan0.json(); row["pan_after"] = pan1.json();
        row["pan_delta"] = numbers(pan1.x - pan0.x, pan1.y - pan0.y);
        J banners1 = report["frames"][name]["banners"]; row["banner_shift"] = J::array();
        for (size_t i = 0; i < banners0["banners"].a.size() && i < banners1["banners"].a.size(); ++i) {
            const J &a = banners0["banners"][i]["screen"], &b = banners1["banners"][i]["screen"];
            if (a.a.size() >= 2 && b.a.size() >= 2) row["banner_shift"].add(numbers(b[0].num() - a[0].num(), b[1].num() - a[1].num()));
        }
        row["callbacks"] = J::array();
        for (size_t i = calls; i < lua.calls.a.size(); ++i)
            if (lua.calls[i]["api"].str() == "Lua.callback" && row["callbacks"].a.size() < 8) row["callbacks"].add(lua.calls[i]);
        row["edges"] = J::array(); edgeState(ui.root, row["edges"]);
        return row;
    }
    void move(Vec logical) {
        Node *receiver = ui.popups.empty() ? ui.root : ui.popups[0].first;
        lua.providerState["native_ui"]["mouse_pos"] = logical.json(); ui.mouse(receiver, WM_MOUSEMOVE, logical, Rect(0, 0, ui.screen.x, ui.screen.y));
    }
    // Keys go to the contexts' input handlers in UI::input order (as the C5t map messages): UI::input itself ends at the
    // first visible ConsumeMouse control, so in the HUD no key reaches WorldView (open question in c5v-open-questions.md).
    J lastKey;
    bool key(unsigned msg, int vk, int lp=0, bool allowPan=false) {
        bool handled = false;
        Node *h = keyInput(ui,lua,msg,vk,lp,allowPan,handled);
        lastKey = J::object(); lastKey["handler"] = h ? J(h->instance) : J(); lastKey["handled"] = handled;
        return handled;
    }
    static void edgeState(Node *n, J &out) {
        if (n->id.compare(0, 6, "Scroll") == 0 && n->id.size() <= 12 && (n->id == "ScrollTop" || n->id == "ScrollBottom" || n->id == "ScrollLeft" || n->id == "ScrollRight")) {
            J e = J::object(); e["id"] = n->id; e["rect"] = n->rect.json(); e["visible"] = n->visible(); e["hover"] = n->hover;
            e["enter"] = n->callbacks.count(5) != 0; e["exit"] = n->callbacks.count(6) != 0; e["void1"] = n->void1; out.add(e);
        }
        for (size_t i = 0; i < n->children.size(); ++i) edgeState(n->children[i], out);
    }
    J camera() {
        J out = J::object(), steps = J::array(); const int updates = 8;
        Vec centre(floor(ui.screen.x / 2), floor(ui.screen.y / 2));
        move(centre); frame("camera-before");
        struct Edge { const char *name; Vec at; } edges[] = {{"left", Vec(0, centre.y)}, {"right", Vec(ui.screen.x - 1, centre.y)},
            {"top", Vec(centre.x, 0)}, {"bottom", Vec(centre.x, ui.screen.y - 1)}};
        for (const Edge &e : edges) {
            Vec at = e.at; steps.add(hold(std::string("camera-edge-") + e.name, [&] { move(at); }, [&] { move(centre); }, updates));
        }
        struct Arrow { const char *name; int vk; } arrows[] = {{"left", VK_LEFT}, {"up", VK_UP}};
        for (const Arrow &a : arrows) {
            int vk = a.vk; J downKey, upKey;
            J row = hold(std::string("camera-key-") + a.name, [&] { key(WM_KEYDOWN, vk); downKey = lastKey; }, [&] { key(WM_KEYUP, vk); upKey = lastKey; }, updates);
            row["key_down"] = downKey; row["key_up"] = upKey; steps.add(row);
        }
        out["steps"] = steps; out["updates_per_hold"] = updates; out["declared_pan_per_update"] = C5V_PAN_PER_UPDATE;
        out["zoom"] = worldCamera["zoom"]; return out;
    }
    // C5v stage 3 (b): unit action hot keys. No original Lua context handles them (census in c5v-open-questions.md);
    // a key the contexts leave unhandled goes to the client's declared exe rule: the GameInfoActions row whose HotKey
    // names the key (no modifiers, CanHandleAction true; highest HotKeyPriority, then lowest ID) -> Game.HandleAction,
    // the provider the UnitPanel button calls.
    J actionKeys() {
        return svRoot(lua, "local out={} for id,v in pairs(GameInfoActions) do if type(v)=='table' and v.HotKey and v.HotKey~='' then "
            "out[#out+1]={id=id,type=v.Type,hotkey=v.HotKey,ctrl=v.CtrlDown and true or false,alt=v.AltDown and true or false,shift=v.ShiftDown and true or false,"
            "priority=v.HotKeyPriority or 0,hotkey_alt=v.HotKeyAlt} end end table.sort(out,function(a,b) return a.id<b.id end) return out");
    }
    static int vkOf(const std::string &hotkey) {
        std::string k = hotkey;
        if (k.find('-') != std::string::npos && k.size() > 1) k = k.substr(k.rfind('-') + 1);  // modifiers are separate columns
        if (k == "Space Key") return VK_SPACE;
        if (k == "Backspace") return VK_BACK;
        if (k.compare(0, 3, "KB_") == 0) k = k.substr(3);
        if (k.size() == 1 && ((k[0] >= 'A' && k[0] <= 'Z') || (k[0] >= '0' && k[0] <= '9'))) return k[0];
        if (k == "SPACE") return VK_SPACE;
        if (k == "BACKSPACE") return VK_BACK;
        if (k == "DELETE") return VK_DELETE;
        if (k == "RETURN") return VK_RETURN;
        if (k[0] == 'F' && k.size() <= 3 && atoi(k.c_str() + 1) >= 1 && atoi(k.c_str() + 1) <= 12) return VK_F1 - 1 + atoi(k.c_str() + 1);
        return -1;
    }
    J hotkey(const std::string &name, int vk, const J &keys) {
        J row = J::object(); row["step"] = name; row["vk"] = vk;
        size_t commands = lua.effects["cl5_commands"].a.size();
        row["head"] = svRoot(lua, "local u=UI.GetHeadSelectedUnit(); return {id=u and u:GetID() or -1}")["id"];
        bool handled = key(WM_KEYDOWN, vk); row["key_down"] = lastKey; key(WM_KEYUP, vk); lua.pump(); row["lua_handled"] = handled;
        if (!handled) {
            J ids = J::array();
            for (size_t i = 0; i < keys.a.size(); ++i)
                if (vkOf(keys[i]["hotkey"].str()) == vk && !keys[i]["ctrl"].boolean() && !keys[i]["alt"].boolean() && !keys[i]["shift"].boolean()) ids.add(keys[i]["id"]);
            row["candidates"] = ids;
            row["dispatched"] = svRoot(lua, actionHotkeyQuery(ids,true));
        }
        lua.pumpCoreCallbacks(true); lua.pump(); ui.tick(ui.root, 0); lua.pump();
        row["commands"] = J::array();
        for (size_t i = commands; i < lua.effects["cl5_commands"].a.size(); ++i) row["commands"].add(lua.effects["cl5_commands"][i]);
        return row;
    }
    J hotkeys() {
        J out = J::object(), keys = actionKeys(); out["action_hotkeys"] = keys; out["steps"] = J::array();
        // the head unit's original panel buttons (action id = button void1), to compare the key's action with the button's
        lua.pump(); ui.tick(ui.root, 0); lua.pump(); ui.layout(ui.root);
        std::vector<DrawItem> items; ui.collectDraw(ui.root, items, NULL, 1, false, false); J buttons = J::array(); std::set<int> seen;
        for (size_t i = 0; i < items.size(); ++i) {
            Node *n = items[i].node;
            if (n->owner && basename(n->owner->source) == "unitpanel.xml" && n->id == "UnitActionButton" && n->visible() && !n->disabled &&
                n->callbacks.count(0) && seen.insert(n->void1).second) buttons.add(n->void1);
        }
        out["head_buttons"] = buttons;
        J f = hotkey("key-F", 'F', keys); out["steps"].add(f);
        bool same = false;
        for (size_t i = 0; i < buttons.a.size(); ++i) same |= buttons[i].dump() == f["dispatched"]["id"].dump();
        out["key_action_is_a_panel_button"] = same;
        frame("hotkey-F");
        return out;
    }
    // C5z play: the right-button release no Lua handler took = the engine's selection-list move of the head unit
    // (as press() above); with no single current legal offer for the hovered plot nothing is submitted.
    J rightMove(const J &pick) {
        J row = J::object(); row["kind"] = "right_move";
        if (lua.providerState["m3_pending"].boolean() || !lua.coreFailure.empty() || !pick["accepted"].boolean()) { row["result"] = "no world target"; return row; }
        J head = svRoot(lua, "local u=UI.GetHeadSelectedUnit(); return {id=u and u:GetID() or -1}");
        J legal = core(lua, "civ5core_legal_commands"); const J &grid = pick["plot"]; std::string offer, type; int count = 0;
        const char *types[] = {"move_to", "move"};
        for (int t = 0; t < 2 && !count; ++t)
            for (size_t i = 0; i < legal["commands"].a.size(); ++i) {
                const J &c = legal["commands"][i];
                if (c["type"].str() == types[t] && c["unit"].num() == head["id"].num() && c["x"].dump() == grid[0].dump() && c["y"].dump() == grid[1].dump()) { offer = c["request"].str(); type = types[t]; ++count; }
            }
        row["head"] = head["id"]; row["plot"] = grid; row["offers"] = count;
        if (count != 1) { row["result"] = "no single legal move offer"; return row; }
        lua.providerState["command_origin"] = "C5z owner right-click (engine selection-list move of the head unit)";
        try { lua.coreCommand(type, (int)head["id"].num(), (int)grid[0].num(), (int)grid[1].num(), offer.substr(offer.rfind(' ') + 1)); row["result"] = "submitted"; }
        catch (const std::exception &e) { row["result"] = std::string("refused: ") + e.what(); }
        lua.providerState.o.erase("command_origin"); return row;
    }
  public:
    // C5z play: one message of the owner's own window. HUD first (UI::mouse hit test, as windowInput), then the contexts'
    // input handlers (CP InGame.lua: SELECTION click -> UI.LocationSelect), then the exe rules of stage 3 (right-button
    // move, action hot keys); edges and arrows drive the camera through the original handlers (cameraTick).
    J live(const MSG &m) {
        static C5tMouseRoute route;
        J row = J::object();
        if (m.message==WM_CANCELMODE || m.message==WM_CAPTURECHANGED) {route.hud(ui,m.message,Vec());return row;}
        if (m.message==WM_MOUSELEAVE || m.message==WM_KILLFOCUS || (m.message==WM_ACTIVATEAPP && !m.wParam)) {
            windowInput(ui,m);return row;
        }
        J &input = lua.providerState["native_ui"];
        input["ctrl"] = (GetKeyState(VK_CONTROL)&0x8000) != 0; input["shift"] = (GetKeyState(VK_SHIFT)&0x8000) != 0; input["alt"] = (GetKeyState(VK_MENU)&0x8000) != 0;
        bool mouse = m.message == WM_MOUSEMOVE || (m.message >= WM_LBUTTONDOWN && m.message <= WM_RBUTTONUP);
        Vec point((short)LOWORD(m.lParam), (short)HIWORD(m.lParam)), logical = mousePoint(point, ui.scale);
        bool world = worldScene && worldSnapshot.type == J::Object && ui.popups.empty() && (!play3d() || play3d()->ready);
        if (mouse) { input["mouse_pos"] = logical.json(); input["num_pointers"] = 1; }
        if (m.message == WM_MOUSEMOVE) { move(logical); if (world) hover(point); return row; }
        if (m.message == WM_LBUTTONDOWN || m.message == WM_LBUTTONUP || m.message == WM_RBUTTONDOWN || m.message == WM_RBUTTONUP) {
            size_t selects=lua.effects["c5t_location_select"].a.size();
            bool right = m.message == WM_RBUTTONDOWN || m.message == WM_RBUTTONUP, down = m.message == WM_LBUTTONDOWN || m.message == WM_RBUTTONDOWN;
            J &manager = lua.providerState["manager_input"];
            manager["ctrl"] = (m.wParam&MK_CONTROL) != 0; manager["shift"] = (m.wParam&MK_SHIFT) != 0; manager["num_pointers"] = 1;
            if (!lua.providerState["m3_pending"].boolean() && lua.coreHandle && lua.coreFailure.empty()) lua.syncCoreInput();
            J pick = world ? hover(point) : J();
            lua.providerState["sv"]["click_consumed"] = false;
            bool hud=false, handled=false;Node *handler=NULL;
            bool mapRight=route.input(ui,m,logical,hud,handled,handler);
            lua.pump(); row["kind"] = right ? "right" : "left"; row["hud"] = hud; row["lua_handled"] = handled;
            if(handler) row["handler"]=handler->instance;
            if(!right && !down) {
                if(!hud && pick.has("raw_plot")) row["map_plot"] = pick["raw_plot"];
                row["location_select"]=J::array();
                for(size_t i=selects;i<lua.effects["c5t_location_select"].a.size();++i) row["location_select"].add(lua.effects["c5t_location_select"][i]);
            }
            if (mapRight && world) row["move"] = rightMove(pick);
            return row;
        }
        if (m.message == WM_MOUSEWHEEL && world) {
            if(play3d() && lua.providerState["loaded_state"]["render_mode"].num()==1) {
                play3d()->wheel(GET_WHEEL_DELTA_WPARAM(m.wParam));play3d()->publish(lua);row["zoom"]=play3d()->zoom;return row;
            }
            // Declared (QUIRKS): the native zoom curve is UNKNOWN; the client steps its strategic zoom by 1.25 per notch
            // within [1/4, 4] x the zoom the session started with.
            static double base = 0; if (!base) base = worldCamera["zoom"].num();
            double z = worldCamera["zoom"].num() * (GET_WHEEL_DELTA_WPARAM(m.wParam) > 0 ? 1.25 : 0.8);
            worldCamera["zoom"] = std::max(base / 4, std::min(base * 4, z));
            if (lua.providerState.has("world_anchor_projection")) lua.providerState["world_anchor_projection"]["zoom"] = worldCamera["zoom"];
            worldScene->prepare(ui, worldSnapshot, worldCamera); row["zoom"] = worldCamera["zoom"]; return row;
        }
        if (m.message == WM_KEYDOWN || m.message == WM_KEYUP) {
            bool handled = key(m.message, (int)m.wParam, (int)m.lParam, world); lua.pump(); row["kind"] = "key"; row["vk"] = (int)m.wParam; row["lua_handled"] = handled;
            if (!handled && m.message == WM_KEYDOWN && ui.popups.empty() && !lua.providerState["m3_pending"].boolean() && lua.coreFailure.empty()) {
                static J keys; if (keys.type != J::Array) keys = actionKeys();
                J ids = J::array();
                for (size_t i = 0; i < keys.a.size(); ++i)
                    if (vkOf(keys[i]["hotkey"].str()) == (int)m.wParam && keys[i]["ctrl"].boolean() == input["ctrl"].boolean() &&
                        keys[i]["alt"].boolean() == input["alt"].boolean() && keys[i]["shift"].boolean() == input["shift"].boolean()) ids.add(keys[i]["id"]);
                if (!ids.a.empty())
                    row["hotkey"] = svRoot(lua, actionHotkeyQuery(ids,false));
            }
            return row;
        }
        return row;
    }
    // C5z play_smoke: what the owner sees of the world (own units on screen; the head unit's legal move targets).
    J seen() {
        J out = J::object(); out["units"] = J::array(); out["moves"] = J::array();
        const J &provider = lua.providerState;
        out["interface_mode"] = provider["loaded_state"]["interface_mode"];
        if (!worldScene || worldSnapshot.type != J::Object) return out;
        int player = (int)worldSnapshot["active_player"].num();
        for (size_t i = 0; i < worldSnapshot["plots"].a.size(); ++i) {
            const J &p = worldSnapshot["plots"][i]; int own = 0, id = -1;
            for (size_t u = 0; u < p["units"].a.size(); ++u) if (p["units"][u]["owner"].num() == player) { ++own; id = (int)p["units"][u]["id"].num(); }
            if (own != 1 || p.has("city") || !p["visible"].boolean()) continue;
            Vec at = screen((int)p["x"].num(), (int)p["y"].num());
            if (at.x < 0 || at.y < 0 || at.x >= renderer.width || at.y >= renderer.height) continue;
            J row = J::object(); row["unit"] = id; row["plot"] = numbers(p["x"].num(), p["y"].num()); row["screen"] = at.json(); out["units"].add(row);
        }
        if (lua.providerState["m3_pending"].boolean() || !lua.coreFailure.empty()) return out;
        J head = svRoot(lua, "local u=UI.GetHeadSelectedUnit(); return {id=u and u:GetID() or -1,x=u and u:GetX(),y=u and u:GetY()}"); out["head"] = head["id"];
        if(head["id"].num()>=0) out["head_plot"]=numbers(head["x"].num(),head["y"].num());
        J legal = core(lua, "civ5core_legal_commands");
        for (size_t k = 0; k < legal["commands"].a.size(); ++k) {
            const J &o = legal["commands"][k];
            if(o["unit"].num()==head["id"].num() && o["type"].str()=="wake") out["wake_offered"]=true;
            if ((o["type"].str() != "move" && o["type"].str() != "move_to") || o["unit"].num() != head["id"].num()) continue;
            Vec to = screen((int)o["x"].num(), (int)o["y"].num());
            if (to.x < 0 || to.y < 0 || to.x >= renderer.width || to.y >= renderer.height) continue;
            J row = J::object(); row["plot"] = numbers(o["x"].num(), o["y"].num()); row["screen"] = to.json(); row["type"] = o["type"]; out["moves"].add(row);
        }
        return out;
    }
    J stage3() {
        J out = J::object();
        try {
            require(worldScene && !lua.providerState["m3_pending"].boolean() && lua.coreFailure.empty(), "C5v stage 3 needs the idle live world");
            out["turn"] = core(lua, "civ5core_legal_commands")["turn"];
            out["camera"] = camera(); out["hotkeys"] = hotkeys(); out["status"] = "DONE";
        } catch (const std::exception &e) { out["status"] = "FAIL"; out["reason"] = e.what(); }
        out["frames"] = report["frames"];
        writeText("client/out/c5v-stage3.json", out.dump() + "\n"); return out;
    }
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
J c5vStage3(UI &ui, LuaHost &lua, Renderer &renderer) { return MapClick(ui, lua, renderer).stage3(); }
J c5zWorldInput(UI &ui, LuaHost &lua, Renderer &renderer, const MSG &message) {
    // Record the original handler's mode at both boundaries. A hotkey can resolve even when its mode is reset.
    bool targetInput = (message.message == WM_KEYDOWN && message.wParam == 'M') || message.message == WM_LBUTTONUP;
    if (!targetInput) return MapClick(ui, lua, renderer).live(message);
    const J &state = lua.providerState;
    J before = state["loaded_state"]["interface_mode"];
    J result = MapClick(ui, lua, renderer).live(message);
    result["interface_mode_before"] = before;
    result["interface_mode_after"] = state["loaded_state"]["interface_mode"];
    return result;
}
J c5zWorldSeen(UI &ui, LuaHost &lua, Renderer &renderer) { return MapClick(ui, lua, renderer).seen(); }
}
