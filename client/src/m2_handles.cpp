#include "play3d.h"
#include "lua_host.h"
#include "m2_surface.h"
#include "c6_world.h"
#include <float.h>
namespace c3 {
void stackAttachment(Node *node);
static float number(lua_State *L, int at) {
    double value = luaL_checknumber(L, at); require(_finite(value), "finite geometry required"); return (float)value;
}
static Vec vector(lua_State *L, int at) {
    luaL_checktype(L, at, LUA_TTABLE); lua_getfield(L, at, "x"); float x = number(L, -1); lua_pop(L, 1);
    lua_getfield(L, at, "y"); float y = number(L, -1); lua_pop(L, 1); return Vec(x, y);
}
void UI::setControlOffset(Node *n, Vec value) {
    n->offset = Vec(floor((float)value.x), floor((float)value.y)); layout(n);
}
void UI::setControlSize(Node *n, Vec value) {
    n->size = Vec((float)value.x, (float)value.y);
    if (n->type == "ScrollPanel") calculateScroll(n);
    if (n->type == "Slider") setValue(n, n->value);
    layout(n);
}
Node *UI::textControl(Node *n) {
    require(n->type == "Button" || n->type == "GridButton", "caption receiver required");
    if (!n->caption) {
        Xml label; label.attr["Font"] = n->font; label.attr["FontStyle"] = n->fontStyle;
        label.attr["Anchor"] = "C,C"; label.attr["Offset"] = J(n->textOffset.x).dump() + "," + J(n->textOffset.y).dump();
        n->caption = embedded(n, label, "Label");
        for (int i = 0; i < 4; ++i) n->caption->palette[i] = n->palette[i];
        if (n->assigned) setText(n->caption, n->text); else { n->caption->text.clear(); n->caption->assigned = true; calculate(n->caption); }
    }
    return n->caption;
}
static void *cdata(lua_State *L, int at) {
    if (!lua_istable(L, at)) return NULL;
    lua_getfield(L, at, "CData"); void *data = lua_touserdata(L, -1); lua_pop(L, 1); return data;
}
int LuaHost::nativeHandleCall(lua_State *L, Node *, const std::string &name) {
    if (!nativeEnabled()) return -1;
    if (name == "ControlHandle.__eq") {
        void *left = cdata(L, 1), *right = cdata(L, 2);
        lua_pushboolean(L, left || right ? left == right : lua_rawequal(L, 1, 2)); return 1;
    }
    if (name == "IsNull") {
        if (lua_gettop(L) != 1) { ui.issue(name, "one actual argument required"); return 0; }
        lua_pushboolean(L, lua_istable(L, 1) && cdata(L, 1) == NULL); return 1;
    }
    if (name == "LookUpControl") {
        const char *value = lua_tostring(L, 1); std::string path = value ? value : "";
        size_t first = path.find_first_not_of('/'); if (first == std::string::npos) return 0;
        size_t slash = path.find('/', first); std::string root = path.substr(first, slash == std::string::npos ? slash : slash - first);
        require(root.size() <= 255, "MEASURE-C4G-HANDLES: context segment length");
        Node *roots[] = {ui.root, ui.tooltipContext, ui.leaderRoot};
        for (int i = 0; i < 3; ++i) if (roots[i] && lower(roots[i]->id.empty() ? roots[i]->instance : roots[i]->id) == lower(root)) {
            Node *found = slash == std::string::npos ? roots[i] : ui.lookup(roots[i], path.substr(slash + 1));
            if (found && found->alive) { control(L, found); return 1; } return 0;
        }
        return 0;
    }
    return -1;
}
static void disabled(UI &ui, Node *n, bool value) {
    if (n->type == "PullDown" && n->displayButton) disabled(ui, n->displayButton, value);
    bool changed = n->disabled != value; n->disabled = value;
    if (value && n->hover) { n->hover = false; n->armed = false; n->trackingRight = n->trackingMiddle = false; }
    if (changed && n->type == "Slider") n->renderObservation["pointer_reevaluation_requested"] = true;
}
void c6RefreshAnchor(LuaHost &host,Node *n,const J &camera) {
    const J position=n->worldAnchor["world_position"],ownHeight=n->worldAnchor["play3d_height"];
    const J &copies=camera["copy_translations"];
    require(camera["render_in_world"].type==J::Bool,"C6 explicit anchor render branch required");
    J candidates=J::array();
    for(size_t i=0;i<copies.a.size();++i) {
        require(copies[i].a.size()==3,"C6 supplied anchor copy translation");J translated=J::array();
        for(int c=0;c<3;++c) translated.add(position[c].num()+copies[i][c].num());
        candidates.add(c6Project(translated,camera["view"],camera["projection"],camera["viewport"]));
    }
    J projected=c6Anchor(candidates,camera["viewport"],camera["extents"]);projected["visited_screen_positions"]=candidates;
    projected["render_in_world"]=camera["render_in_world"];projected["render_position"]=n->worldAnchor["render_position"];
    if(n->owner && basename(n->owner->source)=="yieldiconmanager.xml" && flag(n->xml.get("Scaling")) &&
       camera["scaled_anchor_pixels_per_ui_unit"].type==J::Number)
        projected["layout_scale"]=camera["scaled_anchor_pixels_per_ui_unit"].num()/host.ui.scale;
    if(camera["render_in_world"].boolean() && !projected["culled"].boolean()) {
        projected["render_position"]=J::array();int copy=(int)projected["last_visible"].num();
        for(int c=0;c<3;++c) projected["render_position"].add(position[c].num()+copies[copy][c].num());
    }
    n->renderObservation["anchor_projection"]=projected;
    n->worldAnchor=projected;n->worldAnchor["qualified"]=true;n->worldAnchor["world_position"]=position;
    if(ownHeight.type==J::Number) n->worldAnchor["play3d_height"]=ownHeight;
    n->worldAnchor["camera_generation"]=camera["generation"].num();
    n->renderObservation["projected_position"]=projected["screen_position"];
    host.ui.setControlOffset(n,Vec(projected["screen_position"][0].num(),projected["screen_position"][1].num()));
}
void c6RefreshAnchors(LuaHost &host,Node *n,const J &camera,unsigned generation) {
    if(!n || !n->alive) return;
    if(n->type=="WorldAnchor" && n->worldAnchor["qualified"].boolean() && n->worldAnchor.has("camera_generation") &&
        n->worldAnchor["camera_generation"].num()!=generation) c6RefreshAnchor(host,n,camera);
    for(size_t i=0;i<n->children.size();++i) c6RefreshAnchors(host,n->children[i],camera,generation);
    for(size_t i=0;i<n->chrome.size();++i) c6RefreshAnchors(host,n->chrome[i],camera,generation);
}
int nativeControlCall(LuaHost &host, lua_State *L, Node *n, const std::string &method) {
    UI &ui = host.ui;
    if (method == "SetWorldPosition" || method == "SetWorldPositionVal" || method == "SetHexPosition") {
        n->worldAnchor["qualified"]=false;
        J position = J::array();
        if (method == "SetHexPosition") {
            J key = numbers((int)lua_tointeger(L, 2), (int)lua_tointeger(L, 3));
            position = host.providerState["world_anchor_conversions"][key.dump()];
            if (position.type==J::Null && host.providerState.has("world_basis")) {
                position=play3dWorldTuple(host,c6Cube((int)key[0].num(),(int)key[1].num()));
                if(position.type==J::Null && !host.providerState["play3d"].boolean()) position=c6MeasuredWorldTuple(host,c6Cube((int)key[0].num(),(int)key[1].num()),L,n);
                if(position.type!=J::Null) { n->worldAnchor.o.erase("unresolved_z");n->renderObservation.o.erase("unresolved_z"); }
                if(position.type==J::Null) position=c6WorldTuple(host.providerState["world_basis"],c6Cube((int)key[0].num(),(int)key[1].num()),host.providerState["world_terrain"]);
                position.a.resize(3);
            }
            require(position.a.size() == 3, "CL-C4G-WORLD-C6: anchor grid-to-world conversion unavailable");
        } else {
            const char *keys[] = {"x", "y", "z"}; if (method == "SetWorldPosition") luaL_checktype(L, 2, LUA_TTABLE);
            for (int i = 0; i < 3; ++i) {
                if (method == "SetWorldPosition") { lua_getfield(L, 2, keys[i]); position.add((float)lua_tonumber(L, -1)); lua_pop(L, 1); }
                else position.add((float)lua_tonumber(L, i + 2));
            }
        }
        // Decision 130: an unresolved Z (null from the provider, NaN through Lua) is never a number;
        // the anchor keeps its XY, is not projected and renders nothing.
        bool unresolved = false;
        for (size_t i = 0; i < position.a.size(); ++i) if (position[i].type == J::Null || position[i].num() != position[i].num()) { position[i] = J(); unresolved = true; }
        if (unresolved) {
            Node *owner = n; while (owner && !host.contexts.count(owner)) owner = owner->parent;
            host.unresolvedZ(L, owner, method, "consumed");
            n->renderObservation["world_position"] = position; n->renderObservation["unresolved_z"] = true;
            n->worldAnchor = J::object(); n->worldAnchor["qualified"] = false; n->worldAnchor["unresolved_z"] = true; n->worldAnchor["world_position"] = position;
            return 0;
        }
        n->renderObservation["world_position"] = position;
        n->worldAnchor["world_position"] = position;
        if(play3d() && host.providerState["play3d"].boolean()) play3d()->rememberAnchor(n);
        n->renderObservation["projection_requested"] = method != "SetHexPosition";
        if (method != "SetHexPosition") {
            J projection = host.providerState["world_anchor_projections"][position.dump()];
            if (projection.type==J::Null && host.providerState["loaded_state"]["render_mode"].num()==2 && host.providerState.has("world_anchor_projection")) {
                J projected=c6StrategicAnchor(position,host.providerState["world_anchor_projection"]);
                n->renderObservation["anchor_projection"]=projected;projection=projected["screen_position"];
                J ownHeight=n->worldAnchor["play3d_height"];
                n->worldAnchor=projected;n->worldAnchor["qualified"]=true;n->worldAnchor["world_position"]=position;
                if(ownHeight.type==J::Number) n->worldAnchor["play3d_height"]=ownHeight;
                n->worldAnchor["render_in_world"]=host.providerState["world_anchor_projection"]["render_in_world"].boolean();
            }
            if (projection.type==J::Null && host.providerState["loaded_state"]["render_mode"].num()==1 && host.providerState.has("world_anchor_3d_projection")) {
                c6RefreshAnchor(host,n,host.providerState["world_anchor_3d_projection"]);
                projection=n->worldAnchor["screen_position"];
            }
            require(projection.a.size() == 2, "CL-C4G-WORLD-C6: world anchor stored; projection/visibility provider unavailable");
            n->renderObservation["projected_position"] = projection; ui.setControlOffset(n, Vec(projection[0].num(), projection[1].num()));
        }
        return 0;
    }
    if (method == "GetTextButton") { require(n->caption && n->caption->type == "TextButton", "existing CheckBox text button required"); host.control(L, n->caption); return 1; }
    if (method == "GetTextControl") { host.control(L, ui.textControl(n)); return 1; }
    if (method == "GetText" && n->button() && n->caption) { lua_pushlstring(L, n->caption->text.data(), n->caption->text.size()); return 1; }
    if (method == "ReleaseChild") {
        Node *child = luaControl(L, 2); require(child != NULL, "ReleaseChild requires native handle");
        auto found = std::find(n->children.begin(), n->children.end(), child);
        if (found != n->children.end()) {
            if (child->ownedByParent) ui.destroy(child);
            n->children.erase(found); ui.retired.push_back(child);
        }
        return 0;
    }
    if (method == "ChangeParent") {
        Node *parent = luaControl(L, 2); if (!parent) return 0;
        require(parent->alive && n->alive, "stale ChangeParent handle");
        for (Node *p = parent; p; p = p->parent) require(p != n, "ChangeParent cycle rejected");
        if (n->parent) { auto &children = n->parent->children; auto found = std::find(children.begin(), children.end(), n); require(found != children.end(), "MEASURE-C4G-HANDLES: chrome reparent"); children.erase(found); }
        parent->children.push_back(n); n->parent = parent; n->owner = parent->isContext() ? parent : parent->owner; stackAttachment(n); return 0;
    }
    if (method == "SetSize" || method == "SetSizeVal" || method == "SetSizeX" || method == "SetSizeY" || method == "Resize") {
        Vec size = n->size;
        if (method == "SetSize") size = vector(L, 2);
        else if (method == "SetSizeVal") size = Vec(number(L, 2), number(L, 3));
        else if (method == "Resize") size = Vec((int)lua_tointeger(L, 2), (int)lua_tointeger(L, 3));
        else if (method == "SetSizeX") size.x = number(L, 2); else size.y = number(L, 2);
        ui.setControlSize(n, size); if (method == "Resize") ui.normalizeTexture(n); return 0;
    }
    if (method == "SetOffset" || method == "SetOffsetVal" || method == "SetOffsetX" || method == "SetOffsetY") {
        Vec offset = n->offset;
        if (method == "SetOffset") offset = vector(L, 2);
        else if (method == "SetOffsetVal") offset = Vec(number(L, 2), number(L, 3));
        else if (method == "SetOffsetX") offset.x = number(L, 2); else offset.y = number(L, 2);
        ui.setControlOffset(n, offset); return 0;
    }
    if (method == "GetOffsetX") { lua_pushnumber(L, (float)n->offset.x); return 1; }
    if (method == "GetNumChildren") { lua_pushinteger(L, (int)n->children.size()); return 1; }
    if (method == "SetModal" || method == "EnableToolTip" || method == "SetConsumeMouseOver" || method == "SetConsumeMouseButton" || method == "SetConsumeMouseWheel" || method == "SetNoClip") {
        bool value = lua_toboolean(L, 2) != 0;
        if (method == "SetModal") n->modal = value; else if (method == "EnableToolTip") n->toolTipEligible = value;
        else if (method == "SetConsumeMouseOver") n->consumeOver = value; else if (method == "SetConsumeMouseButton") n->consumeButton = value;
        else if (method == "SetConsumeMouseWheel") n->consumeWheel = value; else n->noClip = value; return 0;
    }
    if (method == "IsModal" || method == "IsToolTipEnabled" || method == "HasMouseOver" || method == "GetConsumeMouseOver" || method == "GetConsumeMouseButton" || method == "GetConsumeMouseWheel") {
        bool value = method == "IsModal" ? n->modal : method == "IsToolTipEnabled" ? n->toolTipEligible : method == "HasMouseOver" ? n->hover :
            method == "GetConsumeMouseOver" ? n->consumeOver : method == "GetConsumeMouseButton" ? n->consumeButton : n->consumeWheel;
        lua_pushboolean(L, value); return 1;
    }
    if (method == "SetDisabled") { disabled(ui, n, lua_toboolean(L, 2) != 0); return 0; }
    if (method == "SetAnchor") {
        std::vector<std::string> parts = tokens(luaL_checkstring(L, 2)); char x = parts.empty() || parts[0].empty() ? 'L' : (char)toupper(parts[0][0]);
        char y = parts.size() < 2 || parts[1].empty() ? 'T' : (char)toupper(parts[1][0]);
        n->anchorX = x == 'C' || x == 'R' ? x : 'L'; n->anchorY = y == 'C' || y == 'B' ? y : 'T'; return 0;
    }
    if (method == "GetVoid1" || method == "GetVoid2") { lua_pushinteger(L, method == "GetVoid1" ? n->void1 : n->void2); return 1; }
    if (method == "SetVoid1" || method == "SetVoid2" || method == "SetVoids") {
        if (method != "SetVoid2") n->void1 = (int)lua_tointeger(L, 2);
        if (method != "SetVoid1") n->void2 = (int)lua_tointeger(L, method == "SetVoids" ? 3 : 2); return 0;
    }
    if (method == "ClearCallback") {
        int slot = (int)lua_tonumber(L, 2); if (slot < 0) { ui.issue(method, "negative callback slot diagnostic", n); return 0; }
        require(slot <= 6, "MEASURE-C4G-HANDLES: callback slot outside qualified range");
        if (n->callbacks.count(slot)) { luaL_unref(L, LUA_REGISTRYINDEX, n->callbacks[slot]); n->callbacks.erase(slot); } return 0;
    }
    if (method == "IsTrackingLeftMouseButton" || method == "IsTrackingRightMouseButton" || method == "IsTrackingMiddleMouseButton") {
        lua_pushboolean(L, method == "IsTrackingLeftMouseButton" ? n->armed : method == "IsTrackingRightMouseButton" ? n->trackingRight : n->trackingMiddle); return 1;
    }
    if (method == "CallParentShowHideHandler") {
        Node *parent = n->parent; while (parent && !parent->isContext()) parent = parent->parent;
        if (parent && parent->handlers.count("show")) { J args = J::array(); args.add(lua_toboolean(L, 2) != 0); args.add(false); host.invoke(parent, parent->handlers["show"], args); } return 0;
    }
    if (method == "SortChildren") {
        luaL_checktype(L, 2, LUA_TFUNCTION); bool failed = false;
        std::vector<Node *> original = n->children;
        std::sort(n->children.begin(), n->children.end(), [&](Node *left, Node *right) {
            if (failed) return false;
            lua_pushvalue(L, 2); host.control(L, left); host.control(L, right);
            int rc = lua_pcall(L, 2, 1, 0); bool less = !rc && lua_toboolean(L, -1);
            if (rc) { failed = true; ui.issue("SortChildren", lua_tostring(L, -1) ? lua_tostring(L, -1) : "comparator error", n); }
            lua_pop(L, 1); return less;
        });
        if (failed) n->children = original; return 0;
    }
    if (method == "ClearString" || method == "SetString" || (method == "SetText" && n->type == "Label")) {
        const char *text = method == "ClearString" ? "" : lua_tostring(L, 2); ui.setText(n, text ? text : "");
        if (method == "ClearString") { n->xml.attr["CursorPosition"] = n->xml.attr["SelectionPosition"] = "0"; if (n->caption) n->caption->offset = Vec(); } return 0;
    }
    if (method == "TakeFocus") {
        if (ui.focus && ui.focus != n) { ui.focus->focused = false; ui.focus->xml.attr["SelectionPosition"] = "0"; }
        ui.focus = n; n->focused = true;
        if (flag(n->xml.get("EditMode"))) { n->editSnapshot = n->text; n->xml.attr["SelectionPosition"] = "0"; n->xml.attr["CursorPosition"] = J((int)codepoints(n->text).size()).dump(); }
        host.providerState["text_input_enabled"] = true; return 0;
    }
    if (method == "HasFocus") { lua_pushboolean(L, ui.focus == n); return 1; }
    if (method == "SetTruncateWidth") {
        int width = (int)lua_tointeger(L, 2); require(width >= 0 && width <= 32767, "MEASURE-C4G-HANDLES: truncate width bound");
        n->truncate = width; n->wrap = -1; ui.calculate(n); return 0;
    }
    if (method == "SetFontByName") {
        std::string font = luaL_checkstring(L, 2); try { ui.vfs.font(font); } catch (const std::exception &) { return 0; }
        n->font = font; ui.calculate(n); return 0;
    }
    if (method == "SetTextureHandle") {
        double value = lua_tonumber(L, 2); if (value < 0) { ui.issue(method, "negative texture handle diagnostic", n); return 0; }
        require(_finite(value) && value == floor(value), "MEASURE-C4G-HANDLES: opaque texture handle bound");
        n->texture.clear(); n->externalTextureHandle = value; n->textureOffset = n->normalizedOrigin = Vec(); n->normalizedExtent = Vec(1, 1); return 0;
    }
    if (method == "SetTextureOffset" || method == "SetTextureOffsetVal") {
        n->textureOffset = method == "SetTextureOffset" ? vector(L, 2) : Vec(number(L, 2), number(L, 3));
        n->grid.attr["TextureOffset"] = J(n->textureOffset.x).dump() + "," + J(n->textureOffset.y).dump(); ui.normalizeTexture(n); return 0;
    }
    if (method == "SetMask") {
        std::string mask = luaL_checkstring(L, 2); try { ui.vfs.texture(mask); } catch (const std::exception &) { lua_pushboolean(L, 0); return 1; }
        n->mask = mask; lua_pushboolean(L, 1); return 1;
    }
    if (n->type == "Line" && (method == "SetStartVal" || method == "SetEndVal" || method == "SetWidth")) {
        if (method == "SetWidth") n->lineWidth = number(L, 2);
        else { Vec point(number(L, 2), number(L, 3)); if (method == "SetStartVal") n->lineStart = point; else n->lineEnd = point; }
        n->size = Vec(n->lineEnd.x - n->lineStart.x, n->lineEnd.y - n->lineStart.y); n->renderObservation["line_geometry_dirty"] = true; return 0;
    }
    if (method == "GetRatio") { require(n->scrollRatioKnown, "MEASURE-C4G-HANDLES: no established scroll ratio"); lua_pushnumber(L, n->scrollRatio); return 1; }
    return -1;
}
}
