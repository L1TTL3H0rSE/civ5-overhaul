#include "ui.h"
#include <float.h>
namespace c3 {
static std::string sizeText(Vec v) { return J(v.x).dump() + "," + J(v.y).dump(); }
static double along(Vec v, bool vertical) { return vertical ? v.y : v.x; }
static void extent(Vec &v, bool vertical, double size) { if (vertical) v.y = size; else v.x = size; }
static Color editColor(std::string text) {
    std::replace(text.begin(), text.end(), ',', ' ');
    Color c; std::istringstream input(text);
    require(bool(input >> c.r >> c.g >> c.b >> c.a), "invalid edit color"); return c;
}
Node *UI::embedded(Node *parent, Xml x, const std::string &type) {
    x.tag = type;
    bool saved = instanceConstruction;
    instanceConstruction = true;
    Node *child = create(x, parent, parent->owner, parent->instance);
    instanceConstruction = saved;
    parent->children.erase(std::find(parent->children.begin(), parent->children.end(), child));
    parent->chrome.push_back(child);
    return child;
}
void UI::composite(Node *n) {
    const Xml &x = n->xml;
    bool checkbox = n->type == "CheckBox" || n->type == "RadioButton";
    bool native = vfs.profile["m2"].boolean() || vfs.profile["provider_state"]["native_surface"].boolean();
    if (n->type == "Bar") {
        Xml foreground, background;
        foreground.attr["Color"] = x.get("FGColor", "0,255,0,255");
        foreground.attr["Size"] = background.attr["Size"] = sizeText(n->size);
        background.attr["Color"] = x.get("BGColor", "0,0,0,255");
        background.attr["Hidden"] = x.has("BGColor") ? "0" : "1";
        embedded(n, foreground, "Box"); embedded(n, background, "Box");
    }
    if (n->type == "TextureBar" && !n->texture.empty()) {
        Texture &texture = vfs.texture(n->texture);
        initializeTextureBar(n, Vec(texture.w, texture.h));
    }
    if (checkbox) {
        n->size = pair(x.get("ButtonSize", "32,32"), screen);
        n->checked = flag(x.get("IsChecked"));
        Xml button; button.attr["Size"] = sizeText(n->size);
        button.attr["Texture"] = x.get("ButtonTexture", "CheckBox.dds");
        n->displayButton = embedded(n, button, native ? "Button" : "Image");
        Xml check; check.attr["Size"] = x.get("CheckSize", "32,32");
        check.attr["Offset"] = x.get("CheckOffset", "0,0");
        check.attr["TextureOffset"] = x.get("CheckTextureOffset", "0,0");
        check.attr["Texture"] = x.get("CheckTexture", "CheckMark.dds");
        n->checkImage = embedded(n, check, "Image"); n->checkImage->hidden = !n->checked;
    }
    if (checkbox || n->type == "EditBox") {
        Xml label; label.attr["Font"] = n->font; label.attr["FontStyle"] = n->fontStyle;
        label.attr["Anchor"] = checkbox ? x.get("TextAnchor", "L,C") : "L,C";
        label.attr["AnchorSide"] = checkbox ? x.get("TextAnchorSide", "O,I") : "I,I";
        label.attr["Offset"] = x.get("TextOffset", "0,0");
        n->caption = embedded(n, label, native && checkbox ? "TextButton" : "Label");
        for (int i = 0; i < 4; ++i) n->caption->palette[i] = n->palette[i];
        if (n->type == "EditBox") {
            Xml caret; caret.attr["Size"] = sizeText(Vec(1, n->size.y)); caret.attr["Hidden"] = "1";
            Node *c = embedded(n, caret, "Box"); c->color = editColor(x.get("CursorColor", "1,1,0.75,1"));
            Xml selection; selection.attr["Hidden"] = "1";
            Node *s = embedded(n, selection, "Box"); s->color = editColor(x.get("HighlightColor", "0.35,0.35,0.35,1"));
        }
    }
    if (n->type == "Slider") {
        n->vertical = flag(x.get("Vertical"));
        n->gutter = atof(x.get("Gutter", "0").c_str());
        n->wheelSteps = atof(x.get("WheelSteps", "15").c_str());
        if (x.has("Length")) extent(n->size, n->vertical, atof(x.get("Length").c_str()));
        const Xml *shuttle = x.child("Shuttle");
        if (shuttle) {
            n->shuttle = embedded(n, *shuttle, "Grid");
            n->shuttle->anchorX = n->vertical ? 'C' : 'L';
            n->shuttle->anchorY = n->vertical ? 'T' : 'C';
        }
        setValue(n, atof(x.get("Value", "0").c_str()));
    }
    if (n->type == "ScrollPanel") {
        n->vertical = flag(x.get("Vertical"));
        n->autoScrollBar = !x.has("AutoScrollBar") || flag(x.get("AutoScrollBar"));
        n->hideScrollBar = flag(x.get("HideScrollBar"));
        const Xml *up = x.child("UpButton"), *down = x.child("DownButton"), *bar = x.child("ScrollBar");
        if (bar) n->bar = embedded(n, *bar, "Slider");
        if (up) n->up = embedded(n, *up, "Button");
        if (down) n->down = embedded(n, *down, "Button");
        if (!n->autoScrollBar && n->hideScrollBar) {
            Node *chrome[] = {n->bar, n->up, n->down};
            for (int i = 0; i < 3; ++i) if (chrome[i]) chrome[i]->hidden = true;
        }
        if (!instanceConstruction && n->owner) {
            Node *chrome[] = {n->bar, n->up, n->down};
            for (int i = 0; i < 3; ++i) if (chrome[i] && !chrome[i]->id.empty()) n->owner->controls[chrome[i]->id] = chrome[i];
        }
        if (n->bar) n->bar->selectionOwner = n;
        if (n->up) n->up->selectionOwner = n;
        if (n->down) n->down->selectionOwner = n;
    }
    if (n->type == "PullDown") {
        n->autoSizePopup = flag(x.get("AutoSizePopup")) || flag(x.get("AutoSizePopUp"));
        n->spaceForScroll = flag(x.get("SpaceForScroll"));
        n->scrollThreshold = atof(x.get("ScrollThreshold", "100").c_str());
        const Xml *button = x.child("ButtonData"), *grid = x.child("GridData"),
                  *scroll = x.child("ScrollPanelData"), *stack = x.child("StackData");
        require(button && !button->children.empty() && grid && scroll && stack, "UNKNOWN malformed PullDown sections");
        n->displayButton = embedded(n, button->children[0], button->children[0].tag);
        n->displayButton->size = n->size; n->displayButton->selectionOwner = n;
        // C5l: IDs under ButtonData are the owner's controls (InfoCorner.lua:61 Controls.PDButton/PDImage/PDAlpha).
        if (!instanceConstruction && n->owner) {
            std::vector<Node *> todo(1, n->displayButton);
            while (!todo.empty()) {
                Node *c = todo.back(); todo.pop_back();
                if (!c->id.empty()) n->owner->controls[c->id] = c;
                todo.insert(todo.end(), c->children.begin(), c->children.end());
                todo.insert(todo.end(), c->chrome.begin(), c->chrome.end());
            }
        }
        n->popup = embedded(n, *grid, "Grid"); n->popup->hidden = true;
        n->popupPadding = pair(grid->get("Padding", "0,0"), screen);
        Xml scrollXml = *scroll; scrollXml.tag = "ScrollPanel";
        n->scroll = create(scrollXml, n->popup, n->owner, n->instance);
        Xml stackXml = *stack; stackXml.tag = "Stack";
        n->entryStack = create(stackXml, n->scroll, n->owner, n->instance);
        calculatePullDown(n);
    }
}
void UI::setValue(Node *n, double value) {
    require(_finite(value), "slider finite value required");
    n->value = std::max(0., std::min(1., value));
    if (!n->shuttle) return;
    double travel = along(n->size, n->vertical) - along(n->shuttle->size, n->vertical) - 2 * n->gutter;
    travel = travel < 0 ? ceil(travel) : floor(travel);
    double offset = floor(travel * n->value + n->gutter);
    n->shuttle->offset = n->vertical ? Vec(0, offset) : Vec(offset, 0);
    layout(n->shuttle);
}
void UI::setScroll(Node *n, double value) {
    require(_finite(value), "scroll finite value required");
    if (value < 0 || value > 1) {
        issue("ScrollPanel.SetScrollValue", "C4-QSCROLL-03: normalized value clamped", n);
        missing.a.back()["status"] = "DIAGNOSTIC";
    }
    n->value = std::max(0., std::min(1., value));
    double translation = floor((along(n->size, n->vertical) - along(n->internal, n->vertical)) * n->value);
    n->translation = n->vertical ? Vec(0, translation) : Vec(translation, 0);
    if (n->bar) setValue(n->bar, n->value);
    layout(n);
}
void UI::calculateScroll(Node *n) {
    n->internal = n->size;
    double viewport = along(n->size, n->vertical), content = viewport;
    for (size_t i = 0; i < n->children.size(); ++i) {
        Node *c = n->children[i];
        if (!c->hidden && c->alive && !c->outsideX && !c->outsideY)
            content = std::max(content, along(c->size, n->vertical) + fabs(along(c->offset, n->vertical)));
    }
    extent(n->internal, n->vertical, content);
    require(_finite(viewport) && _finite(content) && viewport >= 0 && content >= 0,
            "UNKNOWN negative/nonfinite ScrollPanel geometry");
    n->scrollRatio = (float)(content != 0 ? viewport / content : viewport);
    n->scrollRatioKnown = true;
    bool overflow = n->scrollRatio > 0 && n->scrollRatio < 1;
    Node *chrome[] = {n->up, n->down, n->bar};
    for (int i = 0; i < 3; ++i) if (chrome[i]) {
        if (n->autoScrollBar) chrome[i]->hidden = !overflow;
        else chrome[i]->disabled = !overflow;
    }
    if (n->bar && viewport > 0 && content > 0) {
        double track = viewport - (n->up ? along(n->up->size, n->vertical) : 0) -
                       (n->down ? along(n->down->size, n->vertical) : 0);
        if (track > 0) {
            extent(n->bar->size, n->vertical, track);
            if (n->bar->shuttle) extent(n->bar->shuttle->size, n->vertical, track * viewport / content);
        }
    }
    setScroll(n, n->value);
}
void UI::calculatePullDown(Node *n) {
    if (!n->entryStack) return;
    calculate(n->entryStack);
    double width = n->autoSizePopup ? n->size.x - 2 * n->popupPadding.x -
        (n->spaceForScroll && n->scroll->bar ? n->scroll->bar->size.x : 0) : n->entryStack->size.x;
    n->scroll->size = Vec(width, std::min(n->entryStack->size.y, n->scrollThreshold));
    calculateScroll(n->scroll);
    n->popup->size = Vec(n->autoSizePopup ? n->size.x : width + 2 * n->popupPadding.x,
                        n->scroll->size.y + 2 * n->popupPadding.y);
    layout(n);
}
Node *UI::buildInstance(Node *receiver, const std::string &name, Node *parent, int index) {
    require(receiver->templates.count(name) != 0, "UNKNOWN missing local instance template " + name);
    bool pullDown = receiver->type == "PullDown";
    if (!parent) parent = pullDown ? receiver->entryStack : receiver;
    require(parent && parent->alive, "instance parent unavailable");
    require(index >= -1 && (index == -1 || (size_t)index <= parent->children.size()), "UNKNOWN invalid instance index");
    bool saved = instanceConstruction;
    instanceConstruction = true;
    Node *root;
    try { root = create(receiver->templates[name], parent, pullDown ? receiver->owner : receiver, receiver->instance); }
    catch (...) { instanceConstruction = saved; throw; }
    instanceConstruction = saved;
    if (index >= 0) {
        parent->children.pop_back(); parent->children.insert(parent->children.begin() + index, root);
    }
    if (pullDown) {
        Node *button = lookup(root, "Button");
        require(button && button->button(), "UNKNOWN PullDown entry without Button");
        button->selectionOwner = receiver;
        if (receiver->autoSizePopup)
            button->size.x = receiver->size.x - 2 * receiver->popupPadding.x -
                (receiver->spaceForScroll && receiver->scroll->bar ? receiver->scroll->bar->size.x : 0);
    }
    initialize(root); layout(root); instanceRoots.push_back(root);
    return root;
}
void UI::destroyChildren(Node *n) {
    for (size_t i = 0; i < n->children.size(); ++i) { destroy(n->children[i]); retired.push_back(n->children[i]); }
    n->children.clear();
}
}
