#pragma once
#include "render.h"
#include "database.h"
namespace c3 {
class UI;
void windowInput(UI &ui, const MSG &message);
std::vector<std::string> tokens(const std::string &value);
Vec pair(const std::string &text, Vec screen);
double anchor(double parent, double size, double offset, char anchor, bool outside);
bool flag(const std::string &value);
Rect intersect(const Rect &a, const Rect &b);
bool hit(const Rect &r, Vec point, const Rect &clip);
Vec mousePoint(Vec physical, double scale);
double progressPercent(double value);
std::string progressDirection(const std::string &value, const std::string &previous);
J progressExtents(const std::string &type, const std::string &direction, Vec size, double percent);
std::string textButtonFont(const Xml &xml, const std::string &inherited, bool resolved);
struct TextGlyph {
    const Glyph *glyph;
    const Font *font;
    bool icon;
    Color primary;
    Color secondary, tertiary;
    std::string markup;
    double x, y;
};
struct TextRun {
    Vec size;
    int baseline;
    std::vector<TextGlyph> glyphs;
    std::string visible;
    bool mixedFonts;
    bool truncated;
    int stackDepth, tokenCount, automaticWraps;
    std::vector<double> lineWidths;
};
TextRun measure(const Font &font, const std::string &text, double wrap = -1, double truncate = -1,
                double leading = 0, UI *ui = NULL, Color primary = Color(), const Color *palette = NULL, bool markup = true);
struct ImageRegions {
    Rect source, dest;
};
ImageRegions imageRegions(Vec size, Vec texture, Vec offset, const std::string &stretch, double scale = 1);
std::map<std::string, ImageRegions> nineRegions(const Xml &data, Vec size, Vec screen, int state = 0);
class Locale {
    std::map<std::string, std::string> rows;
    bool loaded;

  public:
    mutable std::string diagnostic;
    explicit Locale() : loaded(false) {}
    void load(Vfs &vfs);
    bool has(const std::string &key) const { return rows.count(key) != 0; }
    std::string lookup(const std::string &format, const J &args, int depth = 0) const;
};
struct Node {
    std::string type, id, instance, source, luaSource, font, fontStyle, text, texture, stretch, growth, wrapGrowth;
    Xml xml, grid;
    Node *parent;
    Node *owner;
    bool ownedByParent, modal, focused, trackingRight, trackingMiddle;
    double externalTextureHandle;
    std::string mask, editSnapshot;
    Vec lineStart, lineEnd;
    float lineWidth, scrollRatio;
    bool scrollRatioKnown;
    std::vector<Node *> children;
    std::vector<Node *> chrome;
    std::vector<Node *> hideOnHover;
    std::map<std::string, Node *> controls;
    std::map<std::string, Xml> styles;
    std::map<std::string, Xml> templates;
    Node *caption, *checkImage, *shuttle, *displayButton, *popup, *scroll, *entryStack, *up, *down, *bar, *selectionOwner;
    std::map<int, int> callbacks;
    std::map<std::string, int> handlers;
    std::string toolTipString;
    J toolTipType;
    bool toolTipEligible;
    Vec size, offset, textureOffset, textOffset;
    Vec textureExtent, normalizedExtent, normalizedOrigin;
    bool textureNormalized;
    float animationProgress;
    Vec animationBegin, animationEnd, animationScroll;
    float animationApplied;
    float animationPause, animationStartPause, animationSpeed, alphaStart, alphaEnd;
    bool animationReady, animationStopped, animationReverse;
    std::string animationCycle, animationFailure;
    Rect rect;
    double layoutScale;
    Color color;
    Color palette[4];
    Color buttonPalettes[4][4];
    std::string progressDirection;
    double percent, nextPercent;
    Vec gridPadding, flipStep;
    std::string radioGroup;
    int flipColumns, flipLast, flipFrame;
    double flipSpeed, flipRate, shadowAlpha;
    bool hasShadow, explicitFlipFrame;
    J replay;
    bool percentAssigned, nextPercentAssigned, percentUnknown;
    ImageRegions progressPieces[2];
    Vec progressTextureExtent;
    Color progressShadowColor;
    bool progressReady;
    std::string progressResource;
    J progressHistory;
    bool hidden, disabled, hoverOnly, hover, armed, defer, initialized, luaFailed, alive, popupActive, noClip,
        needsMouse, consume, consumeButton, consumeOver, consumeWheel, noStateChange, assigned;
    bool outsideX, outsideY;
    char anchorX, anchorY;
    double alpha, padding, wrap, truncate, leading, wrapPadding;
    int void1, void2;
    bool checked, vertical, autoScrollBar, hideScrollBar, autoSizePopup, spaceForScroll;
    double value, gutter, wheelSteps, scrollThreshold;
    Vec internal, translation, popupPadding;
    TextRun run;
    J renderObservation;
    J worldAnchor;
    explicit Node(const std::string &tag);
    ~Node();
    static double live; // C5w: Node objects alive (retired ones included)
    bool isContext() const { return type == "Context" || type == "LuaContext"; }
    bool button() const { return type == "Button" || type == "GridButton" || type == "TextButton" || type == "BoxButton"; }
    bool animated() const { return type == "AlphaAnim" || type == "SlideAnim" || type == "ScrollAnim" || type == "FlipAnim"; }
    bool visible() const;
    double opacity() const;
    bool flow() const;
};
struct Hooks {
    virtual ~Hooks() {}
    virtual J invoke(Node *, int, const J &) = 0;
    virtual void releaseCallback(int) {}
    virtual void initialize(Node *) = 0;
    virtual void cleanup(Node *) = 0;
    virtual double tooltipDelay() const { return 0.5; }
    virtual bool backgroundCallbacksReady(Node * = NULL) const { return true; }
};
struct DrawItem {
    Node *node;
    Rect clip;
    bool caption;
    double opacity;
    bool clipped;
    DrawItem(Node *n, const Rect &c, bool text, double a, bool hasClip = false)
        : node(n), clip(c), caption(text), opacity(a), clipped(hasClip) {}
};
void initializeTextureBar(Node *node, Vec textureExtent);
void cropTextureBar(Node *node, double percent, bool second);
Rect textureBarUV(const Node &node, const Rect &source);
J textureBarSubmission(const Node &node, double opacity);
bool scrollsWithParent(const Node *node);
Rect captionRect(const Node &button);
class UI {
    void apply(Node *node, const Xml &xml);
    void append(Node *node, const std::vector<Xml> &children, bool hoverOnly);
    bool instanceConstruction;
    Database *textDatabase;
    Node *embedded(Node *parent, Xml xml, const std::string &type);
    void composite(Node *node);

