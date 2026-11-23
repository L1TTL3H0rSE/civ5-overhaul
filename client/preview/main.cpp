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
}
int wmain(int argc,wchar_t **argv) {
    try {
        std::map<std::string,std::string> args;
        for(int i=1;i<argc;++i) {
            std::string key=utf8(argv[i]);
            if(key.substr(0,2)!="--") {require(!args.count("--scene"),"one scenario required");args["--scene"]=key;continue;}
            require(key=="--scene" || key=="--physical" || key=="--output-dir" || key=="--validate-only" || key=="--help","unknown option: "+key);
            require(!args.count(key),"duplicate option: "+key);
            if(key=="--validate-only" || key=="--help") args[key]="1";
            else {require(i+1<argc,"missing argument: "+key);args[key]=utf8(argv[++i]);}
        }
        if(args.count("--help")) {
            puts("civ5-preview.exe --scene <file.json|terrain> [--physical WxH] [--output-dir <directory>] [--validate-only]\n"
                "Interactive: wheel zoom, arrows pan, 1-9 select view, Tab/N next, R reset view, Escape exit.\n"
                "Batch: --output-dir captures every named view and report.json in one process. Terrain only; no game core, save load or Lua UI.");return 0;
        }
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
        report["scope"]="Production Play3D terrain and own markers only; no Lua UI, resource/yield sprites, game core or save load";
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
        puts("Terrain only. Wheel: zoom; arrows: pan; 1-9: view; Tab/N: next; R: reset; Escape: exit.");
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
