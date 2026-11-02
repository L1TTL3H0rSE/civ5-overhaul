#include "play3d.h"
#include "c6_world.h"
#include "ui.h"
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
}
void play3dSelfTest() {
    Play3D surface;surface.viewport=Vec(1280,720);J basis=c6WorldBasis(5,5,false),s=fixture();surface.prepare(s,basis);
    require(surface.mesh.size()==25*18,"Play3D terrain mesh count");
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
    // Adjacent cells use bit-identical shared corner XY and neutral edge Z, independent of visibility/material.
    std::map<std::string,int> corners;
    for(size_t i=0;i<surface.mesh.size();++i) if(i%3) {
        const Play3DVertex &v=surface.mesh[i];require(v.z==0,"Play3D common edge height");++corners[numbers(v.x,v.y).dump()];
    }
    bool shared=false;for(auto i=corners.begin();i!=corners.end();++i) if(i->second>=6) shared=true;
    require(shared,"Play3D shared interior corner coordinates");
    s["plots"][12]["plot_type"]=0;surface.prepare(s,basis);require(surface.heights[12]==64,"Play3D own mountain relief");
    s["plots"][12]["plot_type"]=1;surface.prepare(s,basis);require(surface.heights[12]==25,"Play3D own hill relief");
    s["plots"][12]["plot_type"]=3;s["plots"][12]["terrain"]=1;surface.prepare(s,basis);require(surface.heights[12]==0,"Play3D own water plane");
    for(int revealed=0;revealed<2;++revealed) {
        J hidden=fixture();J &p=hidden["plots"][12];p["visible"]=false;p["revealed"]=revealed!=0;
        p.o.erase("terrain");p.o.erase("plot_type");p.o.erase("units");surface.prepare(hidden,basis);
        require(surface.heights[12]==0 && surface.mesh[12*18].u>.8,"Play3D hidden neutral material/height");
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
    std::map<std::string,std::string> args;args["--play-3d"]="1";args["--m4"]="play";args["--sv-camera"]="camera.json";play3dOptions(args);
    args["--c6-surface-snapshot"]="fixture";bool rejected=false;try {play3dOptions(args);}catch(const std::exception &) {rejected=true;}
    require(rejected,"Play3D cannot widen diagnostic snapshot");
}
}
