#include "m3.h"
#include "c5t_world.h"
#include "sv_session.h"
#include "sv_gate.h"
#include "c5w_memory.h"
namespace c3 {
std::string m2Ownership(Node *node);
static J readCore(LuaHost &lua, const char *name) {
    typedef const char *(__cdecl *Read)(civ5core_handle);
    Read read = (Read)GetProcAddress(GetModuleHandleA("civ5core64.dll"), name);
    require(read != NULL, std::string("C5b read export absent: ") + name);
    const char *value = read(lua.coreHandle);
    require(value != NULL, std::string("C5b read failed: ") + name);
    return parseJson(std::string(value));
}
// Same clip rule as UI::mouse (and draw): only ScrollPanels clip their children,
// so a source control offset outside its parent (TradeLogic's Refuse stack) is reachable.
static Node *mouseTarget(Node *n, Vec point, Rect clip, Vec screen) {
    if (!n->visible()) return NULL;
    Rect panel = clip;
    if (n->type == "ScrollPanel") {
        panel = intersect(clip, n->rect);
        if (!flag(n->xml.get("FullClip"))) {
            if (n->vertical) { panel.x = 0; panel.w = screen.x; }
            else { panel.y = 0; panel.h = screen.y; }
        }
    }
    for (size_t i = n->children.size(); i > 0; --i) {
        Node *child = n->children[i-1];
        if (n->type == "Stack" && (child->size.x == 0 || child->size.y == 0)) continue;
        Rect children = clip;
        if (n->type == "ScrollPanel") { if (!child->outsideX && !child->outsideY) children = panel; }
        else if (n->type != "Stack" && child->noClip) children = Rect(0, 0, screen.x, screen.y);
        Node *target = mouseTarget(child, point, children, screen);
        if (target) return target;
    }
    return hit(n->rect, point, clip) && ((n->button() && !n->disabled) || n->consumeButton) ? n : NULL;
}
static void postClick(HWND window, Vec physical) {
    DWORD process = 0; DWORD thread = GetWindowThreadProcessId(window, &process);
    require(process == GetCurrentProcessId() && thread == GetCurrentThreadId(), "C5b input only targets this process and thread");
    RECT client; require(GetClientRect(window, &client) != 0, "C5b window client bounds");
    int x = (int)physical.x, y = (int)physical.y;
    require(x >= 0 && y >= 0 && x < client.right && y < client.bottom && x < 32768 && y < 32768, "C5b input outside actual window");
    require(PostMessageW(window, WM_LBUTTONDOWN, MK_LBUTTON, MAKELPARAM(x,y)) &&
        PostMessageW(window, WM_LBUTTONUP, 0, MAKELPARAM(x,y)), "C5b own-window input enqueue failed");
}
void m3InputSelfTest(UI &ui, LuaHost &lua, Node *context) {
    Node *button = context->controls["Probe"];
    require(button != NULL, "C5b synthetic input test control");
    context->rect = Rect(0,0,100,100); button->rect = Rect(10,10,20,20); button->hidden = false;
    lua.evaluate(context, "input_count=0; Controls.Probe:RegisterCallback(0,function() input_count=input_count+1 end); return nil");
    HWND window = CreateWindowExW(0, L"STATIC", L"C5b input self-test", WS_POPUP, 0,0,200,200,NULL,NULL,GetModuleHandleW(NULL),NULL);
    require(window != NULL, "C5b self-test window");
    Node *previous = ui.root; ui.root = context;
    try {
        Vec point(20,20); require(mouseTarget(context, point, context->rect, ui.screen) == button, "C5b target routing");
        postClick(window, Vec(point.x*ui.scale, point.y*ui.scale));
        MSG message; int delivered = 0;
        while (PeekMessageW(&message, window, WM_LBUTTONDOWN, WM_LBUTTONUP, PM_REMOVE)) { windowInput(ui, message); ++delivered; }
        require(delivered == 2 && lua.evaluate(context, "return input_count").num() == 1, "C5b posted click invokes exactly one Lua handler");
        button->hidden = true;
        require(mouseTarget(context, point, context->rect, ui.screen) != button, "C5b hidden target refusal");
        button->hidden = false; button->disabled = true;
        require(mouseTarget(context, point, context->rect, ui.screen) != button, "C5b disabled target refusal"); button->disabled = false;
        bool refused = false; try { postClick(window, Vec(-1, 20)); } catch (const std::exception &) { refused = true; }
        require(refused, "C5b outside-window refusal");
    } catch (...) { ui.root = previous; DestroyWindow(window); throw; }
    ui.root = previous; DestroyWindow(window);
}
class M3Input {
    UI &ui; LuaHost &lua; Renderer &renderer;
    J report; std::vector<Node *> ordered;  // C5o: the last find()'s matches in draw order
    std::map<Node *, Vec> clickPoints;  // C5v: the unoccluded logical point find() chose for a control
    void save() { writeJson("client/out/m3-ui-run.json", report); }
    J checkpoint(const std::string &name) {
        J result = J::object();
        result["legal"] = readCore(lua, "civ5core_legal_commands");
        result["ui"] = readCore(lua, "civ5core_ui_state");
        result["timer"] = readCore(lua, "civ5core_turn_timer");
        J observation = readCore(lua, "civ5core_observe");
        std::string path = "client/out/m3-"+name+"-observation.json";
        writeText(path, observation.dump()+"\n"); result["observation_sha256"] = hash(readFile(path));
        if (!lua.providerState["m3_pending"].boolean()) {
            result["hud"] = svRoot(lua, "local p=Players[Game.GetActivePlayer()]; return {turn=Game.GetGameTurn(),date=Game.GetTurnString(),science=p:GetScience(),culture=p:GetJONSCulture(),culture_rate=p:GetTotalJONSCulturePerTurn(),faith=p:GetFaith(),faith_rate=p:GetTotalFaithPerTurn(),gold=p:GetGold(),gold_rate=p:CalculateGoldRate(),happiness=p:GetExcessHappiness()}");
            result["hud_basis"] = "independent core read; original control text retained separately";
        }
        if (name == "R129" || name == "H130") {
            const std::string output = lua.providerState["m3_output"].str();
            requireOutputPath(output+"/.checkpoint-check");
            result["journals"] = J::object();
            WIN32_FIND_DATAW data; HANDLE search = FindFirstFileW(wide(output+"/*.jsonl").c_str(), &data);
            require(search != INVALID_HANDLE_VALUE, "M3 checkpoint journal inventory absent");
            do {
                require(!(data.dwFileAttributes & (FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT|FILE_ATTRIBUTE_DEVICE)), "M3 checkpoint journal path refused");
                std::string file = utf8(data.cFileName); Bytes bytes = readFile(output+"/"+file);
                result["journals"][file]["sha256"] = hash(bytes); result["journals"][file]["bytes"] = (double)bytes.size();
            } while (FindNextFileW(search, &data));
            DWORD end = GetLastError(); FindClose(search);
            require(end == ERROR_NO_MORE_FILES, "M3 checkpoint journal enumeration failed");
            std::string step = J((int)result["legal"]["next_sequence"].num()-1).dump();
            // C5x (C5w Q5): the 124 MB snapshot stays on disk; c5g_compare reads snapshot_path and checks this hash.
            result["snapshot_path"] = output+"/snap_step_"+step+".json";
            require(jsonFile(result["snapshot_path"].str()).type == J::Object, "M3 checkpoint snapshot unreadable");
            result["snapshot_sha256"] = hash(readFile(result["snapshot_path"].str()));
            result["state_path"] = output+"/state_step_"+step+".bin";
            result["state_sha256"] = hash(readFile(result["state_path"].str()));
        }
        report["checkpoints"][name] = result; save(); return result;
    }
    void frame(const std::string &name) {
        J world = c5tWorldUpdate(ui, lua);  // C5t: the live strategic world (null when not bound)
        ui.layout(ui.root); if (ui.leaderRoot) ui.layout(ui.leaderRoot);
        renderer.begin(); c5tWorldDraw(renderer); ui.draw(renderer, ui.root);
        std::string path = "client/out/m3-frame-"+name+".png";
        renderer.screenshot(path); renderer.present();
        J row = J::object(); row["path"] = path; row["sha256"] = hash(readFile(path));
        row["physical"] = numbers(renderer.width, renderer.height); row["utc"] = m3Utc(); row["end_turn_text"] = m3EndTurnText(lua);
        if (world.type != J::Null) { row["world"] = world; row["banners_drawn"] = c5tBannersDrawn(ui); }
        report["frames"][name] = row;
        c5wMemoryMark("frame " + name, &lua, &ui, &renderer, &report); report["memory"] = c5wMemorySummary();
        writeText("client/out/m3-"+name+"-tree.json", ui.dump(ui.root).dump()+"\n"); save();
        if (ui.leaderRoot) writeText("client/out/m3-"+name+"-leader-tree.json", ui.dump(ui.leaderRoot).dump()+"\n");
    }
    // C5k: the same resolution without the requirement (dry run of a later click; candidates named).
    J query(const std::string &context, const std::string &id, int first, int second, bool matchFirst, bool matchSecond) {
        J saved = report["last_control_query"], result;
        try { find(context, id, first, second, matchFirst, matchSecond); } catch (const std::exception &) {}
        result = report["last_control_query"]; report["last_control_query"] = saved; return result;
    }
    static bool isDescendant(Node *node, Node *ancestor) { for (Node *p = node; p; p = p->parent) if (p == ancestor) return true; return false; }
    Node *find(const std::string &context, const std::string &id, int first, int second, bool matchFirst, bool matchSecond) {
        std::vector<DrawItem> items; ui.collectDraw(ui.root, items, NULL, 1, false, false);
        std::set<Node *> matches; J rejected = J::array(); ordered.clear();
        for (size_t i = 0; i < items.size(); ++i) {
            Node *n = items[i].node;
            if (!n->owner || basename(n->owner->source) != context || (!id.empty() && n->id != id)) continue;
            // C5j: name why a same-context candidate is not the control (bounded diagnostic).
            std::string why = (matchFirst && n->void1 != first) ? "void1 "+J(n->void1).dump() : (matchSecond && n->void2 != second) ? "void2" :
                !n->button() ? "" : n->disabled ? "disabled" : !n->callbacks.count(0) ? "no click callback" :
                m2Ownership(n) != "screen-hud" ? "ownership "+m2Ownership(n) :
                n->renderObservation["draw_status"][items[i].caption ? "caption" : "geometry"].str() != "DRAWN" ? "not drawn" : "";
            Rect area = intersect(n->rect, items[i].clip);
            Vec point(n->rect.x+n->rect.w/2, n->rect.y+n->rect.h/2);
            Node *receiver = ui.popups.empty() ? ui.root : ui.popups[0].first;
            if (why.empty() && n->button()) {
                if (area.w <= 0 || area.h <= 0 || !n->visible()) why = "clipped or hidden";
                else if (!hit(n->rect, point, items[i].clip)) why = "center outside clip";
                else {
                    // C5v: the centre first; when an own child button covers it (EUI TechTree small buttons once the Stack
                    // wraps), the left-middle (portrait) and top-middle (name strip) points of the same control.
                    Vec points[] = {point, Vec(n->rect.x+std::min(32.0, n->rect.w/2), point.y), Vec(point.x, n->rect.y+std::min(10.0, n->rect.h/2))};
                    Node *target = NULL; bool found = false;
                    for (int k = 0; k < 3 && !found; ++k) {
                        if (!hit(n->rect, points[k], items[i].clip)) continue;
                        target = mouseTarget(receiver, points[k], Rect(0,0,ui.screen.x,ui.screen.y), ui.screen);
                        if (target == n) { found = true; clickPoints[n] = points[k]; }
                        if (!k && target != n && !(target && target->parent && isDescendant(target, n))) break;  // occluded by another control
                    }
                    if (found) { if (matches.insert(n).second) ordered.push_back(n); continue; }
                    why = "occluded by " + (target ? target->instance+"/"+target->id : std::string("nothing")) + " (receiver " + receiver->instance + ")";
                }
            }
            // C5k: plain void mismatches are other items; keep the bounded list for real candidates.
            if (!why.empty() && why.compare(0, 4, "void") == 0) continue;
            if (!why.empty() && rejected.a.size() < 12) { J r = J::object(); r["id"] = n->id; r["why"] = why; r["rect"] = n->rect.json(); rejected.add(r); }
        }
        J query = J::object(); query["rejected"] = rejected; query["context"] = context; query["id"] = id;
        query["void1"] = matchFirst ? J(first) : J(); query["void2"] = matchSecond ? J(second) : J();
        query["rendered_enabled_unoccluded_matches"] = (int)matches.size(); report["last_control_query"] = query; save();
        require(matches.size() == 1, "C5B-CONTROL: expected exactly one rendered, enabled, unoccluded original control: "+query.dump());
        return *matches.begin();
    }
    void click(const std::string &name, Node *control, const std::string &expected, bool action) {
        J row = J::object(); row["step"] = name; row["control"] = control->id; row["context"] = control->instance;
        row["voids"] = numbers(control->void1, control->void2); row["rect"] = control->rect.json();
        row["expected_command"] = expected; row["gameplay_action"] = action;
        size_t calls = lua.calls.a.size(), commands = lua.effects["cl5_commands"].a.size();
        J before = readCore(lua, "civ5core_legal_commands");
        bool diplomacy = before["phase"].str() == "diplomacy"; row["diplomacy"] = diplomacy;
        bool choice = lua.providerState["m3_pending"].boolean() && lua.providerState["m3_decision_kind"].str() == "mandatory_choice";
        row["mandatory_choice"] = choice;
        // CL22 reply window: no command is offered (phase "initial"); its BackButton click carries no command stamp.
        bool reply = lua.providerState["cl22_reply_window"].boolean(); row["cl22_reply_window"] = reply;
        row["stamp"] = diplomacy ? m3PendingStamp(before, lua.coreHandle) : reply ? J() : commandStamp(before, lua.coreHandle);
        if (diplomacy) {
            // R6/CL8: DiscussionDialog ButtonK stages iButtonID K (DiscussionDialog.lua OnButtonK); Back/Cancel stage 0.
            int matches = 0, button = control->id.size() > 6 && control->id.compare(0, 6, "Button") == 0 ? atoi(control->id.c_str()+6) : 0;
            for (size_t i = 0; i < before["commands"].a.size(); ++i) {
                const J &c = before["commands"][i];
                if (c["type"].str() == "diplomacy_choice" && c["x"].dump() == before["diplomacy"]["from"].dump() && c["y"].num(-1) == button) {
                    row["pending_request"] = c["request"]; ++matches;
                }
            }
            require(matches == 1, "C5d the clicked control's answer is not offered exactly once");
        }
        lua.providerState["command_input"] = row;
        Vec logicalPoint = clickPoints.count(control) ? clickPoints[control] : Vec(control->rect.x+control->rect.w/2, control->rect.y+control->rect.h/2);
        Vec point(floor(logicalPoint.x*ui.scale), floor(logicalPoint.y*ui.scale));
        row["physical_click"] = point.json(); report["attempts"].add(row); save();
        try {
            postClick(renderer.window, point); MSG message; int delivered = 0;
            while (PeekMessageW(&message, renderer.window, 0, 0, PM_REMOVE)) {
                J &input = lua.providerState["native_ui"];
                input["ctrl"] = (GetKeyState(VK_CONTROL)&0x8000) != 0; input["shift"] = (GetKeyState(VK_SHIFT)&0x8000) != 0;
                input["alt"] = (GetKeyState(VK_MENU)&0x8000) != 0; input["focused"] = GetForegroundWindow() == renderer.window;
                require(!input["ctrl"].boolean() && !input["alt"].boolean() && !input["shift"].boolean(), "C5b canonical click requires actual unmodified input");
                if (message.message == WM_LBUTTONDOWN || message.message == WM_LBUTTONUP) {
                    ++delivered; Vec logical = mousePoint(point, ui.scale);
                    J &manager = lua.providerState["manager_input"];
                    manager["ctrl"] = (message.wParam&MK_CONTROL) != 0; manager["shift"] = (message.wParam&MK_SHIFT) != 0;
                    manager["num_pointers"] = 1;
                    input["mouse_pos"] = logical.json(); input["num_pointers"] = 1;
                    if (!diplomacy && !choice && !reply) lua.syncCoreInput(); windowInput(ui, message);
                }
                TranslateMessage(&message); DispatchMessageW(&message);
            }
            require(delivered == 2, "C5b posted press/release delivery");
            row["callbacks"] = J::array();
            for (size_t i = calls; i < lua.calls.a.size(); ++i) if (lua.calls[i]["api"].str() == "Lua.callback") row["callbacks"].add(lua.calls[i]);
            require(!row["callbacks"].a.empty() && row["callbacks"][0]["control"].str() == control->id &&
                row["callbacks"][0]["context"].str() == control->instance, "C5b clicked handler identity changed");
            row["commands"] = J::array();
            for (size_t i = commands; i < lua.effects["cl5_commands"].a.size(); ++i) row["commands"].add(lua.effects["cl5_commands"][i]);
            require(row["callbacks"][0]["completed"].boolean(), "C5b original Lua handler failed");
            if (expected.empty()) require(row["commands"].a.empty(), "C5n selection click submitted a command: " + row["commands"].dump());
            else {
            // C5x (CONTRACT row 60, CL26): EUI CityView's list click in a CHOOSEPRODUCTION popup stages production_push and
            // then UI.SelectCity(next own city with an empty queue); the core appends that city_select after the answer.
            if (expected == "production_push" && row["commands"].a.size() == 2 &&
                (row["commands"][1]["request"].str().compare(0, 14, "UI.SelectCity ") == 0 ||  // c01: "UI.SelectCity 2655"
                 row["commands"][1]["request"].str().find(" city_select ") != std::string::npos)) {
                require(row["commands"][1]["outcome"].str() == "ok", "C5x row-60 city_select follow-up not ok: " + row["commands"][1].dump());
                row["row60_city_select"] = row["commands"][1]; row["commands"].a.pop_back();
                lua.providerState["c5x_row60_city_select"] = row["row60_city_select"];  // the next city's CityView is open
            }
            require(row["commands"].a.size() == 1, "C5b original click did not submit exactly one command");
            require(row["commands"][0]["request"].str().find(" "+expected+" ") != std::string::npos, "C5b original click submitted a different command");
            bool boundary = expected == "end_turn" && lua.providerState["c5j_end_turn_boundary"].boolean() &&
                row["commands"][0]["outcome"].str() == "pending_decision" && (lua.providerState["m3_decision_kind"].str() == "mandatory_choice" ||
                lua.providerState["c5o_m4"].boolean());  // C5o M4: the next state names any returned decision
            require(row["commands"][0]["outcome"].str() == "ok" || boundary, "C5b command rejected, errored, or awaiting an unexpected mandatory choice");
            }
            row["camera_requests"] = lua.effects["c5n_camera_requests"];
            if (action) report["actions_completed"] = report["actions_completed"].num()+1;
            lua.providerState.o.erase("command_input");
            // C5o M4: an End Turn that returned a diplomacy keeps the turn's engine operation open; CL8 dispatches it next.
            bool returned = lua.providerState["m3_pending"].boolean() && lua.providerState["m3_decision_kind"].str() != "mandatory_choice";
            if (!diplomacy && !returned) { lua.pumpCoreCallbacks(true); lua.pump(); ui.tick(ui.root, 0); lua.pump(); }
            row["status"] = "PASS"; report["attempts"].a.back() = row;
            checkpoint(name); frame(name);
        } catch (const std::exception &e) {
            row["status"] = "FAIL"; row["reason"] = e.what();
            row["commands"] = J::array(); for (size_t i = commands; i < lua.effects["cl5_commands"].a.size(); ++i) row["commands"].add(lua.effects["cl5_commands"][i]);
            report["attempts"].a.back() = row; lua.providerState.o.erase("command_input"); save(); throw;
        }
        save();
    }
    // C5j live C5e refusals: the client's own answer gate on the live pending envelope;
    // each must refuse with zero submitted commands and an unchanged native sequence.
    void refusal(const std::string &kind, J stamp, const std::string &request) {
        J before = readCore(lua, "civ5core_legal_commands"), row = J::object(), input = J::object();
        size_t commands = lua.effects["cl5_commands"].a.size();
        row["kind"] = kind; row["phase"] = before["phase"];
        try {
            // Duplicate: the answered decision's own envelope, rebuilt exactly as a new click would.
            if (stamp.type == J::Null) stamp = m3PendingStamp(before, lua.coreHandle);
            input["stamp"] = stamp; input["pending_request"] = request; row["input"] = input;
            m3PendingRequest(before, input, lua.coreHandle, lua.providerState["last_command_request"].str()); row["refused"] = false; }
        catch (const std::exception &e) { row["refused"] = true; row["error"] = e.what(); }
        J after = readCore(lua, "civ5core_legal_commands");
        row["commands_submitted"] = (int)(lua.effects["cl5_commands"].a.size()-commands);
        row["sequence_unchanged"] = before["next_sequence"].dump() == after["next_sequence"].dump();
        row["status"] = row["refused"].boolean() && row["commands_submitted"].num() == 0 && row["sequence_unchanged"].boolean() ? "PASS" : "FAIL";
        report["live_refusals"].add(row); save();
    }
    std::string offered(const J &legal) {
        for (size_t i = 0; i < legal["commands"].a.size(); ++i) {
            const J &c = legal["commands"][i];
            if (c["type"].str() == "diplomacy_choice" && c["x"].dump() == legal["diplomacy"]["from"].dump() && c["y"].num(-1) == 0) return c["request"].str();
        }
        return "";
    }
    // Escape posted to our own window: the focused original handler consumes it; nothing may be submitted.
    void escape(const std::string &where) {
        J before = readCore(lua, "civ5core_legal_commands"), row = J::object();
        size_t commands = lua.effects["cl5_commands"].a.size(), calls = lua.calls.a.size();
        row["kind"] = "escape"; row["where"] = where;
        require(PostMessageW(renderer.window, WM_KEYDOWN, VK_ESCAPE, 0x00010001) && PostMessageW(renderer.window, WM_KEYUP, VK_ESCAPE, 0xC0010001), "C5j Escape enqueue");
        MSG message; int delivered = 0;
        while (PeekMessageW(&message, renderer.window, 0, 0, PM_REMOVE)) {
            if (message.message == WM_KEYDOWN || message.message == WM_KEYUP) { ++delivered; windowInput(ui, message); }
            TranslateMessage(&message); DispatchMessageW(&message);
        }
        lua.pump();
        row["delivered"] = delivered; row["callbacks"] = J::array();
        for (size_t i = calls; i < lua.calls.a.size(); ++i) if (lua.calls[i]["api"].str() == "Lua.callback") row["callbacks"].add(lua.calls[i]);
        J after = readCore(lua, "civ5core_legal_commands");
        row["commands_submitted"] = (int)(lua.effects["cl5_commands"].a.size()-commands);
        row["sequence_unchanged"] = before["next_sequence"].dump() == after["next_sequence"].dump();
        row["refused"] = row["commands_submitted"].num() == 0;
        row["status"] = delivered == 2 && row["refused"].boolean() && row["sequence_unchanged"].boolean() ? "PASS" : "FAIL";
        report["live_refusals"].add(row); save();
    }
    // C5k: the registered listeners of one engine event, in delivery (registration) order.
    J listeners(const std::string &event) {
        J rows = J::array(); const std::vector<Subscription> &list = lua.subscribers[event];
        for (size_t i = 0; i < list.size(); ++i) {
            lua_rawgeti(lua.state, LUA_REGISTRYINDEX, list[i].ref); lua_Debug info;
            J row = J::object(); row["context"] = list[i].node ? list[i].node->instance : "";
            row["file"] = list[i].node ? list[i].node->source : "";
            if (lua_getinfo(lua.state, ">S", &info)) { row["source"] = info.source; row["line"] = info.linedefined; }
            else lua_pop(lua.state, 1);
            rows.add(row);
        }
        return rows;
    }
    // C5n: one context control's visible text/state (first loaded instance of that XML).
    J control(const std::string &xml, const std::string &id) {
        for (auto c = lua.contexts.begin(); c != lua.contexts.end(); ++c)
            if (basename(c->first->source) == xml && c->first->controls.count(id)) {
                Node *n = c->first->controls[id]; J row = J::object();
                row["text"] = n->text; row["visible"] = n->visible(); row["hidden"] = n->hidden; row["disabled"] = n->disabled; return row;
            }
        return J();
    }
    // C5n: the idle HUD state the canonical script needs next (dry run: no input posted, candidates named).
    J idleDry(int fortify) {
        J dry = J::object();
        dry["head_unit"] = svRoot(lua, "local u=UI.GetHeadSelectedUnit(); return u and {id=u:GetID(),owner=u:GetOwner(),x=u:GetX(),y=u:GetY()} or false");
        dry["ui_state_selection"] = readCore(lua, "civ5core_ui_state")["selection"];
        dry["unit_panel"] = control("unitpanel.xml", "Panel"); dry["unit_actions"] = control("unitpanel.xml", "Actions");
        dry["top_panel_turn"] = control("toppanel.xml", "CurrentTurn"); dry["top_panel_date"] = control("toppanel.xml", "CurrentDate");
        dry["end_turn_text"] = m3EndTurnText(lua);
        dry["unit_cycle"] = query("unitpanel.xml","CycleLeft",0,0,false,false);
        dry["fortify"] = query("unitpanel.xml","UnitActionButton",fortify,0,true,false);
        dry["end_turn"] = query("actioninfopanel.xml","EndTurnButton",0,0,false,false);
        dry["resume_rows"] = lua.effects["c5n_resume_rows"];
        return dry;
    }
    // CL22 (CONTRACT row 48): an answer whose speaker replied opens the reply window (CL22.LeaderReplyOpened) instead
    // of leaving the leader view. The reply reaches the original DiscussionDialog through dispatch; its own BackButton
    // (OnBack -> UI.RequestLeaveLeader, no command) closes it; only then does the turn continue.
    void continueAfterAnswer(const std::string &tag, J &step) {
        J opened = m3ReplyOpened(lua);
        if (opened.type == J::Object) {
            J reply = J::object(); reply["opened"] = opened; reply["dispatch"] = J::array();
            for (int i = 0; i < 8; ++i) { int r = m3DispatchReply(lua); reply["dispatch"].add(r); if (!r) break; }
            require(reply["dispatch"].a.size() >= 2 && reply["dispatch"][0].num() == 1 && reply["dispatch"].a.back().num() == 0, "CL22 reply delivery did not end with 0: " + reply["dispatch"].dump());
            reply["legal"] = readCore(lua, "civ5core_legal_commands"); reply["ui_state"] = readCore(lua, "civ5core_ui_state");
            reply["dialog"] = J::object();
            const char *ids[] = {"LeaderSpeech", "BackButton", "Button1"};
            for (int i = 0; i < 3; ++i) reply["dialog"][ids[i]] = control("discussiondialog.xml", ids[i]);
            step["reply"] = reply; checkpoint(tag+"-reply"); frame(tag+"-reply"); save();
            lua.providerState["cl22_reply_window"] = true;
            try { click(tag+"-reply-back", find("discussiondialog.xml","BackButton",0,0,false,false), "", false); }
            catch (...) { lua.providerState["cl22_reply_window"] = false; throw; }
            lua.providerState["cl22_reply_window"] = false;
            m3ReplyOpened(lua);
            J closed = J(); J &rows = lua.effects["civ5core_ui_drain_callbacks"];
            for (size_t i = 0; i < rows.a.size(); ++i) if (rows[i]["name"].str() == "CL22.LeaderReplyClosed") closed = rows[i];
            require(closed.type == J::Object, "CL22 reply BackButton did not close the reply window");
            step["reply"]["closed"] = closed; step["reply"]["leaving"] = lua.providerState["cl8_leaving"]; save();
        }
        m3ContinueTurn(lua);
    }
    // C5o M4: a returned T130+ production choice, answered as Library at R129: the original production
    // notification opens CityView, then the first rendered, enabled original list item (train/construct) is clicked.
    void answerProduction(const std::string &tag, J &steps) {
        if (row60CityView(tag, steps)) return;
        dismissSplashes(tag, steps);
        J state = readCore(lua, "civ5core_ui_state"), ids = svRoot(lua, "return {production_type=NotificationTypes.NOTIFICATION_PRODUCTION}");
        int notification = -1;
        for (size_t i = 0; i < state["native"]["notifications"].a.size(); ++i) {
            const J &n = state["native"]["notifications"][i];
            if (n["type"].dump() == ids["production_type"].dump() && n["dismissed"].num(-1) == 0 && notification == -1) notification = (int)n["id"].num(-1);
        }
        require(notification >= 0, "C5o M4 UNANSWERABLE: mandatory choice without a native production notification");
        click(tag+"-notification", find("notificationpanel.xml", "", notification,0,true,false), "notification_activate", false);
        chooseProduction(tag, steps, notification);
    }
    // C5x (row 60): after a production click selected the next own city with an empty queue (city_select: head city,
    // city screen, native production prompt), its CityView is already up; its production is chosen there, without the
    // NotificationPanel/End Turn controls the city screen covers.
    bool row60CityView(const std::string &tag, J &steps) {
        if (lua.providerState["c5x_row60_city_select"].type != J::Object) return false;
        J selected = lua.providerState["c5x_row60_city_select"]; lua.providerState.o.erase("c5x_row60_city_select");
        lua.pumpCoreCallbacks(false); lua.pump(); ui.tick(ui.root, 0); lua.pump(); frame(tag+"-row60-cityview");
        J row = J::object(); row["step"] = tag; row["kind"] = "row60_cityview"; row["city_select"] = selected;
        row["ui_state"] = readCore(lua, "civ5core_ui_state"); steps.add(row); save();
        chooseProduction(tag, steps, -1); return true;
    }
    void chooseProduction(const std::string &tag, J &steps, int notification) {
        try { find("cityview.xml", "Button", 0,0,false,false); } catch (const std::exception &) {}
        J candidates = J::array(); Node *chosen = NULL;
        for (size_t i = 0; i < ordered.size(); ++i) {
            J c = J::object(); c["voids"] = numbers(ordered[i]->void1, ordered[i]->void2); c["rect"] = ordered[i]->rect.json(); candidates.add(c);
            if (!chosen && (ordered[i]->void1 == 0 || ordered[i]->void1 == 1) && ordered[i]->void2 >= 0) chosen = ordered[i];
        }
        J row = J::object(); row["step"] = tag; row["kind"] = "production"; row["notification"] = notification; row["candidates"] = candidates;
        steps.add(row); save();
        require(chosen != NULL, "C5o M4 UNANSWERABLE: no rendered, enabled CityView production item");
        steps.a.back()["chosen"] = numbers(chosen->void1, chosen->void2);
        click(tag+"-production", chosen, "production_push", true);
        if (lua.providerState["m3_pending"].boolean()) { lua.providerState["m3_pending_answered"] = true; m3ContinueTurn(lua); }
    }
    // C5u (C5t Q5): per-TechButton census. TechTree's own locals (g_activePlayer, g_activeTeamTechs, g_scienceEnabled, ...)
    // are read through its CloseButton handler's upvalue chain (CloseTechTree -> InitActivePlayerData -> RefreshDisplay ->
    // RefreshDisplayOfSpecificTech) and compared per tech with the same reads through Players[Game.GetActivePlayer()].
    J techCensus(const std::string &stage) {
        Node *close = NULL; std::map<int, Node *> buttons; std::vector<Node *> stack(1, ui.root);
        while (!stack.empty()) {
            Node *n = stack.back(); stack.pop_back();
            if (n->owner && basename(n->owner->source) == "techtree.xml") {
                if (n->id == "CloseButton") close = n;
                if (n->id == "TechButton") buttons[n->void1] = n;
            }
            for (size_t i = 0; i < n->children.size(); ++i) stack.push_back(n->children[i]);
        }
        J out = J::object(); out["stage"] = stage; out["buttons"] = (int)buttons.size();
        if (!close || !close->callbacks.count(0)) { out["error"] = "TechTree CloseButton handler absent"; return out; }
        lua_State *L = lua.state; int base = lua_gettop(L);
        lua_newtable(L); int found = lua_gettop(L);
        std::set<const void *> seen; std::vector<std::pair<int, int> > work;  // (stack index of a function, depth)
        lua_rawgeti(L, LUA_REGISTRYINDEX, close->callbacks[0]); work.push_back(std::make_pair(lua_gettop(L), 0));
        for (size_t w = 0; w < work.size(); ++w) {
            int f = work[w].first; if (!seen.insert(lua_topointer(L, f)).second) continue;
            for (int i = 1; ; ++i) {
                const char *name = lua_getupvalue(L, f, i); if (!name) break;
                lua_getfield(L, found, name); bool known = !lua_isnil(L, -1); lua_pop(L, 1);
                if (!known) { lua_pushvalue(L, -1); lua_setfield(L, found, name); }
                if (lua_isfunction(L, -1) && !lua_iscfunction(L, -1) && work[w].second < 4) work.push_back(std::make_pair(lua_gettop(L), work[w].second + 1));
                else lua_pop(L, 1);
            }
        }
        lua_pushvalue(L, found); lua_setglobal(L, "C5uTechTreeLocals"); lua_settop(L, base);
        try {
            out["census"] = svRoot(lua,
                "local U=C5uTechTreeLocals; local P=Players[Game.GetActivePlayer()]; local T=Teams[P:GetTeam()]:GetTeamTechs()\n"
                "local function v(f) local ok,r=pcall(f); if ok then return r end return 'ERROR '..tostring(r) end\n"
                "local g=U.g_activePlayer\n"
                "local r={active_player=Game.GetActivePlayer(), tree_player_id=U.g_activePlayerID, tree_player_is_active=rawequal(g,P),\n"
                " tree_player_type=type(g), tree_player_team=g and v(function() return g:GetTeam() end), tree_player_ref=g and v(function() return g:GetID() end),\n"
                " science_enabled=U.g_scienceEnabled, gk_mode=U.gk_mode, espionage=U.g_EspionageViewMode, stealing=U.g_stealingTechTargetPlayer~=nil,\n"
                " stealing_id=U.g_stealingTechTargetPlayerID, popup_type=U.g_popupInfoType, needs_full_refresh=U.g_NeedsFullRefresh,\n"
                " free_techs=g and v(function() return g:GetNumFreeTechs() end), free_techs_active=v(function() return P:GetNumFreeTechs() end),\n"
                " current=g and v(function() return g:GetCurrentResearch() end), current_active=v(function() return P:GetCurrentResearch() end),\n"
                " locals={}, techs={}}\n"
                "for k,x in pairs(U) do if type(x)~='function' and type(x)~='table' and type(x)~='userdata' then r.locals[k]=tostring(x) end end\n"
                "local B=U.g_techButtons or {}\n"
                "for tech in GameInfo.Technologies() do local id=tech.ID; local b=B[id]\n"
                " local row={id=id, type=tech.Type, has=g and U.g_activeTeamTechs and v(function() return U.g_activeTeamTechs:HasTech(id) end),\n"
                "  has_active=v(function() return T:HasTech(id) end), can=g and v(function() return g:CanResearch(id) end),\n"
                "  can_active=v(function() return P:CanResearch(id) end), ever=g and v(function() return g:CanEverResearch(id) end),\n"
                "  ever_active=v(function() return P:CanEverResearch(id) end)}\n"
                " if b then for _,k in ipairs({'AlreadyResearched','FreeTech','CurrentlyResearching','Available','Unavailable','Locked'}) do\n"
                "  if b[k] then row[k]=v(function() return not b[k]:IsHidden() end) end end end\n"
                " r.techs[#r.techs+1]=row end\n"
                "return r");
        } catch (const std::exception &e) { out["error"] = e.what(); }
        J clickable = J::array();
        for (std::map<int, Node *>::iterator i = buttons.begin(); i != buttons.end(); ++i)
            if (i->second->callbacks.count(0)) clickable.add(i->first);
        out["clickable"] = clickable;
        // Why a clickable button is not a find() match: draw item, clip, visibility, draw status, ownership.
        std::vector<DrawItem> items; ui.collectDraw(ui.root, items, NULL, 1, false, false); J draw = J::object();
        for (size_t i = 0; i < items.size(); ++i) {
            Node *n = items[i].node; if (n->id != "TechButton" || !n->callbacks.count(0) || !buttons.count(n->void1) || buttons[n->void1] != n) continue;
            J row = J::object(); row["rect"] = n->rect.json(); row["clip"] = items[i].clip.json(); row["visible"] = n->visible();
            row["draw_status"] = n->renderObservation["draw_status"]; row["ownership"] = m2Ownership(n); row["caption"] = items[i].caption ? true : false;
            draw[J(n->void1).dump()] = row;
        }
        out["clickable_draw"] = draw;
        frame(stage + "-techtree");
        J mouse = svRoot(lua, "return {l=Mouse and Mouse.eLClick, r=Mouse and Mouse.eRClick}"); out["mouse"] = mouse;
        report["c5u_tech_census"][stage] = out; save();
        return out;
    }
    // C5q M4: the first rendered, enabled original TechTree TechButton (Void1 = tech) whose tech the player can research now;
    // its installed handler stages Network.SendResearch -> research_choice. An open TechTree is closed with its own button.
    void chooseResearch(const std::string &tag, J &steps, int notification) {
        techCensus(tag);
        try { find("techtree.xml", "TechButton", 0,0,false,false); } catch (const std::exception &) {}
        std::vector<Node *> found = ordered; J candidates = J::array(); Node *chosen = NULL;
        for (size_t i = 0; i < found.size(); ++i) {
            bool can = svRoot(lua, "return Players[Game.GetActivePlayer()]:CanResearch("+J(found[i]->void1).dump()+")").boolean();
            J c = J::object(); c["tech"] = found[i]->void1; c["can_research"] = can; c["rect"] = found[i]->rect.json(); candidates.add(c);
            if (!chosen && can) chosen = found[i];
        }
        J opened = J::array(); for (size_t i = 0; i < ui.popups.size(); ++i) opened.add(ui.popups[i].first->instance);
        J row = J::object(); row["step"] = tag; row["kind"] = "research"; row["notification"] = notification; row["candidates"] = candidates; row["popups"] = opened;
        steps.add(row); save();
        require(chosen != NULL, "C5q M4 UNANSWERABLE: no rendered, enabled, researchable TechTree TechButton (popups " + opened.dump() + ")");
        steps.a.back()["chosen"] = chosen->void1;
        click(tag+"-research", chosen, "research_choice", true);
        if (lua.providerState["m3_pending"].boolean()) { lua.providerState["m3_pending_answered"] = true; m3ContinueTurn(lua); }
        J close = query("techtree.xml", "CloseButton", 0,0,false,false);
        if (close["rendered_enabled_unoccluded_matches"].num() == 1) click(tag+"-techtree-close", find("techtree.xml","CloseButton",0,0,false,false), "", false);
    }
    // C5r M4: CP EventChoicePopupCity (BUTTONPOPUP_MODDER_8): the first rendered, enabled choice Button selects (no command),
    // then the original ConfirmButton commits it (CommitItems -> City.DoCityEventChoice -> city_event_choice).
    void chooseCityEvent(const std::string &tag, J &steps, int notification) {
        try { find("eventchoicepopupcity.xml", "Button", 0,0,false,false); } catch (const std::exception &) {}
        std::vector<Node *> found = ordered; J candidates = J::array();
        for (size_t i = 0; i < found.size(); ++i) { J c = J::object(); c["rect"] = found[i]->rect.json(); c["instance"] = found[i]->instance; candidates.add(c); }
        J opened = J::array(); for (size_t i = 0; i < ui.popups.size(); ++i) opened.add(ui.popups[i].first->instance);
        J row = J::object(); row["step"] = tag; row["kind"] = "city_event"; row["notification"] = notification; row["candidates"] = candidates; row["popups"] = opened;
        steps.add(row); save();
        require(!found.empty(), "C5r M4 UNANSWERABLE: no rendered, enabled EventChoicePopupCity choice Button (popups " + opened.dump() + ")");
        // C5x: the choice row only selects (no answer; ConfirmButton answers) -> a plain callback inside a returned choice (Q-010).
        lua.providerState["c5x_splash_close"] = true;
        try { click(tag+"-event-select", found[0], "", false); } catch (...) { lua.providerState["c5x_splash_close"] = false; throw; }
        lua.providerState["c5x_splash_close"] = false;
        click(tag+"-event-confirm", find("eventchoicepopupcity.xml","ConfirmButton",0,0,false,false), "city_event_choice", true);
        if (lua.providerState["m3_pending"].boolean()) { lua.providerState["m3_pending_answered"] = true; m3ContinueTurn(lua); }
    }
    // C5r M4: a returned research/city-event choice: the blocking notification (the player's own index) is activated in the
    // original NotificationPanel, then the chooser it opens answers.
    void answerNotification(const std::string &tag, J &steps, int blocking) {
        dismissSplashes(tag, steps);
        int notification = (int)svRoot(lua, "return Players[Game.GetActivePlayer()]:GetEndTurnBlockingNotificationIndex()").num(-1);
        require(notification >= 0, "C5r M4 UNANSWERABLE: returned blocking " + J(blocking).dump() + " without a notification index");
        click(tag+"-notification", find("notificationpanel.xml", "", notification,0,true,false), "notification_activate", false);
        if (blocking == 1) chooseResearch(tag, steps, notification); else chooseCityEvent(tag, steps, notification);
    }
    // C5x: informational splashes (CONTRACT row 83) queue at their PopupPriority since the full c7c table (C5x LA1;
    // before, PopupPriority.TechAward was nil and the queue call failed). The queue head is closed with its original
    // close button (no command), as a player would, before the next step's control is looked up.
    void dismissSplashes(const std::string &tag, J &steps) {
        static const char *xmls[] = {"techawardpopup.xml", "wonderpopup.xml", "neweraPopup.xml", "goldenagepopup.xml", "naturalwonderpopup.xml",
            "greatpersonrewardpopup.xml", "goodyhutpopup.xml", "barbariancamppopup.xml", "textpopup.xml"};
        for (int guard = 0; guard < 8 && !ui.popups.empty(); ++guard) {
            Node *head = ui.popups[0].first; std::string xml = lower(basename(head->source)); int k = 0;
            while (k < 9 && xml != lower(xmls[k])) ++k;
            if (k == 9) return;
            J row = J::object(); row["step"] = tag; row["kind"] = "splash"; row["popup"] = head->instance; steps.add(row); save();
            frame(tag + "-splash-" + J(guard).dump());
            // Inside a returned choice the close handler (UIManager:DequeuePopup, PopupProcessed) runs as a plain callback,
            // not as a choice response: it answers nothing (c04: the engine refused it as an answer-less response).
            Node *close = find(xml, k == 0 ? "ContinueButton" : "CloseButton", 0,0,false,false);
            lua.providerState["c5x_splash_close"] = true;
            try { click(tag + "-splash-close-" + J(guard).dump(), close, "", false); } catch (...) { lua.providerState["c5x_splash_close"] = false; throw; }
            lua.providerState["c5x_splash_close"] = false;
        }
    }
    // C5o M4: turns after H130 through the original controls only. Per idle state the original End Turn button
    // names the next mandatory item (ActionInfoPanel OnEndTurnLeftClicked); a presented unit is fortified.
    void m4Turns(int limit, int fortify) {
        report["m4"] = J::object(); J &m4 = report["m4"]; m4["limit"] = limit; m4["turns"] = J::array();
        m4["policy"] = "End Turn button for the next mandatory item; Fortify on a presented unit; production = first original list item";
        lua.providerState["c5o_m4"] = true;
        try {
            for (int n = 0; n < limit; ++n) {
                int start = (int)readCore(lua, "civ5core_legal_commands")["turn"].num();
                J turn = J::object(); turn["turn"] = start; turn["steps"] = J::array(); m4["turns"].add(turn);
                c5wCompact(lua); c5wMemoryMark("turn " + J(start).dump(), &lua, &ui, &renderer, &report);
                size_t calls = lua.calls.a.size();
                for (int step = 0; ; ++step) {
                    J &steps = m4["turns"].a.back()["steps"];
                    require(step < 24, "C5o M4 step bound per turn");
                    J legal = readCore(lua, "civ5core_legal_commands");
                    if (legal["turn"].num() != start && !lua.providerState["m3_pending"].boolean()) break;
                    std::string tag = "m4-T"+J((int)legal["turn"].num()).dump()+"-"+J(step).dump();
                    dismissSplashes(tag, steps);
                    if (lua.providerState["m3_pending"].boolean()) {
                        if (lua.providerState["m3_decision_kind"].str() != "mandatory_choice") {
                            // Dry run: the original leader message reaches its listeners (no command), candidates are named.
                            J row = J::object(); row["step"] = tag; row["kind"] = lua.providerState["m3_decision_kind"]; row["diplomacy"] = legal["diplomacy"];
                            row["offered"] = J::array();
                            for (size_t i = 0; i < legal["commands"].a.size(); ++i) row["offered"].add(legal["commands"][i]["request"]);
                            steps.add(row); checkpoint(tag+"-pending");
                            size_t failedBefore = lua.effects["cl8_pending_callback_failures"].a.size();
                            try { m3DispatchPending(lua); steps.a.back()["dispatch"] = "PASS"; } catch (const std::exception &e) { steps.a.back()["dispatch"] = e.what(); }
                            frame(tag+"-pending");
                            const char *xmls[] = {"discussiondialog.xml", "leaderheadroot.xml", "diplotrade.xml"};
                            J candidates = J::array();
                            for (int x = 0; x < 3; ++x) {
                                try { find(xmls[x], "", 0,0,false,false); } catch (const std::exception &) {}
                                for (size_t i = 0; i < ordered.size(); ++i) {
                                    J c = J::object(); c["context"] = xmls[x]; c["id"] = ordered[i]->id; c["text"] = ordered[i]->text; candidates.add(c);
                                }
                            }
                            steps.a.back()["candidates"] = candidates; save();
                            // Contract rows with a named control: state 12 Back (CL8 BLANK_DISCUSSION, button 0), state 4 AI offer
                            // Cancel (DoTradeScreenClosed, 0), state 28 the lowest offered button (R6 WORK_WITH_US_RESPONSE; B1's policy),
                            // C5q: state 13 BLANK_DISCUSSION_MEAN_HUMAN Button1 "Sorry" (CONTRACT R11: OnButton1 -> OnBack(true), no event).
                            int state = (int)legal["diplomacy"]["state"].num(-1);
                            const char *xml = state == 4 ? "diplotrade.xml" : "discussiondialog.xml";
                            const char *id = state == 12 ? "BackButton" : state == 4 ? "CancelButton" : state == 28 || state == 13 ? "Button1" : NULL;
                            // A refused read in another context's listener (e.g. DiploTrade's g_Deal:ClearItems for a non-trade
                            // state) is recorded with the step; the answer needs the owning dialog's listener to have completed.
                            bool owner = steps.a.back()["dispatch"].str() == "PASS";
                            if (!owner && id) {
                                owner = true; J &failures = lua.effects["cl8_pending_callback_failures"]; J mine = J::array();
                                std::string dialog = state == 4 ? "DiploTrade" : "DiscussionDialog";
                                for (size_t i = failedBefore; i < failures.a.size(); ++i) {
                                    mine.add(failures[i]);
                                    if (failures[i]["context"].str().find(dialog) != std::string::npos) owner = false;
                                }
                                steps.a.back()["dispatch_failures"] = mine;
                            }
                            if (id && legal["phase"].str() == "diplomacy" && owner) {
                                steps.a.back()["answer"] = std::string(xml) + " " + id;
                                click(tag+"-answer", find(xml, id, 0,0,false,false), "diplomacy_choice", true);
                                continueAfterAnswer(tag, steps.a.back()); continue;
                            }
                            throw std::runtime_error("C5o M4 UNANSWERABLE: returned decision " + lua.providerState["m3_decision_kind"].dump() +
                                " " + legal["diplomacy"].dump() + " offered " + steps.a.back()["offered"].dump() +
                                "; the C5d answer gate needs the offered request each original control stages (no contract row maps them)");
                        }
                        // C5s: as at R129 (C5j), the returned choice first gets the copied callbacks only, so the original
                        // NotificationPanel has built the blocking notification's button before it is clicked.
                        if (lua.providerState["c5s_choice_after_continuation"].boolean()) { lua.providerState.o.erase("c5s_choice_after_continuation"); lua.pumpCoreCallbacks(false); lua.pump(); ui.tick(ui.root, 0); lua.pump(); frame(tag+"-returned"); }
                        // C5r: a returned research (1) or city-event (26) choice opens through its blocking notification.
                        int returned = (int)lua.providerState["m3_blocking_type"].num(2);
                        if (returned == 1 || returned == 26) { answerNotification(tag, steps, returned); continue; }
                        answerProduction(tag, steps); continue;
                    }
                    lua.refreshCoreUI(); lua.pumpCoreCallbacks(true); lua.pump(); ui.tick(ui.root, 0); lua.pump();
                    J state = svRoot(lua, "local p=Players[Game.GetActivePlayer()]; local u=UI.GetHeadSelectedUnit(); return {blocking=p:GetEndTurnBlockingType(),notification=p:GetEndTurnBlockingNotificationIndex(),head=u and u:GetID() or -1,head_type=u and GameInfo.Units[u:GetUnitType()].Type or false,head_ready=u and u:IsReadyToMove() or false}");
                    state["end_turn_text"] = m3EndTurnText(lua); state["step"] = tag; steps.add(state); save();
                    int blocking = (int)state["blocking"].num(), head = (int)state["head"].num();
                    bool unitBlocking = blocking == 3 || blocking == 7 || blocking == 8;  // CvEnums: UNITS / STACKED_UNITS / UNIT_NEEDS_ORDERS
                    if (unitBlocking && head != -1 && state["head_ready"].boolean()) {
                        // Fortify; a unit without it (worker, settler) gets the original Sleep button.
                        J f = query("unitpanel.xml","UnitActionButton",fortify,0,true,false);
                        if (f["rendered_enabled_unoccluded_matches"].num() == 1)
                            click(tag+"-fortify-"+J(head).dump(), find("unitpanel.xml","UnitActionButton",fortify,0,true,false), "fortify", true);
                        else {
                            int sleep = (int)svRoot(lua, "local a; for id,v in pairs(GameInfoActions) do if v.Type=='MISSION_SLEEP' then assert(not a); a=id end end; return assert(a)").num();
                            J z = query("unitpanel.xml","UnitActionButton",sleep,0,true,false);
                            require(z["rendered_enabled_unoccluded_matches"].num() == 1, "C5o M4 UNANSWERABLE: head unit " + state["head_type"].dump() + " without an enabled Fortify or Sleep: " + f.dump() + " " + z.dump());
                            click(tag+"-sleep-"+J(head).dump(), find("unitpanel.xml","UnitActionButton",sleep,0,true,false), "sleep", true);
                        }
                    } else if (blocking == -1) {
                        click(tag+"-end-turn", find("actioninfopanel.xml","EndTurnButton",0,0,false,false), "end_turn", true);
                    } else if (unitBlocking) {
                        click(tag+"-select", find("actioninfopanel.xml","EndTurnButton",0,0,false,false), "", false);
                        require(readCore(lua,"civ5core_ui_state")["selection"]["unit"].num(-1) != -1, "C5o M4 UNANSWERABLE: End Turn selected no unit (blocking "+state["blocking"].dump()+")");
                    } else if (blocking == 2 && row60CityView(tag, steps)) {
                    } else if (blocking == 2) {  // PRODUCTION: End Turn activates the blocking notification (UI.ActivateNotification)
                        click(tag+"-activate", find("actioninfopanel.xml","EndTurnButton",0,0,false,false), "notification_activate", false);
                        chooseProduction(tag, steps, (int)state["notification"].num());
                    } else if (blocking == 1) {  // C5q RESEARCH: End Turn activates the notification; EUI TechTree answers CHOOSETECH
                        click(tag+"-activate", find("actioninfopanel.xml","EndTurnButton",0,0,false,false), "notification_activate", false);
                        chooseResearch(tag, steps, (int)state["notification"].num());
                    } else if (blocking == 26) {  // C5r EVENT_CHOICE: End Turn activates the notification; CP EventChoicePopupCity answers it
                        click(tag+"-activate", find("actioninfopanel.xml","EndTurnButton",0,0,false,false), "notification_activate", false);
                        chooseCityEvent(tag, steps, (int)state["notification"].num());
                    } else if (state["notification"].num(-1) >= 0) {  // other notification-activated blocking: record what opens, then stop
                        click(tag+"-activate", find("actioninfopanel.xml","EndTurnButton",0,0,false,false), "notification_activate", false);
                        J opened = J::array(); for (size_t i = 0; i < ui.popups.size(); ++i) opened.add(ui.popups[i].first->instance);
                        throw std::runtime_error("C5o M4 UNANSWERABLE: End Turn blocking " + state["blocking"].dump() + " (" + state["end_turn_text"].str() +
                            ") opened " + opened.dump() + "; no qualified answer path for this chooser");
                    } else throw std::runtime_error("C5o M4 UNANSWERABLE: End Turn blocking " + state["blocking"].dump() + " (" + state["end_turn_text"].str() + ")");
                }
                J &done = m4["turns"].a.back(); done["failed_callbacks"] = J::array();
                for (size_t i = calls; i < lua.calls.a.size(); ++i)
                    if (lua.calls[i]["api"].str() == "Lua.callback" && !lua.calls[i]["completed"].boolean() && done["failed_callbacks"].a.size() < 24) {
                        J f = J::object(); f["context"] = lua.calls[i]["context"]; f["line"] = lua.calls[i]["handler_line"]; f["diagnostic"] = lua.calls[i]["diagnostic"];
                        done["failed_callbacks"].add(f);
                    }
                done["end_turn"] = readCore(lua, "civ5core_legal_commands")["turn"]; save();
            }
            m4["status"] = "PASS";
        } catch (const std::exception &e) { m4["status"] = "STOPPED"; m4["stop"] = e.what(); }
        m4["turns_completed"] = (int)m4["turns"].a.size() - (m4["status"].str() == "PASS" ? 0 : 1);
        lua.providerState["c5o_m4"] = false; save();
    }
  public:
    M3Input(UI &u, LuaHost &l, Renderer &r) : ui(u), lua(l), renderer(r), report(J::object()) {}
    void run() {
        report["schema"] = "C5d-original-controls-1"; report["status"] = "RUNNING"; report["actions_completed"] = 0;
        report["decisions_completed"] = 0; report["live_refusals"] = J::array(); report["cl22_replies"] = J::array();
        report["attempts"] = J::array(); report["input_path"] = "PostMessageW(own HWND) -> shared windowInput -> UI::mouse -> original registered Lua handler";
        report["real_game_reference"] = "NOT RUN"; report["native_cross_buffer_timing"] = "NOT VERIFIED";
        try {
            ShowWindow(renderer.window, SW_SHOWNOACTIVATE);
            SetWindowTextW(renderer.window, L"C5d original controls - own client, M3 verification");
            // Posted input belongs to this HWND even while the owner uses another
            // app. Keep real focus/modifier readback; never steal desktop focus.
            require(IsWindowVisible(renderer.window), "C5d original-controls input requires the visible client window");
            report["foreground_at_start"] = GetForegroundWindow() == renderer.window;
            while (lua.providerState["m3_pending"].boolean()) {
                c5wCompact(lua);  // C5w: between decisions no driver window is open
                int index = (int)report["decisions_completed"].num();
                J legal = readCore(lua, "civ5core_legal_commands");
                // C5i/CL14: after both answers the continuation returns at T129 human_active with the
                // mandatory production choice pending; that is R129, handled by the original notification.
                if (index == 2 && legal["turn"].num() == 129 && legal["phase"].str() == "human_active") {
                    report["r129_pending_decision"] = lua.providerState["m3_pending"]; break;
                }
                const int speakers[] = {9,16}, states[] = {12,4};
                require(index < 2 && legal["turn"].num() == 128 && legal["diplomacy"]["from"].num() == speakers[index] &&
                        legal["diplomacy"]["state"].num() == states[index], "C5d unexpected decision: "+legal["diplomacy"].dump());
                std::string phase = "T128-leader-"+J(index+1).dump(); checkpoint(phase);
                try { m3DispatchPending(lua); }
                catch (...) { frame(phase+"-failed"); throw; }
                frame(phase);
                if (index == 0) {
                    J live = readCore(lua, "civ5core_legal_commands"), stale = m3PendingStamp(live, lua.coreHandle), speaker = stale;
                    stale["next_sequence"] = live["next_sequence"].num()-1; speaker["speaker"] = 16;
                    refusal("stale", stale, offered(live)); refusal("wrong_speaker", speaker, offered(live));
                }
                click(phase+"-answer", find(index == 0 ? "discussiondialog.xml" : "diplotrade.xml",
                    index == 0 ? "BackButton" : "CancelButton",0,0,false,false), "diplomacy_choice", false);
                report["decisions_completed"] = index+1; save();
                if (index == 0) {
                    // The answered France decision is still the suspended boundary: resend its own request.
                    refusal("duplicate", J(), lua.providerState["last_command_request"].str());
                }
                J step = J::object(); continueAfterAnswer(phase, step);
                if (step.has("reply")) report["cl22_replies"].add(step["reply"]);
            }
            bool choice = lua.providerState["m3_pending"].boolean() && lua.providerState["m3_decision_kind"].str() == "mandatory_choice";
            report["r129_decision_kind"] = lua.providerState["m3_decision_kind"];
            // C5j: the returned mandatory choice keeps the T128 operation open; deliver the copied
            // callbacks only (no raw input/notification update/HUD refresh outside the response).
            lua.providerState.o.erase("c5s_choice_after_continuation");  // R129 gets its delivery here
            if (choice) { lua.pumpCoreCallbacks(false); lua.pump(); ui.tick(ui.root, 0); lua.pump(); }
            else { lua.refreshCoreUI(); lua.pumpCoreCallbacks(true); lua.pump(); }
            J leftover = J::object();
            leftover["leader_root_visible"] = ui.leaderRoot ? J(ui.leaderRoot->visible()) : J();
            leftover["popups"] = J::array(); for (size_t i = 0; i < ui.popups.size(); ++i) leftover["popups"].add(ui.popups[i].first->instance);
            leftover["leaving_leader_deliveries"] = lua.effects["c5h_leaving_leader"];
            report["leftover_leader"] = leftover; save();
            J initial = checkpoint("R129"); frame("R129");
            if (choice && ui.leaderRoot && ui.leaderRoot->visible()) { escape("R129 leftover LeaderHeadRoot"); frame("R129-after-escape"); }
            else if (choice) {
                // C5k: with the leave completed the focused original handler is InGame's (Escape queues GameMenu,
                // InGame.lua:85-86); GameMenu's own handler closes it (GameMenu.lua:450). Nothing may be submitted.
                escape("R129 HUD (InGame.lua:86 GameMenu)"); frame("R129-after-escape");
                if (!ui.popups.empty() && basename(ui.popups[0].first->source) == "gamemenu.xml") {
                    escape("R129 GameMenu (GameMenu.lua:450 OnReturn)"); frame("R129-after-escape-2");
                }
                require(ui.popups.empty() || basename(ui.popups[0].first->source) != "gamemenu.xml", "C5k Escape left GameMenu open");
            }
            require(initial["legal"]["turn"].num() == 129 && initial["legal"]["phase"].str() == "human_active", "C5b R129 checkpoint");
            const int rome = 1174;
            J ids = svRoot(lua, "return {library=GameInfo.Buildings.BUILDING_LIBRARY.ID,production_type=NotificationTypes.NOTIFICATION_PRODUCTION}");
            report["choice_ids"] = ids; save();
            int notification = -1;
            for (size_t i = 0; i < initial["ui"]["native"]["notifications"].a.size(); ++i) {
                const J &n = initial["ui"]["native"]["notifications"][i];
                if (n["type"].dump() == ids["production_type"].dump() && n["dismissed"].num(-1) == 0) {
                    require(notification == -1, "C5b ambiguous production notification"); notification = (int)n["id"].num(-1);
                }
            }
            require(notification >= 0, "C5b native production notification missing");
            report["production_notification"] = notification; save();
            {   // C5k dry run of every later original control (no input posted; C5B-CONTROL candidates named).
                J dry = J::object(), fortify;
                try { fortify = svRoot(lua, "local a; for id,v in pairs(GameInfoActions) do if v.Type=='MISSION_FORTIFY' then assert(not a); a=id end end; return assert(a)"); }
                catch (const std::exception &e) { dry["fortify_action_error"] = e.what(); }
                dry["fortify_action"] = fortify;
                dry["production_notification"] = query("notificationpanel.xml", "", notification,0,true,false);
                dry["library"] = query("cityview.xml", "Button",1,(int)ids["library"].num(),true,true);
                dry["unit_cycle"] = query("unitpanel.xml","CycleLeft",0,0,false,false);
                if (fortify.type == J::Number) dry["fortify"] = query("unitpanel.xml","UnitActionButton",(int)fortify.num(),0,true,false);
                dry["end_turn"] = query("actioninfopanel.xml","EndTurnButton",0,0,false,false);
                dry["gameplay_set_active_player_listeners"] = listeners("Events.GameplaySetActivePlayer");
                dry["gameplay_set_active_player_deliveries"] = lua.effects["c5k_active_player"];
                dry["random_vc_popup"] = J::array();
                for (auto c = lua.contexts.begin(); c != lua.contexts.end(); ++c) if (basename(c->first->source) == "randomvcpopup.xml") {
                    J row = J::object(); row["instance"] = c->first->instance; row["visible"] = c->first->visible(); row["hidden"] = c->first->hidden;
                    dry["random_vc_popup"].add(row);
                }
                report["r129_control_dry_run"] = dry; save();
            }
            click("production-notification", find("notificationpanel.xml", "", notification,0,true,false), "notification_activate", false);
            {   // C5k: the original CityView popup handler's UI.DoSelectCityAtPlot is the core's city_select reply;
                // the UI-state selection is recorded beside it (it may lag inside the returned choice).
                J selected = J::object(); selected["ui_state_city"] = readCore(lua,"civ5core_ui_state")["selection"]["city"];
                std::string journal = lua.providerState["m3_output"].str()+"/core_requests.jsonl"; requireOutputPath(journal);
                Bytes bytes = readFile(journal); std::istringstream lines(std::string(bytes.begin(), bytes.end())); std::string line; bool replied = false;
                while (std::getline(lines, line)) {
                    if (line.find(" city_select ") == std::string::npos) continue;
                    J entry = parseJson(line);
                    if (entry["reply"]["status"].str() == "ok" && entry["reply"]["native_result"]["city"].num(-1) == rome) { replied = true; selected["city_select"] = entry; }
                }
                report["production_city_selection"] = selected; save();
                require(replied || selected["ui_state_city"].num(-1) == rome, "C5b production notification did not select the recorded Rome city");
            }
            click("library", find("cityview.xml", "Button",1,(int)ids["library"].num(),true,true), "production_push", true);
            {   // C5k: handleBuildOrder's default branch passes (Alt, Shift, not Ctrl) of the click's actual key
                // state; CONTRACT bits 1=Alt, 2=Shift, 4=third boolean. The command's flags must equal it.
                J &row = report["attempts"].a.back(); const J &keys = lua.providerState["native_ui"];
                int expected = (keys["alt"].boolean() ? 1 : 0) | (keys["shift"].boolean() ? 2 : 0) | (keys["ctrl"].boolean() ? 0 : 4);
                std::istringstream words(row["commands"][0]["request"].str()); std::vector<std::string> tokens; std::string word;
                while (words >> word) tokens.push_back(word);
                size_t at = std::find(tokens.begin(), tokens.end(), "production_push") - tokens.begin();
                require(at + 2 < tokens.size(), "C5k production_push request shape");
                J answer = J::object(); answer["key_state"] = keys; answer["original_flags"] = expected;
                answer["command_order"] = tokens[at+1]; answer["command_flags"] = tokens[at+2]; answer["request"] = row["commands"][0]["request"];
                answer["equal"] = tokens[at+2] == J(expected).dump() && tokens[at+1] == "1";
                report["production_answer"] = answer; save();
                require(answer["equal"].boolean(), "C5k production_push flags differ from the original handleBuildOrder: " + answer.dump());
            }
            if (lua.providerState["m3_pending"].boolean()) {
                // The answered choice resumes the suspended operation through the same fiber.
                lua.providerState["m3_pending_answered"] = true; m3ContinueTurn(lua);
                report["r129_continuation"] = lua.effects["cl8_continuations"].a.back(); save();
            }
            require(!lua.providerState["m3_pending"].boolean(), "C5j R129 continuation returned another decision");
            lua.refreshCoreUI(); lua.pumpCoreCallbacks(true); lua.pump(); ui.tick(ui.root, 0); lua.pump();
            J idle = checkpoint("T129-idle"); frame("T129-idle");
            require(idle["legal"]["turn"].num() == 129 && idle["legal"]["phase"].str() == "human_active", "C5j T129 idle checkpoint");
            J census = svRoot(lua, "local p=Players[Game.GetActivePlayer()]; local c=assert(p:GetCapitalCity()); local us={}; for u in p:Units() do us[#us+1]={id=u:GetID(),owner=u:GetOwner(),x=u:GetX(),y=u:GetY(),type=GameInfo.Units[u:GetUnitType()].Type} end; local a; for id,v in pairs(GameInfoActions) do if v.Type=='MISSION_FORTIFY' then assert(not a); a=id end end; return {capital=c:GetID(),capital_name=c:GetName(),capital_x=c:GetX(),capital_y=c:GetY(),units=us,fortify=assert(a)}");
            report["native_census"] = census; report["t129_idle_dry_run"] = idleDry((int)census["fortify"].num()); save();
            require(census["capital"].num() == rome, "C5b CL0/CL5 Rome binding changed");
            const int units[] = {1002,1003,1758};
            const char *types[] = {"UNIT_WARRIOR", "UNIT_SHOSHONE_PATHFINDER", "UNIT_WARRIOR"};
            for (int i = 0; i < 3; ++i) {
                bool bound = false;
                for (size_t u = 0; u < census["units"].a.size(); ++u)
                    if (census["units"][u]["id"].num() == units[i] && census["units"][u]["type"].str() == types[i] &&
                        census["units"][u]["owner"].num() == initial["legal"]["player"].num()) bound = true;
                require(bound, "C5b recorded owned unit absent");
            }
            // C5n: fortify each canonical unit when the original selection (automatic cycle, then CycleLeft) presents it.
            std::set<int> remaining(units, units+3); size_t cycles = 0;
            while (!remaining.empty()) {
                int head = (int)readCore(lua,"civ5core_ui_state")["selection"]["unit"].num(-1);
                if (remaining.count(head)) {
                    click("fortify-"+J(head).dump(), find("unitpanel.xml","UnitActionButton",(int)census["fortify"].num(),0,true,false), "fortify", true);
                    remaining.erase(head); report["after_fortify_"+J(head).dump()] = idleDry((int)census["fortify"].num()); save(); continue;
                }
                require(cycles++ < census["units"].a.size()+1, "C5b canonical unit unavailable through original cycle controls");
                // CL18: with AutoUnitCycle 0 nothing is head-selected at T129 idle; the original first selection is the
                // End Turn button (blocking UNITS -> Actions.SelectUnit(GetFirstReadyUnit())), which submits nothing.
                if (head == -1) click("select-first-"+J((int)cycles).dump(), find("actioninfopanel.xml","EndTurnButton",0,0,false,false), "", false);
                else click("cycle-"+J((int)cycles).dump(), find("unitpanel.xml","CycleLeft",0,0,false,false), "unit_cycle", false);
            }
            lua.providerState["c5j_end_turn_boundary"] = true;
            click("end-turn", find("actioninfopanel.xml","EndTurnButton",0,0,false,false), "end_turn", true);
            J final = checkpoint("H130"); require(final["legal"]["turn"].num() == 130, "C5b H130 checkpoint"); frame("H130");
            report["turn_execution"] = "PASS";
            const char *panels[] = {"actioninfopanel.xml","notificationpanel.xml","unitpanel.xml","cityview.xml","toppanel.xml"};
            report["path_failures"] = J::array();
            for (auto context = lua.contexts.begin(); context != lua.contexts.end(); ++context) {
                Node *n = context->first; bool required = false;
                for (int i = 0; i < 5; ++i) required |= basename(n->source) == panels[i];
                if (!required) continue;
                if (n->luaFailed) report["path_failures"].add(n->instance+": original chunk failed");
                for (size_t i = 0; i < lua.calls.a.size(); ++i)
                    if (lua.calls[i]["api"].str() == "Lua.callback" && lua.calls[i]["context"].str() == n->instance &&
                        !lua.calls[i]["completed"].boolean()) report["path_failures"].add(lua.calls[i]);
            }
            const char *m4 = getenv("CIV5_C5O_M4_TURNS");
            c5wCompact(lua);
            if (m4 && atoi(m4) > 0) m4Turns(atoi(m4), (int)census["fortify"].num());
            require(report["path_failures"].a.empty(), "C5b M3-path original HUD context/callback failures remain");
            report["status"] = "PASS";
        } catch (const std::exception &e) { report["status"] = "BLOCKED"; report["reason"] = e.what(); }
        report["commands"] = lua.effects["cl5_commands"]; report["remaining_actions"] = 5-report["actions_completed"].num();
        report["pending_dispatch"] = lua.effects["cl8_pending_dispatch"]; report["pending_messages"] = lua.effects["cl8_pending_messages"];
        report["pending_callback_failures"] = lua.effects["cl8_pending_callback_failures"];
        for (auto frame = lua.effects["cl8_ai_frames"].o.begin(); frame != lua.effects["cl8_ai_frames"].o.end(); ++frame)
            report["frames"][frame->first] = frame->second;
        report["ai_update_failures"] = lua.effects["cl8_ai_update_failures"];
        report["continuations"] = lua.effects["cl8_continuations"]; report["response_refusals"] = lua.effects["cl8_response_refusals"];
        lua.effects["m3_status"] = report["status"]; save();
    }
};
void m3Interact(UI &ui, LuaHost &lua, Renderer &renderer) { M3Input(ui,lua,renderer).run(); }
}
