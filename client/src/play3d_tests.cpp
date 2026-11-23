#include "play3d.h"
#include "c6_world.h"
#include "ui.h"
#include "lua_host.h"
#include "sv.h"
#include <io.h>
namespace c3 {
namespace {
J fixture() {
    J s=parseJson("{\"width\":5,\"height\":5,\"wrap_x\":false,\"wrap_y\":false,\"team\":0,\"turn\":1,\"capital\":{\"x\":2,\"y\":2},\"type_ids\":{\"TERRAIN_GRASS\":0,\"TERRAIN_COAST\":1},\"plots\":[]}");
    for(int y=0;y<5;++y) for(int x=0;x<5;++x) {
        J p=J::object();p["index"]=y*5+x;p["x"]=x;p["y"]=y;p["visible"]=true;p["revealed"]=true;
        p["terrain"]=0;p["plot_type"]=2;p["units"]=J::array();s["plots"].add(p);
    }
    return s;
}
struct ResourceCallbacks {
    Play3D &surface;LuaHost &host;Node *anchor;J events;bool fail;
    ResourceCallbacks(Play3D &s,LuaHost &h,Node *a):surface(s),host(h),anchor(a),events(J::array()),fail(false) {}
};
struct ResourceErrorCapture {
    char path[MAX_PATH];FILE *file;int saved;bool owned;
    ResourceErrorCapture():file(NULL),saved(-1),owned(false) {}
    ~ResourceErrorCapture() {
        if(saved>=0) {
            fflush(stderr);
            // Never continue with redirected diagnostics if descriptor restoration itself fails.
            if(_dup2(saved,_fileno(stderr))!=0) std::abort();
            _close(saved);
        }
        if(file) fclose(file);
        if(owned) DeleteFileA(path);
    }
    void begin() {
        char temp[MAX_PATH];DWORD length=GetTempPathA(MAX_PATH,temp);
        require(length>0 && length<MAX_PATH,"Play3D error test temp directory");
        require(GetTempFileNameA(temp,"p3d",0,path)!=0,"Play3D error test capture file");
        owned=true;
        file=fopen(path,"w+");require(file!=NULL,"Play3D error test capture open");
        require(fflush(stderr)==0,"Play3D error test stderr flush");
        saved=_dup(_fileno(stderr));require(saved>=0,"Play3D error test stderr duplicate");
        require(_dup2(_fileno(file),_fileno(stderr))==0,"Play3D error test stderr redirect");
    }
    std::string finish() {
        require(fflush(stderr)==0,"Play3D error test capture flush");
        require(_dup2(saved,_fileno(stderr))==0,"Play3D error test stderr restore");
        _close(saved);saved=-1;
        require(fseek(file,0,SEEK_SET)==0,"Play3D error test capture rewind");
        char text[128];size_t count=fread(text,1,sizeof text,file);
        require(!ferror(file),"Play3D error test capture read");return std::string(text,count);
    }
};
int resourceCallback(lua_State *L) {
    ResourceCallbacks &test=*(ResourceCallbacks *)lua_touserdata(L,lua_upvalueindex(1));
    int kind=(int)lua_tointeger(L,lua_upvalueindex(2));
    if(test.host.providerState["m3_pending"].boolean()) return luaL_error(L,"resource callback entered pending decision");
    if(test.fail) return luaL_error(L,"resource callback fixture failure");
    J event=J::array();event.add(kind);
    for(int i=1;i<=lua_gettop(L);++i) event.add(test.host.get(L,i));
    test.events.add(event);
    if(kind==0) {
        J position=test.surface.world(c6Cube(2,2));position.a.resize(3);
        test.anchor->worldAnchor["world_position"]=position;test.surface.rememberAnchor(test.anchor);
    }
    // Original callbacks can publish a new LookAt; this must not recursively deliver the resource diff.
    test.surface.publish(test.host);return 0;
}
void resourceCallbacksSelfTest(Play3D &surface) {
    Vfs v("","","client/spec");UI ui(v,1280,720,1,false);LuaHost host(ui);
    Node *manager=ui.create(parseXml("<Context ID='ResourceCallbackFixture'><WorldAnchor ID='Resource'/></Context>"));
    // Synthetic listeners exercise production subscription validation/dispatch, without loading the game or replacing its Lua.
    manager->source="fixture/ResourceIconManager.xml";manager->initialized=true;
    Node *anchor=manager->controls["Resource"];ResourceCallbacks test(surface,host,anchor);
    const char *events[]={"Events.SerialEventRawResourceIconCreated","Events.SerialEventRawResourceIconDestroyed","Events.RequestYieldDisplay"};
    for(int i=0;i<3;++i) {
        lua_pushlightuserdata(host.state,&test);lua_pushinteger(host.state,i);lua_pushcclosure(host.state,resourceCallback,2);
        Subscription entry={manager,luaL_ref(host.state,LUA_REGISTRYINDEX)};host.subscribers[events[i]].push_back(entry);
    }
    host.providerState["loaded_state"]["render_mode"]=1;host.providerState["current_options"]["GetResourceOn"]=true;
    J plots=fixture(),basis=c6WorldBasis(5,5,false);plots["active_player"]=0;
    plots["plots"][12]["resource"]=3;plots["plots"][12]["improvement"]=-1;
    surface.prepare(plots,basis);surface.finishUIInitialization(host);
    require(test.events.dump()=="[[0,1,2,-1,3],[2,2]]" && !anchor->worldAnchor["culled"].boolean(),"Play3D idle resource callbacks install current anchor once");
    host.providerState["m3_pending"]=true;plots["plots"][12]["resource"]=4;surface.prepare(plots,basis);
    surface.publish(host);surface.publish(host);
    require(test.events.a.size()==2 && surface.ready && surface.drawCount()>0 && anchor->worldAnchor["culled"].boolean(),
        "Play3D pending decision retains terrain, culls stale resource and defers every resource callback");
    plots["plots"][12]["resource"]=5;surface.prepare(plots,basis);surface.publish(host);
    host.providerState["m3_pending"]=false;surface.publish(host);surface.publish(host);
    require(test.events.dump()=="[[0,1,2,-1,3],[2,2],[1,1,2],[0,1,2,-1,5],[2,2]]" && !anchor->worldAnchor["culled"].boolean(),
        "Play3D idle publication delivers only the latest deferred resource diff once, including recursive publication");
    const char *busy[]={"command_inflight","m3_response_inflight","m3_choice_inflight","command_input"};
    for(int i=0;i<5;++i) {
        size_t before=test.events.a.size();
        if(i<4) host.providerState[busy[i]]=i==3?J::object():J(true);else host.callbackThread=host.state;
        plots["plots"][12]["resource"]=6+i;surface.prepare(plots,basis);surface.publish(host);
        require(surface.ready && test.events.a.size()==before,"Play3D transaction publication leaves resource callbacks deferred");
        if(i<4) host.providerState.o.erase(busy[i]);else host.callbackThread=NULL;
        surface.publish(host);surface.publish(host);
        require(test.events.a.size()==before+3 && test.events[before+1][4].num()==6+i,"Play3D completed transaction flushes retained diff once");
    }
    size_t before=test.events.a.size();surface.rememberAnchor(anchor);host.providerState["m3_pending"]=true;surface.publish(host);
    require(test.events.a.size()==before && anchor->worldAnchor["culled"].boolean(),"Play3D pending rebuild cannot readmit an unbound anchor");
    host.providerState["m3_pending"]=false;surface.publish(host);
    require(test.events.a.size()==before+3 && !anchor->worldAnchor["culled"].boolean(),"Play3D pending rebuild survives deferral");
    test.fail=true;plots["plots"][12]["resource"]=99;surface.prepare(plots,basis);bool refused=false;
    require(ui.missing.a.empty(),"Play3D resource fixture has no earlier diagnostics");
    std::string diagnostic;
    {
        ResourceErrorCapture capture;capture.begin();
        try {surface.publish(host);}catch(const std::exception &e) {refused=std::string(e.what()).find("resource callback fixture failure")!=std::string::npos;}
        diagnostic=capture.finish();
    }
    require(diagnostic=="MISSING Lua.callback: resource callback fixture failure\n","Play3D error test captures exactly its expected diagnostic and no extras");
    J expected=parseJson("[{\"api\":\"Lua.callback\",\"reason\":\"resource callback fixture failure\",\"context\":\"\","
        "\"control\":\"ResourceCallbackFixture\",\"control_type\":\"Context\",\"status\":\"UNIMPLEMENTED/UNKNOWN\"}]");
    require(ui.missing.dump()==expected.dump(),"Play3D callback failure retains exactly its expected missing row");
    require(refused && !surface.ready && surface.drawCount()==0 && anchor->worldAnchor["culled"].boolean(),"Play3D idle callback failures still fail closed");
}
void hoverCallbacksSelfTest() {
    Vfs v("","","client/spec");v.profile["play"]=true;UI ui(v,1280,720,1,false);LuaHost host(ui);
    Node *root=ui.create(parseXml("<Context ID='HoverFixture'/>"));root->source="fixture/WorldView.xml";
    host.evaluate(root,"hovers={};Events.SerialEventMouseOverHex.Add(function(x,y) table.insert(hovers,{x,y});end);return nil");
    svInitialize(host);Play3D surface;surface.viewport=Vec(1280,720);surface.prepare(fixture(),c6WorldBasis(5,5,false));
    Vec first=surface.screen(1,1);host.providerState["native_ui"]["mouse_pos"]=first.json();
    host.providerState["native_ui"]["num_pointers"]=1;surface.publish(host);host.pump();
    J before=host.evaluate(root,"return hovers"),grid=host.providerState["sv"]["mouse_grid"];
    host.providerState["m3_pending"]=true;
    require(!svHover(host,numbers(4,4),true) && host.pending.empty() && host.providerState["sv"]["mouse_grid"].dump()==grid.dump(),
        "pending own hover does not advance emitted coordinates or queue unsafe WorldView callbacks");
    Vec current=surface.screen(2,2);host.providerState["native_ui"]["mouse_pos"]=current.json();
    surface.wheel(1);surface.publish(host);surface.publish(host);
    require(host.pending.empty() && host.providerState["sv"]["hover_deferred"].boolean(),
        "camera publication retains deferred hover after consuming its own camera generation");
    J expected=surface.pick(current)["raw_plot"];
    host.providerState["m3_pending"]=false;surface.publish(host);host.pump();surface.publish(host);host.pump();
    J after=host.evaluate(root,"return hovers");
    require(after.a.size()==before.a.size()+1,
        "idle hover event count: before="+before.dump()+" after="+after.dump());
    require(after.a.back().dump()==expected.dump(),
        "idle hover current camera hit: expected="+expected.dump()+" actual="+after.a.back().dump());
    const J &sv=host.providerState["sv"];
    require(!sv["hover_deferred"].boolean(),
        "idle hover must not remain deferred: marker="+sv["hover_deferred"].dump());
    require(ui.missing.a.empty(),"hover scheduling fixture preserves clean diagnostics");
}
void cameraDeliverySelfTest() {
    Vfs v("","","client/spec");UI ui(v,1280,720,1,false);LuaHost host(ui);
    Node *root=ui.create(parseXml("<Context ID='Play3DCameraDelivery'/>"));
    host.evaluate(root,"views=0;bounds=0;timerResets=0;Events.CameraViewChanged.Add(function(v) views=views+1;view=v end);"
        "Events.CameraViewChanged.Add(function() timerResets=timerResets+1 end);"
        "Events.VisibilityUpdated.Add(function(...) bounds=bounds+1;visibility={...} end);return nil");
    Play3D surface;surface.viewport=Vec(1280,720);surface.prepare(fixture(),c6WorldBasis(5,5,false));
    host.providerState["loaded_state"]["render_mode"]=1;host.providerState["native_ui"]["num_pointers"]=0;
    std::string authoritative=surface.camera.dump();surface.publish(host);surface.publish(host);
    require(surface.camera.dump()==authoritative && host.providerState["world_anchor_3d_projection"].dump()==authoritative &&
        host.evaluate(root,"return {views,bounds,timerResets}").dump()=="[1,1,1]","Play3D one initial HUD pair preserves the authoritative camera");
    J adapted=host.evaluate(root,"return view"),visibility=host.evaluate(root,"return visibility");
    require(adapted.dump()!=surface.camera["view"].dump() && adapted[0][2].num()==0 && adapted[1][2].num()==0 &&
        fabs(adapted[0][0].num()*adapted[1][1].num()-1)<.0001 && visibility.a.size()==8,
        "Play3D HUD uses explicit orthographic ratios with stable determinant and bounded visibility payload");
    for(int i=0;i<4;++i) require(visibility[i].num()>=0 && visibility[i].num()<=4,"Play3D HUD bounds stay on the canonical map");
    surface.focusPlot(2,2);surface.publish(host);
    require(host.evaluate(root,"return views").num()==1,"unchanged LookAt generation does not duplicate the HUD view");
    surface.pan(Vec(10,0));surface.publish(host);surface.wheel(1);surface.publish(host);
    surface.viewport=Vec(1920,1080);surface.focusPlot(2,2);surface.publish(host);
    require(host.evaluate(root,"return {views,bounds,timerResets}").dump()=="[4,4,4]",
        "Play3D pan, zoom and backbuffer viewport changes each invalidate the original HUD once");
    host.providerState["loaded_state"]["render_mode"]=0;surface.publish(host);
    host.providerState["loaded_state"]["render_mode"]=1;surface.publish(host);
    require(host.evaluate(root,"return views").num()==5,"returning from strategic view republishes the ordinary HUD camera");
    host.ui.root->initialized=true;
    Node *manager=ui.create(parseXml("<Context ID='ResourceDeliveryFixture'/>"));manager->source="resourceiconmanager.xml";manager->initialized=true;
    host.evaluate(manager,"Events.SerialEventRawResourceIconCreated.Add(function()end);Events.SerialEventRawResourceIconDestroyed.Add(function()end);return nil");
    host.evaluate(root,"lateViews=0;Events.CameraViewChanged.Add(function()lateViews=lateViews+1 end);return nil");
    surface.finishUIInitialization(host);surface.finishUIInitialization(host);
    require(host.evaluate(root,"return {views,lateViews}").dump()=="[6,1]","original InGame subscriber initialization gets exactly one fresh HUD view");
}
void scaledYieldSelfTest() {
    Play3D surface;surface.viewport=Vec(1280,720);surface.prepare(fixture(),c6WorldBasis(5,5,false));
    for(int dpi=1;dpi<=2;++dpi) {
        Vfs v("","","client/spec");UI ui(v,1280,720,dpi,false);LuaHost host(ui);
        Node *manager=ui.create(parseXml("<Context><WorldAnchor ID='Anchor' Scaling='True'>"
            "<Stack ID='Stacks' Anchor='C,C' StackGrowth='Bottom' Padding='-40' Offset='0,-10'>"
            "<Stack ID='Row' Anchor='C,C' StackGrowth='Right' Padding='-40'>"
            "<Image ID='First' Size='128,128'><Image ID='Count' Size='128,128'/></Image>"
            "<Image Size='128,128'/><Image Size='128,128'/><Image ID='Last' Size='128,128'/></Stack>"
            "<Stack ID='SecondRow' Anchor='C,C' StackGrowth='Right' Padding='-40'><Image Size='128,128'/></Stack>"
            "</Stack></WorldAnchor></Context>"));
        manager->source="fixture/YieldIconManager.xml";
        Node *anchor=manager->controls["Anchor"],*row=manager->controls["Row"],*first=manager->controls["First"],*last=manager->controls["Last"];
        first->textureOffset=Vec(256,384);
        ui.calculate(row);ui.calculate(manager->controls["SecondRow"]);ui.calculate(manager->controls["Stacks"]);
        J position=surface.world(c6Cube(2,2));position.a.resize(3);anchor->worldAnchor["world_position"]=position;
        const double zooms[]={.375,1.5,6};
        for(int z=0;z<3;++z) {
            surface.zoom=zooms[z]/1.25;surface.wheel(1);surface.focusPlot(2,2);
            c6RefreshAnchor(host,anchor,surface.camera);
            double width=(last->rect.x+last->rect.w-first->rect.x)*dpi;
            double cell=surface.screen(3,2).x-surface.screen(2,2).x;
            require(width<cell && width>cell*.95,"Play3D four yields fit the same hex width at every zoom and UI scale");
            require(first->size.json().dump()=="[128,128]" && row->padding==-40,"Play3D yield scaling retains source size and grouped padding");
            Node *count=manager->controls["Count"],*second=manager->controls["SecondRow"];
            require(count->rect.json().dump()==first->rect.json().dump() &&
                fabs((second->rect.y-row->rect.y)-88*first->layoutScale)<.001,"Play3D numeric overlays and multiple rows retain the grouped layout");
            ImageRegions image=imageRegions(first->size,Vec(512,896),first->textureOffset,first->stretch,first->layoutScale);
            require(image.source.json().dump()=="[256,384,128,128]" && image.dest.w==first->rect.w && image.dest.h==first->rect.h,
                "Play3D yield draw and hit bounds share scale without changing atlas crop or aspect");
            Rect clip(0,0,ui.screen.x,ui.screen.y);
            require(hit(first->rect,Vec(first->rect.x+first->rect.w*.5,first->rect.y+first->rect.h*.5),clip) &&
                !hit(first->rect,Vec(first->rect.x+first->rect.w+1,first->rect.y+first->rect.h*.5),clip),"Play3D scaled yield hit bounds reject the old oversized extent");
            double x=first->rect.x;surface.pan(Vec(32/surface.zoom,0));c6RefreshAnchor(host,anchor,surface.camera);
            require(fabs((x-first->rect.x)*dpi-32)<.001,"Play3D yield subtree pans with the shared camera");
        }
        double scale=first->layoutScale;first->parent=manager;ui.layout(first);
        require(first->layoutScale==1 && first->rect.w==128,"Play3D partial layout leaves the scaled subtree after reparenting");
        first->parent=row;ui.layout(first);
        require(first->layoutScale==scale,"Play3D partial layout readmits the new parent's scale");
        manager->source="fixture/IGE_Overlay.xml";c6RefreshAnchor(host,anchor,surface.camera);
        require(first->layoutScale==1 && first->rect.w==128,"Play3D yield scaling preserves other Scaling=True owners");
        manager->source="fixture/YieldIconManager.xml";anchor->xml.attr["Scaling"]="False";c6RefreshAnchor(host,anchor,surface.camera);
        require(first->layoutScale==1,"Play3D unscaled anchors retain ordinary screen sizing");
        anchor->xml.attr["Scaling"]="True";J otherCamera=surface.camera;otherCamera.o.erase("scaled_anchor_pixels_per_ui_unit");
        c6RefreshAnchor(host,anchor,otherCamera);
        require(first->layoutScale==1,"Play3D scaling does not leak into another camera mode");
        require(ui.missing.a.empty(),"Play3D yield scaling has clean diagnostics");
    }
}
void unitGeometrySelfTest() {
    Play3D surface;surface.viewport=Vec(1280,720);J basis=c6WorldBasis(5,5,false),s=fixture();
    const char *types[]={"UNIT_WARRIOR","UNIT_SHOSHONE_PATHFINDER","UNIT_PATHFINDER","UNIT_SCOUT"};
    for(int kind=0;kind<4;++kind) {
        s=fixture();s["plots"][12]["plot_type"]=1;surface.prepare(s,basis);J pick=surface.pick(surface.screen(2,2));
        J unit=J::object();unit["type"]=types[kind];s["plots"][12]["units"].add(unit);surface.prepare(s,basis);
        require(surface.report[kind?"unit_scouts":"unit_warriors"].num()==1 && surface.report["unit_fallbacks"].num()==0,
            "Play3D qualified named land type selects its authored silhouette");
        size_t start=25*18,count=(size_t)surface.report["unit_vertices"].num();
        require(count>200 && count<=300 && surface.drawCount()==start+count,"Play3D one figure has a bounded solid body and equipment budget");
        double top=0;
        for(size_t k=start;k<start+count;++k) {
            const Play3DVertex &v=surface.mesh[k];require(_finite(v.x) && _finite(v.y) && _finite(v.z),"Play3D unit vertices stay finite");top=std::max(top,(double)v.z);
        }
        require(top>40 && top<60,"Play3D figure height remains bounded on its off-centre hill footprint");
        for(int leg=0;leg<2;++leg) for(int face=0;face<4;++face) for(int corner=0;corner<2;++corner) {
            const Play3DVertex &foot=surface.mesh[start+leg*30+face*6+corner];J ground=surface.world(c6WorldCube(basis,numbers(foot.x,foot.y)));
            require(fabs(foot.z-ground[2].num())<.001,"Play3D both boot footprints conform to the shared sloped relief");
        }
        require(surface.pick(surface.screen(2,2)).dump()==pick.dump(),"Play3D authored equipment leaves terrain picking unchanged");
        std::vector<Play3DVertex> named=surface.mesh;
        s["type_ids"][types[kind]]=731+kind;s["plots"][12]["units"][0]["type"]=731+kind;surface.prepare(s,basis);
        require(surface.mesh.size()==named.size(),"Play3D live type map and symbolic export share the same geometry size");
        for(size_t k=start;k<start+count;++k) {
            const Play3DVertex &a=surface.mesh[k],&b=named[k];
            require(a.x==b.x && a.y==b.y && a.z==b.z && a.u==b.u && a.v==b.v && a.shade==b.shade,
                "Play3D live qualified numeric IDs and exported symbols produce identical solids");
        }
        surface.pan(Vec(12,8));surface.wheel(1);
        require(surface.mesh[start].x==named[start].x && surface.mesh[start].z==named[start].z,"Play3D units stay attached to world relief during camera movement");
    }
    for(int state=0;state<6;++state) {
        s=fixture();J unit=J::object();unit["type"]="UNIT_WARRIOR";
        if(state==0) unit["embarked"]=true;
        if(state==1) unit["air"]=true;
        if(state==2) s["plots"][12]["plot_type"]=3;
        if(state==3) unit["type"]="UNIT_UNMAPPED";
        if(state==4) {unit["type"]=42;s["type_ids"]["UNIT_WARRIOR"]=41;}
        if(state==5) {unit["type"]=-1;s["type_ids"]["UNIT_WARRIOR"]=-1;}
        s["plots"][12]["units"].add(unit);surface.prepare(s,basis);
        require(surface.report["unit_fallbacks"].num()==1 && surface.report["unit_warriors"].num()==0 && surface.report["unit_vertices"].num()<100,
            "Play3D unsupported IDs, embark, air and water use a compact generic token");
        require(surface.report["unit_embarked_fallbacks"].num()==(state==0) && surface.report["unit_air_fallbacks"].num()==(state==1) &&
            surface.report["unit_water_fallbacks"].num()==(state==2),"Play3D fallback report distinguishes observed state from missing type art");
    }
    s=fixture();s["plots"][12]["city"]=J::object();J warrior=J::object();warrior["type"]="UNIT_WARRIOR";
    for(int n=0;n<4;++n) s["plots"][12]["units"].add(warrior);
    surface.prepare(s,basis);
    require(surface.report["unit_figures"].num()==3 && surface.report["unit_omitted_by_cap"].num()==1 && surface.report["city_vertices"].num()==174,
        "Play3D city garrison and stacked units remain visible within the three-figure cap");
    size_t start=25*18+174,count=(size_t)surface.report["unit_vertices"].num();double left=1e9,right=-1e9;
    for(int n=0;n<3;++n) {
        const Play3DVertex &foot=surface.mesh[start+n*count/3];left=std::min(left,(double)foot.x);right=std::max(right,(double)foot.x);
        J centre=c6WorldXY(basis,c6Cube(2,2));require(foot.y<centre[1].num()-19,"Play3D garrison row stands in front of settlement footprints");
    }
    require(right-left>=29 && count<=3*300 && surface.report["unit_budget_fallbacks"].num()==0 && surface.report["unit_omitted_by_budget"].num()==0,
        "Play3D ordinary stacks spread across their plot and fit the existing mesh budget");
    J &hidden=s["plots"][12];hidden["visible"]=false;hidden.o.erase("terrain");hidden.o.erase("plot_type");hidden.o.erase("city");hidden.o.erase("units");
    surface.prepare(s,basis);require(surface.report["unit_figures"].num()==0 && surface.report["unit_vertices"].num()==0,"Play3D hidden plots infer no remembered units");
    hidden["units"]=J::array();hidden["units"].add(warrior);bool refused=false;
    try {surface.prepare(s,basis);}catch(const std::exception &) {refused=true;}
    require(refused && !surface.ready && surface.drawCount()==0,"Play3D hidden current unit facts fail closed");
}
void unitYieldPlacementSelfTest() {
    Play3D surface;surface.viewport=Vec(3834,2120);surface.zoom=play3dInitialZoom(2120);
    J basis=c6WorldBasis(5,5,false),s=fixture(),unit=J::object();unit["type"]="UNIT_WARRIOR";
    s["plots"][12]["units"].add(unit);surface.prepare(s,basis);Vec centre=surface.screen(2,2);
    // T130 paired ON/OFF frames: glyph bounds relative to the same plot-ground anchor, in native pixels.
    const double masks[2][4]={{-9.316,-25.275,10.684,15.725},{-9.098,-24.719,10.902,16.281}};
    bool oldOverlap[2]={false,false};
    for(size_t i=25*18;i<25*18+180;i+=3) {
        double left=1e9,top=1e9,right=-1e9,bottom=-1e9;
        for(int k=0;k<3;++k) {
            const Play3DVertex &v=surface.mesh[i+k];J at=c6Project(numbers(v.x,v.y,v.z),surface.camera["view"],surface.camera["projection"],surface.camera["viewport"]);
            double x=at[0].num()-centre.x,y=at[1].num()-centre.y;
            left=std::min(left,x);right=std::max(right,x);top=std::min(top,y);bottom=std::max(bottom,y);
        }
        for(int m=0;m<2;++m) {
            const double *mask=masks[m];
            require(right<mask[0] || left>mask[2] || bottom<mask[1] || top>mask[3],
                "Play3D single Warrior body clears the measured original T130 yield glyph bounds");
            double restore=16*surface.zoom;
            if(right+restore>=mask[0] && left+restore<=mask[2] && bottom>=mask[1] && top<=mask[3]) oldOverlap[m]=true;
        }
    }
    require(oldOverlap[0] && oldOverlap[1],"Play3D measured yield fixture detects both original centred body occlusions");
    for(int city=0;city<2;++city) for(int count=1;count<=3;++count) {
        s=fixture();if(city) s["plots"][12]["city"]=J::object();
        for(int n=0;n<count;++n) {unit["type"]=n==1?"UNIT_SCOUT":"UNIT_WARRIOR";s["plots"][12]["units"].add(unit);}
        surface.prepare(s,basis);surface.zoom=6;surface.focusPlot(2,2);
        size_t start=25*18+(city?174:0);
        for(int n=0;n<count;++n) {
            // Boots, torso, head and arms use the first six blocks in either figure; equipment stays decorative.
            for(int face=0;face<180;face+=3) {
                double x=0,y=0,z=0;
                for(int k=0;k<3;++k) {const Play3DVertex &v=surface.mesh[start+face+k];x+=v.x/3.;y+=v.y/3.;z+=v.z/3.;}
                J at=c6Project(numbers(x,y,z),surface.camera["view"],surface.camera["projection"],surface.camera["viewport"]);
                J pick=surface.pick(Vec(at[0].num(),at[1].num()));
                require(pick["accepted"].boolean() && pick["plot"].dump()=="[2,2]",
                    "Play3D single, stacked and city body clicks still hit their native tile at maximum zoom");
            }
            start+=n==1?300:294;
        }
        require(surface.snapshot.dump()==s.dump(),"Play3D display slots preserve unit coordinates and native snapshot facts");
    }
}
}
void play3dSelfTest() {
    hoverCallbacksSelfTest();
    cameraDeliverySelfTest();
    scaledYieldSelfTest();
    unitGeometrySelfTest();
    unitYieldPlacementSelfTest();
    Play3D surface;surface.viewport=Vec(1280,720);J basis=c6WorldBasis(5,5,false),s=fixture();surface.prepare(s,basis);
    require(surface.report["terrain_vertices"].num()==25*18 && surface.drawCount()==25*18 &&
        surface.report["grid_vertices"].num()==25*36,"Play3D grid is separate from terrain/picking vertices and initially off");
    for(int k=0;k<6;++k) {
        const Play3DVertex &terrain=surface.mesh[12*18+k*3+1],&grid=surface.mesh[25*18+12*36+k*6];
        require(terrain.x==grid.x && terrain.y==grid.y && fabs(grid.z-terrain.z-.2)<.0001,"Play3D grid uses exact terrain edges with depth offset");
    }
    // The same matrix and triangle geometry must agree for picks, world heights and anchors at three zoom levels.
    for(int zoom=0;zoom<3;++zoom) {
        surface.focusPlot(2,2);surface.wheel(zoom==0?-1:1);
        for(int k=0;k<6;++k) {
            const Play3DVertex &a=surface.mesh[12*18+3*k],&b=surface.mesh[12*18+3*k+1],&c=surface.mesh[12*18+3*k+2];
            J at=numbers(.4*a.x+.3*b.x+.3*c.x,.4*a.y+.3*b.y+.3*c.y,.4*a.z+.3*b.z+.3*c.z);
            J pixel=c6Project(at,surface.camera["view"],surface.camera["projection"],surface.camera["viewport"]);
            J pick=surface.pick(Vec(pixel[0].num(),pixel[1].num()));
            require(pick["accepted"].boolean() && pick["plot"].dump()=="[2,2]","Play3D shared camera triangle pick");
            J height=surface.world(c6WorldCube(basis,at));require(height.a.size()==4 && fabs(height[2].num()-at[2].num())<.001,"Play3D mesh and world height agree");
        }
    }
    surface.focusPlot(2,2);Vec centre=surface.screen(2,2);double initialZoom=surface.zoom;
    for(int z=0;z<3;++z) {
        surface.wheel(1);surface.focusPlot(2,2);centre=surface.screen(2,2);
        surface.pan(Vec(32/surface.zoom,0));Vec shifted=surface.screen(2,2);
        require(fabs((centre.x-shifted.x)-32)<.001 && fabs(centre.y-shifted.y)<.001,"Play3D tap projects consistently at every zoom");
        require(surface.pick(shifted)["plot"].dump()=="[2,2]","Play3D panned projection and triangle pick agree");
        surface.pan(Vec(-32/surface.zoom,0));
        require(fabs(surface.screen(2,2).x-centre.x)<.001,"Play3D opposite pan returns to original projection");
    }
    surface.pan(Vec(-1e6,-1e6));J lo=c6WorldXY(basis,c6Cube(0,0));
    require(surface.focus.json().dump()==numbers(lo[0].num(),lo[1].num()).dump(),"Play3D pan clamps low map edges");
    surface.pan(Vec(1e6,1e6));J hi=c6WorldXY(basis,c6Cube(4,4));
    require(surface.focus.json().dump()==numbers(hi[0].num(),hi[1].num()).dump(),"Play3D pan clamps high map edges");
    surface.zoom=initialZoom;surface.focusPlot(2,2);
    // Uniform plains stay level through every shared corner, without radial lighting stripes.
    std::map<std::string,int> corners;
    for(size_t i=0;i<(size_t)surface.report["terrain_vertices"].num();++i) if(i%3) {
        const Play3DVertex &v=surface.mesh[i];require(v.z==5 && v.shade==surface.mesh[0].shade,"Play3D level plains have level corners and one physical light");++corners[numbers(v.x,v.y).dump()];
    }
    bool shared=false;for(auto i=corners.begin();i!=corners.end();++i) if(i->second>=6) shared=true;
    require(shared,"Play3D shared interior corner coordinates");
    s["plots"][12]["plot_type"]=0;surface.prepare(s,basis);require(surface.heights[12]==64,"Play3D own mountain relief");
    for(int k=0;k<6;++k) require(surface.mesh[12*18+k*3+1].z==(float)(74./3),"Play3D mountain shoulders meet neighboring plains above zero");
    s["plots"][12]["plot_type"]=1;surface.prepare(s,basis);require(surface.heights[12]==25,"Play3D own hill relief");
    s["plots"][12]["plot_type"]=3;s["plots"][12]["terrain"]=1;surface.prepare(s,basis);require(surface.heights[12]==0,"Play3D own water plane");
    for(int k=0;k<18;++k) require(surface.mesh[12*18+k].z==0 && surface.mesh[12*18+k].shade==1,"Play3D water stays flat and unstriped beside land");
    std::map<std::pair<float,float>,float> sharedZ;
    for(size_t i=0;i<25*18;++i) if(i%3) {
        const Play3DVertex &v=surface.mesh[i];std::pair<float,float> key(v.x,v.y);
        require(!sharedZ.count(key) || sharedZ[key]==v.z,"Play3D land-water corners share exact XYZ");sharedZ[key]=v.z;
    }
    for(int revealed=0;revealed<2;++revealed) {
        J hidden=fixture();J &p=hidden["plots"][12];p["visible"]=false;p["revealed"]=revealed!=0;
        p.o.erase("terrain");p.o.erase("plot_type");p.o.erase("units");surface.prepare(hidden,basis);
        require(surface.heights[12]==0 && surface.mesh[12*18].u>.8,"Play3D hidden neutral material/height");
        require(surface.report["grid_vertices"].num()==(revealed?25:24)*36,"Play3D grid excludes unexplored cells without leaking terrain");
        const char *forbidden[]={"terrain","plot_type","city","units"};
        for(int field=0;field<4;++field) {
            J leaked=hidden;leaked["plots"][12][forbidden[field]]=0;bool rejected=false;
            try {surface.prepare(leaked,basis);}catch(const std::exception &) {rejected=true;}
            require(rejected && !surface.ready && !surface.pick(Vec(640,360))["accepted"].boolean(),"Play3D hidden leak fail closed");
        }
    }
    // Lua moves the flag before the next visible snapshot: preserve its +35 offset when hidden terrain becomes a hill.
    J before=fixture();before["plots"][12]["visible"]=false;before["plots"][12].o.erase("terrain");
    before["plots"][12].o.erase("plot_type");before["plots"][12].o.erase("units");surface.prepare(before,basis);
    Node flag("WorldAnchor");J position=surface.world(c6Cube(2,2));position.a.resize(3);position[2]=35;
    flag.worldAnchor["world_position"]=position;surface.rememberAnchor(&flag);
    J after=fixture();after["plots"][12]["plot_type"]=1;surface.prepare(after,basis);surface.rebaseAnchor(&flag);
    require(fabs(flag.worldAnchor["world_position"][2].num()-60)<.001,"Play3D hidden-to-visible flag preserves Lua offset");
    surface.rebaseAnchor(&flag);require(fabs(flag.worldAnchor["world_position"][2].num()-60)<.001,"Play3D anchor rebase does not accumulate height");
    surface.prepare(fixture(),basis);surface.clear();require(surface.world(c6Cube(2,2)).type==J::Null && !surface.pick(Vec(640,360))["accepted"].boolean(),"Play3D cleared state cannot pick or supply heights");
    Vec clearedFocus=surface.focus;surface.pan(Vec(100,100));
    require(surface.focus.json().dump()==clearedFocus.json().dump(),"Play3D unready surface cannot pan");
    J effects=parseJson("{\"cl5_commands\":[],\"cl8_continuations\":[]}"),viewer=parseJson("{\"player\":0,\"team\":0,\"turn\":129}");
    J generation=play3dSnapshotGeneration(effects,true,viewer);effects["cl8_continuations"].add(J::object());
    require(play3dSnapshotGeneration(effects,true,viewer).dump()!=generation.dump(),"Play3D same-turn continuation invalidates visible snapshot");
    surface.prepare(after,basis);surface.prepare(before,basis);
    require(surface.heights[12]==0 && !surface.snapshot["plots"][12]["visible"].boolean(),"Play3D refreshed continuation hides former hill");
    J resource=fixture();resource["active_player"]=0;resource["plots"][12]["resource"]=3;resource["plots"][12]["improvement"]=-1;
    surface.prepare(resource,basis);require(surface.resources.o.size()==1 && surface.resources["12"]["type"].num()==3,"Play3D qualified visible resource selected");
    resource["plots"][12]["resource"]=-1;surface.prepare(resource,basis);require(surface.resources.o.empty(),"Play3D tech-filtered absent resource stays absent");
    resource["plots"][12]=before["plots"][12];surface.prepare(resource,basis);require(surface.resources.o.empty(),"Play3D hidden resources are not inferred");
    surface.clear();require(surface.resources.o.empty() && surface.drawCount()==0,"Play3D invalid snapshot clears display eligibility");
    surface.prepare(fixture(),basis);J invalid=fixture();invalid["width"]=0;bool invalidRefused=false;
    try {surface.prepare(invalid,basis);}catch(const std::exception &) {invalidRefused=true;}
    require(invalidRefused && !surface.ready && surface.drawCount()==0,"Play3D malformed snapshot cannot retain last valid draw state");
    std::map<std::string,std::string> args;args["--play-3d"]="1";args["--m4"]="play";args["--sv-camera"]="camera.json";play3dOptions(args);
    args["--c6-surface-snapshot"]="fixture";bool rejected=false;try {play3dOptions(args);}catch(const std::exception &) {rejected=true;}
    require(rejected,"Play3D cannot widen diagnostic snapshot");
    resourceCallbacksSelfTest(surface);
}
void play3dCameraSelfTest(LuaHost &base) {
    const std::string path="mods/(1) Community Patch/Core Files/New UI/CameraView.lua";
    DWORD attributes=GetFileAttributesW(wide(base.ui.vfs.physical(path)).c_str());
    if(attributes==INVALID_FILE_ATTRIBUTES) {
        require(!base.ui.vfs.profile["source_hashes"].has(path),"declared original CP camera source unavailable");
        return; // The ordinary CPU math/delivery tests also run without installed private UI sources.
    }
    Bytes bytes=base.ui.vfs.read(path);
    require(hash(bytes)=="41eb8a8ec9feeb2a0c1f0f26cf4b5c5506e353fa5e0b103b033cafee39c06dc3","Play3D HUD adapter requires the reviewed original CP camera contract");
    for(int wrap=0;wrap<2;++wrap) {
        J plots=J::object();plots["width"]=166;plots["height"]=118;plots["wrap_x"]=wrap!=0;plots["wrap_y"]=false;
        plots["capital"]=parseJson("{\"x\":65,\"y\":33}");plots["plots"]=J::array();
        for(int i=0;i<166*118;++i) {
            J p=J::object();p["index"]=i;p["x"]=i%166;p["y"]=i/166;p["visible"]=p["revealed"]=false;plots["plots"].add(p);
        }
        J basis=c6WorldBasis(166,118,wrap!=0),points=J::array();
        points.add(c6WorldXY(basis,c6Cube(0,0)));points.add(c6WorldXY(basis,c6Cube(1,0)));points.add(c6WorldXY(basis,c6Cube(0,1)));
        std::string coordinates=points.dump();std::replace(coordinates.begin(),coordinates.end(),'[','{');std::replace(coordinates.begin(),coordinates.end(),']','}');
        Vfs v("","","client/spec");UI ui(v,3834,2120,1,false);LuaHost host(ui);
        Node *context=ui.create(parseXml("<Context ID='OriginalCPCamera'/>"));
        std::string setup="include=function()end;Map={IsWrapX=function()return "+std::string(wrap?"true":"false")+
            " end,IsWrapY=function()return false end,GetGridSize=function()return 166,118 end};local points="+coordinates+
            ";GridToWorld=function(x,y)return unpack(points[y==1 and 3 or x==1 and 2 or 1])end;"
            "CPK={Util={Timer={New=function(opts)opts.onReady({CreateTask=function(self,task)ContextPtr.CameraTick=task.callback end})end}}};"
            "ContextPtr.InView={};LuaEvents.PlotEnterView.Add(function(i)ContextPtr.InView[i]=true end);"
            "LuaEvents.PlotLeaveView.Add(function(i)ContextPtr.InView[i]=nil end);"
            "LuaEvents.RespondViewPlots.Add(function(caller,plots)if caller=='play3d-test' then local n=0;"
            "for i,v in pairs(plots)do assert(v==true);n=n+1 end;ContextPtr.ResponseCount=n end end);";
        host.evaluate(context,setup+std::string(bytes.begin(),bytes.end())+"\nreturn nil");
        Play3D surface;surface.viewport=Vec(3834,2120);surface.zoom=play3dInitialZoom(2120);surface.prepare(plots,basis);
        host.providerState["loaded_state"]["render_mode"]=1;host.providerState["native_ui"]["num_pointers"]=0;
        auto update=[&]() {
            std::string before=surface.camera.dump();surface.publish(host);host.evaluate(context,"ContextPtr.CameraTick();return nil");
            require(surface.camera.dump()==before && host.providerState["world_anchor_3d_projection"].dump()==before,"original CP delivery cannot change render/picking camera");
            J expected=J::array();const J &v=surface.camera["view"],&p=surface.camera["projection"];
            for(int i=0;i<166*118;++i) {
                const Play3DVertex &at=surface.mesh[i*18];double x=(at.x+v[3][0].num())*p[0][0].num();bool in=false;
                const double heights[]={0,5,25,64};
                for(double height:heights) {double y=(at.y*v[1][1].num()+height*v[2][1].num()+v[3][1].num())*p[1][1].num();in=in || (fabs(x)<=1 && fabs(y)<=1);}
                if(in) expected.add(i);
            }
            std::string ids=expected.dump();ids[0]='{';ids[ids.size()-1]='}';
            require(host.evaluate(context,"for _,i in ipairs("+ids+")do assert(ContextPtr.InView[i], 'visible own-camera centre missing')end;return true").boolean(),
                "original CP culling retains every on-screen centre at all authored terrain heights");
            return host.evaluate(context,"return CountViewportPlots()").num();
        };
        double count=update();require(count>=349 && count<1000,"original CP initial own viewport is bounded rather than the entire 19588-plot map");
        size_t events=host.effects["events"].a.size();surface.publish(host);surface.publish(host);
        require(host.effects["events"].a.size()==events,"stationary own camera does not deliver duplicate per-frame views");
        host.evaluate(context,"LuaEvents.RequestViewPlots('play3d-test');ContextPtr.CameraTick();return nil");
        require(host.evaluate(context,"return ContextPtr.ResponseCount").num()==count,"stationary yield request receives the original CP current viewport without camera motion");
        surface.pan(Vec(640,480));update();surface.wheel(1);update();
        surface.zoom=.375;surface.focusPlot(65,33);update();surface.zoom=6;surface.focusPlot(65,33);update();
        surface.viewport=Vec(1024,2048);surface.focusPlot(65,33);update();
        surface.viewport=Vec(1280,720);surface.focusPlot(0,60);update();
        require(host.evaluate(context,"for i in pairs(ContextPtr.InView)do assert(i%166<20)end;return true").boolean(),"canonical left edge does not cull through X-wrap into the far image");
        surface.focusPlot(165,60);update();
        require(host.evaluate(context,"for i in pairs(ContextPtr.InView)do assert(i%166>145)end;return true").boolean(),"canonical right edge does not cull through X-wrap into the far image");
        require(surface.snapshot.dump()==plots.dump() && surface.heights[65+33*166]==0 && host.effects["cl5_commands"].a.empty() && ui.missing.a.empty(),
            "viewport geometry uses no hidden terrain facts, native orders or unresolved UI callbacks");
    }
}
}
