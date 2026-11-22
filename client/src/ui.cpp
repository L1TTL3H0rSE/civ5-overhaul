#include "ui.h"
namespace c3 {
bool m2DrawIncluded(UI &ui,Node *node);
J m2DrawManifest(UI &ui);
std::vector<std::string> tokens(const std::string &s) {
    std::vector<std::string> r;
    size_t p = 0;
    while (p < s.size()) {
        p = s.find_first_not_of(" .,x*|", p);
        if (p == std::string::npos)
            break;
        size_t e = s.find_first_of(" .,x*|", p);
        r.push_back(s.substr(p, e == std::string::npos ? e : e - p));
        if (e == std::string::npos)
            break;
        p = e;
    }
    return r;
}
Vec pair(const std::string &s, Vec screen) {
    std::vector<std::string> t = tokens(s);
    if (t.size() == 1) {
        char *end = NULL;
        strtol(t[0].c_str(), &end, 10);
        require(end != t[0].c_str(), "UNKNOWN nonnumeric single pair " + s);
        t.push_back(t[0]);
    }
    require(t.size() >= 2, "UNKNOWN incomplete pair " + s);
    return Vec(t[0][0] == 'F' || t[0][0] == 'f' ? screen.x : atoi(t[0].c_str()),
               t[1][0] == 'F' || t[1][0] == 'f' ? screen.y : atoi(t[1].c_str()));
}
bool flag(const std::string &s) {
    return !s.empty() && (s[0] == 'T' || s[0] == 't' || s[0] == '1');
}
double anchor(double p, double size, double off, char a, bool outside) {
    a = (char)toupper(a);
    if (a == 'C') {
        double n = (p - size) / 2;
        return (n < 0 ? ceil(n - .5) : floor(n + .5)) + off;
    }
    if (a == 'R' || a == 'B')
        return outside ? p + off : p - size - off;
    return outside ? -off - size : off;
}
Rect intersect(const Rect &a, const Rect &b) {
    double x = std::max(a.x, b.x), y = std::max(a.y, b.y);
    return Rect(x, y, std::max(0., std::min(a.x + a.w, b.x + b.w) - x),
                std::max(0., std::min(a.y + a.h, b.y + b.h) - y));
}
bool hit(const Rect &r, Vec p, const Rect &c) {
    return p.x >= r.x && p.y >= r.y && p.x < r.x + r.w && p.y < r.y + r.h && p.x >= c.x && p.y >= c.y &&
           p.x < c.x + c.w && p.y < c.y + c.h;
}
Vec mousePoint(Vec p, double s) {
    double reciprocal = ceil(65536 / s);
    return Vec(floor((short)p.x * reciprocal / 65536), floor((short)p.y * reciprocal / 65536));
}
struct TextAtom {
    unsigned ch;
    const Font *font;
    Color palette[3];
    std::string markup;
    TextAtom(unsigned c, const Font *f, const Color *p, const std::string &source = "") : ch(c), font(f), markup(source) {
        for (int i = 0; i < 3; ++i) palette[i] = p[i];
    }
    int advance() const { return ch == '\n' && markup.empty() ? 0 : font->glyph(ch).advance(); }
};
TextRun measure(const Font &f, const std::string &text, double wrap, double truncate, double leading, UI *ui, Color primary, const Color *initialPalette, bool markup) {
    TextRun run;
    run.baseline = f.baseline();
    run.mixedFonts = false;
    run.truncated = false; run.stackDepth = run.tokenCount = run.automaticWraps = 0;
    std::vector<TextAtom> chars;
    std::vector<Color> colors(1, primary);
    Color palette[3], initial[3];
    for (int i = 0; i < 3; ++i) palette[i] = initial[i] = initialPalette ? initialPalette[i] : primary;
    for (size_t i = 0; i < text.size();) {
        if (markup && text.compare(i, 9, "[NEWLINE]") == 0) {
            chars.push_back(TextAtom('\n', &f, palette)); ++run.tokenCount;
            i += 9;
        } else if (markup && text.compare(i, 2, "[[") == 0) {
            chars.push_back(TextAtom('[', &f, palette));
            i += 2;
        } else if (markup && text[i] == '[') {
            size_t end = text.find(']', i);
            require(end != std::string::npos, "UNKNOWN malformed rich-text token");
            std::string token = text.substr(i + 1, end - i - 1);
            ++run.tokenCount;
            if (token == "ENDCOLOR") { for (int c = 0; c < 3; ++c) palette[c] = initial[c]; }
            else if (token == "/COLOR") { if (colors.size() > 1) colors.pop_back(); palette[0] = colors.back(); }
            else if (token.substr(0, 6) == "COLOR:" || (token.size() > 6 && token.substr(0, 5) == "COLOR" && token[6] == ':')) {
                bool direct = token[5] != ':'; int slot = direct ? token[5] - '0' : 0;
                require(slot >= 0 && slot < 3, "UNKNOWN inline color palette slot");
                std::string channels = token.substr(direct ? 7 : 6); std::replace(channels.begin(), channels.end(), ':', ' ');
                std::istringstream in(channels); double r, g, b, a; std::string extra;
                require(bool(in >> r >> g >> b >> a) && !(in >> extra) && r >= 0 && r <= 255 && g >= 0 && g <= 255 &&
                        b >= 0 && b <= 255 && a >= 0 && a <= 255, "UNKNOWN malformed/out-of-range inline color");
                palette[slot] = Color(r/255, g/255, b/255, a/255);
                if (!direct) colors.push_back(palette[0]);
            } else if (token.substr(0, 6) == "COLOR_") {
                require(ui != NULL, "inline named color requires DATA view"); Color color;
                if (ui->inlineColor(token, color)) { palette[0] = color; colors.push_back(color); }
            } else if (token.substr(0, 5) == "ICON_") {
                require(ui != NULL, "inline icon requires DATA view"); J icon = ui->inlineIcon(token);
                if (icon.type != J::Null) {
                    const Font &font = ui->vfs.font(icon["font_file"].str());
                    chars.push_back(TextAtom((unsigned)icon["glyph"].num(), &font, palette, "[" + token + "]")); run.mixedFonts = true;
                }
            }
            i = end + 1;
        } else {
            size_t end = markup ? text.find('[', i) : text.size();
            if (end == std::string::npos) end = text.size();
            std::vector<unsigned> decoded = codepoints(text.substr(i, end - i));
            for (size_t c = 0; c < decoded.size(); ++c) chars.push_back(TextAtom(decoded[c], &f, palette));
            i = end;
        }
    }
    run.stackDepth = (int)colors.size() - 1;
    double width = 0, lineWidth = 0;
    for (size_t i = 0; i < chars.size(); ++i) {
        if (chars[i].ch == '\n' && chars[i].font == &f) lineWidth = 0;
        else lineWidth += chars[i].advance();
        width = std::max(width, lineWidth);
    }
    if (truncate > 0) {
        wrap = -1;
        if (width > truncate) {
            run.truncated = true;
            double pen = 0, marker = f.glyph('.').advance() * 3;
            size_t n = 0;
            while (n < chars.size()) {
                if (chars[n].ch == '\n' && chars[n].font == &f) pen = 0;
                else {
                    if ((int)(pen + chars[n].advance() + marker) > truncate) break;
                    pen += (int)chars[n].advance();
                }
                ++n;
            }
            chars.erase(chars.begin() + n, chars.end());
            for (int i = 0; i < 3; ++i) chars.push_back(TextAtom('.', &f, initial));
        }
    }
    double x = 0, y = 0, max = 0;
    bool suppressSpaces = false;
    for (size_t i = 0; i < chars.size(); ++i) {
        if (chars[i].ch == '\n' && chars[i].font == &f) {
            max = std::max(max, x);
            run.lineWidths.push_back(x);
            x = 0;
            y += f.lineStep() + leading;
            suppressSpaces = false;
            run.visible += '\n';
            continue;
        }
        bool icon = chars[i].font != &f, space = !icon && chars[i].ch == ' ';
        if (wrap > 0 && !icon) require(chars[i].ch < 128 || chars[i].ch == 169, "UNKNOWN Unicode word wrapping beyond LegalScreen repertoire");
        if (suppressSpaces && space) continue;
        if (!space) suppressSpaces = false;
        const Glyph &g = chars[i].font->glyph(chars[i].ch);
        if (wrap > 0 && x + g.advance() > wrap) {
            max = std::max(max, x); run.lineWidths.push_back(x); ++run.automaticWraps;
            x = 0; y += f.lineStep() + leading; suppressSpaces = true;
            if (space) continue;
            suppressSpaces = false;
        }
        // C4-RICHTEXT-06: an icon checks the source's first character for a break.
        if (wrap > 0 && !space && !(icon && !text.empty() && text[0] == ' ') &&
            (i == 0 || (chars[i - 1].font == &f && chars[i - 1].ch == ' '))) {
            double word = 0;
            for (size_t j = i; j < chars.size() && (chars[j].font != &f || (chars[j].ch != ' ' && chars[j].ch != '\n')); ++j)
                word += chars[j].advance();
            if (word < wrap && x + word >= wrap) {
                run.lineWidths.push_back(x); ++run.automaticWraps;
                max = std::max(max, x); x = 0; y += f.lineStep() + leading;
            }
        }
        TextGlyph placed;
        placed.glyph = &g;
        placed.font = chars[i].font;
        placed.icon = chars[i].font != &f;
        placed.primary = chars[i].palette[0]; placed.secondary = chars[i].palette[1]; placed.tertiary = chars[i].palette[2];
        placed.markup = icon ? chars[i].markup : encode(chars[i].ch);
        placed.x = x;
        placed.y = y;
        run.glyphs.push_back(placed);
        if (chars[i].font == &f) run.visible += encode(chars[i].ch);
        x += g.advance();
    }
    run.lineWidths.push_back(x);
    run.size = Vec(std::max(max, x), f.baseline() + y);
    return run;
}
ImageRegions imageRegions(Vec size, Vec texture, Vec off, const std::string &stretch, double scale) {
    // C2-TEXTURE-09–12: omitted stretch keeps the crop; named grid borders are separate data.
    require(texture.x > 0 && texture.y > 0, "texture extent");
    ImageRegions r;
    r.source = Rect(off.x, off.y, size.x, size.y);
    r.dest = Rect(0, 0, size.x, size.y);
    if (stretch == "None") {
        r.source.w = r.dest.w = std::min(size.x, texture.x);
        r.source.h = r.dest.h = std::min(size.y, texture.y);
    } else if (stretch == "Fill" || stretch == "Uniform") {
        r.source.w = texture.x;
        r.source.h = texture.y;
        if (stretch == "Uniform") {
            double s = std::min(size.x / texture.x, size.y / texture.y);
            r.dest.w = texture.x * s;
            r.dest.h = texture.y * s;
        }
    } else if (stretch == "UniformToFill") {
        double s = std::max(size.x / texture.x, size.y / texture.y);
        require(s > 0, "UniformToFill zero extent");
        r.source.w = size.x / s;
        r.source.h = size.y / s;
    } else
        require(stretch.empty(), "unknown StretchMode " + stretch);
    r.dest = Rect(r.dest.x*scale,r.dest.y*scale,r.dest.w*scale,r.dest.h*scale);
    return r;
}
std::map<std::string, ImageRegions> nineRegions(const Xml &data, Vec size, Vec screen, int state) {
    const char *names[] = {"UL", "UC", "UR", "L", "C", "R", "LL", "LC", "LR"};
    Vec sizes[9], starts[9];
    Vec increment = pair(data.get("StateOffsetIncrement", "0,0"), screen),
        offset = pair(data.get("TextureOffset", "0,0"), screen);
    for (int i = 0; i < 9; ++i) {
        sizes[i] = pair(data.get(std::string(names[i]) + "Size", "0,0"), screen);
        starts[i] = pair(data.get(std::string(names[i]) + "TexStart", "0,0"), screen);
    }
    Rect dest[] = {
        Rect(0, 0, sizes[0].x, sizes[0].y),
        Rect(sizes[0].x, 0, size.x - sizes[0].x - sizes[2].x, sizes[1].y),
        Rect(size.x - sizes[2].x, 0, sizes[2].x, sizes[2].y),
        Rect(0, sizes[0].y, sizes[3].x, size.y - sizes[0].y - sizes[6].y),
        Rect(sizes[3].x, sizes[1].y, size.x - sizes[3].x - sizes[5].x, size.y - sizes[1].y - sizes[7].y),
        Rect(size.x - sizes[5].x, sizes[2].y, sizes[5].x, size.y - sizes[2].y - sizes[8].y),
        Rect(0, size.y - sizes[6].y, sizes[6].x, sizes[6].y),
        Rect(sizes[6].x, size.y - sizes[7].y, size.x - sizes[6].x - sizes[8].x, sizes[7].y),
        Rect(size.x - sizes[8].x, size.y - sizes[8].y, sizes[8].x, sizes[8].y)};
    std::map<std::string, ImageRegions> result;
    for (int i = 0; i < 9; ++i) {
        ImageRegions r;
        r.dest = dest[i];
        r.source = Rect(starts[i].x + offset.x + increment.x * state,
                        starts[i].y + offset.y + increment.y * state, sizes[i].x, sizes[i].y);
        result[names[i]] = r;
    }
    return result;
}
Node::Node(const std::string &tag)
    : type(tag), parent(NULL), owner(NULL), caption(NULL), checkImage(NULL), shuttle(NULL), displayButton(NULL),
      popup(NULL), scroll(NULL), entryStack(NULL), up(NULL), down(NULL), bar(NULL), selectionOwner(NULL),
      toolTipEligible(false), layoutScale(1), hidden(false), disabled(false), hoverOnly(false), hover(false),
      armed(false), defer(false), initialized(false), luaFailed(false), alive(true), popupActive(false),
      noClip(false), needsMouse(false), consume(false), consumeButton(false), consumeOver(false),
      consumeWheel(false), noStateChange(false), assigned(false), outsideX(false), outsideY(false),
      anchorX('L'), anchorY('T'), alpha(1), padding(0), wrap(-1), truncate(-1), leading(0), void1(0),
      void2(0), checked(false), vertical(false), autoScrollBar(true), hideScrollBar(false), autoSizePopup(false),
      spaceForScroll(false), value(0), gutter(0), wheelSteps(15), scrollThreshold(100) {
    ++live;
    percent = nextPercent = 0; percentAssigned = nextPercentAssigned = percentUnknown = false;
    progressDirection = "Right"; progressReady = false;
    progressShadowColor = Color(1, 1, 1, .5); progressHistory = J::array();
    ownedByParent = true; modal = focused = trackingRight = trackingMiddle = false;
    externalTextureHandle = 0; lineWidth = 1; scrollRatio = 0; scrollRatioKnown = false;
    flipColumns = 1; flipLast = flipFrame = 0; flipSpeed = 30; flipRate = 0;
    hasShadow = explicitFlipFrame = false; shadowAlpha = .5;
    replay = J::object();
    textureNormalized = false; normalizedExtent = Vec(1, 1);
    animationProgress = 0;
    animationApplied = 0;
    animationPause = animationStartPause = 0; animationSpeed = 1; alphaStart = 0; alphaEnd = 1;
    animationReady = false; animationStopped = true; animationReverse = false; animationCycle = "Once";
    if (tag == "GridButton")
        size = Vec(256, 38);
    needsMouse = button();
    growth = "Bottom";
}
double Node::live = 0;
Node::~Node() {
    --live;
    for (size_t i = 0; i < children.size(); ++i)
        delete children[i];
    for (size_t i = 0; i < chrome.size(); ++i) delete chrome[i];
}
bool Node::visible() const {
    return alive && !hidden && (!hoverOnly || (parent && parent->hover)) &&
           !(type == "WorldAnchor" && (worldAnchor["culled"].boolean() || worldAnchor["unresolved_z"].boolean())) &&
           (popupActive || !parent || parent->visible());
}
double Node::opacity() const {
    return alpha * (parent ? parent->opacity() : 1);
}
bool Node::flow() const {
    return alive && !hidden && size.x != 0 && size.y != 0 && !outsideX && !outsideY;
}
void stackAttachment(Node *n) {
    if (!n->parent || n->parent->type != "Stack") return;
    bool vertical = n->parent->growth == "Bottom" || n->parent->growth == "Top";
    if (vertical && !n->outsideY) n->anchorY = 'T';
    if (!vertical && !n->outsideX) n->anchorX = 'L';
}
// C5v (DECLARED; wrapping is UNKNOWN in C2-STACK-07/C4-QSTACK-08): with WrapWidth > 0 a Stack starts a new row when the
// next child's growth extent would pass WrapWidth; rows advance along WrapGrowth (perpendicular to growth) by the previous
// row's largest cross extent plus WrapPadding. Without WrapWidth the C4-QSTACK-03 flow is unchanged.
struct StackRow { double cross = 0, extent = 0; bool any = false; };
static bool wrapsNegative(const Node *stack) { return stack->wrapGrowth == "Top" || stack->wrapGrowth == "Left"; }
static Vec stackFlow(Node *stack, Node *child, double &cursor, StackRow &row) {
    bool vertical = stack->growth == "Bottom" || stack->growth == "Top";
    double sign = stack->growth == "Left" || stack->growth == "Top" ? -1 : 1;
    double along = vertical ? child->size.y + child->offset.y : child->size.x + child->offset.x;
    double across = vertical ? child->size.x : child->size.y;
    bool wraps = stack->type == "Stack" && stack->wrap > 0 && vertical != (stack->wrapGrowth == "Bottom" || stack->wrapGrowth == "Top");
    if (wraps && row.any && fabs(cursor) + along > stack->wrap) {
        row.cross += row.extent + stack->wrapPadding; row.extent = 0; cursor = 0;
    }
    row.any = true; row.extent = std::max(row.extent, across);
    double advance = sign * (along + stack->padding);
    double flow = cursor;
    cursor += sign * fabs(advance);
    if (advance < 0) flow = cursor;
    double cross = !wraps ? 0 : wrapsNegative(stack) ? -(row.cross + across) : row.cross;
    return vertical ? Vec(cross, flow) : Vec(flow, cross);
}
UI::UI(Vfs &v, double w, double h, double s, bool resources)
    : instanceConstruction(false), textDatabase(NULL), vfs(v), screen(ceil(w / s), ceil(h / s)), scale(s), root(NULL),
      leaderRoot(NULL), tooltipContext(NULL), tipRoot(NULL), tipContainer(NULL), tipLabel(NULL), tipGrid(NULL), tipTarget(NULL),
      tipContent(NULL), tipElapsed(0), tipPointerKnown(false), tipDirty(false), tipBusy(false),
      tooltipRefresh(J::array()), hooks(NULL), missing(J::array()), contextLoads(J::array()) {
    animationEvents = J::array();
    focus = rightCapture = NULL;
    if (resources) {
        const J &resourceProfile = vfs.profile;
        if (resourceProfile.type != J::Null) {
            const J &cs = resourceProfile["colors"], &ss = resourceProfile["styles"];
            for (size_t i = 0; i < cs.a.size(); ++i) colorAtlas(vfs.xml(cs[i].str()));
            for (size_t i = 0; i < ss.a.size(); ++i) {
                Xml x = vfs.xml(ss[i].str());
                for (size_t n = 0; n < x.children.size(); ++n) styles[x.children[n].tag] = x.children[n];
            }
        } else {
            colorAtlas(vfs.xml("game/Assets/UI/ColorAtlas.xml"));
            Xml x = vfs.xml("game/Assets/UI/Styles.xml");
            for (size_t n = 0; n < x.children.size(); ++n) styles[x.children[n].tag] = x.children[n];
        }
        locale.load(vfs);
    }
}
UI::~UI() {
    delete textDatabase;
    delete root;
    delete leaderRoot;
    delete tooltipContext;
    for (size_t i = 0; i < retired.size(); ++i) delete retired[i];
}
void UI::issue(const std::string &api, const std::string &reason, Node *n) {
    J e = J::object();
    e["api"] = api;
    e["reason"] = reason;
    e["context"] = n ? n->instance : "";
    if (n) { e["control"] = n->id; e["control_type"] = n->type; }
    e["status"] = "UNIMPLEMENTED/UNKNOWN";
    missing.add(e);
    fprintf(stderr, "MISSING %s: %s\n", api.c_str(), reason.c_str());
}
Color UI::color(const std::string &value) const {
    std::vector<std::string> t = tokens(value);
    if (t.empty())
        return Color();
    std::map<std::string, Color>::const_iterator n = colors.find(t[0]);
    double v[4] = {0, 0, 0, 255};
    if (n != colors.end()) {
        Color c = n->second;
        if (t.size() > 1)
            c.a = std::max(0, std::min(255, atoi(t[1].c_str()))) / 255.;
        return c;
    }
    for (size_t i = 0; i < std::min(size_t(4), t.size()); ++i)
        v[i] = std::max(0, std::min(255, atoi(t[i].c_str())));
    return Color(v[0] / 255, v[1] / 255, v[2] / 255, v[3] / 255);
}
void UI::colorAtlas(const Xml &x) {
    for (size_t i = 0; i < x.children.size(); ++i) {
        const Xml &a = x.children[i];
        std::string name = a.get("Name");
        if (a.tag == "Color" && !colors.count(name))
            colors[name] = color(a.get("Color"));
        else if (a.tag == "ColorSet" && !palettes.count(name)) {
            std::vector<Color> p(4);
            for (int c = 0; c < 4; ++c) {
                std::string k = "Color" + J(c).dump();
                if (a.has(k))
                    p[c] = color(a.get(k));
            }
            palettes[name] = p;
        }
    }
}
Xml UI::styled(const Xml &x, Node *owner) const {
    Xml out = x;
    std::string name = x.get("Style");
    if (name.empty())
        return out;
    const Xml *style = NULL;
    if (owner && owner->styles.count(name))
        style = &owner->styles[name];
    else {
        std::map<std::string, Xml>::const_iterator i = styles.find(name);
        if (i != styles.end())
            style = &i->second;
    }
    require(style != NULL, "style missing " + name);
    out = *style;
    out.tag = x.tag;
    out.sourceOffset = x.sourceOffset; out.sourceLine = x.sourceLine;
    const char *positive[] = {"Hidden",        "Disabled",           "NoClip",           "NeedsMouseOver",
                              "ConsumeMouse",  "ConsumeMouseButton", "ConsumeMouseOver", "ConsumeMouseWheel",
                              "NoStateChange", "DeferLoad",          "AutoSize"};
    for (std::map<std::string, std::string>::const_iterator i = x.attr.begin(); i != x.attr.end(); ++i) {
        if ((x.tag == "Bar" || x.tag == "TextureBar") && i->first == "Direction") {
            out.attr[i->first] = progressDirection(i->second, progressDirection(out.get("Direction"), "Right"));
            continue;
        }
        if (x.tag == "TextureBar" && i->first == "HasShadow") {
            std::string previous = lower(out.get("HasShadow"));
            if (!previous.empty() && (previous[0] == 't' || previous == "1")) continue;
        }
        bool accumulated = false;
        for (size_t p = 0; p < sizeof(positive) / sizeof(*positive); ++p)
            if (i->first == positive[p] && flag(out.get(i->first)))
                accumulated = true;
        if (!accumulated)
            out.attr[i->first] = i->second;
    }
    out.children.insert(out.children.end(), x.children.begin(), x.children.end());
    return out;
}
void UI::apply(Node *n, const Xml &source) {
    Xml x = styled(source, n->owner);
    n->xml = x;
    n->id = x.get("ID", n->id);
    if (x.has("Size"))
        n->size = pair(x.get("Size"), screen);
    if (n->isContext())
        n->size = screen;
    if (x.has("Offset"))
        n->offset = pair(x.get("Offset"), screen);
    if (n->type == "SlideAnim" && x.has("End"))
        n->offset = pair(x.get("End"), screen); // M1's authorized static final-state approximation.
    std::vector<std::string> a = tokens(x.get("Anchor", "L,T")), b = tokens(x.get("AnchorSide", "I,I"));
    if (a.size() >= 2) {
        char h = (char)toupper(a[0][0]), v = (char)toupper(a[1][0]);
        n->anchorX = h == 'C' || h == 'R' ? h : 'L';
        n->anchorY = v == 'C' || v == 'B' ? v : 'T';
    }
    if (b.size() >= 2) {
        n->outsideX = toupper(b[0][0]) == 'O';
        n->outsideY = toupper(b[1][0]) == 'O';
    }
    n->hidden = n->hidden || flag(x.get("Hidden"));
    n->disabled = flag(x.get("Disabled"));
    n->defer = flag(x.get("DeferLoad"));
    n->noClip = flag(x.get("NoClip"));
    n->needsMouse = n->needsMouse || flag(x.get("NeedsMouseOver"));
    n->consume = flag(x.get("ConsumeMouse"));
    n->consumeButton = n->consume || flag(x.get("ConsumeMouseButton"));
    n->consumeOver = n->consume || flag(x.get("ConsumeMouseOver"));
    n->consumeWheel = n->consume || flag(x.get("ConsumeMouseWheel"));
    n->noStateChange = flag(x.get("NoStateChange"));
    n->alpha = atof(x.get("BranchAlpha", "1").c_str());
    if (n->animated()) {
        n->animationStartPause = (float)atof(x.get("Pause", "0").c_str());
        n->animationSpeed = (float)atof(x.get("Speed", "1").c_str());
        n->animationCycle = x.get("Cycle", "Once");
        // Original TurnProcessing.xml uses this spelling of C4-ANIMATION-08.
        if (n->animationCycle == "once") n->animationCycle = "Once";
        n->alphaStart = (float)atof(x.get("AlphaStart", "0").c_str());
        n->alphaEnd = (float)atof(x.get("AlphaEnd", "1").c_str());
    }
    if (n->type == "AlphaAnim")
        n->alpha *= atof(x.get("AlphaEnd", "1").c_str()); // M1 explicitly uses the static final state.
    n->texture = x.get("Texture");
    n->textureOffset = pair(x.get("TextureOffset", "0,0"), screen);
    n->stretch = x.get("StretchMode");
    n->textOffset = pair(x.get("TextOffset", "0,0"), screen);
    n->font = x.get("Font", n->owner ? n->owner->font : "TwCenMT14");
    if (n->font.empty())
        n->font = "TwCenMT14";
    n->fontStyle = x.get("FontStyle", n->owner ? n->owner->fontStyle : "");
    for (int c = 0; c < 4; ++c)
        n->palette[c] = n->owner ? n->owner->palette[c] : Color();
    if (x.has("ColorSet")) {
        std::string p = x.get("ColorSet");
        require(palettes.count(p) != 0, "missing ColorSet " + p);
        for (int c = 0; c < 4; ++c)
            n->palette[c] = palettes[p][c];
    }
    if (x.has("Color") && n->type != "TextureBar" && n->type != "Bar") {
        n->color = color(x.get("Color"));
        n->palette[0] = n->color;
    }
    for (int c = 0; c < 4; ++c) {
        std::string key = "Color" + J(c).dump();
        if (x.has(key))
            n->palette[c] = color(x.get(key));
    }
    if (n->type == "TextButton") {
        const char *states[] = {"NormalState", "MouseOver", "ButtonDown", "Disabled"};
        for (int s = 0; s < 4; ++s) {
            std::string name = x.get(states[s]);
            require(name.empty() || palettes.count(name), "missing TextButton color set " + name);
            for (int c = 0; c < 4; ++c)
                n->buttonPalettes[s][c] = name.empty() ? (s ? n->buttonPalettes[0][c] : n->palette[c]) : palettes[name][c];
        }
        for (int c = 0; c < 4; ++c) n->palette[c] = n->buttonPalettes[0][c];
        bool resolved = resolveMounted(vfs.mounts, vfs.rootEntries, n->font + ".ggxml").type != J::Null;
        n->font = textButtonFont(x, n->owner ? n->owner->font : "", resolved);
    }
    if (n->type == "Bar" || n->type == "TextureBar")
        n->progressDirection = c3::progressDirection(x.get("Direction"), n->progressDirection);
    if (n->type == "TextureBar") {
        std::string shadow = lower(x.get("HasShadow"));
        n->hasShadow = n->hasShadow || (!shadow.empty() && (shadow[0] == 't' || shadow == "1"));
        if (x.has("ShadowColor")) { n->progressShadowColor = color(x.get("ShadowColor")); n->hasShadow = true; }
        n->stretch.clear();
    }
    if (n->type == "Grid") n->gridPadding = pair(x.get("Padding", "0,0"), screen);
    if (n->type == "Meter") {
        n->hasShadow = flag(x.get("HasShadow"));
        n->shadowAlpha = atof(x.get("ShadowAlpha", "0.5").c_str());
    }
    if (n->type == "FlipAnim") {
        n->flipColumns = atoi(x.get("Columns", "1").c_str());
        if (!n->flipColumns) n->flipColumns = 1;
        n->flipSpeed = atof(x.get("Speed", "30").c_str());
        if (x.has("StepSize")) {
            n->flipStep = pair(x.get("StepSize"), screen);
            n->flipLast = atoi(x.get("FrameCount", "1").c_str()) - 1;
        }
        require(n->flipLast >= 0 && n->flipColumns > 0, "UNKNOWN invalid FlipAnim initialization");
        n->flipRate = n->flipLast > 0 ? n->flipSpeed/n->flipLast : 0;
        setFrame(n, 0);
    }
    if (n->type == "SlideAnim") {
        n->animationBegin = pair(x.get("Start", x.get("Begin", "0,0")), screen);
        n->animationEnd = pair(x.get("End", "0,0"), screen);
    }
    if (n->type == "RadioButton") n->radioGroup = x.get("RadioGroup");
    if (n->type == "ReplayMap") {
        n->replay["dirty"] = true;
        n->replay["plots"] = J::array();
        n->replay["raster"] = "UNKNOWN MEASURE-C4C-REPLAY; no GPU resource fabricated";
    }
    n->wrap = atof(x.get("WrapWidth", "-1").c_str());
    n->truncate = atof(x.get("TruncateWidth", "-1").c_str());
    if (x.has("TruncateWidth"))
        n->wrap = -1;
    n->leading = atof(x.get("LeadingOffset", "0").c_str());
    n->void1 = atoi(x.get("Void1", "0").c_str());
    n->void2 = atoi(x.get("Void2", "0").c_str());
    if (n->type == "Stack") {
        n->padding = atof(x.get("Padding", "0").c_str());
        char c = (char)toupper(x.get("StackGrowth", "Bottom")[0]);
        n->growth = c == 'R' ? "Right" : c == 'L' ? "Left" : c == 'T' || c == 'U' ? "Top" : "Bottom";
        c = (char)toupper(x.get("WrapGrowth", "Left")[0]);
        n->wrapGrowth = c == 'R' ? "Right" : c == 'L' ? "Left" : c == 'T' || c == 'U' ? "Top" : "Bottom";
        n->wrapPadding = atof(x.get("WrapPadding", "0").c_str());
    }
    n->grid = x;
    const Xml *gd = x.child("GridData");
    if (gd)
        n->grid = styled(*gd, n->owner);
    // C5x: grid data is read for attributes only (nineRegions, Texture/TextureOffset); every node kept a deep copy of
    // its whole XML subtree here (the "tree XML" article C5w left, ~218 MB at T129).
    std::vector<Xml>().swap(n->grid.children);
    if (x.has("String")) {
        try {
            setText(n, x.get("String"), true);
        } catch (const std::exception &e) {
            issue("Locale/XML.String", e.what(), n);
            n->text = x.get("String");
            n->assigned = true;
        }
    }
    if (x.has("ToolTip")) {
        // C5i H07: a declared ToolTip is the control's localized tooltip string (GetToolTipString/SortChildren).
        // A key needing format arguments (set later by Lua) keeps its literal key; the reason stays on the node.
        std::string key = x.get("ToolTip"), value;
        try { value = locale.lookup(key, J::array()); } catch (const std::exception &e) { locale.diagnostic = e.what(); }
        n->toolTipString = locale.diagnostic.empty() ? value : key;
        if (!locale.diagnostic.empty()) n->xml.attr["C5iToolTipLocalization"] = "UNRESOLVED: " + locale.diagnostic;
        n->toolTipEligible = !n->toolTipString.empty();
    }
    if (x.has("ToolTipType")) {
        n->toolTipType = x.get("ToolTipType");
        n->toolTipEligible = true;
    }
}
void UI::append(Node *n, const std::vector<Xml> &children, bool hoverOnly) {
    for (size_t i = 0; i < children.size(); ++i) {
        const Xml &x = children[i];
        if (x.tag == "ToolTipType") {
            try { declareTooltip(n->isContext() ? n : n->owner, x); }
            catch (const std::exception &e) { issue("ToolTipType", e.what(), n); }
            continue;
        }
        if (x.tag == "ShowOnMouseOver") {
            n->needsMouse = true;
            append(n, x.children, true);
            continue;
        }
        if (x.tag == "HideOnMouseOver") {
            n->needsMouse = true;
            size_t first = n->children.size();
            append(n, x.children, false);
            n->hideOnHover.insert(n->hideOnHover.end(), n->children.begin() + first, n->children.end());
            continue;
        }
        if (x.tag == "Instance" || x.tag == "InstanceData") {
            Node *registry = x.tag == "InstanceData" ? n : n->isContext() ? n : n->owner;
            if (!x.has("Name")) continue;
            if (registry && x.children.size() == 1)
                registry->templates[x.get("Name")] = x.children[0];
            else issue("Instance.template", "UNKNOWN missing name or multiple template roots", n);
            continue;
        }
        if (x.tag == "GridData" || x.tag == "StyleSheet" || x.tag == "ButtonData" ||
            x.tag == "StackData" || x.tag == "ScrollPanelData" || x.tag == "Shuttle" ||
            x.tag == "ScrollBar" || x.tag == "UpButton" || x.tag == "DownButton")
            continue;
        Node *c = NULL;
        if (x.tag == "LuaContext") {
            std::string file = x.get("FileName");
            size_t slash = file.find_last_of("/\\");
            std::string stem = slash == std::string::npos ? file : file.substr(slash + 1);
            std::string path = n->instance + "/" + x.get("ID", stem);
            try {
                c = loadContext(path, n, &x);
            } catch (const std::exception &e) {
                issue("LuaContext.load", e.what(), n);
                c = create(x, n, n->isContext() ? n : n->owner, path);
                if (vfs.profile["m2"].boolean()) c->luaFailed = true;
            }
        } else
            c = create(x, n, n->isContext() ? n : n->owner, n->instance);
        c->hoverOnly = hoverOnly;
    }
}
Node *UI::create(const Xml &x, Node *parent, Node *owner, const std::string &instance) {
    Node *n = new Node(x.tag);
    n->parent = parent;
    n->owner = owner;
    n->instance = instance;
    if (parent)
        parent->children.push_back(n);
    else if (!root)
        root = n;
    if (n->isContext()) {
        for (size_t i = 0; i < x.children.size(); ++i)
            if (x.children[i].tag == "StyleSheet")
                for (size_t j = 0; j < x.children[i].children.size(); ++j)
                    n->styles[x.children[i].children[j].tag] = x.children[i].children[j];
    }
    try {
        apply(n, x);
    } catch (const std::exception &e) {
        issue("XML.attributes", e.what(), n);
    }
    stackAttachment(n);
    if (owner && !n->id.empty() && !instanceConstruction)
        owner->controls[n->id] = n;
    static const char *known[] = {"Context",   "LuaContext",  "Grid",       "Box",        "Image",
                                  "Label",     "Button",      "GridButton", "TextButton", "Stack",
                                  "Container", "ScrollPanel", "AlphaAnim", "SlideAnim", "ScrollAnim",
                                  "CheckBox", "EditBox", "Slider", "PullDown", "Bar", "TextureBar", "Meter",
                                  "FlipAnim", "RadioButton", "ReplayMap", "ColorBox", "BoxButton", "WorldAnchor"};
    bool supported = false;
    for (size_t i = 0; i < sizeof(known) / sizeof(*known); ++i)
        if (n->type == known[i])
            supported = true;
    if (!supported)
        issue(n->type, "P1 control semantics absent; structural handle only", n);
    if (!n->defer) {
        composite(n);
        append(n, n->xml.children, false);
        // C5w: the children are built; nothing reads a built node's child XML again (deferred contexts re-read the
        // manifest XML in setHide), and every node kept a deep copy of its whole subtree (~320 MB at T128).
        std::vector<Xml>().swap(n->xml.children);
    }
    try {
        calculate(n);
    } catch (const std::exception &e) {
        issue("control measurement", e.what(), n);
    }
    layout(n);
    return n;
}
Node *UI::loadContext(const std::string &instance, Node *parent, const Xml *declaration) {
    if (vfs.profile["m2"].boolean() && instance != "ToolTips") return loadM2Context(instance, parent, declaration);
    const J *record = vfs.context(instance);
    if (declaration && flag(declaration->get("DeferLoad"))) {
        Node *n = new Node("LuaContext");
        n->parent = parent;
        n->owner = parent->isContext() ? parent : parent->owner;
        n->instance = instance;
        n->xml = *declaration;
        n->id = declaration->get("ID");
        n->hidden = flag(declaration->get("Hidden"));
        n->defer = true;
        n->size = screen;
        parent->children.push_back(n);
        n->owner->controls[n->id] = n;
        return n;
    }
    bool support = instance == "ToolTips" && !parent && !declaration;
    require(record != NULL || support, "context not in conditional manifest " + instance);
    std::string source = vfs.resolve(support ? "FrontEnd/ToolTips.xml" : (*record)["xml"].str());
    require(!source.empty(), "context has ambiguous/missing XML " + instance);
    Xml x = vfs.xml(source);
    if (declaration) {
        x.attr["ID"] = declaration->get("ID", x.get("ID"));
        x.attr["Hidden"] = declaration->get("Hidden", "0");
    }
    Node *n = create(x, parent, parent ? (parent->isContext() ? parent : parent->owner) : NULL, instance);
    n->source = source;
    n->type = "Context";
    if (support) {
        n->luaSource = vfs.resolve("FrontEnd/ToolTips.lua");
        require(!n->luaSource.empty(), "tooltip support Lua missing"); return n;
    }
    const J &lua = (*record)["paired_lua_candidates"];
    if (lua.a.size() == 1)
        n->luaSource = vfs.resolve(lua[0].str());
    else if (!lua.a.empty()) {
        try {
            n->luaSource = vfs.resolve(basename(lua[0].str()));
        } catch (const std::exception &e) {
            issue("paired Lua selection", e.what(), n);
        }
    }
    return n;
}
void UI::calculate(Node *n) {
    if (n->type == "Label" && n->assigned) {
        n->run = measure(vfs.font(n->font), n->text, n->wrap, n->truncate, n->leading, this, n->palette[0], n->palette);
        n->size = n->run.size;
    } else if (n->button() && n->assigned)
        n->run = measure(vfs.font(n->font), n->text, n->wrap, n->truncate, n->leading, this, n->palette[0], n->palette);
    if (n->type == "TextButton" && n->parent && n->parent->caption == n &&
        (n->parent->type == "CheckBox" || n->parent->type == "RadioButton")) n->size = n->run.size;
    if (n->type == "Stack") {
        double cursor = 0;
        StackRow row;
        Vec low, high;
        for (size_t i = 0; i < n->children.size(); ++i) {
            Node *c = n->children[i];
            if (!c->flow())
                continue;
            Vec flow = stackFlow(n, c, cursor, row);
            low.x = std::min(low.x, flow.x); low.y = std::min(low.y, flow.y);
            high.x = std::max(high.x, flow.x + c->size.x + fabs(c->offset.x));
            high.y = std::max(high.y, flow.y + c->size.y + fabs(c->offset.y));
        }
        n->size = Vec(high.x-low.x, high.y-low.y);
    }
    if (n->type == "Slider" && n->shuttle) setValue(n, n->value);
    if (n->type == "ScrollPanel") calculateScroll(n);
    if (n->type == "EditBox" && n->caption) {
        bool obscure = flag(n->xml.get("Obscure"));
        if (obscure) require(n->text.find('[') == std::string::npos, "UNKNOWN obscure markup-like text/IME");
        setText(n->caption, obscure ? std::string(codepoints(n->text).size(), '*') : n->text);
        if (n->text.empty()) { n->xml.attr["CursorPosition"] = "0"; n->xml.attr["SelectionPosition"] = "0"; }
    }
    if ((n->type == "CheckBox" || n->type == "RadioButton") && n->caption && n->assigned) setText(n->caption, n->text);
    if (n->button() && n->caption && n->assigned) setText(n->caption, n->text);
}
// C2-LAYOUT-13/14: outside children keep the panel's unscrolled origin.
bool scrollsWithParent(const Node *n) {
    return n->parent && n->parent->type == "ScrollPanel" && !n->outsideX && !n->outsideY &&
        std::find(n->parent->children.begin(), n->parent->children.end(), n) != n->parent->children.end();
}
void UI::layout(Node *n) {
    n->layoutScale=n->type=="WorldAnchor"?n->worldAnchor["layout_scale"].num(1):n->parent?n->parent->layoutScale:1;
    double s=n->layoutScale;
    Vec parentSize = n->parent ? n->parent->size : screen;
    Vec at(n->parent ? n->parent->rect.x : 0, n->parent ? n->parent->rect.y : 0);
    if (scrollsWithParent(n)) {
        at.x += n->parent->translation.x*s; at.y += n->parent->translation.y*s;
    }
    n->rect = Rect(at.x + s*anchor(parentSize.x, n->size.x, n->offset.x, n->anchorX, n->outsideX),
                   at.y + s*anchor(parentSize.y, n->size.y, n->offset.y, n->anchorY, n->outsideY), n->size.x*s,
                   n->size.y*s);
    if (n->type == "WorldAnchor" && n->worldAnchor["qualified"].boolean()) {
        n->rect.x = n->worldAnchor["screen_position"][0].num()/scale;
        n->rect.y = n->worldAnchor["screen_position"][1].num()/scale;
    }
    double cursor = 0;
    StackRow row;
    for (size_t i = 0; i < n->children.size(); ++i) {
        Node *c = n->children[i];
        if (n->type == "Stack" && c->flow()) {
            Vec flow = stackFlow(n, c, cursor, row);
            Vec saved = c->offset;
            bool back = n->wrap > 0 && wrapsNegative(n);  // rows growing Up/Left start from the far edge, like Top/Left growth
            c->offset = Vec(saved.x + flow.x + (n->growth == "Left" || (back && n->wrapGrowth == "Left") ? n->size.x : 0),
                            saved.y + flow.y + (n->growth == "Top" || (back && n->wrapGrowth == "Top") ? n->size.y : 0));
            layout(c);
            c->offset = saved;
        } else layout(c);
    }
    if (n->type == "Bar" && n->percentAssigned && n->chrome.size() == 2) {
        J extents = progressExtents(n->type, n->progressDirection, n->size, n->percent);
        double filled = extents["filled_extent"].num(), unfilled = extents["remaining_extent"].num();
        bool horizontal = n->progressDirection == "Left" || n->progressDirection == "Right";
        bool reverse = n->progressDirection == "Left" || n->progressDirection == "Up";
        n->chrome[0]->offset = horizontal ? Vec(reverse ? unfilled : 0, 0) : Vec(0, reverse ? unfilled : 0);
        n->chrome[1]->offset = horizontal ? Vec(reverse ? 0 : filled, 0) : Vec(0, reverse ? 0 : filled);
        n->chrome[0]->size = horizontal ? Vec(filled, n->size.y) : Vec(n->size.x, filled);
        n->chrome[1]->size = horizontal ? Vec(unfilled, n->size.y) : Vec(n->size.x, unfilled);
    }
    for (size_t i = 0; i < n->chrome.size(); ++i) layout(n->chrome[i]);
}
void UI::setText(Node *n, const std::string &text, bool localized) {
    n->text = localized ? localize(text, J::array(), n) : text;
    n->assigned = true;
    const Vec before = n->size;
    calculate(n);
    // C7-MTAIL-01: standalone TextButton setters own the measured text bounds.
    if (n->type == "TextButton") n->size = n->run.size;
    // C5i H06: a text extent change reflows its parent Stack (city-ribbon rows are never CalculateSize'd by the
    // source, yet keep their 20-unit row separation). Inferred from source + A5; native trigger NOT VERIFIED.
    if (n->parent && n->parent->type == "Stack" && (before.x != n->size.x || before.y != n->size.y)) {
        calculate(n->parent);
        layout(n->parent);
    } else layout(n);
}
std::string UI::localize(const std::string &text, const J &args, Node *n) {
    std::string value = locale.lookup(text, args);
    if (!locale.diagnostic.empty()) {
        issue("Locale.Lookup", locale.diagnostic, n); missing.a.back()["status"] = "DIAGNOSTIC";
    }
    return value;
}
Database &UI::textData() {
    if (!textDatabase) {
        const J &snapshot = vfs.profile["database"];
        std::string path = snapshot["file"].str(); requireOutputPath(path);
        require(hash(readFile(path)) == snapshot["sha256"].str(), "text database snapshot hash mismatch");
        textDatabase = new Database(path);
    }
    return *textDatabase;
}
bool UI::inlineColor(const std::string &name, Color &result) {
    J args = J::array(); args.add(name);
    J rows = textData().query("SELECT Red, Green, Blue, Alpha FROM Colors WHERE Type=?", args);
    if (rows.a.empty()) return false;
    require(rows.a.size() == 1, "ambiguous inline named color " + name);
    result = Color(rows[0]["Red"].num(), rows[0]["Green"].num(), rows[0]["Blue"].num(), rows[0]["Alpha"].num()); return true;
}
J UI::inlineIcon(const std::string &name) {
    J args = J::array(); args.add(name);
    J rows = textData().query("SELECT m.IconMapping AS glyph, m.IconFontTexture AS font_texture, "
        "t.IconFontTextureFile AS font_file FROM IconFontMapping m JOIN IconFontTextures t "
        "ON m.IconFontTexture=t.IconFontTexture WHERE m.IconName=?", args);
    if (rows.a.empty()) return J();
    require(rows.a.size() == 1, "ambiguous inline icon/font data " + name);
    // Resolve real installed font bytes now, even for a token-only data probe.
    vfs.font(rows[0]["font_file"].str()).glyph((unsigned)rows[0]["glyph"].num());
    return rows[0];
}
void UI::initialize(Node *n) {
    if (n->defer || n->initialized || (n->luaFailed && !vfs.profile["m2"].boolean()))
        return;
    for (size_t i = 0; i < n->children.size(); ++i)
        initialize(n->children[i]);
    for (size_t i = 0; i < n->chrome.size(); ++i) initialize(n->chrome[i]);
    if (n->luaFailed) return;
    n->initialized = true;
    if (n->isContext() && hooks) {
        hooks->initialize(n);
        // Failed-load recovery is UNKNOWN; retain the failure without retrying or notifying success.
        if (n->luaFailed) {
            n->initialized = false;
            return;
        }
        if (n->handlers.count("show")) {
            J a = J::array();
            a.add(n->hidden);
            a.add(true);
            hooks->invoke(n, n->handlers["show"], a);
        }
    }
}
void UI::destroy(Node *n) {
    if (!n->alive)
        return;
    tooltipDestroyed(n);
    if (focus == n) focus = NULL;
    if (rightCapture == n) rightCapture = NULL;
    if (!n->luaFailed && hooks && n->handlers.count("shutdown"))
        hooks->invoke(n, n->handlers["shutdown"], J::array());
    for (size_t i = 0; i < n->children.size(); ++i)
        destroy(n->children[i]);
    for (size_t i = 0; i < n->chrome.size(); ++i) destroy(n->chrome[i]);
    if (hooks)
        hooks->cleanup(n);
    n->alive = false;
}
void UI::setHide(Node *n, bool hide) {
    require(n && n->alive, "SetHide destroyed/missing control");
    n->hidden = hide;
    if (tipTarget && !tipTarget->visible()) clearTooltip();
    if (n->defer && !hide) {
        n->defer = false;
        const J *record = vfs.context(n->instance);
        require(record != NULL, "deferred context absent from manifest");
        Xml x = vfs.xml((*record)["xml"].str());
        apply(n, x);
        append(n, x.children, false);
        std::vector<Xml>().swap(n->xml.children);  // C5w: see create()
        const J &lua = (*record)["paired_lua_candidates"];
        if (lua.a.size() == 1)
            n->luaSource = vfs.resolve(lua[0].str());
        initialize(n);
    } else if (n->initialized && hooks && n->handlers.count("show")) {
        J a = J::array();
        a.add(hide);
        hooks->invoke(n, n->handlers["show"], a);
    }
}
void UI::queue(Node *n, unsigned p) {
    require(n != NULL, "QueuePopup nil");
    if (p == 10000)
        p = 0;
    else if (p == 9999)
        p = popups.empty() ? 0 : popups[0].second;
    size_t old = popups.size();
    for (size_t i = 0; i < popups.size(); ++i)
        if (popups[i].first == n) {
            if (p < popups[i].second)
                return;
            old = i;
            break;
        }
    Node *previous = popups.empty() ? NULL : popups[0].first;
    size_t pos = 0;
    while (pos < popups.size() && popups[pos].second > p)
        ++pos;
    bool newHead = pos == 0;
    size_t originalSize = popups.size();
    bool replacement = old < originalSize;
    popups.insert(popups.begin() + pos, std::make_pair(n, p));
    if (old < originalSize && pos <= old) ++old;
    if (newHead && previous) {
        previous->popupActive = false;
        setHide(previous, true);
    }
    if (newHead) {
        n->popupActive = true;
        setHide(n, false);
    }
    require(popups.size() == originalSize+1 && pos < popups.size() && popups[pos].first == n,
        "C5B-POPUP: reentrant context queue mutation is not qualified");
    if (replacement) {
        require(popups[old].first == n, "C5B-POPUP: replacement entry changed during callbacks");
        popups.erase(popups.begin() + old);
    }
}
void UI::dequeue(Node *n) {
    for (size_t i = 0; i < popups.size(); ++i)
        if (popups[i].first == n) {
            n->popupActive = false;
            setHide(n, true);
            popups.erase(popups.begin() + i);
            if (i == 0 && !popups.empty()) {
                popups[0].first->popupActive = true;
                setHide(popups[0].first, false);
            }
            return;
        }
}
Node *UI::lookup(Node *n, const std::string &path) const {
    if (path.empty())
        return n;
    size_t at = 0;
    if (path[0] == '/') {
        n = root;
        at = 1;
        size_t slash = path.find('/', at);
        std::string name = path.substr(at, slash == std::string::npos ? slash : slash-at);
        if (leaderRoot && (name == leaderRoot->id || name == leaderRoot->instance)) n = leaderRoot;
    }
    while (at < path.size() && n) {
        size_t end = path.find('/', at);
        std::string part = path.substr(at, end == std::string::npos ? end : end - at);
        if (part == "..")
            n = n->parent ? n->parent : n;
        else if (part == n->id) {
        } else if (n->controls.count(part))
            n = n->controls.find(part)->second;
        else {
            Node *found = NULL;
            for (size_t i = 0; i < n->children.size(); ++i)
                if (n->children[i]->id == part) {
                    found = n->children[i];
                    break;
                }
            n = found;
        }
        if (end == std::string::npos)
            break;
        at = end + 1;
    }
    return n;
}
void UI::tick(Node *n, double delta) {
    if (n == root && vfs.profile["play"].boolean() && hooks && !hooks->backgroundCallbacksReady()) clearTooltip();
    if (!n->visible())
        return;
    if (n->animated() && n->animationReady) {
        try { stepAnimation(n, (float)delta); n->animationFailure.clear(); }
        catch (const std::exception &e) { n->animationFailure = e.what(); issue("animation step", e.what(), n); }
    }
    if (!n->luaFailed && hooks && n->isContext() && n->handlers.count("postinit")) {
        hooks->invoke(n, n->handlers["postinit"], J::array());
        // POSTINIT-05 / Q-114: clear the current slot after the call, including a self-replacement.
        std::map<std::string, int>::iterator pending = n->handlers.find("postinit");
        if (pending != n->handlers.end()) {
            hooks->releaseCallback(pending->second);
            n->handlers.erase(pending);
        }
    }
    // A returned production choice needs CityView's deferred refresh before the user can answer.
    // Other updates stay registered until idle; transaction guards apply to every context.
    if (!n->luaFailed && hooks && n->handlers.count("update") &&
        (!vfs.profile["play"].boolean() || hooks->backgroundCallbacksReady(n))) {
        J a = J::array();
        a.add(delta);
        hooks->invoke(n, n->handlers["update"], a);
    }
    for (size_t i = 0; i < n->children.size(); ++i)
        if (!n->children[i]->popupActive)
            tick(n->children[i], delta);
    if (n == root && !popups.empty() && popups[0].first != root)
        tick(popups[0].first, delta);
    if (n == root && vfs.profile["play"].boolean() && tipPointerKnown) tipElapsed += std::max(0.0, delta);
}
bool UI::input(Node *n, unsigned msg, int wp, int lp) {
    if (!n->visible())
        return false;
    for (size_t i = n->children.size(); i > 0; --i)
        if (input(n->children[i - 1], msg, wp, lp))
            return true;
    if (n->consume)
        return true;
    if (hooks && n->handlers.count("input")) {
        J a = J::array();
        a.add(msg);
        a.add(wp);
        a.add(lp);
        return hooks->invoke(n, n->handlers["input"], a).boolean();
    }
    return false;
}
bool UI::mouse(Node *n, unsigned msg, Vec p, const Rect &clip) {
    bool entry=n==root || (!popups.empty() && n==popups[0].first);
    if(entry) tooltipInput(msg,p);
    if(entry && msg==WM_RBUTTONDOWN) rightCapture=NULL;
    struct ReleaseRight {
        Node **capture;
        explicit ReleaseRight(Node **value) : capture(value) {}
        ~ReleaseRight() { if(capture) *capture=NULL; }
    } release(entry && msg==WM_RBUTTONUP ? &rightCapture : NULL);
    if (!n->visible())
        return false;
    // Match draw traversal: ordinary containers do not clip their children.
    Rect panelClip = clip;
    if (n->type == "ScrollPanel") {
        panelClip = intersect(clip, n->rect);
        if (!flag(n->xml.get("FullClip"))) {
            if (n->vertical) { panelClip.x = 0; panelClip.w = screen.x; }
            else { panelClip.y = 0; panelClip.h = screen.y; }
        }
    }
    for (size_t i = n->children.size(); i > 0; --i) {
        Node *child = n->children[i - 1];
        if (n->type == "Stack" && (child->size.x == 0 || child->size.y == 0)) continue;
        Rect childClip = clip;
        if (n->type == "ScrollPanel") {
            if (!child->outsideX && !child->outsideY) childClip = panelClip;
        } else if (n->type != "Stack" && child->noClip) childClip = Rect(0, 0, screen.x, screen.y);
        if (mouse(child, msg, p, childClip))
            return true;
    }
    bool inside = hit(n->rect, p, clip);
    if (msg == 512) {
        // C5v (DECLARED; C2-INPUT-07 leaves enter/exit timing UNKNOWN): a hover change on a mouse move invokes the
        // registered eMouseEnter (5) / eMouseExit (6) callback with the C2-INPUT-03 arguments (CP InGame edge scrolling).
        int slot = inside && !n->hover ? 5 : !inside && n->hover ? 6 : -1;
        n->hover = inside;
        if (slot >= 0 && hooks && n->callbacks.count(slot)) {
            J a = J::array(); a.add(n->void1); a.add(n->void2);
            J control = J::object(); control["control"] = n->id; a.add(control); a.add(p.x - n->rect.x); a.add(p.y - n->rect.y);
            hooks->invoke(n, n->callbacks[slot], a);
        }
    }
    if (vfs.profile["play"].boolean() && !m2DrawIncluded(*this,n)) return false;
    if (n->button() && !n->disabled) {
        if(msg==WM_RBUTTONDOWN && inside) { rightCapture=n;return true; }
        if(msg==WM_RBUTTONUP && inside) {
            if(rightCapture==n && hooks && n->callbacks.count(2)) {
                J a=J::array();a.add(n->void1);a.add(n->void2);
                J control=J::object();control["control"]=n->id;a.add(control);
                a.add(p.x-n->rect.x);a.add(p.y-n->rect.y);
                hooks->invoke(n,n->callbacks[2],a);
            }
            return true;
        }
        if (msg == 513 && inside) {
            n->armed = true;
            return true;
        }
        if (msg == 514) {
            bool click = n->armed && inside;
            n->armed = false;
            if (click && hooks && n->callbacks.count(0)) {
                J a = J::array();
                a.add(n->void1);
                a.add(n->void2);
                J control = J::object();
                control["control"] = n->id;
                a.add(control);
                a.add(p.x - n->rect.x);
                a.add(p.y - n->rect.y);
                hooks->invoke(n, n->callbacks[0], a);
            }
            if (click)
                return true;
        }
    }
    return inside && (msg == 512 ? n->consumeOver : n->consumeButton);
}
void windowInput(UI &ui, const MSG &message) {
    Node *receiver = ui.popups.empty() ? ui.root : ui.popups[0].first;
    if(message.message==WM_CANCELMODE || message.message==WM_CAPTURECHANGED || message.message==WM_MOUSELEAVE ||
       message.message==WM_KILLFOCUS || (message.message==WM_ACTIVATEAPP && !message.wParam)) {
        ui.rightCapture=NULL;ui.tooltipInput(WM_MOUSELEAVE,Vec());return;
    }
    if (message.message == WM_MOUSEMOVE || message.message == WM_LBUTTONDOWN || message.message == WM_LBUTTONUP ||
        message.message == WM_RBUTTONDOWN || message.message == WM_RBUTTONUP)
        ui.mouse(receiver, message.message, mousePoint(Vec((short)LOWORD(message.lParam), (short)HIWORD(message.lParam)), ui.scale),
            Rect(0, 0, ui.screen.x, ui.screen.y));
    else if (message.message == WM_KEYDOWN || message.message == WM_KEYUP)
        ui.input(receiver, message.message, (int)message.wParam, (int)message.lParam);
}
// C2-TEXT-27–29: TextRun is the measured built-in label; its anchor basis is its button.
Rect captionRect(const Node &n) {
    return Rect(n.rect.x + anchor(n.size.x, n.run.size.x, floor(n.textOffset.x), 'C', false),
                n.rect.y + anchor(n.size.y, n.run.size.y, floor(n.textOffset.y), 'C', false),
                n.run.size.x, n.run.size.y);
}
void UI::drawText(Renderer &r, Node *n, Vec origin, const Rect &clip, double opacity) {
    std::string style = n->fontStyle.empty() ? "Base" : n->fontStyle;
    size_t layerCount = 0;
    for (size_t k = 0; k < n->run.glyphs.size(); ++k) {
        const TextGlyph &p = n->run.glyphs[k];
        if (p.icon) continue;
        const Font &font = *p.font;
        const std::string &selected = font.styleNames[namedStyleIndex(font.styleNames, style)];
        require(font.layers.count(selected) != 0, "UNKNOWN font style without layers");
        layerCount = std::max(layerCount, font.layers.find(selected)->second.size());
    }
    for (size_t reverse = std::max(size_t(1), layerCount); reverse > 0; --reverse) {
        size_t i = reverse - 1;
        for (size_t k = 0; k < n->run.glyphs.size(); ++k) {
            const TextGlyph &p = n->run.glyphs[k]; const Font &f = *p.font;
            std::string texture;
            if (p.icon) {
                if (i != 0) continue;
                require(f.textures.size() == 1, "UNKNOWN inline icon texture selection");
                texture = f.textures.begin()->second;
            } else {
                const std::string &selected = f.styleNames[namedStyleIndex(f.styleNames, style)];
                const std::vector<Xml> &layers = f.layers.find(selected)->second;
                if (i >= layers.size()) continue;
                std::string name = layers[i].get("tex");
                require(f.textures.count(name) != 0, "ggxml texture reference");
                texture = f.textures.find(name)->second;
            }
            Texture &t = vfs.texture(texture);
            Color c = i == 0 ? p.primary : i == 1 ? p.secondary : i == 2 ? p.tertiary : n->palette[3]; c.a *= opacity;
            const Glyph &g = *p.glyph;
            if ((!p.icon && g.ch == 32) || g.w == 0 || g.h == 0) continue;
            Rect dest = inlineGlyphQuad(g, f.spacing, p.icon ? n->run.baseline : 0, f.baseline(),
                                        Vec(origin.x + p.x, origin.y + p.y));
            Rect src((g.u - f.spacing) * double(t.w) / f.w, (g.v - f.spacing) * double(t.h) / f.h,
                     (g.w + 2 * f.spacing) * double(t.w) / f.w, (g.h + 2 * f.spacing) * double(t.h) / f.h);
            r.sprite(t, dest, src, c, clip);
            Rect visible=intersect(dest,clip);
            if(c.a>0 && visible.w>0 && visible.h>0) {
                J &bounds=n->renderObservation["text_draw_bounds"];
                if(bounds.type==J::Null) bounds=visible.json();
                else {
                    double left=std::min(bounds[0].num(),visible.x),top=std::min(bounds[1].num(),visible.y);
                    double right=std::max(bounds[0].num()+bounds[2].num(),visible.x+visible.w),bottom=std::max(bounds[1].num()+bounds[3].num(),visible.y+visible.h);
                    bounds=numbers(left,top,right-left,bottom-top);
                }
                n->renderObservation["text_draw_alpha"]=std::max(n->renderObservation["text_draw_alpha"].num(),c.a);
            }
        }
    }
}
void UI::collectDraw(Node *n, std::vector<DrawItem> &items, const Rect *clip, double opacity, bool popupPass, bool recordObservation) {
    // C5e owns a separate leader application view. Its original foreground
    // context (including the reparented CivPanel) replaces the ordinary HUD.
    // The renderer's clear supplies the declared flat backdrop, without 3D.
    if (n == root && !popupPass && leaderRoot && !popups.empty()) {
        for (Node *owner = popups[0].first; owner; owner = owner->parent) if (owner == leaderRoot) {
            collectDraw(popups[0].first, items, NULL, 1, true, recordObservation);
            return;
        }
    }
    if (!n->alive || n->hidden || (n->hoverOnly && (!n->parent || !n->parent->hover)))
        return;
    if (n->type == "WorldAnchor" && (n->worldAnchor["culled"].boolean() || n->worldAnchor["unresolved_z"].boolean())) return;
    if (n->percentUnknown) return;
    opacity = n->type == "TextureBar" || n->type == "Bar" || (n->parent && n->parent->type == "Bar")
        ? (double)((float)opacity * (float)n->alpha) : opacity * n->alpha;
    if (recordObservation) {
        n->renderObservation = J::object();
        n->renderObservation["incoming_clip"] = clip ? clip->json() : J();
        n->renderObservation["branch_opacity"] = opacity;
    }
    if (!n->animationFailure.empty()) {
        if (recordObservation) {
            n->renderObservation["draw_status"]["branch"] = "NOT RUN: unsupported animation";
            n->renderObservation["draw_error"]["branch"] = n->animationFailure;
        }
        return;
    }
    Rect viewport(0, 0, screen.x, screen.y), primitiveClip = clip ? *clip : viewport;
    // C2-STYLE-12: grid/image first; GridButton caption follows ordinary children.
    items.push_back(DrawItem(n, primitiveClip, false, opacity, clip != NULL));
    bool text = n->assigned && (n->type == "Label" || n->button()) && !(n->button() && n->caption);
    if (text && n->type != "GridButton") items.push_back(DrawItem(n, primitiveClip, true, opacity));
    if (n->button() && n->caption && n->type != "GridButton") collectDraw(n->caption, items, clip, opacity, popupPass, recordObservation);
    Rect panelClip;
    if (n->type == "ScrollPanel") {
        panelClip = clip ? intersect(*clip, n->rect) : n->rect;
        if (!flag(n->xml.get("FullClip"))) {
            if (n->vertical) { panelClip.x = 0; panelClip.w = screen.x; }
            else { panelClip.y = 0; panelClip.h = screen.y; }
        }
    }
    if (recordObservation)
        n->renderObservation["children_clip"] = n->type == "ScrollPanel" ? panelClip.json() : clip ? clip->json() : J();
    if (n->type == "Bar" && n->chrome.size() == 2) {
        collectDraw(n->chrome[1], items, clip, opacity, popupPass, recordObservation);
        collectDraw(n->chrome[0], items, clip, opacity, popupPass, recordObservation);
    }
    for (size_t i = 0; i < n->children.size(); ++i) {
        Node *child = n->children[i];
        if (n->type == "Stack" && (child->size.x == 0 || child->size.y == 0)) continue;
        bool queued = false;
        for (size_t j = 0; j < popups.size(); ++j) if (popups[j].first == child) queued = true;
        if (queued) continue;
        const Rect *next = clip;
        // C2-LAYOUT-10–14: only specialized panels establish clips; NoClip is caller dispatch.
        if (n->type == "ScrollPanel") {
            if (!child->outsideX && !child->outsideY) next = &panelClip;
        } else if (n->type != "Stack" && child->noClip) next = NULL;
        collectDraw(child, items, next, opacity, popupPass, recordObservation);
    }
    for (size_t i = 0; i < n->chrome.size(); ++i)
        if (n->type != "Bar" &&
            !(n->button() && n->type != "GridButton" && n->chrome[i] == n->caption)) collectDraw(n->chrome[i], items, clip, opacity, popupPass, recordObservation);
    if (text && n->type == "GridButton") items.push_back(DrawItem(n, primitiveClip, true, opacity));
    if (n == root && !popupPass && !popups.empty() && popups[0].first != root)
        collectDraw(popups[0].first, items, NULL, 1, true, recordObservation);
}
void UI::draw(Renderer &r, Node *rootNode, const Rect *incoming, double branchOpacity, bool popupPass) {
    std::vector<DrawItem> items;
    if (rootNode == root && !popupPass) tooltipFrame();
    collectDraw(rootNode, items, incoming, branchOpacity, popupPass);
    if (rootNode == root && !popupPass && tipContent && tooltipContext && tipRoot->visible()) {
        Rect viewport(0,0,screen.x,screen.y);
        collectDraw(tooltipContext, items, &viewport);
    }
    std::set<Node *> failed;
    for (size_t item = 0; item < items.size(); ++item) {
        Node *n = items[item].node;
        if (!m2DrawIncluded(*this,n)) continue;
        const char *part = items[item].caption ? "caption" : "geometry";
        if (items[item].caption && failed.count(n)) {
            n->renderObservation["draw_status"][part] = "SKIPPED after geometry failure"; continue;
        }
        n->renderObservation["draw_status"][part] = "ATTEMPTED";
        n->renderObservation["draw_error"][part] = J();
        const Rect &clip = items[item].clip;
        double opacity = items[item].opacity;
        Color c = n->color;
        c.a *= opacity;
        try {
            if (n->externalTextureHandle != 0) throw std::runtime_error("CL-C4G-WORLD-C6: external texture resource not installed in renderer");
            if (n->type == "Meter") n->renderObservation["meter_submission"] = meterSubmission(*n);
            if (n->type == "FlipAnim" && !n->explicitFlipFrame)
                throw std::runtime_error("UNKNOWN MEASURE-C4C-FLIP: original animation phase; explicit frame geometry implemented");
            if (n->type == "ReplayMap") throw std::runtime_error("UNKNOWN MEASURE-C4C-REPLAY: renderer and Lua returns");
            if (n->type == "Meter")
                throw std::runtime_error("UNKNOWN MEASURE-C4S-METER radial raster; arithmetic state retained");
            if (n->type == "TextureBar") {
                Texture &t = vfs.progressTexture(n->texture);
                J submission = textureBarSubmission(*n, opacity);
                bool smooth = items[item].clipped && vfs.profile["launcher_settings"]["launcher"]["smooth"].str() == "1";
                submission["dispatch"] = items[item].clipped ? "clip" : "ordinary";
                submission["sampling"] = smooth ? "clamped alpha-weighted four taps" : "native point wrap";
                submission["clip"] = clip.json(); submission["resource"] = vfs.resolve(n->texture);
                submission["resource_sha256"] = hash(vfs.read(submission["resource"].str()));
                submission["texture_header"] = t.header;
                submission["uploaded_mip_levels"] = 1 + (int)t.rgbaMips.size();
                if (t.header["paired"].boolean())
                    submission["index_sha256"] = hash(vfs.read(t.header["companion_source"].str()));
                for (size_t i = 0; i < submission["pieces"].a.size(); ++i) {
                    const J &piece = submission["pieces"][i];
                    const J &d = piece["destination"], &uv = piece["uv_origin_extent"], &rgba = piece["rgba"];
                    r.progressSprite(t, Rect(d[0].num(), d[1].num(), d[2].num(), d[3].num()),
                        Rect(uv[0].num(), uv[1].num(), uv[2].num(), uv[3].num()),
                        Color(rgba[0].num(), rgba[1].num(), rgba[2].num(), rgba[3].num()), (float)opacity, clip, smooth);
                }
                n->renderObservation["texturebar_submission"] = submission;
                n->renderObservation["draw_status"][part] = "DRAWN";
                continue;
            }
            if (items[item].caption) {
                Vec at(n->rect.x, n->rect.y);
                if (n->type == "GridButton") {
                    Rect caption = captionRect(*n); at = Vec(caption.x, caption.y);
                    n->renderObservation["caption_parent"] = n->id;
                    n->renderObservation["caption_anchor"] = "C,C";
                } else if (n->button()) {
                    at.x += anchor(n->size.x, n->run.size.x, 0, 'C', false) + n->textOffset.x;
                    at.y += anchor(n->size.y, n->run.size.y, 0, 'C', false) + n->textOffset.y;
                }
                n->renderObservation["text_origin"] = at.json();
                n->renderObservation["text_size"] = n->run.size.json();
                n->renderObservation["text_baseline"] = n->run.baseline;
                drawText(r, n, at, clip, opacity);
                n->renderObservation["draw_status"][part] = "DRAWN";
                continue;
            }
            if (n->type == "ScrollAnim") throw std::runtime_error("UNKNOWN MEASURE-C2B-SCROLL: visible ScrollAnim pixels/phase");
            if ((n->type == "Box" || n->type == "ColorBox" || n->type == "BoxButton") && !flag(n->xml.get("HideBox"))) {
                if (n->parent && n->parent->type == "Bar") r.progressBox(n->rect, n->color, (float)opacity, clip);
                else r.box(n->rect, c, clip);
            }
            std::string texture =
                n->type == "Grid" || n->type == "GridButton" ? n->grid.get("Texture", n->texture) : n->texture;
            if (!texture.empty()) {
                Texture &t = vfs.texture(texture);
                n->renderObservation["texture_extent"] = numbers(t.w, t.h);
                n->renderObservation["texture_format"] = t.format;
                if (n->type == "Grid" || n->type == "GridButton" || n->type == "Slider") {
                    std::map<std::string, ImageRegions> pieces = nineRegions(n->grid, n->size, screen,
                                                                             n->noStateChange ? 0
                                                                             : n->disabled    ? 3
                                                                             : n->armed       ? 2
                                                                             : n->hover       ? 1
                                                                                              : 0);
                    for (std::map<std::string, ImageRegions>::iterator i = pieces.begin(); i != pieces.end();
                         ++i) {
                        ImageRegions p = i->second;
                        p.dest.x += n->rect.x;
                        p.dest.y += n->rect.y;
                        n->renderObservation["grid_regions"][i->first]["source"] = p.source.json();
                        n->renderObservation["grid_regions"][i->first]["destination"] = p.dest.json();
                        r.sprite(t, p.dest, p.source, c, clip);
                    }
                } else {
                    ImageRegions p = imageRegions(n->size, Vec(t.w, t.h), n->textureOffset, n->stretch,n->layoutScale);
                    if (n->textureNormalized) p.source = Rect(n->normalizedOrigin.x*t.w, n->normalizedOrigin.y*t.h,
                                                             n->normalizedExtent.x*t.w, n->normalizedExtent.y*t.h);
                    p.dest.x += n->rect.x;
                    p.dest.y += n->rect.y;
                    n->renderObservation["image_source"] = p.source.json();
                    n->renderObservation["image_destination"] = p.dest.json();
                    r.sprite(t, p.dest, p.source, c, clip);
                }
            }
            n->renderObservation["draw_status"][part] = "DRAWN";
        } catch (const std::exception &e) {
            failed.insert(n);
            n->renderObservation["draw_status"][part] = "FAILED";
            n->renderObservation["draw_error"][part] = e.what();
            issue("render", e.what(), n);
        }
    }
}
J UI::dump(Node *n) const {
    J r = J::object();
    r["id"] = n->id;
    r["type"] = n->type;
    r["instance"] = n->instance;
    r["rect"] = n->rect.json();
    r["offset"] = n->offset.json();
    r["anchor"] = std::string(1, n->anchorX) + "," + n->anchorY;
    r["anchor_outside"] = numbers(n->outsideX, n->outsideY);
    r["no_clip"] = n->noClip;
    r["stack_growth"] = n->growth;
    r["stack_padding"] = n->padding;
    r["text_offset"] = n->textOffset.json();
    r["texture_offset"] = n->textureOffset.json();
    if (n->textureNormalized) {
        r["texture_source_extent"] = n->textureExtent.json();
        r["normalized_extent"] = n->normalizedExtent.json(); r["normalized_origin"] = n->normalizedOrigin.json();
    }
    r["stretch"] = n->stretch;
    if (n->visible()) r["render_observation"] = n->renderObservation;
    if (n->type == "WorldAnchor") r["world_anchor"] = n->worldAnchor;
    r["hidden"] = n->hidden;
    r["visible"] = n->visible();
    r["active_popup"] = n->popupActive;
    r["physical_rect"] = numbers(n->rect.x * scale, n->rect.y * scale, n->rect.w * scale, n->rect.h * scale);
    r["deferred"] = n->defer;
    r["initialized"] = n->initialized;
    r["lua_failed"] = n->luaFailed;
    if (n->animated()) {
        r["animation"]["ready"] = n->animationReady; r["animation"]["progress"] = n->animationProgress;
        r["animation"]["pause"] = n->animationPause; r["animation"]["reverse"] = n->animationReverse;
        r["animation"]["stopped"] = n->animationStopped; r["animation"]["alpha"] = n->alpha;
        r["animation"]["phase"] = n->animationReady ? "explicit state; supplied driver delta" : "UNKNOWN native initial phase; retained M1 static state";
    }
    std::string texture =
        n->type == "Grid" || n->type == "GridButton" ? n->grid.get("Texture", n->texture) : n->texture;
    r["texture"] = texture.empty() ? J() : J(texture);
    r["text"] = n->assigned ? J(n->text) : J();
    r["font"] = n->font;
    r["font_style"] = n->fontStyle;
    r["xml_offset"] = (double)n->xml.sourceOffset;
    r["xml_line"] = (int)n->xml.sourceLine;
    if (n->assigned && n->run.mixedFonts) {
        r["inline_icons"] = J::array();
        for (size_t i = 0; i < n->run.glyphs.size(); ++i) {
            const TextGlyph &p = n->run.glyphs[i]; if (!p.icon) continue;
            J icon = J::object(); icon["glyph"] = p.glyph->ch;
            icon["pen"] = numbers(p.x, p.y);
            icon["quad"] = inlineGlyphQuad(*p.glyph, p.font->spacing, n->run.baseline, p.font->baseline(), Vec(p.x, p.y)).json();
            icon["advance"] = p.glyph->advance();
            icon["layout"] = "C4-RICHTEXT bounded bitmap geometry";
            icon["pixels"] = "NOT VERIFIED"; r["inline_icons"].add(icon);
        }
    }
    if (n->type == "ReplayMap") r["replay"] = n->replay;
    if (n->type == "FlipAnim") {
        r["flip_frame"] = n->flipFrame; r["flip_rate"] = n->flipRate;
        r["flip_phase"] = n->explicitFlipFrame ? "explicit SetFrame" : "UNKNOWN original animation phase";
    }
    if (!n->hideOnHover.empty()) {
        r["hide_on_hover_children"] = (int)n->hideOnHover.size();
        r["hover_transition"] = "UNKNOWN MEASURE-C4C-HOVER";
    }
    if (n->type == "Bar" || n->type == "TextureBar" || n->type == "Meter") {
        r["percent"] = n->percentAssigned ? J(n->percent) : J();
        r["next_percent"] = n->nextPercentAssigned ? J(n->nextPercent) : J();
        r["progress_direction"] = n->progressDirection;
    }
    r["source"] = n->source;
    r["lua_source"] = n->luaSource;
    r["children"] = J::array();
    for (size_t i = 0; i < n->children.size(); ++i)
        r["children"].add(dump(n->children[i]));
    r["chrome"] = J::array();
    for (size_t i = 0; i < n->chrome.size(); ++i) r["chrome"].add(dump(n->chrome[i]));
    r["disabled"] = n->disabled;
    r["checked"] = n->checked;
    r["value"] = n->value;
    r["internal_size"] = n->internal.json();
    r["content_translation"] = n->translation.json();
    return r;
}
J constants() {
    J c = J::object();
    c["ContentType"] = parseJson("{\"COMMON\":0,\"GAMEPLAY\":1,\"UISKIN\":2}");
    const char *mouse[] = {"eLClick", "eLDblClick",  "eRClick",   "eMClick",
                           "eWheel",  "eMouseEnter", "eMouseExit"};
    for (int i = 0; i < 7; ++i)
        c["Mouse"][mouse[i]] = i;
    const char *events[] = {"MouseMove",   "LButtonDown",        "LButtonUp",          "LButtonDoubleClick",
                            "RButtonDown", "RButtonUp",          "RButtonDoubleClick", "MButtonDown",
                            "MButtonUp",   "MButtonDoubleClick", "MouseWheel"};
    for (int i = 0; i < 11; ++i)
        c["MouseEvents"][events[i]] = 512 + i;
    c["KeyEvents"]["KeyDown"] = 256;
    c["KeyEvents"]["KeyUp"] = 257;
    const char *keys[] = {"VK_ESCAPE", "VK_RETURN", "VK_TAB", "VK_SPACE", "VK_UP", "VK_DOWN"};
    int vals[] = {27, 13, 9, 32, 38, 40};
    for (int i = 0; i < 6; ++i)
        c["Keys"][keys[i]] = vals[i];
    // C5v (DECLARED): the in-game handlers (VP WorldView.lua:158-227 camera keys, Squads digits) compare the raw
    // WM_KEYDOWN wParam with further Keys names; they carry the Win32 virtual-key codes, as the six menu constants do.
    const char *more[] = {"VK_LEFT", "VK_RIGHT", "VK_PRIOR", "VK_NEXT", "VK_OEM_PLUS", "VK_OEM_MINUS", "VK_OEM_3", "VK_BACK", "VK_DELETE", "VK_HOME", "VK_END", "VK_SHIFT", "VK_CONTROL"};
    int moreVals[] = {37, 39, 33, 34, 187, 189, 192, 8, 46, 36, 35, 16, 17};
    for (int i = 0; i < 13; ++i) c["Keys"][more[i]] = moreVals[i];
    for (char k = 'A'; k <= 'Z'; ++k) c["Keys"][std::string(1, k)] = (int)k;
    for (char k = '0'; k <= '9'; ++k) c["Keys"][std::string(1, k)] = (int)k;
    for (int k = 1; k <= 12; ++k) c["Keys"]["VK_F" + J(k).dump()] = 111 + k;
    for (int k = 0; k <= 9; ++k) c["Keys"]["VK_NUMPAD" + J(k).dump()] = 96 + k;
    const char *state[] = {"eNormal", "eMouseOver", "eMouseDown", "eDisabled"};
    for (int i = 0; i < 4; ++i)
        c["ButtonStates"][state[i]] = i;
    // C5x (LA1, UI-C7C-POPUP-ENUM): all 70 queue priorities from the contract, one source, every profile.
    static const J popups = jsonFile("client/spec/c7c-popup-data.json")["priorities"];
    for (size_t i = 0; i < popups.a.size(); ++i) c["PopupPriority"][popups[i]["name"].str()] = popups[i]["value"];
    // LA1's public EXE registration values; no aliases or loaded-state dependency.
    static const J enums = jsonFile("client/spec/la1-exe-enums.json")["tables"];
    const char *enumTables[] = {"GameViewTypes", "EndGameTypes", "NetKicked"};
    for (int i = 0; i < 3; ++i) c[enumTables[i]] = enums[enumTables[i]];
    const char *sys[] = {"ScreenResize", "ReloadUI", "ReprocessAnchoring", "BulkHideUI",
                         "BulkShowUI",   "UnloadUI", "RestoreUI"};
    for (int i = 0; i < 7; ++i)
        c["SystemUpdateUIType"][sys[i]] = i;
    return c;
}
void uiSelfTest() {
    std::string metrics="<glyphgen><textures width='8' height='8'/><glyphs ascent='13' descent='2'><glyph ch='46' b='5'/><glyph ch='65' b='13'/></glyphs></glyphgen>";
    Font font(Bytes(metrics.begin(),metrics.end()));
    TextRun fitting = measure(font, "A[NEWLINE]A", -1, 15, 0);
    require(!fitting.truncated && fitting.size.x == 13, "C4l truncation measures maximum explicit line width");
    TextRun truncated = measure(font, "A[NEWLINE]AAAA", -1, 30, 0);
    require(truncated.truncated && truncated.visible == "A\nA..." && truncated.lineWidths.size() == 2 && truncated.lineWidths[1] == 28,
            "C4l truncation resets the pen at explicit newline and stops at first rejected glyph");
    Locale locale;
    require(locale.lookup("{plain:upper}", J::array()) == "PLAIN" && locale.diagnostic.empty(), "named upper needs no positional argument");
    require(locale.lookup("{plain: upper}", J::array()) == "PLAIN", "C7 case transform permits the published leading space");
    bool unicodeRefused = false;
    try { locale.lookup("{\xC3\xA9: upper}", J::array()); } catch (const std::exception &) { unicodeRefused = true; }
    require(unicodeRefused, "XML case must not pretend to convert unsupported non-ASCII text");
    require(locale.lookup("prefix {1_Name} suffix", J::array()).empty() && locale.diagnostic == "missing positional argument 1",
            "absent argument empties entire form with diagnostic");
    require(anchor(101, 20, 0, 'C', false) == 41 && anchor(101, 104, 0, 'C', false) == -2, "anchor ties");
    require(pair("20.5,10.25", Vec()).json().dump() == "[20,5]", "pair delimiter");
    require(mousePoint(Vec(-1, -3), 2).json().dump() == "[-1,-2]", "signed mouse floor");
    require(!hit(Rect(10, 10, 20, 20), Vec(30, 20), Rect(0, 0, 100, 100)), "hit exclusive upper edge");
    struct FailedHooks : Hooks {
        int starts, calls, cleanups;
        FailedHooks() : starts(0), calls(0), cleanups(0) {}
        void initialize(Node *n) {
            ++starts;
            n->luaFailed = true;
        }
        J invoke(Node *, int, const J &) {
            ++calls;
            return J();
        }
        void cleanup(Node *) { ++cleanups; }
    } hooks;
    Vfs v("", "", "client/spec");
    {
        UI icons(v,100,100,1,false);icons.root=new Node("Context");
        Node *anchor=new Node("WorldAnchor");anchor->parent=icons.root;icons.root->children.push_back(anchor);
        Node *icon=new Node("Button");icon->parent=anchor;anchor->children.push_back(icon);icon->rect=Rect(10,10,30,30);
        icon->toolTipString="resource";icon->toolTipEligible=true;
        for(int state=0;state<4;++state) {
            anchor->worldAnchor["qualified"]=true;anchor->worldAnchor["render_in_world"]=state==0;
            anchor->worldAnchor["culled"]=state==2;anchor->worldAnchor["unresolved_z"]=state==3;
            bool shown=state<2;icon->armed=icon->hover=false;
            require(anchor->visible()==shown && icon->visible()==shown,"world and strategic anchors preserve visibility; culled/unresolved children do not");
            icons.mouse(icons.root,WM_MOUSEMOVE,Vec(20,20),Rect(0,0,100,100));
            icons.mouse(icons.root,WM_LBUTTONDOWN,Vec(20,20),Rect(0,0,100,100));
            require(icon->hover==shown && icon->armed==shown,"culled resource children cannot receive hover/tooltip targeting or clicks");
            icons.mouse(icons.root,WM_LBUTTONUP,Vec(20,20),Rect(0,0,100,100));
        }
        anchor->type="Container";require(icon->visible(),"non-anchor visibility ignores anchor-only culling fields");
    }
    {
        // LoadScreen Continue sits below its short MainStack, over the minimap.
        UI clicks(v, 200, 200, 2, false);
        clicks.root = new Node("Context"); clicks.root->rect = Rect(0, 0, 100, 100);
        Node *background = new Node("Button"); background->parent = clicks.root;
        background->rect = Rect(0, 0, 100, 100); clicks.root->children.push_back(background);
        Node *stack = new Node("Stack"); stack->parent = clicks.root;
        stack->rect = Rect(20, 20, 10, 10); clicks.root->children.push_back(stack);
        Node *button = new Node("GridButton"); button->parent = stack;
        button->rect = Rect(20, 70, 30, 20); button->size = Vec(30, 20); stack->children.push_back(button);
        MSG message = {}; message.lParam = MAKELPARAM(60, 160); message.message = WM_LBUTTONDOWN;
        windowInput(clicks, message);
        require(button->armed && !background->armed, "visible out-of-stack Continue must receive the shared mouse input");
        message.message = WM_LBUTTONUP; windowInput(clicks, message);
        require(!button->armed, "Continue release clears the pressed state");
        stack->type = "ScrollPanel"; stack->xml.attr["FullClip"] = "1";
        message.message = WM_LBUTTONDOWN; windowInput(clicks, message);
        require(!button->armed && background->armed, "scroll-clipped controls must not intercept the mouse");
        message.message = WM_LBUTTONUP; windowInput(clicks, message);
    }
    {
        UI capture(v,200,200,2,false);capture.root=new Node("Context");capture.root->source="TopPanel.xml";
        Node *label=new Node("Label");label->parent=label->owner=capture.root;label->assigned=true;capture.root->children.push_back(label);
        J empty=m2DrawManifest(capture);
        require(empty.a.size()==1 && empty[0]["physical_draw_rect"].type==J::Null && empty[0]["effective_alpha"].num()==0,"unsubmitted caption has no measured glyph bounds");
        label->renderObservation["text_draw_bounds"]=numbers(1,2,3,4);label->renderObservation["text_draw_alpha"]=.5;
        J measured=m2DrawManifest(capture);
        require(measured[0]["physical_draw_rect"].dump()=="[2,4,6,8]" && measured[0]["effective_alpha"].num()==.5,"draw report scales observed glyph bounds despite zero control rectangle");
    }
    {
        // C2-LAYOUT-11–14: a generic NoClip removes inheritance, not a panel's own clip.
        UI clips(v, 100, 100, 1, false);
        clips.root = new Node("Container"); clips.root->size = Vec(100, 100);
        Node *panel = new Node("ScrollPanel"); panel->parent = clips.root; clips.root->children.push_back(panel);
        panel->size = Vec(40, 40); panel->offset = Vec(20, 20); panel->vertical = true; panel->noClip = true;
        panel->translation = Vec(0, -7);
        Node *container = new Node("Container"); container->parent = panel; panel->children.push_back(container);
        container->size = Vec(20, 20); container->noClip = true;
        Node *image = new Node("Image"); image->parent = container; container->children.push_back(image);
        image->size = Vec(10, 10); image->noClip = true;
        Node *outside = new Node("Image"); outside->parent = panel; panel->children.push_back(outside);
        outside->size = Vec(10, 10); outside->outsideY = true; outside->anchorY = 'B';
        clips.layout(clips.root);
        require(container->rect.y == 13 && outside->rect.y == 60, "scroll origin only applies to inside children");
        Rect incoming(30, 30, 20, 20); std::vector<DrawItem> items;
        clips.collectDraw(clips.root, items, &incoming);
        require(panel->renderObservation["incoming_clip"].type == J::Null &&
                container->renderObservation["incoming_clip"].dump() == "[0,20,100,40]" &&
                image->renderObservation["incoming_clip"].type == J::Null &&
                outside->renderObservation["incoming_clip"].type == J::Null, "nested caller-specific NoClip");
        panel->noClip = false; panel->vertical = false; items.clear();
        clips.collectDraw(clips.root, items, &incoming);
        require(container->renderObservation["incoming_clip"].dump() == "[30,0,20,100]" &&
                outside->renderObservation["incoming_clip"].dump() == incoming.json().dump(), "horizontal panel resets only unconstrained axis");
        image->renderObservation["draw_status"]["geometry"] = "FAILED";
        J saved = clips.dump(clips.root);
        std::vector<DrawItem> manifest;
        clips.collectDraw(clips.root, manifest, &incoming, 1, false, false);
        require(manifest.size() == items.size() && clips.dump(clips.root).dump() == saved.dump(),
                "draw manifest traversal preserves render observations");
    }
    UI ui(v, 100, 100, 1, false);
    ui.hooks = &hooks;
    ui.root = new Node("Context");
    ui.root->anchorX = 'C'; ui.root->outsideY = true; ui.root->offset = Vec(3, 4);
    J observation = ui.dump(ui.root);
    require(observation["offset"].dump() == "[3,4]" && observation["anchor"].str() == "C,T" &&
            observation["anchor_outside"].dump() == "[0,1]" && observation["render_observation"].type == J::Null,
            "layout dump preserves actual inputs and does not invent a draw");
    ui.root->handlers["show"] = ui.root->handlers["shutdown"] = ui.root->handlers["update"] = ui.root->handlers["postinit"] = 1;
    ui.initialize(ui.root);
    ui.initialize(ui.root);
    ui.tick(ui.root, 0.5);
    require(ui.root->luaFailed && !ui.root->initialized, "failed Lua must not report initialization success");
    ui.destroy(ui.root);
    require(hooks.starts == 1 && hooks.calls == 0 && hooks.cleanups == 1, "failed Lua lifecycle is closed");
}
} // namespace c3
