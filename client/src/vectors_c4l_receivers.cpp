#include "vector_probe.h"
#include "m2_surface.h"
namespace c3 {
static Node *receiverId(Node *node,const std::string &id) {
    if(node->id==id) return node;
    for(size_t i=0;i<node->children.size();++i) { Node *found=receiverId(node->children[i],id);if(found) return found; }
    return NULL;
}
J c4lReceiversVector(Vfs &base,const J &in) {
    J profile=jsonFile(in["runtime_profile_file"].str());Vfs v(base.install,base.mods,"client/spec",profile);
    UI ui(v,1920,1080,1,false);MenuProbe p(ui);Node *node=NULL;J out=J::object();
    bool instance=in["instance"].boolean() || in["context"].str()=="MPList";
    if(instance) {
        std::string path=v.resolve("MPList.xml");Bytes bytes=v.read(path);
        p.context=ui.create(parseXml(std::string(bytes.begin(),bytes.end())),NULL,NULL,"C4l-MPList");
        std::string id=in["id"].str(in["instance"].str());
        Node *root=ui.buildInstance(p.context,id=="ClickEntry" ? "PlayerEntry" : "TeamEntry");
        node=receiverId(root,id);require(node!=NULL,"selected MPList instance receiver absent");
        out["xml_source"]=path;out["xml_sha256"]=hash(bytes);
    } else {
        p.context=ui.create(parseXml("<Context/>"),NULL,NULL,"C4l-receiver");Xml xml;
        xml.tag=in["xml_tag"].str(in["control_type"].str()=="TextControl" ? "Label" : "");xml.attr["ID"]="Probe";
        require(!xml.tag.empty(),"C4l supplied receiver tag required");node=ui.create(xml,p.context,p.context);
    }
    p.context->controls["Probe"]=node;p.start();
    if(in["xml_tag"].str()=="Box") {
        out["granted_by_C4l_boxbutton_mapping"]=p.lua.evaluate(p.context,"return Controls.Probe.RegisterCallback~=nil");return out;
    }
    J meta=p.lua.evaluate(p.context,"local m=getmetatable(Controls.Probe);return {getmetatable_type=type(m),CTypeName=m.CTypeName,boolean_metatable_lock=type(m)=='boolean'}");
    if(in.has("receiver_kind")) return meta;
    if(in["context"].str()=="NotificationLogPopup") {
        out["result"]=meta["CTypeName"];out["boolean_index_error"]=false;return out;
    }
    const J &callback=nativeControlEntry(node,"RegisterCallback"),&color=nativeControlEntry(node,"SetColor");
    bool present=p.lua.evaluate(p.context,"return type(Controls.Probe.RegisterCallback)=='function'").boolean();
    require(present,"C4l button callback method unavailable");
    p.run("Controls.Probe:RegisterCallback(0,function() __handler_calls=__handler_calls+1 end)");
    require(node->callbacks.count(0)!=0,"C4l callback stored on actual instance handle");
    p.lua.invoke(node,node->callbacks[0],J::array());require(p.handlers()==1,"C4l receiver callback identity");
    p.run("Controls.Probe:SetColor({x=.25,y=.5,z=.75,w=1})");
    require(node->color.r==.25 && node->color.g==.5 && node->color.b==.75 && node->color.a==1,"C4l concrete color-box override");
    out["receiver_type"]=meta["CTypeName"];out["method_present"]=present;out["CTypeName"]=meta["CTypeName"];
    out["RegisterCallback_owner"]=callback["receiver_or_namespace"];out["SetColor_owner"]=color["receiver_or_namespace"];return out;
}
}
