#include "ui.h"
#include <float.h>
namespace c3 {
double progressPercent(double value) {
    require(_finite(value) != 0, "UNKNOWN non-finite progress input");
    float narrowed = (float)value;
    require(_finite(narrowed) != 0, "UNKNOWN overflowing progress input");
    return std::max(0., std::min(1., (double)narrowed));
}
std::string progressDirection(const std::string &value, const std::string &previous) {
    if (!value.empty()) {
        int first = toupper((unsigned char)value[0]);
        if (first == 'U') return "Up";
        if (first == 'D') return "Down";
        if (first == 'L') return "Left";
    }
    return previous;
}
J progressExtents(const std::string &type, const std::string &direction, Vec size, double percent) {
    require((type == "Bar" || type == "TextureBar") && (direction == "Up" || direction == "Down" || direction == "Left" || direction == "Right"),
            "UNKNOWN progress geometry type/direction");
    double extent = direction == "Left" || direction == "Right" ? size.x : size.y;
    require(extent >= 0 && _finite(extent), "progress extent must be finite and nonnegative");
    double p = progressPercent(percent);
    bool unfilled = type == "Bar" && (direction == "Up" || direction == "Left");
    double product = (float)((unfilled ? 1.f-(float)p : (float)p) * (float)extent);
    double rounded = floor(product + .5);
    double filled = unfilled ? extent-rounded : rounded;
    J result = J::object(); result["filled_extent"] = filled; result["remaining_extent"] = extent-filled; return result;
}
void UI::setPercent(Node *n, double value, bool next) {
    require(n->type == "Bar" || n->type == "TextureBar" || n->type == "Meter", "SetPercent receiver type");
    // C5m: a finite value whose float32 narrowing overflows is UNKNOWN (C4-PROGRESS-10, C4-STEXTUREBAR-17).
    // The control keeps no invented percent and draws nothing until a qualified value arrives.
    if (_finite(value) && !_finite((float)value)) {
        n->percentUnknown = true; n->renderObservation["progress_unknown"] = value;
        issue("Control.SetPercent", "UNKNOWN overflowing progress input (C4-PROGRESS-10); control not drawn", n); return;
    }
    if (!next) n->percentUnknown = false;
    if (next) { n->nextPercent = progressPercent(value); n->nextPercentAssigned = true; }
    else { n->percent = progressPercent(value); n->percentAssigned = true; }
    if (n->type == "TextureBar") {
        J call = J::object(); call["piece"] = next ? "secondary" : "primary";
        call["supplied"] = value; call["stored"] = next ? n->nextPercent : n->percent;
        n->progressHistory.add(call);
        if (n->progressReady) cropTextureBar(n, call["stored"].num(), next);
    }
    if (n->type != "Meter" && !n->progressDirection.empty() && n->percentAssigned)
        n->renderObservation["progress_geometry"] = progressExtents(n->type, n->progressDirection, n->size, n->percent);
    if (n->type == "Bar") layout(n);
}
std::string textButtonFont(const Xml &xml, const std::string &inherited, bool resolved) {
    std::string selected = xml.get("Font", inherited);
    return resolved && !selected.empty() ? selected : "TwCenMT14";
}
}
