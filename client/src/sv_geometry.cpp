#include "sv_geometry.h"
namespace c3 {
Vec svCenter(int x, int y, int height) {
    require(x >= 0 && y >= 0 && y < height, "canonical SV center precondition");
    return Vec(128+222*x+111*(y%2), 128+192*(height-y));
}
Vec svScreen(Vec art, Vec viewport, Vec pan, double zoom) {
    require(zoom > 0, "positive SV zoom required");
    return Vec(viewport.x/2+zoom*(art.x-pan.x), viewport.y/2+zoom*(art.y-pan.y));
}
Vec svArt(Vec screen, Vec viewport, Vec pan, double zoom) {
    require(zoom > 0, "positive SV zoom required");
    return Vec(pan.x+(screen.x-viewport.x/2)/zoom, pan.y+(screen.y-viewport.y/2)/zoom);
}
Vec svResizePan(Vec pan, Vec oldView, Vec newView, double zoom) {
    require(zoom > 0, "positive SV resize zoom required");
    return Vec(pan.x+(newView.x-oldView.x)/(2*zoom), pan.y+(newView.y-oldView.y)/(2*zoom));
}
Vec svZoomBounds(float width, bool hd) {
    require(width > 0, "SV zoom viewport width");
    const float k = 1.0f/222.0f;
    float upper = std::min(width*k/4.0f, hd ? 1.0f : .75f);
    return Vec(std::min(upper, std::max(.125f, width*k/32.0f)), upper);
}
J svCanonical(int x, int y, int width, int height, bool wrapX, bool wrapY) {
    require(width > 0 && height > 0, "positive map dimensions");
    if (wrapX) x = x < 0 ? width + x%width : x%width;
    if (wrapY) y = y < 0 ? height + y%height : y%height;
    if (x < 0 || x >= width || y < 0 || y >= height) return J();
    J out = numbers(x,y); out.add(x+y*width); return out;
}
std::string svRelief(int type) { return type == 0 ? "mountains" : type == 1 ? "hills" : ""; }
int svFog(bool revealed, bool visible) { return !revealed ? 1 : visible ? 0 : 2; }
J svResourceRect(Vec origin, int index, int textures, bool split) {
    if (index < 0 || index >= std::min(textures,64)) return J();
    return split ? Rect(origin.x+128,origin.y+64,128,128).json() : Rect(origin.x,origin.y,256,256).json();
}
static Vec vec(const J &v) { require(v.a.size() == 2, "SV coordinate pair"); return Vec(v[0].num(),v[1].num()); }
J svGeometryVector(const J &in) {
    J out = J::object();
    if (in.has("map_height")) {
        Vec p = vec(in["grid"]); out["art_center"] = svCenter((int)p.x,(int)p.y,(int)in["map_height"].num()).json();
    } else if (in.has("grid")) {
        Vec p = vec(in["grid"]); double q = p.x-floor(p.y/2);
        out["axial"] = numbers(q,p.y); out["cube_s"] = -q-p.y; out["inverse_grid"] = numbers(q+floor(p.y/2),p.y);
    } else if (in.has("screen")) {
        Vec viewport = vec(in["renderer_viewport"]), pan = vec(in["pan"]);
        Vec art = svArt(vec(in["screen"]),viewport,pan,in["zoom"].num());
        out["art"] = art.json(); out["inverse_screen"] = svScreen(art,viewport,pan,in["zoom"].num()).json();
    } else if (in.has("new_viewport")) {
        out["pan"] = svResizePan(vec(in["pan"]),vec(in["old_viewport"]),vec(in["new_viewport"]),in["zoom"].num()).json();
    } else if (in.has("renderer_width")) {
        Vec bounds = svZoomBounds((float)in["renderer_width"].num(),in["HD"].boolean());
        out["configured_lower"] = bounds.x; out["configured_upper"] = bounds.y; out["interactive_limits_measured"] = false;
    } else if (in.has("strip_indices")) {
        double period = 222*in["map_width"].num(); Vec p = vec(in["art_center"]);
        out["period"] = period; out["images"] = J::array();
        for (size_t i = 0; i < in["strip_indices"].a.size(); ++i)
            out["images"].add(numbers(p.x+period*in["strip_indices"][i].num(),p.y));
        out["canonical_identity_unchanged"] = true;
    } else if (in.has("renderer_viewport")) {
        Vec v = vec(in["renderer_viewport"]); require(v.x > 0 && v.y > 0,"positive orthographic viewport");
        out["projection"] = "orthographic-RH"; out["left"] = 0; out["right"] = v.x;
        out["top"] = 0; out["bottom"] = v.y; out["near"] = 0; out["far"] = 10;
    } else out["not_run"] = "No contracted geometry operation";
    return out;
}
}
