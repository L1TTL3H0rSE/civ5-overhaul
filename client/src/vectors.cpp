#include "tests.h"
namespace c3 {
static Vec vec(const J &a) {
    require(a.a.size() == 2, "expected vector2");
    return Vec(a[0].num(), a[1].num());
}
static Rect rect(const J &a) {
    require(a.a.size() == 4, "expected rect");
    return Rect(a[0].num(), a[1].num(), a[2].num(), a[3].num());
}
struct VectorFixture {
    UI &ui;
    LuaHost lua;
    const J &input;
    std::string family;
    Node *subject;
    std::map<std::string, Node *> nodes;
    std::map<std::string, int> functions;
    J trace, output;
    bool initializing;
    VectorFixture(UI &u, const J &in, const std::string &f)
        : ui(u), lua(u), input(in), family(f), subject(NULL), trace(J::array()), output(J::object()),
          initializing(false) {}
    static int callback(lua_State *L) {
        VectorFixture *f = (VectorFixture *)lua_touserdata(L, lua_upvalueindex(1));
        const char *name = lua_tostring(L, lua_upvalueindex(2));
        J row = J::object();
        row["callback"] = name;
        row["args"] = J::array();
        bool capture = f->input["callback_fixture"]["name"].str() == name;
        for (int i = capture ? 2 : 1; i <= lua_gettop(L); ++i)
            row["args"].add(f->lua.get(L, i));
        if (capture)
            row["captured_value"] = f->lua.get(L, 1);
        f->trace.add(row);
        const J &actions = f->input["handler_actions"][name];
        try {
            for (size_t i = 0; i < actions.a.size(); ++i)
                f->operation(actions[i]);
        } catch (const std::exception &e) {
            lua_pushstring(L, e.what());
            return lua_error(L);
        }
        bool result = false;
        const J &handlers = f->input["input_handlers"];
        for (std::map<std::string, J>::const_iterator i = handlers.o.begin(); i != handlers.o.end(); ++i)
            if (i->second["name"].str() == name)
                result = i->second["return"].boolean();
        lua_pushboolean(L, result);
        return 1;
    }
    int function(const std::string &name) {
        if (functions.count(name))
            return functions[name];
        lua_pushlightuserdata(lua.state, this);
        lua_pushstring(lua.state, name.c_str());
        lua_pushcclosure(lua.state, callback, 2);
        int ref = luaL_ref(lua.state, LUA_REGISTRYINDEX);
        if (input["callback_fixture"]["name"].str() == name) {
            lua.environment(subject);
            lua_State *L = lua.contexts[subject].thread;
            lua_rawgeti(L, LUA_REGISTRYINDEX, ref);
            lua_setglobal(L, "VectorCaptureSink");
            std::string source =
                "local capture=" + input["callback_fixture"]["upvalue"].dump() +
                "; local sink=VectorCaptureSink; return function(...) return sink(capture, ...) end";
            require(luaL_loadbuffer(L, source.data(), source.size(), "upvalue fixture") == 0 &&
                        lua_pcall(L, 0, 1, 0) == 0,
                    "upvalue fixture creation");
            luaL_unref(L, LUA_REGISTRYINDEX, ref);
            ref = luaL_ref(L, LUA_REGISTRYINDEX);
        }
        functions[name] = ref;
        return ref;
    }
    void index(Node *n) {
        if (!n->id.empty())
            nodes[n->id] = n;
        for (size_t i = 0; i < n->children.size(); ++i)
            index(n->children[i]);
    }
    Node *context(const std::string &name, Node *parent = NULL) {
        Xml x;
        x.tag = "Context";
        x.attr["ID"] = name;
        Node *n = ui.create(x, parent, parent, name);
        n->initialized = true;
        nodes[name] = n;
        if (!subject)
            subject = n;
        lua.environment(n);
        return n;
    }
    void init() {
        if (input.has("xml")) {
            Xml x = parseXml(input["xml"].str());
            if (x.tag == "ColorAtlas") {
                if (input["empty_registry"].boolean()) {
                    ui.colors.clear();
                    ui.palettes.clear();
                }
                ui.colorAtlas(x);
            } else {
                subject = ui.create(x);
                index(subject);
                if (input.has("parent_size")) {
                    Node *parent = new Node("Container");
                    parent->size = vec(input["parent_size"]);
                    parent->rect = Rect(0, 0, parent->size.x, parent->size.y);
                    subject->parent = parent;
                    parent->children.push_back(subject);
                    ui.root = parent;
                    ui.layout(subject);
                }
            }
        }
        if (input.has("initialized_tree")) {
            const J &tree = input["initialized_tree"];
            require(!tree.o.empty(), "tree empty");
            std::map<std::string, J>::const_iterator first = tree.o.begin();
            Node *parent = context(first->first);
            for (size_t i = 0; i < first->second.a.size(); ++i)
                context(first->second[i].str(), parent);
        }
        if (input.has("contexts")) {
            if (!ui.root) {
                Xml x;
                x.tag = "Container";
                ui.create(x);
            }
            for (size_t i = 0; i < input["contexts"].a.size(); ++i)
                context(input["contexts"][i].str(), ui.root);
        }
        if (!subject && (input.has("context") || input.has("initialized_context")))
            subject =
                context(input.has("context") ? input["context"].str() : input["initialized_context"].str());
        if (input.has("control")) {
            Xml x;
            x.tag = "GridButton";
            x.attr["ID"] = input["control"].str();
            subject = ui.create(x);
            Rect r = rect(input["rect"]);
            subject->size = Vec(r.w, r.h);
            subject->offset = Vec(r.x, r.y);
            ui.layout(subject);
            subject->void1 = (int)input["void1"].num();
            subject->void2 = (int)input["void2"].num();
            subject->initialized = true;
            nodes[subject->id] = subject;
            lua.environment(subject);
        }
        if (!subject)
            subject = context("VectorContext");
        if (input.has("initial_hidden"))
            subject->hidden = input["initial_hidden"].boolean();
        for (std::map<std::string, Node *>::iterator i = nodes.begin(); i != nodes.end(); ++i) {
            Node *n = i->second;
            if (input["hidden"].has(i->first))
                n->hidden = input["hidden"][i->first].boolean();
            if (input["all_initialized_hidden"].boolean())
                n->hidden = true;
            if (input["trace_show_hide"].boolean())
                n->handlers["show"] = function(i->first);
            const char *sources[] = {"handlers", "shutdown_handlers", "update_handlers"},
                       *slots[] = {"show", "shutdown", "update"};
            for (int k = 0; k < 3; ++k)
                if (input[sources[k]].has(i->first))
                    n->handlers[slots[k]] = function(input[sources[k]][i->first].str());
            if (input["input_handlers"].has(i->first))
                n->handlers["input"] = function(input["input_handlers"][i->first]["name"].str());
        }
        if (input.has("paired_lua_actions")) {
            subject->initialized = false;
            for (size_t i = 0; i < input["paired_lua_actions"].a.size(); ++i)
                operation(input["paired_lua_actions"][i]);
        }
        if (input.has("include_file_list")) {
            ui.vfs.includeList.clear();
            for (size_t i = 0; i < input["include_file_list"].a.size(); ++i)
                ui.vfs.includeList.push_back(input["include_file_list"][i].str());
            output["executed_paths"] = J::array();
            lua.environment(subject);
            lua_State *L = lua.contexts[subject].thread;
            lua_newtable(L);
            lua_setglobal(L, "VectorIncludes");
            for (size_t i = 0; i < ui.vfs.includeList.size(); ++i) {
                std::string path = ui.vfs.includeList[i];
                lua.includeFixtures[path] = "VectorIncludes[#VectorIncludes+1]=" + J(path).dump();
            }
        }
    }
    Node *target(const J &op) {
        std::string key = op["target"].str();
        if (key.empty())
            return subject;
        require(nodes.count(key) != 0, "vector target missing " + key);
        return nodes[key];
    }
    void eventOperation(const std::string &name, const J &args) {
        lua.environment(subject);
        lua_State *L = lua.contexts[subject].thread;
        std::string action = name.substr(name.find_last_of('.') + 1);
        std::string statement;
        if (action == "Add" || action == "Remove") {
            lua_rawgeti(L, LUA_REGISTRYINDEX, function(args[0].str()));
            lua_setglobal(L, "VectorHandler");
            statement = name + "(VectorHandler)";
        } else {
            for (size_t i = 0; i < args.a.size(); ++i) {
                if (i)
                    statement += ',';
                statement += args[i].dump();
            }
            statement = name + "(" + statement + ")";
        }
        lua.evaluate(subject, statement + "; return nil");
    }
    void operation(const J &op) {
        std::string call = op["call"].str();
        const J &a = op["args"];
        Node *n = target(op);
        if (call == "SetOffsetVal") {
            n->offset = Vec(floor(a[0].num()), floor(a[1].num()));
            ui.layout(n);
        } else if (call == "SetSizeVal") {
            n->size = vec(a);
            ui.layout(n);
        } else if (call == "SetText")
            ui.setText(n, a[0].str());
        else if (call == "CalculateSize")
            ui.calculate(n);
        else if (call == "ReprocessAnchoring")
            ui.layout(n);
        else if (call == "SetAlpha")
            n->alpha = a[0].num();
        else if (call == "SetHide")
            ui.setHide(n, a[0].boolean());
        else if (call == "SetShowHideHandler")
            n->handlers["show"] = function(a[0].str());
        else if (call == "SetUpdate")
            n->handlers["update"] = function(a[0].str());
        else if (call == "ClearUpdate")
            n->handlers.erase("update");
        else if (call == "RegisterCallback")
            n->callbacks[(int)a[0].num()] = function(a[1].str());
        else if (call == "initialize")
            ui.initialize(n);
        else if (call == "destroy")
            ui.destroy(n);
        else if (call == "tick")
            ui.tick(n, a[0].num());
        else if (call == "message")
            output["consumed"] = ui.input(n, (unsigned)a[0].num(), (int)a[1].num(), (int)a[2].num());
        else if (call == "mouse_move" || call == "left_down" || call == "left_up")
            ui.mouse(ui.root,
                     call == "mouse_move"  ? 512
                     : call == "left_down" ? 513
                                           : 514,
                     vec(a), Rect(0, 0, ui.screen.x, ui.screen.y));
        else if (call == "UIManager.QueuePopup") {
            require(nodes.count(a[0].str()) != 0, "popup missing");
            ui.queue(nodes[a[0].str()], (unsigned)a[1].num());
        } else if (call == "UIManager.DequeuePopup") {
            std::map<std::string, Node *>::iterator i = nodes.find(a[0].str());
            ui.dequeue(i == nodes.end() ? NULL : i->second);
        } else if (call == "mark") {
            J r = J::object();
            r["mark"] = a[0];
            trace.add(r);
        } else if (call == "LookUpControl") {
            Node *found = ui.lookup(n, a[0].str());
            output["return"] = found ? J(found->id) : J();
        } else if (call == "mounted_lookup_key")
            output["lookup_key"] = basename(a[0].str());
        else if (call == "read_constants") {
            J values = J::object(), all = constants();
            for (size_t i = 0; i < a[1].a.size(); ++i) {
                std::string key = a[1][i].str();
                require(all[a[0].str()].has(key), "constant missing");
                values[key] = all[a[0].str()][key];
            }
            output["constants"] = values;
            output["values"] = values;
        } else if (call == "read_named_color")
            output["rgba"] = ui.color(a[0].str()).json();
        else if (call == "read_palette") {
            J p = J::object();
            require(ui.palettes.count(a[0].str()) != 0, "palette missing");
            for (int i = 0; i < 4; ++i)
                p["Color" + J(i).dump()] = ui.palettes[a[0].str()][i].json();
            output["palette"] = p;
        } else if (call == "Locale.ConvertTextKey" || call == "Locale.Lookup") {
            J args = J::array();
            for (size_t i = 1; i < a.a.size(); ++i)
                args.add(a[i]);
            try {
                output["return"] = ui.locale.lookup(a[0].str(), args);
                output["return_type"] = "string";
            } catch (const std::exception &e) {
                if (std::string(e.what()) == "Lua argument error")
                    output["error_class"] = "Lua argument error";
                else
                    throw;
            }
        } else if (call == "Locale.HasTextKey") {
            output["return"] = ui.locale.has(a[0].str());
            output["return_type"] = "boolean";
        } else if (call == "include") {
            J result = lua.include(n, a[0].str(), a.a.size() > 1 && a[1].boolean());
            output["return"] = result;
            lua_State *L = lua.contexts[n].thread;
            lua_getglobal(L, "VectorIncludes");
            output["executed_paths"] = J::array();
            for (size_t i = 1; i <= lua_objlen(L, -1); ++i) {
                lua_rawgeti(L, -1, (int)i);
                output["executed_paths"].add(lua.get(L, -1));
                lua_pop(L, 1);
            }
            lua_pop(L, 1);
            output["executed_sources"] = output["executed_paths"];
            output["returned_paths"] = output["return"];
        } else if (call.substr(0, 7) == "Events.")
            eventOperation(call, a);
        else if (call == "dispatch_pending_event")
            lua.pump();
        else if (call == "assign_global") {
            lua.environment(n);
            lua.push(lua.contexts[n].thread, a[1]);
            lua_setglobal(lua.contexts[n].thread, a[0].str().c_str());
        } else if (call == "read_global") {
            lua.environment(n);
            lua_State *L = lua.contexts[n].thread;
            lua_getglobal(L, a[0].str().c_str());
            output["return"] = lua.get(L, -1);
            lua_pop(L, 1);
        } else if (call == "getmetatable" || call == "type") {
            if (!output.has("returns"))
                output["returns"] = J::array();
            output["returns"].add(lua.evaluate(n, "return " + call + "(" + a[0].str() + ")"));
        } else if (call == "collectgarbage")
            lua_gc(lua.state, LUA_GCCOLLECT, 0);
        else if (call == "release_local_reference") {
            functions.erase(a[0].str());
        } else if (call == "DisplayDLCButtons")
            throw std::runtime_error("unchanged MainMenu startup blocked by UNKNOWN external providers; "
                                     "promotion function NOT RUN");
        else
            throw std::runtime_error("unsupported vector stimulus " + call);
    }
    void collectIds(Node *n, J &all, J &drawn) {
        if (!n->id.empty()) {
            all.add(n->id);
            if (n->visible())
                drawn.add(n->id);
        }
        for (size_t i = 0; i < n->children.size(); ++i)
            collectIds(n->children[i], all, drawn);
    }
    J result() {
        Node *n = subject;
        output["trace"] = trace;
        output["pending_event_count"] = (int)lua.pending.size();
        output["queue"] = J::array();
        for (size_t i = 0; i < ui.popups.size(); ++i)
            output["queue"].add(ui.popups[i].first->id);
        if (family == "C2-LIFETIME" && input.has("initialized_tree")) {
            output["hidden"] = J::object();
            output["effectively_visible"] = J::object();
            for (std::map<std::string, Node *>::iterator i = nodes.begin(); i != nodes.end(); ++i) {
                output["hidden"][i->first] = i->second->hidden;
                output["effectively_visible"][i->first] = i->second->visible();
            }
        } else
            output["hidden"] = n->hidden;
        output["rect"] = n->rect.json();
        output["size"] = n->size.json();
        output["offset"] = n->offset.json();
        output["disabled"] = n->disabled;
        output["branch_alpha"] = n->alpha;
        if (!output.has("rgba"))
            output["rgba"] = n->color.json();
        output["texture"] = n->texture.empty() ? J() : J(n->texture);
        output["texture_offset"] = n->textureOffset.json();
        output["padding"] =
            n->type == "Stack" ? J(n->padding) : pair(n->xml.get("Padding", "0,0"), ui.screen).json();
        output["auto_size"] = flag(n->xml.get("AutoSize"));
        output["no_state_change"] = n->noStateChange;
        output["growth"] = n->growth;
        output["wrap_width"] = n->type == "Stack" ? atof(n->xml.get("WrapWidth", "0").c_str()) : n->wrap;
        output["void1"] = n->void1;
        output["void2"] = n->void2;
        output["needs_mouse_over"] = n->needsMouse;
        output["defer_load"] = n->defer;
        const char *attrs[] = {"AlphaStart", "AlphaEnd", "Speed", "Pause", "EndPause"},
                   *fields[] = {"alpha_start", "alpha_end", "speed", "pause", "end_pause"};
        const char *defaults[] = {"0", "1", "1", "0", "0"};
        for (int i = 0; i < 5; ++i)
            output[fields[i]] = atof(n->xml.get(attrs[i], defaults[i]).c_str());
        output["stopped"] = flag(n->xml.get("Stopped"));
        Node *label = n;
        if (n->controls.count("T"))
            label = n->controls["T"];
        output["label_font"] = label->font;
        output["label_font_style"] = label->fontStyle;
        output["truncate_width"] = label->truncate;
        output["leading_offset"] = label->leading;
        if (label != n)
            output["wrap_width"] = label->wrap;
        J palette = J::object();
        for (int i = 0; i < 4; ++i)
            palette["Color" + J(i).dump()] = label->palette[i].json();
        output["label_palette"] = palette;
        Node *leaf = n;
        if (n->children.size() == 1 && !n->isContext())
            leaf = n->children[0];
        output["effective_alpha_before_blend"] = leaf->color.a * leaf->opacity();
        output["child_positions"] = J::object();
        for (size_t i = 0; i < n->children.size(); ++i) {
            Node *c = n->children[i];
            if (c->flow())
                output["child_positions"][c->id] = numbers(c->rect.x - n->rect.x, c->rect.y - n->rect.y);
        }
        J all = J::array(), drawn = J::array();
        collectIds(n, all, drawn);
        output["control_ids"] = all;
        output["drawn_ids"] = drawn;
        output["extra_group_rectangle"] = false;
        if (n->assigned) {
            output["text"] = n->text;
            output["baseline"] = n->run.baseline;
            output["line_advances"] = J::array();
            double line = -1, advance = 0;
            for (size_t k = 0; k < n->run.glyphs.size(); ++k) {
                const TextGlyph &g = n->run.glyphs[k];
                if (g.y != line) { if (line >= 0) output["line_advances"].add(advance); line = g.y; advance = 0; }
                advance = g.x + g.glyph->advance();
            }
            output["line_advances"].add(advance);
            output["glyph_codepoints"] = J::array();
            for (size_t i = 0; i < n->run.glyphs.size(); ++i)
                output["glyph_codepoints"].add(n->run.glyphs[i].glyph->ch);
        }
        if (family == "C2-ENV" && input.has("contexts")) {
            Node *a = nodes[input["contexts"][0].str()], *b = nodes[input["contexts"][1].str()];
            lua.environment(a);
            lua.environment(b);
            lua_rawgeti(lua.state, LUA_REGISTRYINDEX, lua.contexts[a].environment);
            lua_getfield(lua.state, -1, "Controls");
            lua_rawgeti(lua.state, LUA_REGISTRYINDEX, lua.contexts[b].environment);
            lua_getfield(lua.state, -1, "Controls");
            output["same_controls_table"] = lua_rawequal(lua.state, -1, -3) != 0;
            lua_settop(lua.state, 0);
            lua.control(lua.state, a);
            lua.control(lua.state, b);
            output["same_context_ptr"] = lua_rawequal(lua.state, -1, -2) != 0;
            lua_settop(lua.state, 0);
        }
        return output;
    }
};
static J evaluateVector(Vfs &v, const std::string &family, const J &in) {
    J extended;
    if (in["c2f_protocol"].boolean()) return c2fVector(v, family, in);
    if (in.has("case")) return c2eVector(v, family, in);
    if (in["c2d_protocol"].boolean()) return c2dVector(v, family, in);
    if (in["c3c_protocol"].boolean()) return c2cVector(v, family, in);
    if (c2bVector(v, family, in, extended)) return extended;
    Vec viewport = vec(in["viewport"]);
    double scale = in["scale"].num();
    UI ui(v, viewport.x, viewport.y, scale);
    for (size_t i = 0; i < in["fixture_styles"].a.size(); ++i) {
        Xml source = v.xml(in["fixture_styles"][i].str());
        for (size_t k = 0; k < source.children.size(); ++k) ui.styles[source.children[k].tag] = source.children[k];
    }
    VectorFixture fixture(ui, in, family);
    fixture.init();
    const J &ops = in["operations"];
    for (size_t i = 0; i < ops.a.size(); ++i)
        fixture.operation(ops[i]);
    J out = fixture.result();
    if (family == "C2-TEXT" && in.has("codepoint")) {
        Font &font = v.font(in["font"].str());
        const Glyph &g = font.glyph((unsigned)in["codepoint"].num());
        Vec p = vec(in["pen"]);
        out["advance"] = g.advance();
        out["baseline"] = font.baseline();
        out["ink_rect"] = Rect(p.x + g.a, p.y + font.baseline() - g.oy, g.w, g.h).json();
        out["draw_rect"] = Rect(p.x + g.a - font.spacing, p.y + font.baseline() - g.oy - font.spacing,
                                g.w + 2 * font.spacing, g.h + 2 * font.spacing)
                               .json();
        out["uv_rect"] =
            numbers((g.u - font.spacing) / double(font.w), (g.v - font.spacing) / double(font.h),
                    (g.w + 2 * font.spacing) / double(font.w), (g.h + 2 * font.spacing) / double(font.h));
    }
    if (family == "C2-TEXTURE") {
        Node *n = fixture.subject;
        if (in.has("logical_texture_size")) {
            Vec size = vec(in["logical_texture_size"]);
            ImageRegions r = imageRegions(n->size, size, n->textureOffset, n->stretch);
            out["source_extent"] = numbers(r.source.w, r.source.h);
            out["destination_extent"] = numbers(r.dest.w, r.dest.h);
            out["uv_rect"] =
                numbers(r.source.x / size.x, r.source.y / size.y, r.source.w / size.x, r.source.h / size.y);
        } else {
            std::map<std::string, ImageRegions> regions = nineRegions(n->grid, n->size, ui.screen);
            out["destination_regions"] = J::object();
            for (std::map<std::string, ImageRegions>::iterator i = regions.begin(); i != regions.end(); ++i)
                out["destination_regions"][i->first] = i->second.dest.json();
        }
    }
    if (family == "C2-SCALE") {
        if (in.has("physical_viewport")) {
            Vec p = vec(in["physical_viewport"]);
            double s = in["requested_scale"].num();
            out["logical_screen"] = numbers(ceil(p.x / s), ceil(p.y / s));
            out["projection_diagonal"] = numbers(2 * s / p.x, -2 * s / p.y);
        }
        if (in.has("physical_point"))
            out["logical_point"] = mousePoint(vec(in["physical_point"]), scale).json();
        if (in.has("rect")) {
            Rect r = rect(in["rect"]);
            out["rect_physical"] = numbers(r.x * scale, r.y * scale, r.w * scale, r.h * scale);
        }
        if (in.has("font")) {
            Font &f = v.font(in["font"].str());
            Texture &t = v.texture(f.textures.begin()->second);
            out["tier"] = "x" + J((int)ceil(scale)).dump();
            out["metric_extent"] = numbers(f.w, f.h);
            out["logical_page_extent"] = numbers(t.w, t.h);
            out["a_advance_logical"] = f.glyph('A').advance();
            out["a_advance_physical"] = f.glyph('A').advance() * scale;
        }
        if (in.has("logical_clip_min_max")) {
            Rect r = rect(in["logical_clip_min_max"]);
            Vec p = vec(in["physical_sample_position"]);
            out["survives_shader_clip"] =
                p.x / scale >= r.x && p.y / scale >= r.y && p.x / scale <= r.w && p.y / scale <= r.h;
        }
    }
    if (family == "C2-INPUT" && in.has("logical_point"))
        out["hit"] = hit(rect(in["rect"]), vec(in["logical_point"]), rect(in["clip_rect"]));
    require(ui.missing.a.empty(), "vector generated an unsupported behavior diagnostic");
    return out;
}
J runVectors(Vfs &vfs, const J &doc) {
    J profile = vfs.profile;
    J output = J::object();
    output["family"] = doc["family"];
    output["results"] = J::array();
    for (size_t i = 0; i < doc["vectors"].a.size(); ++i) {
        const J &vector = doc["vectors"][i];
        J row = J::object();
        row["id"] = vector["id"];
        try {
            vfs.profile = profile;
            vfs.refreshIncludes();
            row["actual"] = evaluateVector(vfs, doc["family"].str(), vector["input"]);
        } catch (const std::exception &e) {
            row["error"] = e.what();
        }
        output["results"].add(row);
    }
    return output;
}
} // namespace c3
