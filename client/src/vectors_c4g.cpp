#include "vector_probe.h"
#include "m2_surface.h"
namespace c3 {
J c4gProtocolsVector(MenuProbe &, const std::string &, const J &);
J c4gRenderVector(MenuProbe &, const std::string &, const J &);
J c4gSettingsVector(MenuProbe &, const std::string &, const J &);
J c4gUnicodeVector(MenuProbe &, const std::string &, const J &);
J c4gNativeUIVector(MenuProbe &, const std::string &, const J &);
J c4gSignalsVector(MenuProbe &p, const std::string &id, const J &in);
J c4gHandlesVector(MenuProbe &p, const std::string &id, const J &in);
J c4gMotionVector(MenuProbe &p, const std::string &id, const J &in);
static void tableInput(MenuProbe &p, const J &input) {
    p.global("__input", input);
    p.lua.evaluate(p.context, "t={}; for k,v in pairs(__input) do t[tonumber(k) or k]=v end; return nil");
}
J c4gVector(Vfs &v, const std::string &family, const std::string &id, const J &in) {
    if (in.has("prepared_texture")) {
        J profile = v.profile; const J &asset = in["prepared_texture"];
        profile["root_entries"].add(asset["path"]); profile["source_hashes"][asset["path"].str()] = asset["sha256"];
        Vfs fixture(v.install, v.mods, "client/spec", profile); fixture.user = asset["root"].str(); requireOutputPath(fixture.user);
        J stimulus = in; stimulus.o.erase("prepared_texture"); return c4gVector(fixture, family, id, stimulus);
    }
    if (in.has("prepared_database")) v.profile["database"] = in["prepared_database"];
    v.profile["provider_state"]["native_surface"] = true;
    UI ui(v, 3834, 2120, 2, false); MenuProbe p(ui);
    p.context = ui.create(parseXml("<Context ID='C4gProbe'/>"), NULL, NULL, "C4g-vector-fixture");
    J out = J::object(); p.start();
    if (family == "C4-SIGNALS") return c4gSignalsVector(p, id, in);
    if (family == "C4-HANDLES") return c4gHandlesVector(p, id, in);
    if (family == "C4-MOTION") return c4gMotionVector(p, id, in);
    if (family == "C4-NATIVEUI") return c4gNativeUIVector(p, id, in);
    if (family == "C4-UNICODE") return c4gUnicodeVector(p, id, in);
    if (family == "C4-SETTINGS") return c4gSettingsVector(p, id, in);
    if (family == "C4-RENDERAPI") return c4gRenderVector(p, id, in);
    if (family == "C4-PROTOCOLS") return c4gProtocolsVector(p, id, in);
    if (family != "C4-SURFACE") throw std::runtime_error("NOT RUN: C4g family adapter not exercised");
    if (in["lookup"].str() == "exposure parent") {
        out["parent"] = nativeSurface()["lua_exposure_parents"][in["receiver"].str()]; return out;
    }
    if (in.has("lookup")) {
        std::string name = in["lookup"].str(); const J &entry = nativeEntry(name);
        if (entry["kind"].str() == "typed method") {
            Node *n = new Node("CheckBox"); ui.retired.push_back(n); p.lua.control(p.lua.contexts[p.context].thread, n);
            lua_setglobal(p.lua.contexts[p.context].thread, "subject");
            out["exported"] = p.lua.evaluate(p.context, "return type(subject." + entry["name"].str() + ")== 'function'");
        } else out["exported"] = p.lua.evaluate(p.context, "return " + name + " ~= nil");
        out["entry"] = name; return out;
    }
    if (in.has("actual_stack_count")) {
        Node *n = ui.create(parseXml("<Container ID='Subject'/>"), p.context, p.context);
        p.lua.control(p.lua.contexts[p.context].thread, n); lua_setglobal(p.lua.contexts[p.context].thread, "subject");
        int count = (int)in["actual_stack_count"].num(); std::string args;
        for (int i = 0; i < count; ++i) args += (i ? "," : "") + std::string(i == 0 && in["valid_receiver"].boolean() ? "subject" : "nil");
        p.run("subject.SetModal(" + args + ")");
        out["result_count"] = p.arities.a.back(); out["diagnostic"] = !ui.missing.a.empty();
        out["operation_invoked"] = ui.missing.a.empty(); return out;
    }
    if (in.has("requested_export")) {
        std::string name = in["requested_export"].str(), root = name.substr(0, name.find('.'));
        out["exported"] = p.lua.evaluate(p.context, "return " + root + " ~= nil and " + name + " ~= nil"); return out;
    }
    if (id.find(".r10-") != std::string::npos) {
        tableInput(p, in["table"]);
        J result = p.lua.evaluate(p.context, "local a,b,c=ipairs(t); local r={initial_index=c,visited={}}; for k,v in a,b,c do r.visited[#r.visited+1]={k,v} end; return r");
        if (result["visited"].type == J::Object) result["visited"] = J::array(); return result;
    }
    if (id.find(".r11-") != std::string::npos) {
        tableInput(p, in["table"]); J before = p.lua.evaluate(p.context, "return t");
        out["count"] = p.lua.evaluate(p.context, "return table.count(t)");
        out["mutated"] = before.dump() != p.lua.evaluate(p.context, "return t").dump(); return out;
    }
    if (id.find(".r12-") != std::string::npos) {
        if (in.has("args")) { p.call("table.fill", in["args"]); out["new"] = p.lua.evaluate(p.context, "return type(__last)=='table'"); }
        else {
            tableInput(p, in["table"]); p.global("fill", in["fill_value"]); p.global("count", in["count"]);
            p.run("table.fill(t,fill,count)"); out["same_identity"] = p.lua.evaluate(p.context, "return t==__last");
        }
        out["table"] = p.lua.evaluate(p.context, "local r={}; for k,v in pairs(__last) do r[tostring(k)]=v end; return r"); return out;
    }
    if (id.find(".r13-") != std::string::npos) {
        J values = p.call(in["operations"][0]["call"].str(), in["operations"][0]["args"]);
        out["results"] = J::array(); for (size_t i = 0; i < values.a.size(); ++i) out["results"].add(values[i]["value"]); return out;
    }
    if (id.find(".r14-") != std::string::npos) {
        p.lua.providerState["log_prefix"] = in["context_prefix"]; p.global("converted", in["tostring_results"]);
        p.lua.evaluate(p.context, "local i=0; tostring=function(v) i=i+1; return converted[i] end; return nil");
        bool error = false; try { p.call("print", in["args"]); } catch (const std::exception &) { error = true; }
        if (error) out["lua_error"] = true;
        else { out["result_count"] = p.arities.a.back(); out["log"] = p.lua.effects["console"].a.back()["text"]; }
        return out;
    }
    throw std::runtime_error("NOT RUN: declarative scope/owner evidence is not a runtime fixture");
}
}
