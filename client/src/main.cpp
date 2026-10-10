#include "tests.h"
using namespace c3;
int main(int argc,char** argv){try{
    std::map<std::string,std::string> args;for(int i=1;i<argc;++i){std::string k=argv[i];require(k.substr(0,2)=="--","expected option");args[k]=(i+1<argc&&std::string(argv[i+1]).substr(0,2)!="--")?argv[++i]:"1";}
    assetSelfTest();uiSelfTest();
    if(args.count("--self-test")){puts("PASS parser/hash/loader rejection self-checks");return 0;}
    if(args.count("--vectors")||args.count("--loader-tests")){
        Vfs v(args["--install"],args["--mods"],"client/spec");J output=args.count("--vectors")?runVectors(v,jsonFile(args["--vectors"])):loaderTests(v,"client/spec");
        puts(output.dump().c_str());return 0;
    }
    if(args.count("--inspect-data")){
        Vfs v(args["--install"],args["--mods"],"client/spec");Xml x=v.xml(args["--inspect-data"]);J result=J::object();result["tag"]=x.tag;result["children"]=J::array();
        for(size_t i=0;i<x.children.size();++i){J c=J::object();c["tag"]=x.children[i].tag;for(std::map<std::string,std::string>::const_iterator a=x.children[i].attr.begin();a!=x.children[i].attr.end();++a)c[a->first]=a->second;c["children"]=(int)x.children[i].children.size();result["children"].add(c);}puts(result.dump().c_str());return 0;
    }
    if(args.count("--xml-tree")||args.count("--lua-init")){
        Vfs v(args["--install"],args["--mods"],"client/spec");UI ui(v);ui.loadContext("FrontEnd",NULL);ui.layout(ui.root);
        if(args.count("--lua-init")){LuaHost lua(ui);ui.initialize(ui.root);lua.pump();writeText("client/out/lua-calls.json",lua.calls.dump()+"\n");writeText("client/out/lua-execution.json",lua.executed.dump()+"\n");}
        writeText("client/out/xml-tree.json",ui.dump(ui.root).dump()+"\n");writeText("client/out/xml-missing.json",ui.missing.dump()+"\n");writeText("client/out/xml-assets.json",v.reads.dump()+"\n");printf("XML tree built; %u issues\n",(unsigned)ui.missing.a.size());return 0;
    }
    Renderer render(3840,2160,2,args.count("--visible")!=0);render.begin();render.box(Rect(20,20,120,80),Color(0.2,0.4,0.6),Rect(0,0,1920,1080));
    if(args.count("--screenshot"))render.screenshot(args["--screenshot"]);render.present();writeText("client/out/probe.json",render.probe.dump()+"\n");puts(render.probe.dump().c_str());return 0;
}catch(const std::exception& e){fprintf(stderr,"FAIL: %s\n",e.what());return 1;}}
