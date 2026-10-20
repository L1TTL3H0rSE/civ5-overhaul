#include "m4.h"
#include "sv_draw.h"
#include "sv_session.h"
#include "c5w_memory.h"
#include "../../host/core/civ5core64.h"
namespace c3 {
void m4HumanReturn(LuaHost &lua);
static Node *target(Node *n,Vec point,Rect clip) {
    if(!n || !n->visible()) return NULL;
    if(n->type=="CheckBox") {
        if(n->disabled) return NULL;
        if(hit(n->rect,point,clip)) return n;
        for(size_t i=0;i<n->chrome.size();++i)
            if(n->chrome[i]->visible() && hit(n->chrome[i]->rect,point,clip)) return n;
        return NULL;
    }
    Rect inner=n->type=="ScrollPanel"?intersect(clip,n->rect):clip;
    for(size_t i=n->chrome.size();i>0;--i) { Node *found=target(n->chrome[i-1],point,clip); if(found) return found; }
    for(size_t i=n->children.size();i>0;--i) { Node *found=target(n->children[i-1],point,n->children[i-1]->noClip?Rect(0,0,32768,32768):inner); if(found) return found; }
    return hit(n->rect,point,clip) && !n->disabled && (n->button() || n->type=="EditBox" || n->type=="CheckBox" || n->consumeButton)?n:NULL;
}
static Node *openPullDown(Node *n) {
    if(!n || !n->visible()) return NULL;
    if(n->type=="PullDown" && n->popup && n->popup->visible()) return n;
    for(size_t i=n->children.size();i>0;--i) { Node *found=openPullDown(n->children[i-1]);if(found) return found; }
    return NULL;
}
static Node *pick(Node *receiver,Vec point,Rect clip) {
    Node *pull=openPullDown(receiver);
    if(pull && hit(pull->popup->rect,point,clip)) return target(pull->popup,point,clip);
    return target(receiver,point,clip);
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
        Node *n=pick(receiver,point,clip);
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
class M4Input {
    UI &ui;LuaHost &lua;Renderer &render;SvScene &scene;J report;Node *errorText;
    void record() { writeText("client/out/m4-ui.json",report.dump()+"\n"); }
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
            if(hit(n->rect,p,items[i].clip) && pick(receiver,p,Rect(0,0,ui.screen.x,ui.screen.y))==n) found.push_back(n);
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
        require(n->visible() && !n->disabled && pick(receiver,point,Rect(0,0,ui.screen.x,ui.screen.y))==n,"original click target is obscured");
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
                require(lua.providerState["m4_last_save"].type==J::Object,"original SaveMenu did not publish a checkpoint");
                report["save"]=lua.providerState["m4_last_save"];checkpoint("after-save");report["status"]="PASS";record();return;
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
