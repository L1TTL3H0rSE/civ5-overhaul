#include "sv_click.h"
#include "sv_layers.h"
#include "sv_input.h"
namespace c3 {
std::string m2Ownership(Node *node);
template<class T> static T bridge(const char *name) {
    T fn=(T)GetProcAddress(GetModuleHandleA("civ5core64.dll"),name);require(fn!=NULL,std::string("CL4 input export missing: ")+name);return fn;
}
static const J *unitPlot(const J &snapshot,int owner,int id) {
    for(size_t i=0;i<snapshot["plots"].a.size();++i) for(size_t u=0;u<snapshot["plots"][i]["units"].a.size();++u) {
        const J &unit=snapshot["plots"][i]["units"][u];if(unit["owner"].num()==owner && unit["id"].num()==id) return &snapshot["plots"][i];
    }
    return NULL;
}
static bool hudHit(UI &ui,Vec pixel) {
    Vec point=mousePoint(pixel,ui.scale);std::vector<DrawItem> items;ui.collectDraw(ui.root,items,NULL,1,false,false);
    for(size_t i=0;i<items.size();++i) {
        Node *node=items[i].node;if(m2Ownership(node)!="screen-hud") continue;
        bool primitive=items[i].caption || !node->texture.empty() || node->type=="Grid" || node->type=="Box" || node->button() || node->consumeButton;
        Rect area=intersect(node->rect,items[i].clip);
        if(primitive && area.w>0 && area.h>0 && point.x>=area.x && point.y>=area.y && point.x<area.x+area.w && point.y<area.y+area.h) return true;
    }
    return false;
}
class Input {
    UI &ui;LuaHost &lua;SvSession &session;SvScene &scene;Renderer &renderer;
    J camera,report;bool pressed,running;Vec down;
    J pick(Vec point) {
        J input=J::object();input["screen"]=point.json();input["viewport"]=numbers(renderer.width,renderer.height);input["pan"]=camera["pan"];input["zoom"]=camera["zoom"];
        input["map_size"]=numbers(session.plots["width"].num(),session.plots["height"].num());input["wrap_x"]=session.plots["wrap_x"];return svPick(input);
    }
    std::string owner(Vec point) {
        if(point.x<0 || point.y<0 || point.x>=renderer.width || point.y>=renderer.height) return "outside-window";
        if(!ui.popups.empty()) return "popup";
        if(hudHit(ui,point)) return "HUD";
        J state=svRoot(lua,"return {city=UI.IsCityScreenUp(),mode=UI.GetInterfaceMode(),selection=InterfaceModeTypes.INTERFACEMODE_SELECTION}");
        if(state["city"].boolean() || state["mode"].num(-1)!=state["selection"].num(-2)) return "unsupported-interface-mode";
        return "map";
    }
    void redraw() {
        lua.pumpCoreCallbacks(true);try { lua.pump(); } catch(const std::exception &e) { ui.issue("SV callbacks",e.what(),ui.root); }
        ui.layout(ui.root);scene.prepare(ui,session.plots,camera);renderer.begin();scene.draw(renderer);ui.draw(renderer,ui.root);renderer.present();
    }
    void viewport() {
        RECT rect;require(GetClientRect(renderer.window,&rect)!=0,"SV client rectangle");
        unsigned w=rect.right-rect.left,h=rect.bottom-rect.top;if(!w || !h) return;
        if(w!=renderer.width || h!=renderer.height) {
            SvPipeline::resize(renderer,w,h);ui.screen=Vec(ceil(w/ui.scale),ceil(h/ui.scale));camera["renderer_viewport"]=numbers(w,h);
            ui.layout(ui.root);scene.prepare(ui,session.plots,camera);
            report["viewport_changes"].add(camera["renderer_viewport"]);
        }
    }
    J act(Vec point,bool modifiers) {
        J row=J::object();row["screen"]=point.json();row["camera"]=camera;row["geometric"]=pick(point);row["input_owner"]=owner(point);row["action"]="none";
        if(row["geometric"]["accepted"].boolean()) lua.providerState["sv"]["mouse_grid"]=row["geometric"]["plot"];else lua.providerState["sv"].o.erase("mouse_grid");
        lua.providerState["sv"]["click_consumed"]=false;
        if(!svMapActionCandidate(true,row["input_owner"].str()) || modifiers || !row["geometric"]["accepted"].boolean()) { row["refusal"]=modifiers ? "modified/queued input is outside bounded CL3 routes" : "input owner or geometric rejection";return row; }
        J current=svRoot(lua,"local u=UI.GetHeadSelectedUnit(); return {player=Game.GetActivePlayer(),turn=Game.GetGameTurn(),active=Players[Game.GetActivePlayer()]:IsTurnActive(),id=u and u:GetID(),owner=u and u:GetOwner()} ");
        require(current["active"].boolean() && current["player"].num()==session.legal["player"].num() && current["turn"].num()==session.legal["turn"].num(),"stale SV input turn/player");
        const J &grid=row["geometric"]["plot"];int x=(int)grid[0].num(),y=(int)grid[1].num(),w=(int)session.plots["width"].num();const J &plot=session.plots["plots"][x+y*w];
        if(!plot["revealed"].boolean() || !plot["visible"].boolean()) { row["refusal"]="geometric hit does not disclose hidden contents";return row; }
        int ownCount=0,own=-1;
        for(size_t i=0;i<plot["units"].a.size();++i) if(plot["units"][i]["owner"].num()==current["player"].num()) { ++ownCount;own=(int)plot["units"][i]["id"].num(); }
        if(ownCount>1) { row["refusal"]="stack selection priority UNKNOWN";return row; }
        if(ownCount==1) {
            int ok=bridge<decltype(&civ5core_ui_select_unit)>("civ5core_ui_select_unit")(lua.coreHandle,(int)current["player"].num(),own);
            if(!ok) { const char *error=bridge<decltype(&civ5core_last_error)>("civ5core_last_error")();throw std::runtime_error(error ? error : "CL4 selection failed"); }
            J selected=svRoot(lua,"local u=assert(UI.GetHeadSelectedUnit()); local p=assert(UI.GetSelectionPlot()); return {id=u:GetID(),owner=u:GetOwner(),x=p:GetX(),y=p:GetY()} ");
            require(selected["id"].num()==own && selected["owner"].num()==current["player"].num() && selected["x"].num()==x && selected["y"].num()==y,"CL4 selection readback differs");
            row["action"]="select";row["selection"]=selected;session.refresh();lua.providerState["loaded_state"]["selected_unit"]=selected;
        } else {
            if(current["id"].type!=J::Number || current["owner"].num()!=current["player"].num()) { row["refusal"]="no owned live CL4 selection";return row; }
            session.refresh();J candidate;int count=0;
            for(size_t i=0;i<session.legal["commands"].a.size();++i) {
                const J &c=session.legal["commands"][i];std::string type=c["type"].str();
                if((type=="move" || type=="attack" || type=="ranged_attack") && c["unit"].num()==current["id"].num() && c["x"].num()==x && c["y"].num()==y) { candidate=c;++count; }
            }
            if(count!=1) { row["refusal"]=count ? "ambiguous command intent" : "no current bounded CL3 offer";return row; }
            row["request"]=candidate["request"];row["reply"]=session.command((int)current["player"].num(),(int)current["id"].num(),(int)current["turn"].num(),candidate["type"].str(),x,y);
            row["action"]=candidate["type"];row["selection_after"]=svRoot(lua,"local u=UI.GetHeadSelectedUnit(); return {id=u and u:GetID(),owner=u and u:GetOwner(),x=u and u:GetX(),y=u and u:GetY()} ");
        }
        lua.providerState["sv"]["click_consumed"]=true;redraw();return row;
    }
    void message(const MSG &msg) {
        if(msg.hwnd!=renderer.window) return;Vec point((short)LOWORD(msg.lParam),(short)HIWORD(msg.lParam));
        J &input = lua.providerState["native_ui"];
        input["ctrl"] = (GetKeyState(VK_CONTROL) & 0x8000) != 0; input["alt"] = (GetKeyState(VK_MENU) & 0x8000) != 0;
        input["shift"] = (GetKeyState(VK_SHIFT) & 0x8000) != 0; input["focused"] = GetForegroundWindow() == renderer.window;
        if (msg.message >= WM_MOUSEFIRST && msg.message <= WM_MOUSELAST) {
            Vec logical = mousePoint(point, ui.scale); const J old = input["mouse_pos"];
            input["mouse_pos"] = numbers((float)logical.x, (float)logical.y);
            input["mouse_delta"] = numbers((float)(logical.x - old[0].num()), (float)(logical.y - old[1].num())); input["num_pointers"] = 1;
        }
        if(msg.message==WM_LBUTTONDOWN) { down=point;pressed=owner(point)=="map"; }
        else if(msg.message==WM_LBUTTONUP) {
            bool modifiers=(msg.wParam&(MK_CONTROL|MK_SHIFT))!=0 || (GetKeyState(VK_MENU)&0x8000)!=0;
            J row;
            if(pressed && fabs(point.x-down.x)<=4 && fabs(point.y-down.y)<=4) row=act(point,modifiers);
            else { row=J::object();row["screen"]=point.json();row["geometric"]=pick(point);row["input_owner"]=owner(point);row["action"]="none";row["refusal"]="no map-owned click press or drag"; }
            pressed=false;report["clicks"].add(row);writeText("client/out/sv-clicks.json",report.dump()+"\n");
        } else if(msg.message==WM_MOUSEMOVE) {
            J hit=pick(point);if(hit["accepted"].boolean()) lua.providerState["sv"]["mouse_grid"]=hit["plot"];else lua.providerState["sv"].o.erase("mouse_grid");
            PendingEvent over; over.name = "Events.WorldMouseOver"; over.args = J::array(); over.args.add(owner(point) == "map"); lua.pending.push_back(over);
            report["world_mouse_over_producer"] = "own Win32 mouse stream and C6 ownership; native timing NOT VERIFIED";
        }
    }
    void pump() {
        MSG msg;while(PeekMessageW(&msg,NULL,0,0,PM_REMOVE)) {
            if(msg.message==WM_QUIT) { running=false;break; }
            viewport();message(msg);TranslateMessage(&msg);DispatchMessageW(&msg);
        }
        if(running && IsWindow(renderer.window)) { viewport(); lua.pump(); lua.syncCoreInput(); }
    }
    Vec screen(int x,int y) { return svScreen(svCenter(x,y,(int)session.plots["height"].num()),Vec(renderer.width,renderer.height),svPair(camera["pan"]),camera["zoom"].num()); }
    void click(Vec point) {
        int x=(int)floor(point.x+.5),y=(int)floor(point.y+.5);require(x>=0 && y>=0 && x<(int)renderer.width && y<(int)renderer.height,"scripted click lies in actual window");
        size_t before=report["clicks"].a.size();
        require(PostMessageW(renderer.window,WM_LBUTTONDOWN,MK_LBUTTON,MAKELPARAM(x,y)) && PostMessageW(renderer.window,WM_LBUTTONUP,0,MAKELPARAM(x,y)),"queue own-window click");pump();
        require(report["clicks"].a.size()==before+1,"exactly one release processed");
    }
    void capture(const char *name) {
        renderer.begin();scene.draw(renderer);ui.draw(renderer,ui.root);std::string file=std::string("client/out/sv-frame-click-")+name+".png";
        renderer.screenshot(file);renderer.present();J row=J::object();row["path"]=file;row["sha256"]=hash(readFile(file));report["frames"][name]=row;
        writeText(std::string("client/out/sv-click-")+name+"-draw.json",scene.report.dump()+"\n");
    }
  public:
    Input(UI &u,LuaHost &l,SvSession &s,SvScene &sc,Renderer &r) : ui(u),lua(l),session(s),scene(sc),renderer(r),camera(sc.report["camera"]),pressed(false),running(true) {
        report=J::object();report["clicks"]=J::array();report["viewport_changes"]=J::array();report["native_conformance"]="NOT VERIFIED; own Win32 messages and declared camera";
    }
    void run(bool test,bool live) {
        viewport();RECT bounds;GetWindowRect(renderer.window,&bounds);POINT origin={0,0};ClientToScreen(renderer.window,&origin);
        report["window_origin"]=numbers(origin.x,origin.y);report["actual_client"]=numbers(renderer.width,renderer.height);
        RECT work={};SystemParametersInfoW(SPI_GETWORKAREA,0,&work,0);report["work_area"]=numbers(work.left,work.top,work.right-work.left,work.bottom-work.top);
        if(test) {
            session.verifyReadOnly();int player=(int)session.plots["active_player"].num();const J *from=unitPlot(session.plots,player,1002);require(from!=NULL,"Warrior1002 is not visible");
            int x=(int)(*from)["x"].num(),y=(int)(*from)["y"].num();J oldCamera=camera;unsigned oldW=renderer.width,oldH=renderer.height;
            J coldPlots=session.plots,baseFog=scene.report["layer_coverage"]["fog"];
            camera["grid"]=true;redraw();capture("grid-fog-on");
            require(scene.report["layer_coverage"]["fog"].dump()==baseFog.dump(),"grid changed full-hex fog coverage");
            report["cold_load"]["grid_fog_on"]=scene.report["layer_coverage"]["fog"];
            J oldFog=lua.providerState["sv"]["fog_drawing"];
            lua.evaluate(ui.root,"StrategicViewShowFogOfWar(false); return nil");redraw();capture("grid-fog-off");
            const J &off=scene.report["layer_coverage"]["fog"];
            require(off["hidden_draws"].num()==0 && off["unexplored_draws"].num()==baseFog["unexplored_draws"].num() && off["unknown_background_draws"].num()==baseFog["unknown_background_draws"].num() && off["hidden_terrain_restored"].num()==0,"cold fog toggle disclosed unknown terrain or uncovered unexplored");
            report["cold_load"]["grid_fog_off"]=off;session.refresh();require(session.plots.dump()==coldPlots.dump(),"fog/grid toggle changed team knowledge");session.verifyReadOnly();
            lua.evaluate(ui.root,oldFog.boolean() ? "StrategicViewShowFogOfWar(true); return nil" : "StrategicViewShowFogOfWar(false); return nil");camera=oldCamera;redraw();report["cold_load"]["knowledge_unchanged"]=true;
            RECT resized={0,0,1280,720};AdjustWindowRect(&resized,WS_OVERLAPPEDWINDOW,FALSE);
            require(SetWindowPos(renderer.window,NULL,80,100,resized.right-resized.left,resized.bottom-resized.top,SWP_NOZORDER|SWP_NOACTIVATE)!=0,"resize own test window");viewport();
            Vec at=screen(x,y);POINT desktop={(LONG)at.x,(LONG)at.y};ClientToScreen(renderer.window,&desktop);POINT local=desktop;ScreenToClient(renderer.window,&local);
            require(local.x==(LONG)at.x && local.y==(LONG)at.y,"desktop/client origin roundtrip");J hit=pick(Vec(local.x,local.y));require(hit["accepted"].boolean() && hit["plot"].dump()==numbers(x,y).dump(),"resized camera pick");
            report["origin_resize_pick"]=hit;report["resized_actual_client"]=numbers(renderer.width,renderer.height);redraw();capture("resized");
            SetWindowPos(renderer.window,NULL,bounds.left,bounds.top,bounds.right-bounds.left,bounds.bottom-bounds.top,SWP_NOZORDER|SWP_NOACTIVATE);viewport();
            require(renderer.width==oldW && renderer.height==oldH && camera.dump()==oldCamera.dump(),"restore test viewport/camera");
            J legalBefore=session.legal;bool testedHud=false;
            std::vector<DrawItem> items;ui.collectDraw(ui.root,items,NULL,1,false,false);
            for(size_t i=0;i<items.size() && !testedHud;++i) if(m2Ownership(items[i].node)=="screen-hud") {
                Rect r=intersect(items[i].node->rect,items[i].clip);Vec p((r.x+r.w/2)*ui.scale,(r.y+r.h/2)*ui.scale);
                if(r.w>2 && r.h>2 && p.x>0 && p.y>0 && p.x<renderer.width && p.y<renderer.height && hudHit(ui,p)) { click(p);testedHud=true; }
            }
            require(testedHud && report["clicks"].a.back()["action"].str()=="none","actual HUD must intercept map click");session.verifyReadOnly();require(session.legal.dump()==legalBefore.dump(),"HUD click consumed a request");report["hud_interception"]=true;
            click(screen(x,y));require(report["clicks"].a.back()["action"].str()=="select" && report["clicks"].a.back()["selection"]["id"].num()==1002,"Warrior1002 click did not select via CL4");capture("before");
            J target;for(size_t i=0;i<session.legal["commands"].a.size();++i) {
                const J &c=session.legal["commands"][i];if(c["type"].str()=="move" && c["unit"].num()==1002 && c["x"].num()==69 && c["y"].num()==32) target=c;
            }
            require(target.type!=J::Null,"recorded adjacent target is not in the fresh legal list");click(screen(69,32));
            const J &move=report["clicks"].a.back();require(move["action"].str()=="move" && move["reply"]["status"].str()=="ok","click did not submit accepted CL3 move");
            const J *after=unitPlot(session.plots,player,1002);require(after && (*after)["x"].num()==69 && (*after)["y"].num()==32,"core snapshot has no moved Warrior1002");
            require(move["selection_after"]["id"].num()==1002 && move["selection_after"]["x"].num()==69 && move["selection_after"]["y"].num()==32,"reacquired CL4 unit did not move");
            report["move_from"]=numbers(x,y);report["move_to"]=numbers(69,32);report["click_to_move"]=true;capture("after");report["status"]="PASS";session.verifyReadOnly();
        }
        if(live) {
            ShowWindow(renderer.window,SW_SHOWNOACTIVATE);SetWindowTextW(renderer.window,L"C6f strategic view — declared camera, native conformance NOT VERIFIED");
            while(running && IsWindow(renderer.window)) { pump();if(!running) break;renderer.begin();scene.draw(renderer);ui.draw(renderer,ui.root);renderer.present();Sleep(16); }
        }
        writeText("client/out/sv-clicks.json",report.dump()+"\n");
    }
};
void svInteract(const std::map<std::string,std::string> &args,UI &ui,LuaHost &lua,SvSession &session,SvScene &scene,Renderer &renderer) {
    if(!args.count("--sv-click-test") && !args.count("--sv-live")) return;
    Input input(ui,lua,session,scene,renderer);input.run(args.count("--sv-click-test")!=0,args.count("--sv-live")!=0);
}
}
