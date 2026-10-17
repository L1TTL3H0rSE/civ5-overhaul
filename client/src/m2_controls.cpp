#include "lua_host.h"
#include <float.h>
namespace c3 {
void stackAttachment(Node *node);
int animationControl(LuaHost &host, lua_State *L, Node *node, const std::string &method);
int nativeControlCall(LuaHost &host, lua_State *L, Node *node, const std::string &method);
static float component(lua_State *L, int at) {
    double value = luaL_checknumber(L, at); require(_finite(value), "finite control component required"); return (float)value;
}
static Color vectorColor(lua_State *L, int at) {
    require(lua_istable(L, at), "Civ5 color vector required");
    const char *keys[] = {"x", "y", "z", "w"}; float values[4];
    for (int i = 0; i < 4; ++i) { lua_getfield(L, at, keys[i]); values[i] = component(L, -1); lua_pop(L, 1); }
    return Color(values[0], values[1], values[2], values[3]);
}
void UI::normalizeTexture(Node *n) {
    if (n->texture.empty()) return;
    Texture &t = vfs.texture(n->texture); require(t.w && t.h, "positive bound texture dimensions required");
    // C2-DEFAULTS-05: without SetTextureSizeVal the control Size is the source extent
    // (the same window the unnormalized path samples); a never-set extent is not 0x0.
    Vec extent = n->textureExtent.x > 0 || n->textureExtent.y > 0 ? n->textureExtent : n->size;
    n->normalizedExtent = Vec(extent.x/t.w, extent.y/t.h);
    n->normalizedOrigin = Vec(n->textureOffset.x/t.w, n->textureOffset.y/t.h);
    n->textureNormalized = true;
}
int m2Control(LuaHost &host, lua_State *L, Node *n, const std::string &method) {
    UI &ui = host.ui;
    if (host.nativeEnabled()) { int result = nativeControlCall(host, L, n, method); if (result >= 0) return result; }
    if (host.nativeEnabled() && (method == "SetFGColor" || method == "SetBGColor")) {
        require(n->type == "Bar" && n->chrome.size() == 2, "CL-C4G-APPLICATION: Bar color child unavailable");
        Node *piece = n->chrome[method == "SetFGColor" ? 0 : 1];
        piece->color = vectorColor(L, 2); piece->hidden = false; return 0;
    }
    int animation = animationControl(host, L, n, method);
    if (animation >= 0) return animation;
    if (method == "ChangeParent") {
        require(lua_gettop(L) == 2 && luaControl(L, 1) == n, "ChangeParent requires self and parent");
        Node *parent = luaControl(L, 2);
        require(parent && parent->alive && !parent->isContext() && !n->isContext(), "UNKNOWN context/stale ChangeParent receiver");
        for (Node *ancestor = parent; ancestor; ancestor = ancestor->parent) require(ancestor != n, "ChangeParent cycle rejected");
        if (n->parent) {
            std::vector<Node *> &children = n->parent->children;
            auto found = std::find(children.begin(), children.end(), n);
            require(found != children.end(), "UNKNOWN chrome reparenting"); children.erase(found);
        }
        parent->children.push_back(n); n->parent = parent; n->owner = parent->owner; stackAttachment(n); return 0;
    }
    if (method == "GetGrid") {
        require(n->type == "PullDown" && n->popup && lua_gettop(L) == 1, "PullDown GetGrid receiver/arity");
        host.control(L, n->popup); return 1;
    }
    if (method == "GetOffsetY") { require(lua_gettop(L) == 1, "GetOffsetY arity"); lua_pushnumber(L, (float)n->offset.y); return 1; }
    if (method == "SetWrapWidth") {
        require(lua_gettop(L) == 2 && (n->type == "Stack" || n->type == "Label"), "SetWrapWidth receiver/arity");
        int width = (int)luaL_checkinteger(L, 2); require(width >= 0 && width <= 32767, "UNKNOWN wrap width outside bounded range");
        n->wrap = width;
        if (n->type == "Label") { n->truncate = -1; ui.calculate(n); }
        return 0;
    }
    if (method == "SetColor") {
        Color value = vectorColor(L, 2);
        if (n->type == "Label") {
            require(lua_gettop(L) == 3, "text SetColor requires explicit palette index");
            int index = (int)luaL_checkinteger(L, 3); require(index >= 0 && index < 4, "text palette index range");
            n->palette[index] = value; ui.calculate(n);
        } else {
            require(lua_gettop(L) == 2, "drawable SetColor arity");
            require(n->type == "Image" || n->type == "Box" || n->type == "ColorBox" || n->type == "BoxButton" || n->type == "Button" || n->type == "Container", "UNKNOWN SetColor receiver " + n->type);
            if (n->type != "Container") n->color = value;
        }
        return 0;
    }
    if (method == "SetColorVal" || method == "SetColorChannel") {
        require(n->type == "Box" || n->type == "ColorBox", "UNKNOWN color channel receiver " + n->type);
        if (method == "SetColorVal") {
            require(lua_gettop(L) == 5, "ColorBox SetColorVal arity");
            n->color = Color(component(L, 2), component(L, 3), component(L, 4), component(L, 5));
        } else {
            require(lua_gettop(L) == 3, "ColorBox SetColorChannel arity");
            int index = (int)luaL_checkinteger(L, 2); require(index >= 0 && index < 4, "ColorBox channel range");
            double *channels[] = {&n->color.r, &n->color.g, &n->color.b, &n->color.a}; *channels[index] = component(L, 3);
        }
        return 0;
    }
    if (method == "SetTextureSizeVal" || method == "NormalizeTexture" || method == "SetTextureAndResize") {
        require(n->type == "Image", "UNKNOWN image window receiver " + n->type);
        if (method == "SetTextureSizeVal") {
            require(lua_gettop(L) == 3, "SetTextureSizeVal arity"); n->textureExtent = Vec(component(L, 2), component(L, 3));
        } else if (method == "NormalizeTexture") {
            require(lua_gettop(L) == 1, "NormalizeTexture arity"); ui.normalizeTexture(n);
        } else {
            require(lua_gettop(L) == 2, "SetTextureAndResize arity"); std::string name = luaL_checkstring(L, 2);
            Texture *texture;
            try { texture = &ui.vfs.texture(name); } catch (const std::exception &) { lua_pushboolean(L, 0); return 1; }
            n->texture = name; n->size = n->textureExtent = Vec(texture->w, texture->h); ui.normalizeTexture(n);
            lua_pushboolean(L, 1); return 1;
        }
        return 0;
    }
    if (method == "DoAutoSize") {
        if (lua_gettop(L) != 1 || luaControl(L, 1) != n) {
            ui.issue("Control.DoAutoSize", "invalid arity; zero results and unchanged geometry", n); return 0;
        }
        ui.autoSizeGrid(n); return 0;
    }
    if (method == "SetFrame") {
        require(lua_gettop(L) == 2 && luaControl(L, 1) == n, "FlipAnim:SetFrame requires self and frame");
        double frame = luaL_checknumber(L, 2);
        require(frame == floor(frame), "UNKNOWN fractional FlipAnim frame");
        ui.setFrame(n, (int)frame); n->explicitFlipFrame = true; return 0;
    }
    if (n->type == "ReplayMap" && (method == "SetMapSize" || method == "SetPlot")) {
        require(luaControl(L, 1) == n, "ReplayMap receiver required");
        J args = J::array();
        for (int i = 2; i <= lua_gettop(L); ++i) args.add(host.get(L, i));
        if (host.nativeEnabled() && method == "SetPlot") {
            require(args.a.size() >= 3 && n->replay["size"].a.size() == 2, "ReplayMap plot requires initialized extent");
            int x = (int)luaL_checkinteger(L, 2), y = (int)luaL_checkinteger(L, 3);
            if (x < 0 || y < 0 || x >= n->replay["size"][0].num() || y >= n->replay["size"][1].num()) return 0;
        }
        ui.replayInput(n, method, args);
        if (host.nativeEnabled()) return 1;
        throw std::runtime_error("UNKNOWN MEASURE-C4C-REPLAY Lua return stack; input recorded, no return invented");
    }
    return -1;
}
} // namespace c3
