#include "ui.h"
namespace c3 {
void UI::autoSizeGrid(Node *n) {
    require(n->type == "Grid", "UNKNOWN DoAutoSize receiver; C4-AUTOSIZE covers Grid only");
    Vec size;
    for (size_t i = 0; i < n->children.size(); ++i) {
        Node *c = n->children[i];
        if (!c->alive || c->outsideX || c->outsideY) continue;
        size.x = std::max(size.x, c->size.x + fabs(c->offset.x));
        size.y = std::max(size.y, c->size.y + fabs(c->offset.y));
    }
    n->size = Vec(size.x + 2*n->gridPadding.x, size.y + 2*n->gridPadding.y);
    layout(n);
}
void UI::setCheck(Node *n, bool checked) {
    n->checked = checked;
    if (n->checkImage) n->checkImage->hidden = !checked;
    if (n->type != "RadioButton" || !checked || !n->initialized) return;
    std::vector<Node *> pending(1, n->owner);
    for (size_t i = 0; i < pending.size(); ++i) {
        Node *peer = pending[i];
        if (!peer || !peer->alive) continue;
        if (peer != n && peer->type == "RadioButton" && peer->initialized && peer->owner == n->owner &&
            peer->radioGroup == n->radioGroup && peer->checked) {
            peer->checked = false;
            if (peer->checkImage) peer->checkImage->hidden = true;
            if (hooks && peer->handlers.count("RegisterCheckHandler")) {
                J args = J::array(); args.add(false); args.add(peer->void1); args.add(peer->void2);
                hooks->invoke(peer->owner, peer->handlers["RegisterCheckHandler"], args);
            }
        }
        pending.insert(pending.end(), peer->children.begin(), peer->children.end());
    }
}
void UI::setFrame(Node *n, int frame) {
    require(n->type == "FlipAnim" && n->flipLast >= 0 && n->flipColumns > 0, "UNKNOWN invalid FlipAnim frame configuration");
    n->flipFrame = std::max(0, std::min(n->flipLast, frame));
    n->textureOffset = Vec((n->flipFrame % n->flipColumns)*n->flipStep.x,
                          (n->flipFrame / n->flipColumns)*n->flipStep.y);
}
void UI::replayInput(Node *n, const std::string &method, const J &args) {
    require(n->type == "ReplayMap" && args.a.size() >= 3 && args.a.size() <= 7, "UNKNOWN ReplayMap input");
    for (int i = 0; i < 3; ++i) require(args[i].type == J::Number && args[i].num() == floor(args[i].num()), "ReplayMap integer input");
    if (method == "SetMapSize") {
        require(args[0].num() > 0 && args[1].num() > 0, "UNKNOWN nonpositive replay map extent");
        n->replay["size"] = numbers(args[0].num(), args[1].num());
        n->replay["plots"] = J::array();
    } else {
        require(method == "SetPlot" && args[0].num() >= 0 && args[1].num() >= 0 &&
            args[0].num() < n->replay["size"][0].num() && args[1].num() < n->replay["size"][1].num(), "UNKNOWN replay plot bounds");
    }
    J input = J::object(); input["integers"] = J::array(); input["color"] = J::array();
    for (int i = 0; i < 3; ++i) input["integers"].add(args[i]);
    for (int i = 3; i < 7; ++i) {
        require(i >= args.a.size() || args[i].type == J::Number || args[i].type == J::Null, "ReplayMap color component");
        input["color"].add(i < args.a.size() && args[i].type != J::Null ? args[i] : J(0));
    }
    n->replay["last_input"] = input; n->replay["dirty"] = true;
    if (method == "SetMapSize") n->replay["default"] = input;
    else n->replay["plots"].add(input);
}
J meterSubmission(const Node &n) {
    require(n.size.x >= 0 && n.size.y >= 0, "UNKNOWN negative Meter extent");
    double half = floor(n.size.x/2 + .5);
    J out = J::object();
    out["half_size"] = numbers(half, n.size.y);
    out["right_position_offset"] = numbers(half, 0);
    out["foreground_right_source"] = numbers(half, 0);
    out["shadow_right_source"] = n.hasShadow ? numbers(n.size.x/2, 0) : J();
    out["shadow_rgba"] = n.hasShadow ? numbers(n.color.r, n.color.g, n.color.b, n.shadowAlpha) : J();
    J order = J::array();
    if (n.hasShadow) { order.add("shadow-right"); if (n.nextPercent >= .5) order.add("shadow-left"); }
    order.add("foreground-right"); if (n.percent >= .5) order.add("foreground-left");
    order.add("ordinary children"); out["submission_order"] = order;
    out["pixel_coverage_asserted"] = false;
    return out;
}
} // namespace c3
