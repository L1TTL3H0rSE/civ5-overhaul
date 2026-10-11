#include "sv_input.h"
namespace c3 {
bool svHandleKey(LuaHost &lua,Node *receiver,int key,bool ctrl,bool alt,bool shift) {
    if (!lua.providerState.has("sv")) return false;
    J row=lua.dataRow("Controls",J("CONTROL_TOGGLE_STRATEGIC_VIEW"));
    require(row["HotKey"].str()=="KB_F10","unqualified strategic control hotkey changed");
    if (key!=VK_F10 || ctrl!=(row["CtrlDown"].num()!=0) || alt!=(row["AltDown"].num()!=0) || shift!=(row["ShiftDown"].num()!=0)) return false;
    lua.evaluate(receiver,"ToggleStrategicView(); return nil");return true;
}
J svCityHit(const J &rectangles,Vec point) {
    for (size_t i=0;i<rectangles.a.size();++i) {
        const J &r=rectangles[i]["rect"];require(r.a.size()==4 && r[2].num()>=0 && r[3].num()>=0,"city label rectangle");
        if (point.x>=r[0].num() && point.x<=r[0].num()+r[2].num() && point.y>=r[1].num() && point.y<=r[1].num()+r[3].num()) return rectangles[i]["id"];
    }
    return J();
}
}
