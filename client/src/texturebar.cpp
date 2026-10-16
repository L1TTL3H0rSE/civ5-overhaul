#include "ui.h"
#include <float.h>
namespace c3 {
Texture &Vfs::progressTexture(const std::string &request) {
    Texture &t = texture(request);
    unsigned count = std::max(1u, (unsigned)t.header["mip_count"].num(1));
    if (t.header["paired"].boolean() || count == 1 || !t.rgbaMips.empty()) return t;
    unsigned limit = 1, extent = std::max(t.w, t.h);
    while (extent > 1) { extent /= 2; ++limit; }
    require(count <= limit, "regular TextureBar mip count exceeds dimensions");
    Bytes bytes = read(resolve(request));
    size_t offset = 128 + t.raw.size();
    unsigned w = t.w, h = t.h;
    std::vector<Bytes> levels;
    for (unsigned i = 1; i < count; ++i) {
        w = std::max(1u,w/2); h = std::max(1u,h/2);
        size_t size = t.format.substr(0,3) == "DXT" ? size_t((w+3)/4)*((h+3)/4)*(t.format == "DXT1" ? 8 : 16)
                                                     : size_t(w)*h*t.bpp;
        require(offset <= bytes.size() && size <= bytes.size()-offset, "regular TextureBar mip payload truncated");
        Bytes mip(bytes.begin(), bytes.begin()+128);
        unsigned positions[] = {12,16,28}, values[] = {h,w,1};
        for (int field = 0; field < 3; ++field)
            for (int byte = 0; byte < 4; ++byte) mip[positions[field]+byte] = Byte(values[field] >> (byte*8));
        mip.insert(mip.end(), bytes.begin()+offset, bytes.begin()+offset+size);
        levels.push_back(decodeDds(mip).rgba); offset += size;
    }
    t.rgbaMips.swap(levels);
    return t;
}
void initializeTextureBar(Node *n, Vec textureExtent) {
    require(n->type == "TextureBar" && textureExtent.x > 0 && textureExtent.y > 0,
        "TextureBar requires a valid logical texture extent");
    n->progressTextureExtent = textureExtent;
    for (int i = 0; i < 2; ++i) {
        n->progressPieces[i].dest = Rect(0, 0, n->size.x, n->size.y);
        n->progressPieces[i].source = Rect(n->textureOffset.x, n->textureOffset.y, textureExtent.x, textureExtent.y);
    }
    n->progressReady = true;
    n->progressResource = n->texture;
}
void cropTextureBar(Node *n, double value, bool second) {
    require(n->progressReady, "TextureBar crop requires initialized resource");
    if (second) {
        n->hasShadow = value > 0;
        if (!n->hasShadow) return; // Disabled second piece retains its last source/destination windows.
    }
    bool horizontal = n->progressDirection == "Left" || n->progressDirection == "Right";
    bool reverse = n->progressDirection == "Left" || n->progressDirection == "Up";
    double extent = horizontal ? n->size.x : n->size.y;
    require(_finite(extent) && extent >= 0 && _finite((float)extent), "UNKNOWN TextureBar active extent");
    float product = (float)value * (float)extent;
    require(_finite(product), "UNKNOWN TextureBar crop overflow");
    double k = floor((double)product + .5);
    ImageRegions &piece = n->progressPieces[second ? 1 : 0];
    if (horizontal) {
        piece.dest.w = piece.source.w = k;
        if (reverse) { piece.dest.x = extent-k; piece.source.x = n->textureOffset.x-k; }
    } else {
        piece.dest.h = piece.source.h = k;
        if (reverse) { piece.dest.y = extent-k; piece.source.y = n->textureOffset.y-k; }
    }
}
Rect textureBarUV(const Node &n, const Rect &source) {
    return Rect((float)(source.x/n.progressTextureExtent.x), (float)(source.y/n.progressTextureExtent.y),
        (float)(source.w/n.progressTextureExtent.x), (float)(source.h/n.progressTextureExtent.y));
}
J textureBarSubmission(const Node &n, double opacity) {
    require(n.progressReady && n.texture == n.progressResource, "UNKNOWN TextureBar resource replacement/uninitialized resource");
    J result = J::object();
    result["p"] = n.percent; result["q"] = n.nextPercent;
    result["percent_assigned"] = n.percentAssigned; result["next_percent_assigned"] = n.nextPercentAssigned;
    result["shadow_enabled"] = n.hasShadow; result["direction"] = n.progressDirection;
    result["logical_extent"] = n.progressTextureExtent.json(); result["setter_history"] = n.progressHistory;
    result["pieces"] = J::array(); result["order"] = J::array();
    for (int i = n.hasShadow ? 1 : 0; i >= 0; --i) {
        const ImageRegions &piece = n.progressPieces[i];
        Color c = i ? n.progressShadowColor : Color();
        Rect d = piece.dest; d.x += n.rect.x; d.y += n.rect.y;
        J row = J::object(); row["piece"] = i ? "secondary" : "primary";
        row["destination"] = d.json(); row["source"] = piece.source.json();
        row["uv_origin_extent"] = textureBarUV(n, piece.source).json();
        row["rgba"] = numbers((float)c.r, (float)c.g, (float)c.b, (float)c.a);
        row["branch_opacity"] = (double)(float)opacity;
        row["degenerate"] = d.w == 0 || d.h == 0;
        result["pieces"].add(row); result["order"].add(row["piece"]);
    }
    result["order"].add("children");
    return result;
}
}