  public:
    Vfs &vfs;
    Locale locale;
    Vec screen;
    double scale;
    Node *root;
    Node *leaderRoot;
    Node *focus;
    Node *rightCapture;
    Node *tooltipContext, *tipRoot, *tipContainer, *tipLabel, *tipGrid, *tipTarget, *tipContent;
    Vec tipPointer;
    double tipElapsed;
    bool tipPointerKnown, tipDirty, tipBusy;
    std::map<std::string, Node *> tooltipTypes;
    J tooltipRefresh;
    Hooks *hooks;
    J missing;
    J contextLoads;
    J animationEvents;
    std::map<std::string, Color> colors;
    std::map<std::string, std::vector<Color>> palettes;
    std::map<std::string, Xml> styles;
    std::vector<std::pair<Node *, unsigned>> popups;
    std::vector<Node *> retired, instanceRoots;
    std::vector<Node *> modals, pendingModalRemoval;
    UI(Vfs &v, double physicalW = 3840, double physicalH = 2160, double s = 2, bool resources = true);
    ~UI();
    void issue(const std::string &api, const std::string &reason, Node *node = NULL);
    void colorAtlas(const Xml &x);
    Color color(const std::string &value) const;
    Xml styled(const Xml &x, Node *owner) const;
    Node *create(const Xml &x, Node *parent = NULL, Node *owner = NULL, const std::string &instance = "");
    Node *loadContext(const std::string &instance, Node *parent, const Xml *declaration = NULL);
    Node *loadM2Context(const std::string &instance, Node *parent, const Xml *declaration);
    void bootstrapTooltips();
    void declareTooltip(Node *owner, const Xml &xml);
    void tooltipChanged(Node *node);
    void clearTooltip();
    void tooltipInput(unsigned message, Vec point);
    void tooltipFrame();
    void tooltipDestroyed(Node *node);
    void initialize(Node *node);
    void destroy(Node *node);
    void calculate(Node *node);
    void calculateScroll(Node *node);
    void calculatePullDown(Node *node);
    void setValue(Node *node, double value);
    void autoSizeGrid(Node *node);
    void setCheck(Node *node, bool checked);
    void setFrame(Node *node, int frame);
    void replayInput(Node *node, const std::string &method, const J &args);
    void setPercent(Node *node, double percent, bool next = false);
    void normalizeTexture(Node *node);
    void resetAnimation(Node *node, bool branch);
    void stepAnimation(Node *node, float delta);
    void applyAnimation(Node *node, float interpolation);
    void setScroll(Node *node, double value);
    void destroyChildren(Node *node);
    Node *buildInstance(Node *receiver, const std::string &name, Node *parent = NULL, int index = -1);
    void layout(Node *node);
    void setText(Node *node, const std::string &text, bool localized = false);
    Node *textControl(Node *node);
    void setControlSize(Node *node, Vec size);
    void setControlOffset(Node *node, Vec offset);
    std::string localize(const std::string &text, const J &args, Node *node = NULL);
    J inlineIcon(const std::string &name);
    bool inlineColor(const std::string &name, Color &result);
    Database &textData();
    void setHide(Node *node, bool hide);
    void queue(Node *node, unsigned priority);
    void dequeue(Node *node);
    Node *lookup(Node *node, const std::string &path) const;
    void tick(Node *node, double delta);
    bool input(Node *node, unsigned message, int wp, int lp);
    bool mouse(Node *node, unsigned message, Vec point, const Rect &clip);
    void collectDraw(Node *node, std::vector<DrawItem> &items, const Rect *clip = NULL, double opacity = 1, bool popupPass = false,
                     bool recordObservation = true);
    void draw(Renderer &renderer, Node *node, const Rect *clip = NULL, double opacity = 1, bool popupPass = false);
    void drawText(Renderer &renderer, Node *node, Vec origin, const Rect &clip, double alpha);
    J dump(Node *node) const;
};
J constants();
J meterSubmission(const Node &node);
Rect inlineGlyphQuad(const Glyph &glyph, int spacing, int mainBaseline, int iconBaseline, Vec pen);
float animationInterpolation(const Node &node, float progress);
void uiSelfTest();
void tooltipSelfTest();
} // namespace c3
