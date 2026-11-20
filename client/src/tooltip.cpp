#include "lua_host.h"
#include <float.h>
namespace c3 {
bool m2DrawIncluded(UI &ui, Node *node);
void UI::bootstrapTooltips() {
    require(!tooltipContext, "tooltip support already constructed");
    Node *previousRoot = root;
    tooltipContext = loadContext("ToolTips", NULL);
    root = previousRoot;
    initialize(tooltipContext);
    require(tooltipContext->initialized && !tooltipContext->luaFailed && tipRoot && tipContainer && tipLabel && tipGrid,
            "tooltip support initialization failed");
}
void UI::declareTooltip(Node *owner, const Xml &xml) {
    require(tipContainer && tipContainer->alive, "tooltip basic controls must precede type declarations");
    std::string name = xml.get("Name");
    require(owner && !name.empty() && xml.children.size() == 1 && !tooltipTypes.count(name),
            "UNKNOWN malformed/duplicate tooltip type declaration");
    bool saved = instanceConstruction; instanceConstruction = true;
    Node *tip;
    try { tip = create(xml.children[0], tipContainer, owner, owner->instance); }
    catch (...) { instanceConstruction = saved; throw; }
    instanceConstruction = saved;
    tip->hidden = true; initialize(tip); tooltipTypes[name] = tip;
}
// DECLARED play presentation; C2-TOOLTIP-11 native timing/pixels remain unqualified.
static bool tooltipWithin(Node *node, Node *parent) {
    for (; node; node=node->parent) if (node==parent) return true;
    return false;
}
static bool tooltipHit(UI &ui, Node *n, Vec point, const Rect &clip, Node *&target) {
    if (!n || !n->visible() || n->percentUnknown || !n->animationFailure.empty()) return false;
    Rect panelClip=clip;
    if (n->type=="ScrollPanel") {
        panelClip=intersect(clip,n->rect);
        if (!flag(n->xml.get("FullClip"))) {
            if (n->vertical) {panelClip.x=0;panelClip.w=ui.screen.x;}
            else {panelClip.y=0;panelClip.h=ui.screen.y;}
        }
    }
    for (size_t i=n->children.size();i>0;--i) {
        Node *child=n->children[i-1];
        if (n->type=="Stack" && (child->size.x==0 || child->size.y==0)) continue;
        Rect childClip=clip;
        if (n->type=="ScrollPanel") {
            if (!child->outsideX && !child->outsideY) childClip=panelClip;
        } else if (n->type!="Stack" && child->noClip) childClip=Rect(0,0,ui.screen.x,ui.screen.y);
        if (tooltipHit(ui,child,point,childClip,target)) return true;
    }
    if (!hit(n->rect,point,clip) || !m2DrawIncluded(ui,n)) return false;
    if (n->toolTipEligible && n->opacity()>0) {target=n;return true;}
    return n->button() || n->consume || n->consumeOver || n->consumeButton || n->modal;
}
static Node *tooltipTarget(UI &ui) {
    Node *receiver=ui.popups.empty()?ui.root:ui.popups[0].first;
    for (size_t i=ui.modals.size();i>0;--i) {
        Node *modal=ui.modals[i-1];
        if (modal->alive && modal->modal && modal->visible()) {receiver=modal;break;}
    }
    Node *target=NULL;
    tooltipHit(ui,receiver,ui.tipPointer,Rect(0,0,ui.screen.x,ui.screen.y),target);
    return target;
}
double LuaHost::tooltipDelay() const {
    const J &options=providerState[providerState.has("current_options")?"current_options":"committed_options"];
    const J &value=options["GetTooltip1Seconds"];
    return value.type==J::Number && _finite(value.num()) && value.num()>=0 ? value.num()/100.0 : 0.5;
}
bool LuaHost::backgroundCallbacksReady(Node *updateContext) const {
    // CL17 admits CityView's list refresh at the returned production boundary, outside the answer transaction.
    // Only the update scheduler supplies a context; tooltip and hover callers retain the full pending guard.
    bool productionRefresh = updateContext && updateContext->isContext() && basename(updateContext->source)=="cityview.xml" &&
        providerState["m3_decision_kind"].str()=="mandatory_choice" &&
        providerState["m3_blocking_type"].type==J::Number && providerState["m3_blocking_type"].num()==2;
    return !callbackThread && coreFailure.empty() && (!providerState["m3_pending"].boolean() || productionRefresh) &&
        !providerState["cl22_reply_window"].boolean() &&
        !providerState["command_inflight"].boolean() && !providerState["m3_response_inflight"].boolean() &&
        !providerState["m3_choice_inflight"].boolean() && providerState["command_input"].type==J::Null;
}
void UI::clearTooltip() {
    if (tipRoot && tipRoot->alive) tipRoot->hidden=true;
    if (tipGrid && tipGrid->alive) tipGrid->hidden=true;
    if (tipContent && tipContent->alive) tipContent->hidden=true;
    tipTarget=tipContent=NULL;tipElapsed=0;tipDirty=false;
}
void UI::tooltipInput(unsigned message, Vec point) {
    if (!vfs.profile["play"].boolean()) return;
    if (message==WM_MOUSEMOVE) {
        if (!tipPointerKnown || tipPointer.x!=point.x || tipPointer.y!=point.y) clearTooltip();
        tipPointer=point;tipPointerKnown=hit(Rect(0,0,screen.x,screen.y),point,Rect(0,0,screen.x,screen.y));
    } else if (message==WM_MOUSELEAVE || message==WM_LBUTTONDOWN || message==WM_RBUTTONDOWN) {
        clearTooltip();tipPointerKnown=false;
    }
}
void UI::tooltipDestroyed(Node *node) {
    if (tooltipWithin(tipTarget,node) || tooltipWithin(tipContent,node) || node==tooltipContext || node==tipRoot ||
        node==tipContainer || node==tipLabel || node==tipGrid) clearTooltip();
    std::vector<Node *> owned;
    for (auto i=tooltipTypes.begin();i!=tooltipTypes.end();) {
        Node *type=i->second;
        if (type==node || type->owner==node) {
            tooltipTypes.erase(i++);
            if (type!=node) owned.push_back(type);
        } else ++i;
    }
    for (size_t i=0;i<owned.size();++i) destroy(owned[i]);
    if (node==tipRoot) tipRoot=NULL;
    if (node==tipContainer) tipContainer=NULL;
    if (node==tipLabel) tipLabel=NULL;
    if (node==tipGrid) tipGrid=NULL;
}
void UI::tooltipChanged(Node *node) {
    if (node != tipTarget) return;
    if (vfs.profile["play"].boolean()) {tipDirty=true;return;}
    J event = J::object(); event["control"] = node->id; event["context"] = node->instance;
    event["status"] = "UNKNOWN active-target refresh/display; C2-TOOLTIP-10/11"; tooltipRefresh.add(event);
    throw std::runtime_error("UNKNOWN active-target tooltip refresh/display; notification retained");
}
void UI::tooltipFrame() {
    if (!vfs.profile["play"].boolean() || tipBusy) return;
    if (hooks && !hooks->backgroundCallbacksReady()) {clearTooltip();return;}
    if (!tipPointerKnown || !tooltipContext || !tooltipContext->alive || !tipRoot || !tipContainer || !tipLabel || !tipGrid) {
        clearTooltip();return;
    }
    Node *target=tooltipTarget(*this);
    if (target!=tipTarget) {clearTooltip();tipTarget=target;tipDirty=target!=NULL;}
    if (!target || tipElapsed<(hooks?hooks->tooltipDelay():0.5)) return;
    tipBusy=true;
    struct Finish {bool &busy; explicit Finish(bool &v):busy(v){} ~Finish(){busy=false;}} finish(tipBusy);
    try {
        if (tipDirty) {
            if (tipContent) tipContent->hidden=true;
            tipContent=NULL;tipRoot->hidden=true;
            if (hooks && target->handlers.count("tooltip")) {
                size_t errors=missing.a.size();
                J args=J::array(),control=J::object();control["control"]=target->id;args.add(control);
                hooks->invoke(target,target->handlers["tooltip"],args);
                require(missing.a.size()==errors,"play tooltip callback failed; original diagnostic retained");
            }
            // A callback may hide/destroy its target or change the active screen.
            if (tipTarget!=target || !target->alive || tooltipTarget(*this)!=target ||
                (hooks && !hooks->backgroundCallbacksReady())) {clearTooltip();return;}
            if (target->toolTipType.type!=J::Null) {
                auto type=tooltipTypes.find(target->toolTipType.str());
                require(type!=tooltipTypes.end() && type->second->alive && type->second->owner && type->second->owner->alive,
                    "play tooltip type missing or destroyed");
                tipContent=type->second;
            } else if (!target->toolTipString.empty()) {
                setText(tipLabel,target->toolTipString);autoSizeGrid(tipGrid);tipContent=tipGrid;
            }
            tipDirty=false;
            if (!tipContent) return;
            tipContent->hidden=false;tipRoot->hidden=false;
            // Use the original controls at their completed bootstrap alpha/slide state.
            tipRoot->animationStopped=tipContainer->animationStopped=true;
            tipRoot->alpha=1;tipContainer->offset=Vec();
        }
        if (!tipContent) return;
        tipRoot->offset=Vec();layout(tooltipContext);
        Rect bounds=tipContent->rect;
        double x=std::max(0.0,std::min(tipPointer.x+16,screen.x-bounds.w));
        double y=std::max(0.0,std::min(tipPointer.y+16,screen.y-bounds.h));
        tipRoot->offset=Vec(x-bounds.x,y-bounds.y);layout(tooltipContext);
    } catch (...) {clearTooltip();throw;}
}
int LuaHost::tooltipCall(lua_State *L, Node *n, const std::string &name) {
    if (name.substr(0, 10) == "TTManager.") {
        int at = lua_istable(L, 1) && !luaControl(L, 1) ? 2 : 1;
        if (name == "TTManager.RegisterBasicControls") {
            Node *controls[4];
            for (int i = 0; i < 4; ++i) {
                controls[i] = luaControl(L, at + i); require(controls[i] && controls[i]->alive, "tooltip basic control required");
            }
            ui.tipRoot = controls[0]; ui.tipContainer = controls[1]; ui.tipLabel = controls[2]; ui.tipGrid = controls[3]; return 0;
        }
        if (name == "TTManager.GetTypeControlTable") {
            std::string type = luaL_checkstring(L, at); require(lua_istable(L, at + 1), "tooltip output table required");
            if (ui.tooltipTypes.count(type)) fillInstance(L, at + 1, ui.tooltipTypes[type]); return 0;
        }
        return -1;
    }
    if (name.substr(0, 8) != "Control.") return -1;
    std::string method = name.substr(8);
    if (method != "SetToolTipString" && method != "GetToolTipString" && method != "SetToolTipType" &&
        method != "SetToolTipCallback" && method != "LocalizeAndSetToolTip") return -1;
    require(n && n->alive, "tooltip control is destroyed");
    int at = luaControl(L, 1) ? 2 : 1;
    if (method == "GetToolTipString") {
        if (n->toolTipString.empty()) lua_pushnil(L); else push(L, n->toolTipString); return 1;
    }
    if (method == "SetToolTipCallback") {
        require(lua_isfunction(L, at), "UNKNOWN malformed/cleared tooltip callback");
        if (n->handlers.count("tooltip")) luaL_unref(L, LUA_REGISTRYINDEX, n->handlers["tooltip"]);
        lua_pushvalue(L, at); n->handlers["tooltip"] = luaL_ref(L, LUA_REGISTRYINDEX);
        n->toolTipEligible = true;
        if (ui.vfs.profile["play"].boolean()) ui.tooltipChanged(n);
        return 0;
    }
    if (method == "SetToolTipType") {
        n->toolTipType = lua_isnoneornil(L, at) ? J() : J(luaL_checkstring(L, at));
        n->toolTipEligible = n->toolTipType.type != J::Null;
    } else {
        std::string text = lua_isnoneornil(L, at) ? "" : luaL_checkstring(L, at);
        if (method == "LocalizeAndSetToolTip") {
            J args = J::array(); for (int i = at + 1; i <= lua_gettop(L); ++i) args.add(get(L, i));
            text = ui.localize(text, args, n);
        }
        n->toolTipString = text; n->toolTipEligible = !text.empty();
        n->xml.attr["ToolTip"] = text;
    }
    ui.tooltipChanged(n); return 0;
}
void tooltipSelfTest() {
    Vfs v("","","client/spec");v.profile["play"]=true;v.profile["m2"]=true;
    UI ui(v,200,160,1,false);LuaHost host(ui);
    Node *root=ui.create(parseXml("<Context ID='Game'><WorldAnchor ID='Anchor'><Image ID='Resource' Size='30,30'/></WorldAnchor></Context>"));
    root->source="TopPanel.xml";
    Node *anchor=root->controls["Anchor"],*resource=root->controls["Resource"];
    anchor->worldAnchor["qualified"]=true;anchor->worldAnchor["screen_position"]=numbers(20,20);
    // State/lifecycle test has no GPU/font dependency; live acceptance must exercise the original Label raster.
    ui.tooltipContext=ui.create(parseXml("<Context ID='ToolTips'><Container ID='Root' Hidden='1'><Container ID='Store'>"
        "<Grid ID='Grid' Padding='8,8'><Container ID='Text' Size='48,20'/></Grid></Container></Container></Context>"),NULL,NULL,"ToolTips");
    host.evaluate(ui.tooltipContext,"TTManager:RegisterBasicControls(Controls.Root,Controls.Store,Controls.Text,Controls.Grid);return nil");
    host.providerState["current_options"]["GetTooltip1Seconds"]=150;
    require(host.tooltipDelay()==1.5,"play tooltip uses current OptionsManager hundredths");
    host.providerState["current_options"]["GetTooltip1Seconds"]=-1;
    require(host.tooltipDelay()==0.5,"invalid tooltip delay uses declared fallback");
    host.providerState["current_options"]["GetTooltip1Seconds"]=150;
    host.evaluate(root,"Controls.Resource:SetToolTipString('original resource');return nil");
    ui.layout(root);Rect viewport(0,0,200,160);Vec point(25,25);
    ui.mouse(root,WM_MOUSEMOVE,point,viewport);ui.tooltipFrame();ui.tick(root,1.49);ui.tooltipFrame();
    require(ui.tipTarget==resource && !ui.tipContent && ui.tipRoot->hidden,"tooltip delay includes no early frame");
    ui.tick(root,0.01);ui.tooltipFrame();
    require(ui.tipContent==ui.tipGrid && ui.tipLabel->text=="original resource" && ui.tipRoot->visible(),"real Image hover presents registered original string/grid");
    require(m2DrawIncluded(ui,ui.tipLabel),"registered tooltip support subtree enters play draw ownership");
    std::vector<DrawItem> items;ui.collectDraw(ui.tooltipContext,items,&viewport);
    require(!items.empty(),"original tooltip subtree produces draw items");
    host.evaluate(root,"calls=0;Controls.Resource:SetToolTipCallback(function(control) assert(control==Controls.Resource);"
        "calls=calls+1;control:SetToolTipString('callback text');end);return nil");
    ui.tooltipFrame();ui.tooltipFrame();
    require(host.evaluate(root,"return calls").num()==1 && ui.tipLabel->text=="callback text" && !ui.tipBusy,
        "callback receives actual control; setter refresh does not recursively invoke callback");
    Node *cover=ui.create(parseXml("<Button ID='Cover' Size='60,60'/>"),root,root);ui.layout(root);ui.tooltipFrame();
    require(!ui.tipTarget && !ui.tipContent,"higher interactive control with no tooltip blocks resource tooltip");
    cover->alpha=0;ui.tooltipFrame();require(!ui.tipTarget,"transparent interactive overlay still blocks underlying tooltip");
    ui.setHide(cover,true);ui.tooltipFrame();ui.tick(root,1.5);ui.tooltipFrame();require(ui.tipContent,"uncovered resource restarts hover delay");
    ui.setHide(anchor,true);require(!ui.tipTarget && !ui.tipContent,"ancestor hide invalidates immediately");
    ui.setHide(anchor,false);ui.tooltipFrame();ui.tick(root,1.5);ui.tooltipFrame();
    anchor->worldAnchor["culled"]=true;ui.tooltipFrame();require(!ui.tipTarget,"stationary world-anchor cull rejects tooltip");
    anchor->worldAnchor["culled"]=false;ui.tooltipFrame();ui.tick(root,1.5);ui.tooltipFrame();
    anchor->worldAnchor["screen_position"]=numbers(100,100);ui.layout(root);ui.tooltipFrame();
    require(!ui.tipTarget,"camera relocation out from stationary pointer clears target");
    anchor->worldAnchor["screen_position"]=numbers(20,20);ui.layout(root);ui.tooltipFrame();ui.tick(root,1.5);ui.tooltipFrame();
    Node *modal=ui.create(parseXml("<Context ID='Modal'/>"),root,root);modal->modal=true;ui.modals.push_back(modal);ui.tooltipFrame();
    require(!ui.tipTarget,"modal isolates tooltip hit traversal even outside its controls");
    ui.modals.clear();modal->modal=false;
    ui.popups.push_back(std::make_pair(modal,1));ui.tooltipFrame();require(!ui.tipTarget,"popup isolates tooltip hit traversal");ui.popups.clear();
    Node *panel=ui.create(parseXml("<ScrollPanel ID='Clip' Size='10,10' FullClip='1'><Image ID='Clipped' Offset='15,15' Size='20,20'/></ScrollPanel>"),root,root);
    panel->source="TopPanel.xml";panel->owner=panel;panel->children[0]->owner=panel;
    panel->children[0]->toolTipString="clipped";panel->children[0]->toolTipEligible=true;ui.layout(root);ui.tooltipFrame();
    require(ui.tipTarget==resource,"clipped control cannot steal resource hover");ui.setHide(panel,true);
    Node *owner=ui.create(parseXml("<Context ID='TypedOwner'><ToolTipType Name='ResourceDetails'><Grid ID='Details' Size='80,40'>"
        "<Container ID='DetailText'/></Grid></ToolTipType></Context>"),root,root,"TypedOwner");
    host.evaluate(root,"Controls.Resource:SetToolTipType('ResourceDetails');Controls.Resource:SetToolTipCallback(function(control) "
        "calls=calls+1;local t={};TTManager:GetTypeControlTable('ResourceDetails',t);t.DetailText:SetOffsetVal(3,4);end);return nil");
    ui.tick(root,1.5);ui.tooltipFrame();
    require(ui.tipContent==ui.tooltipTypes["ResourceDetails"] && ui.tipContent->children[0]->offset.json().dump()=="[3,4]",
        "typed callback updates original registered controls without replacement");
    anchor->worldAnchor["screen_position"]=numbers(180,140);ui.layout(root);ui.mouse(root,WM_MOUSEMOVE,Vec(190,150),viewport);
    ui.tooltipFrame();ui.tick(root,1.5);ui.tooltipFrame();
    require(ui.tipContent && ui.tipContent->rect.x>=0 && ui.tipContent->rect.y>=0 &&
        ui.tipContent->rect.x+ui.tipContent->rect.w<=200 && ui.tipContent->rect.y+ui.tipContent->rect.h<=160,"tooltip content clamps at viewport edges");
    ui.destroy(owner);require(!ui.tipContent && !ui.tooltipTypes.count("ResourceDetails"),"destroyed type owner retires registered type and active tooltip");
    host.evaluate(root,"Controls.Resource:SetToolTipType(nil);Controls.Resource:SetToolTipCallback(function(control) "
        "Controls.Anchor:DestroyAllChildren();end);return nil");
    ui.tooltipFrame();ui.tick(root,1.5);ui.tooltipFrame();
    require(!resource->alive && !ui.tipTarget && !ui.tipContent && !ui.tipBusy,"callback destruction clears target safely");
    Node *last=ui.create(parseXml("<Image ID='Last' Size='30,30'/>"),anchor,root);last->toolTipString="last";last->toolTipEligible=true;
    ui.layout(root);ui.tooltipFrame();ui.tick(root,1.5);ui.tooltipFrame();require(ui.tipContent,"new target after destruction works");
    MSG leave={};leave.message=WM_MOUSELEAVE;windowInput(ui,leave);
    require(!ui.tipTarget && !ui.tipContent && !ui.tipPointerKnown,"real leave route forgets pointer and tooltip");
    ui.mouse(root,WM_MOUSEMOVE,Vec(190,150),viewport);ui.tooltipFrame();ui.tick(root,1.5);ui.tooltipFrame();
    leave.message=WM_CANCELMODE;windowInput(ui,leave);
    require(!ui.tipPointerKnown && !ui.tipContent,"queued window-procedure focus cancellation clears tooltip");
    ui.mouse(root,WM_MOUSEMOVE,Vec(190,150),viewport);ui.tooltipFrame();ui.tick(root,1.5);ui.tooltipFrame();
    host.evaluate(root,"local last=LookUpControl('/Game/Anchor/Last');assert(last~=nil);"
        "last:SetToolTipCallback(function() error('tooltip failure') end);return nil");
    require(last->handlers.count("tooltip")==1,"dynamic lookup binds callback to the actual newly created control");
    bool failed=false;try {ui.tooltipFrame();} catch(const std::exception &) {failed=true;}
    require(failed && !ui.tipContent && !ui.tipTarget && !ui.tipBusy && !ui.missing.a.empty(),"callback failure retains diagnostic and clears presentation/reentrancy guard");
    ui.destroy(root);ui.destroy(ui.tooltipContext);

    // TopPanel declares its type in XML; its callback requests content from the next context update.
    UI xmlUI(v,200,160,1,false);LuaHost xmlHost(xmlUI);
    Node *xmlRoot=xmlUI.create(parseXml("<Context ID='TopPanel'/>"));xmlRoot->source="TopPanel.xml";
    xmlUI.tooltipContext=xmlUI.create(parseXml("<Context ID='ToolTips'><Container ID='Root' Hidden='1'><Container ID='Store'>"
        "<Grid ID='Grid' Padding='8,8'><Container ID='Text' Size='48,20'/></Grid></Container></Container></Context>"),NULL,NULL,"ToolTips");
    xmlHost.evaluate(xmlUI.tooltipContext,"TTManager:RegisterBasicControls(Controls.Root,Controls.Store,Controls.Text,Controls.Grid);return nil");
    Node *panelOwner=xmlUI.create(parseXml("<Context ID='Panel'><Image ID='Science' Size='30,30' ToolTipType='Progress'/>"
        "<Image ID='Coffee' Offset='100,0' Size='30,30' ToolTip='coffee'/>"
        "<Button ID='Reply' Offset='160,0' Size='30,30'/>"
        "<ToolTipType Name='Progress'><Grid ID='ProgressBox' Size='80,40'><Container ID='ProgressText'/></Grid></ToolTipType>"
        "</Context>"),xmlRoot,xmlRoot,"TopPanel/Panel");
    panelOwner->source="TopPanel.xml";
    Node *science=panelOwner->controls["Science"],*progress=xmlUI.tooltipTypes["Progress"];
    require(science->toolTipType.str()=="Progress" && science->toolTipEligible,"XML ToolTipType binds the declared type before callback registration");
    xmlHost.evaluate(panelOwner,"updates=0;tips=0;replies=0;local pending;local t={};TTManager:GetTypeControlTable('Progress',t);"
        "Controls.Reply:RegisterCallback(0,function() replies=replies+1;end);"
        "Controls.Science:SetToolTipCallback(function(control) tips=tips+1;t.ProgressBox:SetHide(false);pending=control;end);"
        "ContextPtr:SetUpdate(function() updates=updates+1;if pending then assert(pending==Controls.Science);"
        "t.ProgressText:SetOffsetVal(3,4);pending=nil;end end);return nil");
    xmlUI.layout(xmlRoot);
    const char *busy[]={"m3_pending","command_inflight","m3_response_inflight","m3_choice_inflight","command_input","cl22_reply_window"};
    for(int i=0;i<8;++i) {
        if(i<6) xmlHost.providerState[busy[i]]=i==4?J::object():J(true);
        else if(i==6) xmlHost.callbackThread=xmlHost.state;
        else xmlHost.coreFailure="retained failure";
        xmlUI.mouse(xmlRoot,WM_MOUSEMOVE,Vec(10,10),viewport);xmlUI.tooltipFrame();
        xmlUI.tick(xmlRoot,2);xmlUI.tooltipFrame();
        require(!xmlUI.tipTarget && !xmlUI.tipContent && xmlUI.tipRoot->hidden && !xmlUI.tipBusy,
            "busy core cancels tooltip target and presentation before background callbacks");
        if(i<6) xmlHost.providerState.o.erase(busy[i]);
        else if(i==6) xmlHost.callbackThread=NULL;
        else xmlHost.coreFailure.clear();
        require(xmlHost.evaluate(panelOwner,"return {updates,tips}").dump()=="[0,0]",
            "pending, input, response, choice and callback frames defer both original Lua paths");
    }
    xmlHost.providerState["m3_pending"]=true;xmlHost.providerState["m3_decision_kind"]="mandatory_choice";
    xmlUI.mouse(xmlRoot,WM_LBUTTONDOWN,Vec(170,10),viewport);xmlUI.mouse(xmlRoot,WM_LBUTTONUP,Vec(170,10),viewport);
    xmlHost.providerState["m3_pending"]=false;
    require(xmlHost.evaluate(panelOwner,"return replies").num()==1,"pending background deferral leaves real button dispatch live");
    xmlUI.layout(xmlRoot);xmlUI.mouse(xmlRoot,WM_MOUSEMOVE,Vec(10,10),viewport);
    xmlUI.tooltipFrame();xmlUI.tick(xmlRoot,0.5);xmlUI.tooltipFrame();
    require(xmlUI.tipContent==progress && xmlUI.tipRoot->visible() && progress->children[0]->offset.json().dump()=="[0,0]",
        "XML typed callback opens the selected subtree without forcing its deferred update");
    xmlUI.tick(xmlRoot,0.01);xmlUI.tooltipFrame();
    require(progress->children[0]->offset.json().dump()=="[3,4]","normal context tick completes deferred tooltip content");
    xmlUI.mouse(xmlRoot,WM_MOUSEMOVE,Vec(110,10),viewport);xmlUI.tooltipFrame();
    require(progress->hidden && !xmlUI.tipContent,"leaving the XML typed target retires its shared-store subtree");
    xmlUI.tick(xmlRoot,0.5);xmlUI.tooltipFrame();
    require(xmlUI.tipContent==xmlUI.tipGrid && xmlUI.tipLabel->text=="coffee","next resource tooltip presents its own content");
    items.clear();xmlUI.collectDraw(xmlUI.tooltipContext,items,&viewport);
    for(size_t i=0;i<items.size();++i)
        require(!tooltipWithin(items[i].node,progress),"previous top-panel template cannot leak into resource tooltip drawing");
    xmlUI.mouse(xmlRoot,WM_MOUSEMOVE,Vec(10,10),viewport);xmlUI.tooltipFrame();xmlUI.tick(xmlRoot,0.5);xmlUI.tooltipFrame();
    J beforeBusy=xmlHost.evaluate(panelOwner,"return {updates,tips}");
    xmlHost.providerState["m3_pending"]=true;
    xmlUI.tick(xmlRoot,2);xmlUI.tooltipFrame();
    require(!xmlUI.tipContent && progress->hidden && xmlUI.tipRoot->hidden,"entering pending retires an already visible typed tooltip");
    xmlUI.mouse(xmlRoot,WM_MOUSEMOVE,Vec(110,10),viewport);
    xmlHost.providerState["m3_pending"]=false;
    require(xmlHost.evaluate(panelOwner,"return {updates,tips}").dump()==beforeBusy.dump(),"queued original update remains deferred while pending");
    xmlUI.tick(xmlRoot,0.01);xmlUI.tooltipFrame();
    require(xmlHost.evaluate(panelOwner,"return updates").num()==beforeBusy[0].num()+1 && progress->hidden &&
        xmlUI.tipTarget==panelOwner->controls["Coffee"] && !xmlUI.tipContent && xmlUI.tipRoot->hidden,
        "idle resumes queued content without reauthorizing the canceled tooltip or bypassing current-target delay");
    xmlUI.tick(xmlRoot,0.5);xmlUI.tooltipFrame();
    require(xmlUI.tipContent==xmlUI.tipGrid && xmlHost.evaluate(panelOwner,"return tips").num()==beforeBusy[1].num(),
        "idle presents only the current hover after its fresh delay");
    items.clear();xmlUI.collectDraw(xmlUI.tooltipContext,items,&viewport);
    for(size_t i=0;i<items.size();++i)
        require(!tooltipWithin(items[i].node,progress),"deferred old typed content cannot leak after pending recovery");
    xmlUI.destroy(xmlRoot);xmlUI.destroy(xmlUI.tooltipContext);

    // CityView.lua queues UpdateStuffNow, which clears its update before filling the original production list.
    UI choiceUI(v,200,160,1,false);LuaHost choiceHost(choiceUI);
    Node *choiceRoot=choiceUI.create(parseXml("<Context ID='InGame'/>"));
    Node *city=choiceUI.create(parseXml("<Context ID='CityView'><Button ID='Production' Size='30,30' Hidden='1'/></Context>"),
        choiceRoot,choiceRoot,"InGame/CityView");city->source="InGame/CityView.xml";
    Node *other=choiceUI.create(parseXml("<Context ID='Other'/>"),choiceRoot,choiceRoot,"InGame/Other");other->source="TopPanel.xml";
    choiceHost.evaluate(other,"updates=0;ContextPtr:SetUpdate(function() updates=updates+1 end);return nil");
    choiceHost.evaluate(city,"updates=0;clicks=0;function refresh() ContextPtr:ClearUpdate();updates=updates+1;"
        "Controls.Production:SetVoid1(1);Controls.Production:SetVoid2(47);Controls.Production:SetHide(false);"
        "Controls.Production:RegisterCallback(0,function(order,item) assert(order==1 and item==47);clicks=clicks+1 end) end;"
        "ContextPtr:SetUpdate(function() error('superseded update') end);ContextPtr:SetUpdate(refresh);return nil");
    choiceHost.providerState["m3_pending"]=true;
    choiceHost.providerState["m3_decision_kind"]="mandatory_choice";
    choiceHost.providerState["m3_blocking_type"]=2;
    const char *choiceBusy[]={"command_inflight","m3_response_inflight","m3_choice_inflight","command_input","cl22_reply_window"};
    for(int i=0;i<7;++i) {
        if(i<5) choiceHost.providerState[choiceBusy[i]]=i==3?J::object():J(true);
        else if(i==5) choiceHost.callbackThread=choiceHost.state;
        else choiceHost.coreFailure="retained failure";
        choiceUI.tick(choiceRoot,0.25);
        require(city->handlers.count("update") && city->controls["Production"]->hidden &&
            !choiceHost.backgroundCallbacksReady(city),"production refresh retains every core busy guard and its queued update");
        if(i<5) choiceHost.providerState.o.erase(choiceBusy[i]);
        else if(i==5) choiceHost.callbackThread=NULL;
        else choiceHost.coreFailure.clear();
    }
    choiceHost.providerState["m3_decision_kind"]="diplomacy";
    choiceUI.tick(choiceRoot,0.25);
    require(city->controls["Production"]->hidden,"CityView cannot refresh during pending diplomacy");
    choiceHost.providerState.o.erase("m3_decision_kind");choiceUI.tick(choiceRoot,0.25);
    require(city->controls["Production"]->hidden,"unknown pending decisions stay blocked");
    choiceHost.providerState["m3_decision_kind"]="mandatory_choice";
    J blockers=J::array();blockers.add(1);blockers.add(26);blockers.add(J());blockers.add("2");blockers.add(2.5);
    for(size_t i=0;i<blockers.a.size();++i) {
        choiceHost.providerState["m3_blocking_type"]=blockers[i];choiceUI.tick(choiceRoot,0.25);
        require(city->controls["Production"]->hidden,"only the known production blocker admits the required refresh");
    }
    choiceHost.providerState["m3_blocking_type"]=2;
    city->hidden=true;choiceUI.tick(choiceRoot,0.25);city->hidden=false;
    require(city->controls["Production"]->hidden && city->handlers.count("update"),"hidden CityView keeps its one-shot update queued");
    Node *production=city->controls["Production"];production->source=city->source;
    require(!choiceHost.backgroundCallbacksReady(production) && !choiceHost.backgroundCallbacksReady(other) &&
        !choiceHost.backgroundCallbacksReady(),"child controls, unrelated contexts, tooltip and hover do not inherit refresh permission");
    choiceUI.tick(choiceRoot,0.25);choiceUI.tick(choiceRoot,0.25);
    require(choiceHost.evaluate(city,"return {updates,clicks}").dump()=="[1,0]" && !city->handlers.count("update") &&
        !production->hidden && choiceHost.evaluate(other,"return updates").num()==0,
        "returned production refresh executes once, clears its slot, builds the control and leaves unrelated updates deferred");
    require(choiceHost.effects["c5j_choice_responses"].a.empty() && choiceHost.providerState["m3_pending"].boolean(),
        "refresh does not answer or clear the pending choice");
    choiceUI.layout(choiceRoot);choiceUI.mouse(choiceRoot,WM_LBUTTONDOWN,Vec(10,10),viewport);
    choiceUI.mouse(choiceRoot,WM_LBUTTONUP,Vec(10,10),viewport);
    require(choiceHost.evaluate(city,"return clicks").num()==1,"refreshed original-style row receives genuine button input and order/item voids");
    choiceHost.evaluate(city,"ContextPtr:SetUpdate(refresh);return nil");choiceUI.tick(choiceRoot,0.25);
    require(choiceHost.evaluate(city,"return updates").num()==2 && !city->handlers.count("update"),
        "a later dirty event can schedule another one-shot refresh while production remains pending");
    size_t errors=choiceUI.missing.a.size();
    choiceHost.evaluate(city,"ContextPtr:SetUpdate(function() ContextPtr:ClearUpdate();error('city refresh failure') end);return nil");
    size_t failedCall=choiceHost.calls.a.size();
    choiceUI.tick(choiceRoot,0.25);
    require(choiceUI.missing.a.size()==errors+1 && !city->handlers.count("update") &&
        choiceHost.calls[failedCall]["diagnostic"].str().find("city refresh failure")!=std::string::npos,
        "failed required refresh retains its original callback diagnostic");
    choiceHost.providerState["m3_pending"]=false;choiceUI.tick(choiceRoot,0.25);
    require(choiceHost.evaluate(other,"return updates").num()==1,"unrelated queued updates resume only after pending ends");
    choiceUI.destroy(choiceRoot);
}

}
