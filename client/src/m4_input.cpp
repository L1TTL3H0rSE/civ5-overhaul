#include "m4.h"
#include "sv_draw.h"
#include "sv_session.h"
#include "c5w_memory.h"
#include "c5t_world.h"
#include "m3.h"
#include "../../host/core/civ5core64.h"
namespace c3 {
void m4HumanReturn(LuaHost &lua);
bool m2DrawIncluded(UI &ui,Node *node);
static Node *target(UI &ui,Node *n,Vec point,Rect clip) {
    if(!n || !n->visible()) return NULL;
    if(n->type=="CheckBox") {
        if(ui.vfs.profile["play"].boolean() && !m2DrawIncluded(ui,n)) return NULL;
        if(n->disabled) return NULL;
        if(hit(n->rect,point,clip)) return n;
        for(size_t i=0;i<n->chrome.size();++i)
            if(n->chrome[i]->visible() && hit(n->chrome[i]->rect,point,clip)) return n;
        return NULL;
    }
    Rect inner=n->type=="ScrollPanel"?intersect(clip,n->rect):clip;
    for(size_t i=n->chrome.size();i>0;--i) { Node *found=target(ui,n->chrome[i-1],point,clip); if(found) return found; }
    for(size_t i=n->children.size();i>0;--i) { Node *found=target(ui,n->children[i-1],point,n->children[i-1]->noClip?Rect(0,0,32768,32768):inner); if(found) return found; }
    if(ui.vfs.profile["play"].boolean() && !m2DrawIncluded(ui,n)) return NULL;
    return hit(n->rect,point,clip) && !n->disabled && (n->button() || n->type=="EditBox" || n->type=="CheckBox" || n->consumeButton)?n:NULL;
}
static Node *openPullDown(Node *n) {
    if(!n || !n->visible()) return NULL;
    if(n->type=="PullDown" && n->popup && n->popup->visible()) return n;
    for(size_t i=n->children.size();i>0;--i) { Node *found=openPullDown(n->children[i-1]);if(found) return found; }
    return NULL;
}
static Node *pick(UI &ui,Node *receiver,Vec point,Rect clip) {
    Node *pull=openPullDown(receiver);
    if(pull && hit(pull->popup->rect,point,clip)) return target(ui,pull->popup,point,clip);
    return target(ui,receiver,point,clip);
}
static void edited(UI &ui,Node *n,bool enter) {
    if(n->handlers.count("RegisterCallback") && ui.hooks) {
        J args=J::array();args.add(J());args.add(J());args.add(enter);
        ui.hooks->invoke(n,n->handlers["RegisterCallback"],args);
    }
}
static bool menuKey(LuaHost &lua,const MSG &msg) {
    if((msg.message!=WM_KEYDOWN && msg.message!=WM_KEYUP) || (msg.wParam!=VK_ESCAPE && msg.wParam!=VK_RETURN)) return false;
    UI &ui=lua.ui;Node *receiver=ui.popups.empty()?ui.root:ui.popups[0].first;
    std::string source=basename(receiver->source);
    if((source!="loadmenu.xml" && source!="savemenu.xml" && source!="gamemenu.xml") || !receiver->handlers.count("input")) return false;
    // These original context handlers own Escape/Return. Child mouse-consuming
    // decoration must not swallow keyboard messages before they reach them.
    J args=J::array();args.add((int)msg.message);args.add((int)msg.wParam);args.add((int)msg.lParam);
    lua.invoke(receiver,receiver->handlers["input"],args);return true;
}
bool m4WindowInput(LuaHost &lua,const MSG &msg) {
    UI &ui=lua.ui;
    if(!ui.vfs.profile.has("private_saves")) return false;
    if(msg.message==WM_KEYDOWN && msg.wParam==VK_CONTROL) { lua.providerState["m4_ctrl"]=true;return true; }
    if(msg.message==WM_KEYUP && msg.wParam==VK_CONTROL) { lua.providerState["m4_ctrl"]=false;return true; }
    if(msg.message==WM_LBUTTONDOWN || msg.message==WM_LBUTTONUP) {
        Node *receiver=ui.popups.empty()?ui.root:ui.popups[0].first;
        Vec point((short)LOWORD(msg.lParam)/ui.scale,(short)HIWORD(msg.lParam)/ui.scale);
        Rect clip(0,0,ui.screen.x,ui.screen.y);Node *pull=openPullDown(receiver);
        if(pull && msg.message==WM_LBUTTONDOWN && !hit(pull->popup->rect,point,clip) && !hit(pull->displayButton->rect,point,clip))
            ui.setHide(pull->popup,true);
        Node *n=pick(ui,receiver,point,clip);
        if(n && n->selectionOwner && n->selectionOwner->type=="PullDown") {
            if(msg.message==WM_LBUTTONDOWN) n->armed=true;
            else if(n->armed) {
                n->armed=false;Node *pull=n->selectionOwner;
                if(n==pull->displayButton) ui.setHide(pull->popup,!pull->popup->hidden);
                else {
                    if(n->callbacks.count(0)) { J args=J::array();args.add(n->void1);args.add(n->void2);lua.invoke(n,n->callbacks[0],args); }
                    ui.setHide(pull->popup,true);
                }
            }
            return true;
        }
        if(n && (n->type=="EditBox" || n->type=="CheckBox")) {
            if(msg.message==WM_LBUTTONDOWN) { n->armed=true;return true; }
            if(n->armed) {
                n->armed=false;
                if(n->type=="EditBox") {
                    if(ui.focus) ui.focus->focused=false;ui.focus=n;n->focused=true;
                    n->xml.attr["CursorPosition"]=n->xml.attr["SelectionPosition"]=J((int)codepoints(n->text).size()).dump();
                } else {
                    ui.setCheck(n,!n->checked);
                    if(n->handlers.count("RegisterCheckHandler")) { J args=J::array();args.add(n->checked);lua.invoke(n,n->handlers["RegisterCheckHandler"],args); }
                }
            }
            return true;
        }
    }
    Node *n=ui.focus;
    if(!n || !n->visible() || n->disabled || n->type!="EditBox") return menuKey(lua,msg);
    Node *receiver=ui.popups.empty()?ui.root:ui.popups[0].first;
    bool active=false;
    for(Node *p=n;p;p=p->parent) { if(!p->visible()) break;if(p==receiver) { active=true;break; } }
    if(!active) { n->focused=false;ui.focus=NULL;return menuKey(lua,msg); }
    if(msg.message!=WM_CHAR && msg.message!=WM_KEYDOWN) return menuKey(lua,msg);
    std::vector<unsigned> points=codepoints(n->text);
    size_t cursor=std::min(points.size(),(size_t)atoi(n->xml.get("CursorPosition","0").c_str()));
    size_t selection=std::min(points.size(),(size_t)atoi(n->xml.get("SelectionPosition","0").c_str()));
    if(msg.message==WM_KEYDOWN && msg.wParam=='A' && lua.providerState["m4_ctrl"].boolean()) {
        n->xml.attr["SelectionPosition"]="0";n->xml.attr["CursorPosition"]=J((int)points.size()).dump();return true;
    }
    if(msg.message==WM_KEYDOWN && msg.wParam==VK_RETURN) { edited(ui,n,true);return true; }
    if(msg.message==WM_KEYDOWN && msg.wParam!=VK_BACK && msg.wParam!=VK_DELETE) return menuKey(lua,msg);
    unsigned cp=(unsigned)msg.wParam;
    if(msg.message==WM_CHAR && (cp<32 || cp==127)) return true;
    require(cp<0xd800 || cp>0xdfff,"private edit supplementary UTF-16 input is not qualified");
    size_t begin=std::min(cursor,selection),end=std::max(cursor,selection);
    if(begin==end && msg.message==WM_KEYDOWN) {
        if(msg.wParam==VK_BACK && begin) --begin;
        else if(msg.wParam==VK_DELETE && end<points.size()) ++end;
    }
    if(msg.message==WM_CHAR && points.size()-(end-begin)+1>(size_t)atoi(n->xml.get("MaxLength","159").c_str())) return true;
    points.erase(points.begin()+begin,points.begin()+end);cursor=begin;
    if(msg.message==WM_CHAR) { points.insert(points.begin()+begin,cp);++cursor; }
    std::string text;for(size_t i=0;i<points.size();++i) text+=encode(points[i]);
    ui.setText(n,text);n->xml.attr["CursorPosition"]=n->xml.attr["SelectionPosition"]=J((int)cursor).dump();
    if(flag(n->xml.get("CallOnChar"))) edited(ui,n,false);
    return true;
}
static J nativeRead(LuaHost &lua,const char *name) {
    typedef const char *(__cdecl *Read)(civ5core_handle);
    Read read=(Read)GetProcAddress(GetModuleHandleA("civ5core64.dll"),name);
    require(read!=NULL,std::string("private read export missing: ")+name);
    const char *raw=read(lua.coreHandle);require(raw!=NULL,std::string("private read failed: ")+name);return parseJson(std::string(raw));
}
// Diagnostic offers only: submission still obtains its own fresh native legal envelope.
class ObservationLegal {
    unsigned long long owner=0;std::string stamp;J value;
  public:
    void invalidate() {owner=0;stamp.clear();value=J();}
    template<class Read> const J &get(unsigned long long handle,const J &version,Read read) {
        std::string next=version.dump();
        if(owner!=handle || stamp!=next) {
            invalidate(); // A failed refresh must never expose the previous offers.
            J fresh=read();
            require(fresh.type==J::Object && fresh["commands"].type==J::Array,"PLAY observation legal envelope required");
            value=fresh;stamp=next;owner=handle;
        }
        return value;
    }
};
void m4ObservationSelfTest() {
    ObservationLegal cache;int reads=0;
    auto read=[&]() {++reads;J value=parseJson("{\"commands\":[],\"next_sequence\":1}");value["next_sequence"]=reads;return value;};
    J version=parseJson("{\"turn\":128,\"player\":0,\"head\":1758,\"mode\":1,\"input\":0,\"sequence\":1,\"phase\":\"world\",\"generation\":0,\"pending\":false,\"commands\":0,\"choices\":0,\"continuations\":0,\"alt\":false,\"shift\":false,\"ctrl\":false,\"focus\":false}");
    const J *first=&cache.get(1,version,read);
    for(int i=0;i<10000;++i) require(&cache.get(1,version,read)==first && reads==1,"idle PLAY observations share one native enumeration");
    const char *fields[]={"turn","player","head","mode","input","sequence","phase","generation","pending","commands","choices","continuations","alt","shift","ctrl","focus"};
    for(const char *field:fields) {
        version[field]=version[field].dump()+" changed";int before=reads;
        require(cache.get(1,version,read)["next_sequence"].num()==before+1 && reads==before+1,"changed PLAY observation version refreshes offers");
    }
    int before=reads;cache.get(2,version,read);require(reads==before+1,"another core handle refreshes PLAY observations");
    J previous=version;version["phase"]="loadscreen";bool failed=false;
    try {cache.get(2,version,[]()->J {throw std::runtime_error("controlled legal read failure");});}
    catch(const std::exception &) {failed=true;}
    before=reads;cache.get(2,previous,read);
    require(failed && reads==before+1,"failed PLAY observation refresh invalidates the old response");
    cache.invalidate();before=reads;cache.get(2,previous,read);
    require(reads==before+1,"settle invalidation refreshes an otherwise identical PLAY observation");
}
class M4Input {
    UI &ui;LuaHost &lua;Renderer &render;SvScene &scene;J report;Node *errorText;
    ObservationLegal observationLegal; // m4Interact constructs a new M4Input for each host/window generation.
    void record() { writeJson("client/out/m4-ui.json",report); }
    void messages() {
        MSG msg;
        while(PeekMessageW(&msg,render.window,0,0,PM_REMOVE)) {
            if(!m4WindowInput(lua,msg)) windowInput(ui,msg);
            DispatchMessageW(&msg);
        }
        lua.pump();ui.layout(ui.root);
        if(lua.coreHandle && lua.providerState["m4_view"].type==J::Object && !lua.providerState.has("m4_load_request")) {
            try { m4HumanReturn(lua); }
            catch(const std::exception &e) { m4Error(lua,e.what());writeText("client/out/m4-autosave-error.json",J(e.what()).dump()+"\n"); }
        }
    }
    void post(UINT message,WPARAM w,LPARAM l=0) {
        DWORD pid=0;DWORD thread=GetWindowThreadProcessId(render.window,&pid);
        require(pid==GetCurrentProcessId() && thread==GetCurrentThreadId(),"C7d driver only targets our current window/thread");
        require(PostMessageW(render.window,message,w,l)!=0,"private own-window input post failed");
    }
    void key(int key) {
        size_t start=lua.calls.a.size();post(WM_KEYDOWN,key);post(WM_KEYUP,key);messages();
        J row=J::object();row["source"]="own HWND keyboard";row["control"]=key==VK_RETURN?"VK_RETURN":key==VK_ESCAPE?"VK_ESCAPE":J(key).dump();
        row["callbacks"]=J::array();
        for(size_t i=start;i<lua.calls.a.size();++i) if(lua.calls[i]["api"].str()=="Lua.callback") row["callbacks"].add(lua.calls[i]);
        report["input"].add(row);record();
    }
    void type(const std::string &text) {
        post(WM_KEYDOWN,VK_CONTROL);post(WM_KEYDOWN,'A');post(WM_KEYUP,'A');post(WM_KEYUP,VK_CONTROL);
        post(WM_KEYDOWN,VK_BACK);post(WM_KEYUP,VK_BACK);
        std::wstring value=wide(text);for(size_t i=0;i<value.size();++i) post(WM_CHAR,value[i]);messages();
    }
    Node *control(const std::string &source,const std::string &id,int ordinal=0) {
        std::vector<DrawItem> items;ui.collectDraw(ui.root,items,NULL,1,false,false);std::set<Node *> seen;std::vector<Node *> found;
        for(size_t i=0;i<items.size();++i) {
            Node *n=items[i].node;
            if(!n->owner || basename(n->owner->source)!=source || n->id!=id || !n->visible() || n->disabled || seen.count(n)) continue;
            seen.insert(n);Vec p(n->rect.x+n->rect.w/2,n->rect.y+n->rect.h/2);
            Node *receiver=ui.popups.empty()?ui.root:ui.popups[0].first;
            if(hit(n->rect,p,items[i].clip) && pick(ui,receiver,p,Rect(0,0,ui.screen.x,ui.screen.y))==n) found.push_back(n);
        }
        require(ordinal>=0 && (size_t)ordinal<found.size(),"original visible control unavailable: "+source+"/"+id+" count="+J((int)found.size()).dump());
        return found[ordinal];
    }
    void click(const std::string &source,const std::string &id,int ordinal=0) {
        frame("before-input",false);Node *n=control(source,id,ordinal);
        clickNode(n,ordinal);
    }
    void clickNode(Node *n,int ordinal=0) {
        frame("before-input",false);
        Vec point(n->rect.x+n->rect.w/2,n->rect.y+n->rect.h/2);
        Node *receiver=ui.popups.empty()?ui.root:ui.popups[0].first;
        require(n->visible() && !n->disabled && pick(ui,receiver,point,Rect(0,0,ui.screen.x,ui.screen.y))==n,"original click target is obscured");
        J row=J::object();row["source"]=basename(n->owner->source);row["control"]=n->id;row["rect"]=n->rect.json();row["ordinal"]=ordinal;
        int x=(int)floor((n->rect.x+n->rect.w/2)*ui.scale),y=(int)floor((n->rect.y+n->rect.h/2)*ui.scale);
        RECT bounds;require(GetClientRect(render.window,&bounds) && x>=0 && y>=0 && x<bounds.right && y<bounds.bottom,"private click outside own window");
        row["physical"]=numbers(x,y);size_t start=lua.calls.a.size();
        post(WM_LBUTTONDOWN,MK_LBUTTON,MAKELPARAM(x,y));post(WM_LBUTTONUP,0,MAKELPARAM(x,y));messages();
        row["callbacks"]=J::array();for(size_t i=start;i<lua.calls.a.size();++i) if(lua.calls[i]["api"].str()=="Lua.callback") row["callbacks"].add(lua.calls[i]);
        report["input"].add(row);record();
    }
    Node *field(const std::string &source,const std::string &id) {
        Node *found=NULL;
        for(auto it=lua.contexts.begin();it!=lua.contexts.end();++it)
            if(it->first->visible() && basename(it->first->source)==source && it->first->controls.count(id)) {
                require(found==NULL,"ambiguous visible original menu field");found=it->first->controls[id];
            }
        require(found!=NULL,"original field missing: "+source+"/"+id);return found;
    }
    static bool textBelow(Node *n,const std::string &text) {
        if(n->text==text) return true;
        for(size_t i=0;i<n->children.size();++i) if(textBelow(n->children[i],text)) return true;
        return false;
    }
    void select(const std::string &source,const std::string &name) {
        for(int i=0;;++i) {
            Node *n=control(source,"Button",i);
            if(textBelow(n,name) || (n->parent && textBelow(n->parent,name))) { click(source,"Button",i);return; }
        }
    }
    void enterName(const std::string &name) { click("savemenu.xml","NameBox");type(name);key(VK_RETURN); }
    void openMenu() { click("toppanel.xml","MenuButton"); }
    // C5i: with Squads' save-data hooks complete, SquadNames.lua:120 replaces the QuickSave callback with a bare
    // UI.QuickSave(), so the original GameMenu stays up; continue from it instead of reopening an obscured menu.
    void menuAfterQuickSave() {
        for(auto it=lua.contexts.begin();it!=lua.contexts.end();++it)
            if(it->first->visible() && basename(it->first->source)=="gamemenu.xml") { report["quick_menu_left_open"]=true;return; }
        report["quick_menu_left_open"]=false;openMenu();
    }
    void openSave() { click("gamemenu.xml","SaveGameButton"); }
    void load(const std::string &name) {
        click("gamemenu.xml","LoadGameButton");
        chooseLoad(name);
    }
    void chooseLoad(const std::string &name) {
        if(ui.vfs.profile["private_generation"].num()==0 || !lua.coreHandle) {
            click("loadmenu.xml","AutoCheck");frame("load-auto-filter");
            require(field("loadmenu.xml","NoGames")->visible()==m4List(m4Root(ui.vfs.profile),true).a.empty(),"private auto filter did not match private inventory");
            click("loadmenu.xml","AutoCheck");
            Node *sort=field("loadmenu.xml","SortByPullDown");
            clickNode(sort->displayButton);
            require(sort->entryStack->children.size()==2,"original sort choices changed");
            clickNode(ui.lookup(sort->entryStack->children[1],"Button"));
            report["original_name_sort_clicked"]=true;report["original_auto_filter_clicked"]=true;
        }
        select("loadmenu.xml",name);frame("load-menu");
        key(VK_RETURN);
        require(!lua.providerState.has("m4_load_request"),"LoadMenu Return unexpectedly selected a load");
        report["load_return_no_action"]=true;
        click("loadmenu.xml","Delete");key(VK_ESCAPE);
        require(field("loadmenu.xml","DeleteConfirm")->hidden,"LoadMenu Escape did not dismiss confirmation");
        report["load_escape_confirmation"]=true;
        click("loadmenu.xml","StartButton");
        require(lua.providerState["m4_load_request"].type==J::Object,"original LoadMenu did not issue a load intent");
        report["load"]=lua.providerState["m4_load_request"];
    }
    void saveChecks(const std::string &name) {
        std::string root=m4Root(ui.vfs.profile);
        J original=lua.providerState["m4_last_save"];
        openSave();enterName(name);
        require(!field("savemenu.xml","DeleteConfirm")->hidden,"original overwrite confirmation absent");
        frame("overwrite-confirm");key(VK_ESCAPE);
        require(field("savemenu.xml","DeleteConfirm")->hidden,"Escape did not close overwrite confirmation");
        require(hash(readFile(original["path"].str()))==original["sha256"].str(),"cancelled overwrite changed old checkpoint");
        report["overwrite_cancel_old_intact"]=true;
        // Deny list replacement with an ordinary OS share lock, then use the original Yes control.
        key(VK_RETURN);
        std::string index=root+"/manual/list.json";m4Path(root,index,true);
        std::string before=hash(readFile(index));
        HANDLE held=CreateFileW(wide(index).c_str(),GENERIC_READ,FILE_SHARE_READ,NULL,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,NULL);
        require(held!=INVALID_HANDLE_VALUE,"private overwrite fault lock unavailable");
        try { click("savemenu.xml","Yes"); } catch(...) { CloseHandle(held);throw; }
        CloseHandle(held);frame("overwrite-refused");
        require(lua.providerState["m4_error"].type==J::String && hash(readFile(index))==before &&
            hash(readFile(original["path"].str()))==original["sha256"].str(),"failed overwrite did not preserve prior publication");
        report["overwrite_failure_old_intact"]=true;
        key(VK_RETURN);click("savemenu.xml","Yes");
        J replacement=lua.providerState["m4_last_save"];
        require(replacement["path"].str()!=original["path"].str() &&
            hash(readFile(original["path"].str()))==original["sha256"].str(),"confirmed overwrite was not a verified sibling");
        report["save"]=replacement;report["overwrite_sibling"]=true;
        openSave();enterName("CON");frame("invalid-name");
        require(lua.providerState["m4_error"].type==J::String,"device save name was not visibly refused");
        require(lua.providerState["m4_last_save"]["path"].str()==replacement["path"].str(),"invalid save name changed publication");
        report["invalid_name_refused"]=true;
        enterName(name+" delete");J disposable=lua.providerState["m4_last_save"];
        openSave();select("savemenu.xml",name+" delete");click("savemenu.xml","Delete");click("savemenu.xml","Yes");
        require(GetFileAttributesW(wide(disposable["path"].str()).c_str())==INVALID_FILE_ATTRIBUTES,"original Delete retained checkpoint bytes");
        report["delete"]=disposable;click("savemenu.xml","BackButton");
        click("gamemenu.xml","QuickSaveButton");
        report["quick"]=lua.providerState["m4_last_save"];
        require(report["quick"]["kind"].str()=="quick","original QuickSave did not publish a quick checkpoint");
        checkpoint("after-quicksave");frame("quicksave");
        menuAfterQuickSave();load(name);
    }
    void frame(const std::string &name,bool capture=true) {
        if(ui.vfs.profile["play"].boolean()) capture=false;  // C5z: no frames in the owner's game
        ui.layout(ui.root);render.begin();scene.draw(render);ui.draw(render,ui.root);
        Node *pull=openPullDown(ui.popups.empty()?ui.root:ui.popups[0].first);
        if(pull) ui.draw(render,pull->popup);
        if(lua.providerState["m4_error"].type==J::String) {
            ui.setText(errorText,"Save/load failed: "+lua.providerState["m4_error"].str());
            Rect clip(0,0,ui.screen.x,ui.screen.y);render.box(Rect(50,70,ui.screen.x-100,100),Color(.3,0,0,.98),clip);
            ui.drawText(render,errorText,Vec(65,85),clip,1);
        }
        if(capture) {
            std::string path="client/out/m4-frame-"+name+".png";render.screenshot(path);
            J row=J::object();row["path"]=path;row["sha256"]=hash(readFile(path));row["physical"]=numbers(render.width,render.height);
            report["frames"][name]=row;c5wCompact(lua);c5wMemoryMark("m4 frame "+name,&lua,&ui,&render,&report);report["memory"]=c5wMemorySummary();writeText("client/out/m4-tree-"+name+".json",ui.dump(ui.root).dump()+"\n");record();
        }
        render.present();
    }
    void checkpoint(const std::string &name) {
        J value=J::object();value["observation"]=nativeRead(lua,"civ5core_observe");value["ui"]=nativeRead(lua,"civ5core_ui_state");
        value["hud"]=svRoot(lua,"local p=Players[Game.GetActivePlayer()];return {turn=Game.GetGameTurn(),year=Game.GetGameTurnYear(),gold=p:GetGold(),gold_rate=p:CalculateGoldRate(),science=p:GetScience(),culture=p:GetJONSCulture(),culture_rate=p:GetTotalJONSCulturePerTurn(),faith=p:GetFaith(),faith_rate=p:GetTotalFaithPerTurn(),happiness=p:GetExcessHappiness()}");
        value["hud_controls"]=J::object();
        std::string output=ui.vfs.profile["private_output"].str();
        if(!output.empty()) {
            requireOutputPath(output+"/.journal-check");value["journals"]=J::object();
            WIN32_FIND_DATAW data;HANDLE search=FindFirstFileW(wide(output+"/*.jsonl").c_str(),&data);
            if(search!=INVALID_HANDLE_VALUE) {
                do {
                    require(!(data.dwFileAttributes&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT|FILE_ATTRIBUTE_DEVICE)),"private journal snapshot path refused");
                    std::string file=utf8(data.cFileName);Bytes bytes=readFile(output+"/"+file);
                    value["journals"][file]["sha256"]=hash(bytes);value["journals"][file]["bytes"]=(double)bytes.size();
                }while(FindNextFileW(search,&data));DWORD end=GetLastError();FindClose(search);
                require(end==ERROR_NO_MORE_FILES,"private journal snapshot enumeration failed");
            }
        }
        for(auto it=lua.contexts.begin();it!=lua.contexts.end();++it) if(basename(it->first->source)=="toppanel.xml")
            for(auto c=it->first->controls.begin();c!=it->first->controls.end();++c) if(!c->second->text.empty()) value["hud_controls"][c->first]=c->second->text;
        writeText("client/out/m4-checkpoint-"+name+".json",value.dump()+"\n");report["checkpoints"][name]["sha256"]=hash(readFile("client/out/m4-checkpoint-"+name+".json"));record();
    }
    // ---- C5z play: the owner's game. Real window messages only; nothing is clicked for the owner. ----
    bool replyOpen=false,dispatched=false;size_t replyMark=0,choiceMark=0,eventMark=0;int lastTurn=-1,inputSerial=0;double lastState=0,lastTick=0,settleAt=0,lastSequence=-1;std::string lastError="null";
    void playLog(const J &row) {
        J r=row;r["utc"]=m3Utc();
        if(FILE *f=_wfopen(L"client/out/c5z-play-journal.jsonl",L"ab")) { std::string t=r.dump()+"\n";fwrite(t.data(),1,t.size(),f);fclose(f); }
    }
    bool playMessages(bool world,bool &input) {
        MSG msg;bool alive=true;
        while(PeekMessageW(&msg,NULL,0,0,PM_REMOVE)) {
            if(msg.message==WM_QUIT) { alive=false;continue; }
            if(msg.hwnd==render.window) {
                if(msg.message==WM_LBUTTONUP || msg.message==WM_RBUTTONUP || msg.message==WM_KEYDOWN || msg.message==WM_CHAR) ++inputSerial;
                // Menus (Game/Save/Load) change no game state: their clicks and typing need no engine settle.
                std::string head=ui.popups.empty()?"":lower(basename(ui.popups[0].first->source));
                bool menu=head=="gamemenu.xml" || head=="savemenu.xml" || head=="loadmenu.xml";
                bool act=!menu && (msg.message==WM_LBUTTONUP || msg.message==WM_RBUTTONUP || msg.message==WM_KEYDOWN);
                try {
                    MSG mapped=msg;
                    if(render.inputMessage(mapped) && !m4WindowInput(lua,mapped)) {
                        if(world) {
                            J row=c5zWorldInput(ui,lua,render,mapped);
                            if(row.has("kind") && (msg.message==WM_LBUTTONUP || msg.message==WM_RBUTTONUP || row.has("hotkey"))) playLog(row);
                        }
                        else windowInput(ui,mapped);
                    }
                } catch(const std::exception &e) { J row=J::object();row["kind"]="input_error";row["message"]=(int)msg.message;row["error"]=e.what();playLog(row); }
                input=input || act;
            }
            TranslateMessage(&msg);DispatchMessageW(&msg);
        }
        return alive && IsWindow(render.window) && !lua.closeRequested;
    }
    // play_smoke only (CIV5_PLAY_STATE=1): what the window shows, for a test that posts real messages to it.
    void playState(const std::string &phase,bool world) {
        if(!getenv("CIV5_PLAY_STATE") || IsIconic(render.window) || GetTickCount64()/1000.-lastState<0.5) return;
        RECT client;
        if(!GetClientRect(render.window,&client) || client.right<=0 || client.bottom<=0) return;
        lastState=GetTickCount64()/1000.;
        J st=J::object();st["phase"]=phase;st["pid"]=(double)GetCurrentProcessId();st["hwnd"]=(double)(uintptr_t)render.window;
        st["input_serial"]=inputSerial;
        st["client_pixels"]=numbers(client.right,client.bottom);st["backbuffer_pixels"]=numbers(render.width,render.height);
        st["scale"]=ui.scale;st["pending"]=lua.providerState["m3_pending"];st["kind"]=lua.providerState["m3_decision_kind"];
        st["reply_open"]=replyOpen;st["core_failure"]=lua.coreFailure;st["load_request"]=lua.providerState["m4_load_request"].type==J::Object;
        st["last_save"]=lua.providerState["m4_last_save"];st["error"]=lua.providerState["m4_error"];
        const J *legal=NULL;J head;
        if(lua.coreHandle && lua.coreFailure.empty()) {
            try {
                bool selected=world && !lua.providerState["m3_pending"].boolean();
                head=svRoot(lua,selected ?
                    "local u=UI.GetHeadSelectedUnit();return {turn=Game.GetGameTurn(),player=Game.GetActivePlayer(),id=u and u:GetID() or -1,x=u and u:GetX(),y=u and u:GetY(),interface_mode=UI.GetInterfaceMode()}" :
                    "return {turn=Game.GetGameTurn(),player=Game.GetActivePlayer()}");
                const J &ps=lua.providerState,&effects=lua.effects,&profile=ui.vfs.profile;
                J version=J::array();version.add(head);version.add(phase);version.add(world);version.add(inputSerial);version.add(lastSequence);
                version.add(profile["private_generation"]);version.add(ps["m3_pending"]);version.add(ps["m3_decision_kind"]);version.add(replyOpen);
                version.add((double)effects["cl5_commands"].a.size());version.add((double)effects["c5j_choice_responses"].a.size());version.add((double)effects["cl8_continuations"].a.size());
                version.add(ps["native_ui"]["alt"]);version.add(ps["native_ui"]["shift"]);version.add(ps["native_ui"]["ctrl"]);version.add(ui.focus!=NULL);
                legal=&observationLegal.get(lua.coreHandle,version,[&]() {return nativeRead(lua,"civ5core_legal_commands");});
                st["turn"]=(*legal)["turn"];st["sequence"]=(*legal)["next_sequence"];st["phase_core"]=(*legal)["phase"];
            } catch(const std::exception &e) {observationLegal.invalidate();legal=NULL;st["read_error"]=e.what();}
        } else {
            observationLegal.invalidate();
        }
        st["popups"]=J::array();for(size_t i=0;i<ui.popups.size();++i) st["popups"].add(ui.popups[i].first->instance);
        std::vector<DrawItem> items;ui.collectDraw(ui.root,items,NULL,1,false,false);J controls=J::array();
        Node *receiver=ui.popups.empty()?ui.root:ui.popups[0].first;std::set<Node *> seen;
        for(size_t i=0;i<items.size();++i) {
            Node *n=items[i].node;
            if(!n->owner || n->id.empty() || seen.count(n) || !n->visible() || n->disabled) continue;
            if(!((n->button() && n->callbacks.count(0)) || n->type=="EditBox" || n->type=="CheckBox")) continue;
            Vec c(n->rect.x+n->rect.w/2,n->rect.y+n->rect.h/2);
            if(!hit(n->rect,c,items[i].clip) || pick(ui,receiver,c,Rect(0,0,ui.screen.x,ui.screen.y))!=n) continue;
            seen.insert(n);J row=J::object();row["xml"]=basename(n->owner->source);row["id"]=n->id;row["void1"]=n->void1;
            if(world && row["xml"].str()=="unitpanel.xml" && n->id=="UnitActionButton" && !lua.providerState["m3_pending"].boolean())
                row["action"]=svRoot(lua,"local a=GameInfoActions["+J(n->void1).dump()+"]; return a and a.Type");
            Vec at=render.clientPoint(Vec(c.x*ui.scale,c.y*ui.scale));
            row["at"]=numbers(floor(at.x),floor(at.y));std::string text;
            std::vector<Node *> stack(1,n);
            while(!stack.empty() && text.size()<200) { Node *t=stack.back();stack.pop_back();if(!t->text.empty()) text+=t->text+"|";for(size_t k=0;k<t->children.size();++k) stack.push_back(t->children[k]); }
            row["text"]=text;controls.add(row);
        }
        st["controls"]=controls;
        if(world) {
            st["world"]=c5zWorldSeen(ui,lua,render,legal,head);
            const char *groups[]={"units","moves"};
            for(int g=0;g<2;++g) {
                J &rows=st["world"][groups[g]];
                for(size_t i=0;i<rows.a.size();++i) {
                    J &point=rows[i]["screen"];
                    point=render.clientPoint(Vec(point[0].num(),point[1].num())).json();
                }
            }
        }
        writeText("client/out/play-state.json.tmp",st.dump()+"\n");
        MoveFileExW(L"client/out/play-state.json.tmp",L"client/out/play-state.json",MOVEFILE_REPLACE_EXISTING);
    }
    void playDraw(bool world) {
        double now=GetTickCount64()/1000.,dt=lastTick?now-lastTick:0;lastTick=now;
        ui.tick(ui.root,dt);lua.pump();
        if(world) c5tWorldUpdate(ui,lua);
        ui.layout(ui.root);if(ui.leaderRoot) ui.layout(ui.leaderRoot);
        render.begin();if(world) c5tWorldDraw(render);ui.draw(render,ui.root);
        Node *pull=openPullDown(ui.popups.empty()?ui.root:ui.popups[0].first);
        if(pull) ui.draw(render,pull->popup);
        if(lua.providerState["m4_error"].type==J::String) {
            ui.setText(errorText,"Save/load failed: "+lua.providerState["m4_error"].str());
            Rect clip(0,0,ui.screen.x,ui.screen.y);render.box(Rect(50,70,ui.screen.x-100,100),Color(.3,0,0,.98),clip);
            ui.drawText(render,errorText,Vec(65,85),clip,1);
        }
        // play_smoke previews: the test names a shot in client/out/play-shot.txt; never in the owner's game.
        if(getenv("CIV5_PLAY_STATE") && GetFileAttributesW(L"client/out/play-shot.txt")!=INVALID_FILE_ATTRIBUTES) {
            Bytes b=readFile("client/out/play-shot.txt");std::string name(b.begin(),b.end());
            name.erase(name.find_last_not_of("\r\n ")+1);
            DeleteFileW(L"client/out/play-shot.txt");m4Name(name);render.screenshot("client/out/play-shot-"+name+".png");
        }
        render.present();
    }
    bool choiceAnswered() {
        const J &rows=lua.effects["c5j_choice_responses"];bool answered=false;
        for(size_t i=choiceMark;i<rows.a.size();++i) {
            J row=J::object();row["kind"]="choice_response";row["outcome"]=rows[i]["outcome"];row["error"]=rows[i]["error"];row["staged"]=J::array();
            for(size_t k=0;k<rows[i]["reply"]["choice_commands"].a.size();++k) row["staged"].add(rows[i]["reply"]["choice_commands"][k]["request"]);
            playLog(row);
            if(rows[i]["outcome"].str()!="ok") continue;
            const J &staged=rows[i]["reply"]["choice_commands"];
            for(size_t k=0;k<staged.a.size();++k) {
                std::string request=staged[k]["request"].str();
                std::string outcome=staged[k]["outcome"].type==J::String?staged[k]["outcome"].str():staged[k]["status"].type==J::String?staged[k]["status"].str():staged[k]["reply"]["status"].str();
                if(outcome=="ok" && request.find(" notification_activate ")==std::string::npos && request.find("UI.SelectCity")==std::string::npos &&
                   request.find(" city_select ")==std::string::npos) answered=true;
            }
        }
        choiceMark=rows.a.size();return answered;
    }
    // The M4 turn machine (m3_input.cpp m4Turns) without its policy: every answer is the owner's own click.
    void settle(bool input=true) {
        observationLegal.invalidate(); // Includes the late callback pass without another input message.
        J &ps=lua.providerState;
        for(int guard=0;guard<32 && lua.coreFailure.empty();++guard) {
            if(!ps["m3_pending"].boolean()) {
                dispatched=false;choiceMark=lua.effects["c5j_choice_responses"].a.size();
                // The engine's notification Update (and its audit snapshot, Q4) only after the engine executed something.
                double sequence=nativeRead(lua,"civ5core_legal_commands")["next_sequence"].num();
                bool update=sequence!=lastSequence;lastSequence=sequence;
                lua.refreshCoreUI();lua.pumpCoreCallbacks(update);lua.pump();ui.tick(ui.root,0);lua.pump();return;
            }
            if(ps["m3_decision_kind"].str()!="mandatory_choice") {
                if(replyOpen) {
                    m3ReplyOpened(lua);bool closed=false;const J &rows=lua.effects["civ5core_ui_drain_callbacks"];
                    for(size_t i=replyMark;i<rows.a.size();++i) if(rows[i]["name"].str()=="CL22.LeaderReplyClosed") closed=true;
                    if(!closed) return;
                    replyOpen=false;ps["cl22_reply_window"]=false;J row=J::object();row["kind"]="reply_closed";playLog(row);
                    m3ContinueTurn(lua);dispatched=false;continue;
                }
                if(ps["m3_pending_answered"].boolean()) {
                    J opened=m3ReplyOpened(lua);J row=J::object();row["kind"]="diplomacy_answered";row["reply_opened"]=opened.type==J::Object;playLog(row);
                    if(opened.type==J::Object) {
                        for(int i=0;i<8 && m3DispatchReply(lua);++i) {}
                        replyOpen=true;replyMark=lua.effects["civ5core_ui_drain_callbacks"].a.size();ps["cl22_reply_window"]=true;return;
                    }
                    m3ContinueTurn(lua);dispatched=false;continue;
                }
                if(!dispatched) {
                    dispatched=true;J row=J::object();row["kind"]="diplomacy";row["legal"]=nativeRead(lua,"civ5core_legal_commands")["diplomacy"];
                    try { m3DispatchPending(lua);row["dispatch"]="PASS"; } catch(const std::exception &e) { row["dispatch"]=e.what(); }
                    playLog(row);
                }
                return;
            }
            if(ps["c5s_choice_after_continuation"].boolean()) {
                ps.o.erase("c5s_choice_after_continuation");lua.pumpCoreCallbacks(false);lua.pump();ui.tick(ui.root,0);lua.pump();
            } else if(input) { lua.pumpCoreCallbacks(true);lua.pump();ui.tick(ui.root,0);lua.pump(); }  // as M3 click() after a click in a choice
            input=false;
            if(!dispatched) { dispatched=true;J row=J::object();row["kind"]="mandatory_choice";row["blocking"]=ps["m3_blocking_type"];playLog(row); }
            if(!choiceAnswered()) return;
            J row=J::object();row["kind"]="choice_answered";playLog(row);
            ps["m3_pending_answered"]=true;m3ContinueTurn(lua);dispatched=false;
        }
    }
    void playTurn() {
        if(!lua.coreHandle || !lua.coreFailure.empty() || lua.providerState["m3_pending"].boolean()) return;
        J legal=nativeRead(lua,"civ5core_legal_commands");int turn=(int)legal["turn"].num(-1);
        if(turn==lastTurn) return;
        lastTurn=turn;c5wCompact(lua);c5wMemoryMark("play turn "+J(turn).dump(),&lua,&ui,&render,NULL);
        J row=J::object();row["kind"]="turn";row["turn"]=turn;row["sequence"]=legal["next_sequence"];row["memory"]=c5wMemorySummary();playLog(row);
        try { m4HumanReturn(lua); } catch(const std::exception &e) { m4Error(lua,e.what()); }
        lua.providerState["c5z_autosave_armed"]=true;  // autosaves start with the first turn played, not at the load
    }
    std::string playWorld() {
        ShowWindow(render.window,SW_SHOW);SetForegroundWindow(render.window);SetWindowTextW(render.window,L"Civilization V - own client");
        lua.providerState["c5o_m4"]=true;
        // Loader readers are complete; release their histories before the first world settle opens new windows.
        c5wCompact(lua);
        eventMark=lua.effects["native_event_requests"].a.size();choiceMark=lua.effects["c5j_choice_responses"].a.size();
        J start=J::object();start["kind"]="world";start["turn"]=svRoot(lua,"return Game.GetGameTurn()");playLog(start);
        try { settle(false); } catch(const std::exception &e) { J row=J::object();row["kind"]="settle_error";row["error"]=e.what();playLog(row); }
        playTurn();
        for(;;) {
            bool input=false;
            if(!playMessages(true,input)) return lua.closeRequested?"exit_game":"window";
            // The engine's answer to a click (a selection, a popup) can arrive a frame later: settle again shortly after.
            bool late=!input && settleAt>0 && GetTickCount64()/1000.>=settleAt;
            if(input || late) {
                try { settle(input); } catch(const std::exception &e) { J row=J::object();row["kind"]="settle_error";row["error"]=e.what();playLog(row); }
                playTurn();settleAt=input?GetTickCount64()/1000.+0.3:0;
            }
            if(lua.providerState["m4_load_request"].type==J::Object) return "load";
            const J &events=lua.effects["native_event_requests"];
            for(size_t i=eventMark;i<events.a.size();++i) if(events[i]["event"].str()=="Events.ExitToMainMenu") return "main_menu";
            eventMark=events.a.size();
            if(!lua.coreFailure.empty()) { m4Error(lua,lua.coreFailure); }
            if(lua.providerState["m4_error"].dump()!=lastError) {
                lastError=lua.providerState["m4_error"].dump();J row=J::object();row["kind"]="save_load_error";row["error"]=lua.providerState["m4_error"];
                for(auto it=lua.contexts.begin();it!=lua.contexts.end();++it) if(basename(it->first->source)=="savemenu.xml" && it->first->controls.count("NameBox")) row["name_box"]=it->first->controls["NameBox"]->text;
                playLog(row);
            }
            playDraw(true);playState("world",true);Sleep(10);
        }
    }
    // Front end and LoadScreen: the original contexts wait for the owner's clicks.
    bool playWait(const std::string &phase,const char *flag) {
        ShowWindow(render.window,SW_SHOW);SetForegroundWindow(render.window);SetWindowTextW(render.window,L"Civilization V - own client");
        for(;;) {
            bool input=false;
            if(!playMessages(false,input)) return false;
            if(lua.providerState[flag].type==J::Object || lua.providerState[flag].boolean()) return true;
            if(phase=="front" && ui.vfs.profile["m2"].boolean() && ui.popups.empty()) return false;
            playDraw(false);playState(phase,false);Sleep(10);
        }
    }
  public:
    M4Input(UI &u,LuaHost &l,Renderer &r,SvScene &s):ui(u),lua(l),render(r),scene(s),report(J::object()) {
        errorText=ui.create(parseXml("<Label ID='PrivateSaveError' Font='TwCenMT24' WrapWidth='1700' Hidden='1'/>"),ui.root,ui.root);
        report["input"]=J::array();report["status"]="RUNNING";
        report["input_path"]="PostMessageW own HWND -> private input adapter/shared windowInput -> original Lua handlers";
        report["keyboard_scope"]="bounded private edit adapter; original C2-EDIT-15/23 keyboard payload is unmeasured";
    }
    void run(const std::string &scenario) {
        try {
            ShowWindow(render.window,SW_SHOWNOACTIVATE);SetWindowTextW(render.window,L"C7d private save/load - own client");
            if(scenario=="screen-error") {
                frame("load-screen-failed");report["status"]="FAIL";report["error"]=lua.providerState["m4_error"];record();return;
            }
            if(scenario=="play-front") {
                // M1 keeps the underlying MainMenu alive when a child popup closes.
                report["status"]=playWait("front","m4_load_request")?"PASS":"EXIT";record();return;
            }
            if(scenario=="play") {
                std::string reason=playWorld();report["status"]="PASS";report["exit"]=reason;record();
                J exit=J::object();exit["reason"]=reason;exit["turn"]=lastTurn;writeText("client/out/c5z-play-exit.json",exit.dump()+"\n");
                J row=J::object();row["kind"]="exit";row["reason"]=reason;playLog(row);return;
            }
            if(scenario=="continue" && ui.vfs.profile["play"].boolean()) {
                // C5z: the owner presses the original LoadScreen Continue himself.
                if(!playWait("loadscreen","m4_loadscreen_close_requested")) { lua.closeRequested=true;report["status"]="EXIT";record();return; }
                require(!lua.providerState["native_ui"]["dont_show_popups"].boolean(),"original LoadScreen did not release popup suppression");
                report["status"]="PASS";record();return;
            }
            if(scenario=="continue") {
                report["before_continue"]["popup_suppression"]=lua.providerState["native_ui"]["dont_show_popups"];
                report["before_continue"]["native"]=svRoot(lua,"return {paused=Game.GetPausePlayer(),active=Game.GetActivePlayer()}");
                report["before_continue"]["options"]=lua.effects["m4_loadscreen_options"];
                require(report["before_continue"]["popup_suppression"].boolean(),"original LoadScreen did not suppress popups");
                require(report["before_continue"]["native"]["paused"].num(-2)==report["before_continue"]["native"]["active"].num(-3),"original LoadScreen did not pause the active native player");
                require(report["before_continue"]["options"].a.size()==3,"original LoadScreen did not clear all three native MP options");
                frame("load-screen");click("loadscreen.xml","ActivateButton");
                require(lua.providerState["m4_loadscreen_close_requested"].boolean(),"original LoadScreen did not emit close");
                require(!lua.providerState["native_ui"]["dont_show_popups"].boolean(),"original LoadScreen did not release popup suppression");
                const J &callbacks=report["input"].a.back()["callbacks"];
                bool activated=false;
                for(size_t i=0;i<callbacks.a.size();++i) if(callbacks[i]["control"].str()=="ActivateButton") {
                    require(callbacks[i]["completed"].boolean(),"original LoadScreen Continue callback failed");activated=true;
                }
                require(activated,"original LoadScreen Continue callback was not observed");
                require(svRoot(lua,"return Game.GetPausePlayer()").num(-2)==-1,"LoadScreen did not unpause the native game");
                report["status"]="PASS";record();return;
            }
            if(scenario=="select") {
                require(!lua.coreHandle,"fresh list must precede native game opening");
                chooseLoad(ui.vfs.profile["private_selection"].str());
                report["status"]="PASS";record();return;
            }
            if(scenario=="recover" || scenario=="recover-test") {
                require(!lua.coreHandle,"recovery menu must have no attached game");frame("load-error-menu");
                if(scenario=="recover-test") {
                    click("loadmenu.xml","AutoCheck");click("loadmenu.xml","AutoCheck");key(VK_ESCAPE);
                    require(ui.popups.empty(),"recovery menu Back/Escape did not close the original popup");
                    report["recovery_controls_verified"]=true;
                } else {
                    while(IsWindow(render.window) && !ui.popups.empty() && !lua.providerState.has("m4_load_request")) {
                        messages();if(!IsWindow(render.window)) break;frame("recovery",false);Sleep(16);
                    }
                }
                report["status"]="LOAD FAILED";report["error"]=lua.providerState["m4_error"];record();return;
            }
            if(scenario=="m3-save") {
                // C5q: the M3 process at its last M4 turn; the name carries the turn and pid (repeat runs never overwrite).
                checkpoint("before-save");openMenu();frame("game-menu");click("gamemenu.xml","SaveGameButton");frame("save-menu");
                std::string name="C5q T"+J((int)svRoot(lua,"return Game.GetGameTurn()").num()).dump()+" "+J((int)GetCurrentProcessId()).dump();
                click("savemenu.xml","NameBox");type(name);frame("save-name");key(VK_RETURN);frame("after-save");
                report["save"]=lua.providerState["m4_last_save"];checkpoint("after-save");
                m4RequireSaveSuccess(lua.providerState,name);report["status"]="PASS";record();return;
            }
            checkpoint("before");frame("hud");
            int generation=(int)ui.vfs.profile["private_generation"].num();
            report["generation"]=generation;
            if(scenario=="fresh-reload" && generation==0) {
                // C5q: the fresh-process load (generation 0) reloads the same checkpoint through the original LoadMenu.
                openMenu();load(ui.vfs.profile["core"]["save"]["name"].str());report["status"]="PASS";record();return;
            }
            if(generation>0 || scenario=="fresh") {
                frame("after-reload");
                if(scenario=="accept" && generation==1) {
                    openMenu();click("gamemenu.xml","QuickSaveButton");
                    J quick=lua.providerState["m4_last_save"];report["quick"]=quick;
                    require(quick["kind"].str()=="quick","original QuickSave did not publish after reload");
                    checkpoint("after-quicksave");frame("quicksave");
                    menuAfterQuickSave();load(quick["name"].str());
                }
                report["status"]="PASS";record();return;
            }
            openMenu();frame("game-menu");
            click("gamemenu.xml","SaveGameButton");frame("save-menu");
            std::string name="C7d T128 "+J((int)GetCurrentProcessId()).dump();
            click("savemenu.xml","NameBox");type(name);frame("save-name");
            checkpoint("before-save");
            key(VK_RETURN);frame("after-save");
            require(lua.providerState["m4_last_save"].type==J::Object,"original SaveMenu did not publish a checkpoint");
            report["save"]=lua.providerState["m4_last_save"];checkpoint("after-save");
            if(scenario=="accept") saveChecks(name);
            else if(scenario=="reload") load(name);
            report["status"]="PASS";record();
        } catch(const std::exception &e) { report["status"]="FAIL";report["error"]=e.what();m4Error(lua,e.what());frame("failure");record();throw; }
    }
};
void m4Interact(UI &ui,LuaHost &lua,Renderer &renderer,SvScene &scene,const std::string &scenario) {
    M4Input(ui,lua,renderer,scene).run(scenario);
}
}
