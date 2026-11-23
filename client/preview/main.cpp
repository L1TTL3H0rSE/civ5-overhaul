#include "../src/play3d.h"
#include "../src/c6_world.h"
#include "../src/sv_gate.h"
#include <float.h>
using namespace c3;
namespace {
bool safeName(const std::string &name) {
    std::string n=lower(name);
    return !name.empty() && name.size()<=64 && name.find_first_not_of("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_")==std::string::npos &&
        n!="con" && n!="prn" && n!="aux" && n!="nul" &&
        !(n.size()==4 && (n.substr(0,3)=="com" || n.substr(0,3)=="lpt") && n[3]>='1' && n[3]<='9');
}
std::string executableDirectory() {
    wchar_t buffer[32768];DWORD n=GetModuleFileNameW(NULL,buffer,32768);
    require(n>0 && n<32768,"preview executable path");std::wstring path(buffer,n);
    return utf8(path.substr(0,path.find_last_of(L"/\\")));
}
std::string fullPath(const std::string &path) {
    wchar_t buffer[32768];DWORD n=GetFullPathNameW(wide(path).c_str(),32768,buffer,NULL);
    require(n>0 && n<32768,"preview absolute path");return utf8(std::wstring(buffer,n));
}
std::string runtimeDirectory() {
    wchar_t temp[32768];DWORD n=GetTempPathW(32768,temp);require(n>0 && n<32768,"preview temp directory");
    std::string root=utf8(std::wstring(temp,n))+"civ5-preview-"+J((unsigned)GetCurrentProcessId()).dump()+"-"+J((double)GetTickCount64()).dump();
    require(CreateDirectoryW(wide(root).c_str(),NULL)!=0 && CreateDirectoryW(wide(root+"/client").c_str(),NULL)!=0 &&
        CreateDirectoryW(wide(root+"/client/out").c_str(),NULL)!=0,"preview private gate log directory");
    require(SetCurrentDirectoryW(wide(root).c_str())!=0,"preview gate log working directory");return root;
}
Vec physicalSize(const std::string &text) {
    unsigned w=0,h=0;char extra;
    require(text.size()<=11 && text.find_first_not_of("0123456789x")==std::string::npos &&
        sscanf(text.c_str(),"%ux%u%c",&w,&h,&extra)==2 && w>0 && h>0 && w<=8192 && h<=8192 &&
        double(w)*h<=16777216,"--physical requires WxH, up to 8192 per side and 16 megapixels");
    return Vec(w,h);
}
void absent(const std::string &path) {
    require(GetFileAttributesW(wide(path).c_str())==INVALID_FILE_ATTRIBUTES,"output already exists: "+path);
}
void selectView(Play3D &surface,const J &view) {
    surface.zoom=view["zoom"].num();
    surface.focusPlot((int)view["focus"][0].num(),(int)view["focus"][1].num());
}
J viewReport(const Play3D &surface,const J &view) {
    J report=J::object();report["name"]=view["name"];report["zoom"]=surface.zoom;
    report["camera"]=surface.camera;report["focus_world"]=surface.focus.json();
    Vec centre=surface.screen((int)view["focus"][0].num(),(int)view["focus"][1].num());
    report["focus_screen"]=centre.json();report["focus_pick"]=surface.pick(centre);
    return report;
}
void title(Renderer &renderer,const J &scene,const J &view,double zoom) {
    std::string text="Civ5 own terrain preview | "+scene["name"].str("scenario")+" | "+view["name"].str()+" | zoom "+J(zoom).dump();
    SetWindowTextW(renderer.window,wide(text).c_str());
}
void reliefSelfTest(Play3D &surface,const J &fixture) {
    J plots=fixture,basis=c6WorldBasis(3,3,false);
    for(int type=0;type<4;++type) {
        for(size_t i=0;i<9;++i) plots["plots"][i]["plot_type"]=type;
        surface.prepare(plots,basis);double z=type==0?64:type==1?25:type==2?5:0;
        require(surface.report["terrain_vertices"].num()==9*18,"relief retains eighteen ground vertices per plot");
        for(size_t i=0;i<9*18;++i) require(surface.mesh[i].z==z && surface.mesh[i].shade==surface.mesh[0].shade,
            "uniform relief continues across tiles and physical map edges with no radial stripes");
    }
    for(size_t i=0;i<9;++i) plots["plots"][i]["plot_type"]=(int)(i%3);
    surface.prepare(plots,basis);
    require(surface.mesh[4*18+1].z>5 && surface.mesh[4*18+1].z<64 &&
        surface.mesh[4*18].shade!=surface.mesh[4*18+9].shade,"mixed highland shares raised shoulders with directional slope light");
    for(int neutral=0;neutral<3;++neutral) {
        J mixed=plots;J &p=mixed["plots"][4];
        if(neutral==0) p["plot_type"]=3;
        else {p["visible"]=false;p["revealed"]=neutral==1;p.o.erase("plot_type");p.o.erase("terrain");p.o.erase("feature");p.o.erase("units");}
        surface.prepare(mixed,basis);
        for(size_t i=4*18;i<5*18;++i) require(surface.mesh[i].z==0 && surface.mesh[i].shade==1,
            "water, fog and unexplored cells remain flat neutral beside highland");
        std::map<std::pair<float,float>,float> corners;
        for(size_t i=0;i<9*18;++i) if(i%3) {
            const Play3DVertex &v=surface.mesh[i];std::pair<float,float> key(v.x,v.y);
            require(!corners.count(key) || corners[key]==v.z,"mixed relief and neutral cells share bit-identical corner XYZ");corners[key]=v.z;
        }
    }
    // Canonical wrap maps have physical boundaries, rather than borrowing relief from the far edge.
    plots["wrap_x"]=true;basis=c6WorldBasis(3,3,true);surface.prepare(plots,basis);
    std::vector<Play3DVertex> before=surface.mesh;
    for(int y=0;y<3;++y) plots["plots"][y*3+2]["plot_type"]=3;
    surface.prepare(plots,basis);
    for(int y=0;y<3;++y) for(int i=0;i<18;++i) {
        const Play3DVertex &a=before[y*3*18+i],&b=surface.mesh[y*3*18+i];
        require(a.x==b.x && a.y==b.y && a.z==b.z && a.shade==b.shade,"canonical X-wrap image does not connect opposite physical edges");
    }
    require(surface.world(c6Cube(-1,1)).type==J::Null && surface.world(c6Cube(3,1)).type==J::Null,
        "canonical wrap world queries reject off-map copies");
    plots=fixture;plots["width"]=512;plots["height"]=1;plots["capital"]["x"]=255;plots["capital"]["y"]=0;plots["plots"]=J::array();
    for(int x=0;x<512;++x) {J p=fixture["plots"][0];p["index"]=p["x"]=x;p["y"]=0;p["plot_type"]=0;plots["plots"].add(p);}
    surface.prepare(plots,c6WorldBasis(512,1,false));
    require(surface.report["terrain_vertices"].num()==512*18 && surface.mesh[0].z==64 && surface.mesh[512*18-1].z==64,
        "maximum-width single-row cap stays level at both physical ends");
    plots["width"]=1;plots["plots"].a.resize(1);plots["capital"]["x"]=0;
    surface.prepare(plots,c6WorldBasis(1,1,false));
    for(int i=0;i<18;++i) require(surface.mesh[i].z==64,"single-cell map has no invented boundary depression");
    for(int invalid=0;invalid<2;++invalid) {
        plots=fixture;plots["plots"][4]["x"]=invalid?4:1.5;plots["plots"][4]["y"]=invalid?0:5./6;
        bool refused=false;try {surface.prepare(plots,c6WorldBasis(3,3,false));} catch(const std::exception &) {refused=true;}
        require(refused && !surface.ready && surface.drawCount()==0,"noncanonical and fractional coordinates fail closed before corner indexing");
    }
}
void geometrySelfTest() {
    J plots=parseJson("{\"width\":3,\"height\":3,\"wrap_x\":false,\"wrap_y\":false,\"capital\":{\"x\":1,\"y\":1},\"type_ids\":{\"TERRAIN_GRASS\":0,\"FEATURE_FOREST\":5},\"plots\":[]}");
    for(int y=0;y<3;++y) for(int x=0;x<3;++x) {
        J p=J::object();p["index"]=y*3+x;p["x"]=x;p["y"]=y;p["visible"]=p["revealed"]=true;
        p["terrain"]=0;p["plot_type"]=2;p["feature"]=-1;p["units"]=J::array();plots["plots"].add(p);
    }
    Play3D surface;surface.viewport=Vec(1920,1080);reliefSelfTest(surface,plots);surface.clear();J basis=c6WorldBasis(3,3,false);
    surface.zoom=play3dInitialZoom(1080);surface.prepare(plots,basis);double projection=surface.camera["projection"][1][1].num();
    require(surface.zoom==1.5,"1080 reference initial zoom");
    surface.viewport=Vec(3834,2120);surface.zoom=play3dInitialZoom(2120);surface.prepare(plots,basis);
    require(fabs(surface.zoom-2.9444444444444446)<1e-12 && surface.camera["projection"][1][1].num()==projection,"initial framing preserves world height across viewports");
    surface.wheel(-1);double chosen=surface.zoom;surface.prepare(plots,basis);
    require(surface.zoom==chosen,"snapshot refresh retains the user's wheel choice");
    surface.viewport=Vec(1280,720);surface.zoom=1.5;surface.prepare(plots,basis);
    for(int relief=1;relief<=2;++relief) {
        plots["plots"][4]["plot_type"]=relief;plots["plots"][4]["feature"]=5;surface.prepare(plots,basis);
        require(surface.report["forest_plots"].num()==1 && surface.report["forest_vertices"].num()==192 &&
            surface.report["terrain_vertices"].num()==9*18,"only the qualified forest creates four decorative trees");
        for(int tree=0;tree<4;++tree) for(int face=0;face<4;++face) {
            const Play3DVertex &foot=surface.mesh[9*18+tree*48+face*6];
            J ground=surface.world(c6WorldCube(basis,numbers(foot.x,foot.y)));
            require(fabs(foot.z-ground[2].num())<.001,"tree feet rest on the exact shared terrain triangles");
        }
        const Play3DVertex &tip=surface.mesh[9*18+24];
        J pixel=c6Project(numbers(tip.x,tip.y,tip.z),surface.camera["view"],surface.camera["projection"],surface.camera["viewport"]);
        J forestPick=surface.pick(Vec(pixel[0].num(),pixel[1].num()));
        double x=tip.x,y=tip.y,z=tip.z;surface.wheel(1);surface.pan(Vec(16/surface.zoom,0));
        const Play3DVertex &same=surface.mesh[9*18+24];
        require(same.x==x && same.y==y && same.z==z,"forest geometry is stable under pan and zoom");
        surface.zoom=1.5;surface.focusPlot(1,1);plots["plots"][4]["feature"]=-1;surface.prepare(plots,basis);
        require(surface.pick(Vec(pixel[0].num(),pixel[1].num())).dump()==forestPick.dump(),"decorative crowns do not participate in terrain picking");
    }
    plots["plots"][4]["feature"]=8;surface.prepare(plots,basis);
    require(surface.report["forest_vertices"].num()==0,"other features are not interpreted as forest");
    for(int relief=1;relief<=2;++relief) {
        plots["plots"][4]["plot_type"]=relief;plots["plots"][4]["city"]=J::object();
        surface.prepare(plots,basis);Vec centre=surface.screen(1,1);J before=surface.pick(centre);
        require(surface.report["city_plots"].num()==1 && surface.report["city_vertices"].num()==174,"one visible settlement has four pitched buildings");
        size_t start=9*18;
        for(int building=0;building<4;++building) {
            size_t at=start+(building?48+(building-1)*42:0);
            for(int side=0;side<4;++side) for(int corner=0;corner<2;++corner) {
                const Play3DVertex &foot=surface.mesh[at+side*6+corner];J ground=surface.world(c6WorldCube(basis,numbers(foot.x,foot.y)));
                require(fabs(foot.z-ground[2].num())<.001,"settlement wall feet follow the shared terrain");
            }
            require(surface.mesh[at+26].z>surface.mesh[at+24].z,"roof ridge stands above both eaves");
            require(surface.mesh[at+30].shade!=surface.mesh[at+36].shade,"pitched roof slopes have distinct light");
        }
        plots["plots"][4]["feature"]=5;surface.prepare(plots,basis);
        require(surface.report["forest_vertices"].num()==48 && surface.report["city_vertices"].num()==174 &&
            surface.mesh.size()==9*54+48+174,"city forest retains one tree within the existing per-plot vertex cap");
        require(surface.pick(centre).dump()==before.dump(),"settlement and city forest do not affect native terrain picking");
        plots["plots"][4].o.erase("city");plots["plots"][4]["feature"]=8;surface.prepare(plots,basis);
        require(surface.pick(centre).dump()==before.dump(),"removing settlement leaves identical terrain pick");
    }
    require(surface.world(c6Cube(-1,1)).type==J::Null && surface.world(c6Cube(3,1)).type==J::Null &&
        !surface.pick(Vec(-1,100))["accepted"].boolean(),"settlement work preserves off-map negatives");
    J &hidden=plots["plots"][4];hidden["visible"]=false;hidden.o.erase("terrain");hidden.o.erase("plot_type");hidden.o.erase("feature");hidden.o.erase("units");
    surface.prepare(plots,basis);require(surface.report["forest_vertices"].num()==0,"hidden cells do not infer remembered forest");
    hidden["feature"]=5;bool refused=false;try {surface.prepare(plots,basis);} catch(const std::exception &) {refused=true;}
    require(refused && !surface.ready,"hidden feature facts fail closed");
    hidden.o.erase("feature");hidden["city"]=J::object();refused=false;
    try {surface.prepare(plots,basis);} catch(const std::exception &) {refused=true;}
    require(refused && !surface.ready,"hidden city facts fail closed");
    hidden.o.erase("city");surface.prepare(plots,basis);
    require(surface.report["city_vertices"].num()==0,"hidden plots create no settlement");
}
}
int wmain(int argc,wchar_t **argv) {
    try {
        std::map<std::string,std::string> args;
        for(int i=1;i<argc;++i) {
            std::string key=utf8(argv[i]);
            if(key.substr(0,2)!="--") {require(!args.count("--scene"),"one scenario required");args["--scene"]=key;continue;}
            require(key=="--scene" || key=="--physical" || key=="--output-dir" || key=="--validate-only" || key=="--self-test" || key=="--help","unknown option: "+key);
            require(!args.count(key),"duplicate option: "+key);
            if(key=="--validate-only" || key=="--self-test" || key=="--help") args[key]="1";
            else {require(i+1<argc,"missing argument: "+key);args[key]=utf8(argv[++i]);}
        }
        if(args.count("--help")) {
            puts("civ5-preview.exe --scene <file.json|terrain|settlements|units> [--physical WxH] [--output-dir <directory>] [--validate-only]\n"
                "Interactive: wheel zoom, arrows pan, 1-9 select view, Tab/N next, R reset view, Escape exit.\n"
                "Batch: --output-dir captures every named view and report.json in one process. Shared terrain, settlements and units; no save load or Lua HUD.");return 0;
        }
        if(args.count("--self-test")) {geometrySelfTest();puts("PASS preview CPU geometry and initial framing");return 0;}
        std::string path=args.count("--scene")?args["--scene"]:"terrain";
        if(safeName(path)) path=executableDirectory()+"/"+path+".json";
        path=fullPath(path);
        WIN32_FILE_ATTRIBUTE_DATA info;
        require(GetFileAttributesExW(wide(path).c_str(),GetFileExInfoStandard,&info)!=0 &&
            !(info.dwFileAttributes&FILE_ATTRIBUTE_DIRECTORY) && info.nFileSizeHigh==0 && info.nFileSizeLow<=32*1024*1024,"scenario must be a file up to 32 MiB");
        Bytes input=readFile(path);J scene=parseJson(std::string(input.begin(),input.end()));
        require(scene["schema"].str()=="play3d-preview/1","scenario schema must be play3d-preview/1");
        const J &plots=scene["plots"],&views=scene["views"];
        for(int axis=0;axis<2;++axis) {
            const J &dimension=plots[axis?"height":"width"];
            require(dimension.type==J::Number && _finite(dimension.num()) && floor(dimension.num())==dimension.num() &&
                dimension.num()>=1 && dimension.num()<=512,"scenario map dimensions must be integers in 1..512");
        }
        require(plots["wrap_x"].type==J::Bool && plots["wrap_y"].type==J::Bool,"explicit scenario map wrap flags required");
        require(views.type==J::Array && !views.a.empty() && views.a.size()<=32,"scenario requires 1..32 views");
        std::set<std::string> names;
        for(size_t i=0;i<views.a.size();++i) {
            const J &view=views[i];std::string name=view["name"].str();
            require(safeName(name) && names.insert(lower(name)).second,"view names must be unique safe filenames");
            require(view["zoom"].type==J::Number && _finite(view["zoom"].num()) && view["zoom"].num()>=.375 && view["zoom"].num()<=6,"view zoom must be .375..6");
            require(view["focus"].type==J::Array && view["focus"].a.size()==2,"view focus must be [x,y]");
            for(int axis=0;axis<2;++axis) {
                const J &value=view["focus"][axis];double limit=plots[axis?"height":"width"].num();
                require(value.type==J::Number && _finite(value.num()) && floor(value.num())==value.num() && value.num()>=0 && value.num()<limit,"view focus must name an existing plot");
            }
        }
        Vec physical=physicalSize(args.count("--physical")?args["--physical"]:"1280x720");
        Play3D surface;surface.viewport=physical;
        J basis=c6WorldBasis((int)plots["width"].num(),(int)plots["height"].num(),plots["wrap_x"].boolean());
        surface.prepare(plots,basis);
        J report=J::object();report["schema"]="play3d-preview-report/1";report["scenario"]=path;
        report["scenario_sha256"]=hash(input);report["source"]=scene["source"];report["physical"]=physical.json();
        report["scope"]="Shared Play3D terrain, settlements and units; no Lua HUD, resource/yield sprites, game core or save load";
        report["views"]=J::array();report["surface"]=surface.report;
        if(args.count("--validate-only")) {
            require(!args.count("--output-dir"),"--validate-only does not capture output");
            for(size_t i=0;i<views.a.size();++i) {selectView(surface,views[i]);report["views"].add(viewReport(surface,views[i]));}
            puts(report.dump().c_str());return 0;
        }
        bool batch=args.count("--output-dir")!=0;std::string output;
        if(batch) {
            require(!args["--output-dir"].empty(),"output directory required");output=fullPath(args["--output-dir"]);
            DWORD attributes=GetFileAttributesW(wide(output).c_str());
            if(attributes==INVALID_FILE_ATTRIBUTES) require(CreateDirectoryW(wide(output).c_str(),NULL)!=0,"create output directory");
            else require((attributes&FILE_ATTRIBUTE_DIRECTORY)!=0,"output must be a directory");
            absent(output+"/report.json");
            for(size_t i=0;i<views.a.size();++i) absent(output+"/"+views[i]["name"].str()+".png");
        }
        report["gate_logs"]=runtimeDirectory()+"/client/out";
        svDiskGateCached=true; // Reuse only a passed standard disk check for the existing 30-second interval.
        Renderer renderer((unsigned)physical.x,(unsigned)physical.y,1,!batch,!batch);
        surface.initialize(renderer);
        report["startup_camera"]=surface.camera;
        if(batch) {
            for(size_t i=0;i<views.a.size();++i) {
                selectView(surface,views[i]);renderer.begin();surface.draw(renderer);
                std::string file=output+"/"+views[i]["name"].str()+".png";renderer.screenshot(file);
                J frame=viewReport(surface,views[i]);frame["png"]=file;frame["png_sha256"]=hash(readFile(file));report["views"].add(frame);
            }
            report["surface"]=surface.report;report["renderer"]=renderer.probe;
            writeText(output+"/report.json",report.dump()+"\n");
            printf("PASS %u production terrain captures; %s/report.json\n",(unsigned)views.a.size(),output.c_str());return 0;
        }
        size_t selected=0;selectView(surface,views[selected]);title(renderer,scene,views[selected],surface.zoom);
        puts("Scene controls. Wheel: zoom; arrows: pan; 1-9: view; Tab/N: next; R: reset; Escape: exit.");
        bool running=true,dirty=true;
        while(running) {
            MSG message;
            while(PeekMessageW(&message,NULL,0,0,PM_REMOVE)) {
                if(message.message==WM_QUIT) {running=false;break;}
                if(message.hwnd==renderer.window) {
                    if(message.message==WM_PAINT || message.message==WM_SIZE) dirty=true;
                    if(message.message==WM_MOUSEWHEEL) {surface.wheel(GET_WHEEL_DELTA_WPARAM(message.wParam));dirty=true;}
                    if(message.message==WM_KEYDOWN) {
                        unsigned key=(unsigned)message.wParam;bool change=false;
                        if(key==VK_ESCAPE) {running=false;break;}
                        if(key>='1' && key<='9' && key-'1'<views.a.size()) {selected=key-'1';change=true;}
                        if(key==VK_TAB || key=='N') {selected=(selected+1)%views.a.size();change=true;}
                        if(key=='R') change=true;
                        if(change) {selectView(surface,views[selected]);dirty=true;}
                        double dx=(key==VK_RIGHT)-(key==VK_LEFT),dy=(key==VK_UP)-(key==VK_DOWN);
                        if(dx || dy) {surface.pan(Vec(dx*48/surface.zoom,dy*48/surface.zoom));dirty=true;}
                    }
                }
                TranslateMessage(&message);DispatchMessageW(&message);
            }
            if(!running) break;
            if(dirty) {title(renderer,scene,views[selected],surface.zoom);renderer.begin();surface.draw(renderer);renderer.present();dirty=false;}
            Sleep(16);
        }
        return 0;
    } catch(const std::exception &e) {fprintf(stderr,"FAIL preview: %s\n",e.what());return 1;}
}
