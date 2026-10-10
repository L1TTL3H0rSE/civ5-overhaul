use crate::{
    Result,
    assets::{Vfs, Xml, basename, num, text},
    lua::{Host, value},
    require,
    ui::{self, Node, Rect, Ui, V, constants, flag, pair},
};
use mlua::{Function, MultiValue, Table, Value};
use serde_json::{Value as J, json};
use std::{
    cell::{Cell, RefCell},
    collections::BTreeMap,
    rc::Rc,
};
fn array(v: &J) -> &[J] {
    v.as_array().map(Vec::as_slice).unwrap_or(&[])
}
fn v2(v: &J) -> Result<V> {
    require(array(v).len() == 2, "expected vector2")?;
    Ok([num(&v[0]), num(&v[1])])
}
fn rect(v: &J) -> Result<Rect> {
    require(array(v).len() == 4, "expected rect")?;
    Ok([num(&v[0]), num(&v[1]), num(&v[2]), num(&v[3])])
}
fn yes(v: &J) -> bool {
    v.as_bool().unwrap_or(false)
}
struct Fixture {
    host: Host,
    input: J,
    family: String,
    subject: Cell<usize>,
    nodes: RefCell<BTreeMap<String, usize>>,
    functions: RefCell<BTreeMap<String, Function>>,
    trace: RefCell<Vec<J>>,
    output: RefCell<J>,
}
impl Fixture {
    fn context(self: &Rc<Self>, name: &str, parent: Option<usize>) -> Result<usize> {
        let mut x = Xml {
            tag: "Context".into(),
            ..Default::default()
        };
        x.attr.insert("ID".into(), name.into());
        let n = self
            .host
            .state
            .borrow_mut()
            .ui
            .create(&x, parent, parent, name)?;
        self.host.state.borrow_mut().ui.nodes[n].initialized = true;
        self.nodes.borrow_mut().insert(name.into(), n);
        if self.subject.get() == usize::MAX {
            self.subject.set(n);
        }
        self.host.environment(n)?;
        Ok(n)
    }
    fn function(self: &Rc<Self>, name: &str) -> Result<Function> {
        if let Some(f) = self.functions.borrow().get(name) {
            return Ok(f.clone());
        }
        let weak = Rc::downgrade(self);
        let key = name.to_owned();
        let capture = text(&self.input["callback_fixture"]["name"]) == name;
        let mut function=self.host.lua.create_function(move|_,args:MultiValue|{let f=weak.upgrade().ok_or_else(||mlua::Error::runtime("fixture expired"))?;let mut row=json!({"callback":key,"args":args.iter().skip(usize::from(capture)).map(|v|f.host.as_json(v)).collect::<Vec<_>>()});if capture{row["captured_value"]=f.host.as_json(args.front().unwrap_or(&Value::Nil));}f.trace.borrow_mut().push(row);for op in array(&f.input["handler_actions"][&key]){f.operation(op).map_err(|e|mlua::Error::runtime(e.to_string()))?;}let result=f.input["input_handlers"].as_object().is_some_and(|o|o.values().any(|v|text(&v["name"])==key && yes(&v["return"])));Ok(result)})?;
        if capture {
            let env = self.host.environment(self.subject.get())?;
            env.set("VectorCaptureSink", function)?;
            function=self.host.lua.load(format!("local capture={}; local sink=VectorCaptureSink; return function(...) return sink(capture,...) end",self.input["callback_fixture"]["upvalue"])).set_environment(env).eval()?;
        }
        self.functions
            .borrow_mut()
            .insert(name.into(), function.clone());
        Ok(function)
    }
    fn index(&self, n: usize) {
        let node = self.host.state.borrow().ui.nodes[n].clone();
        if !node.id.is_empty() {
            self.nodes.borrow_mut().insert(node.id, n);
        }
        for c in node.children {
            self.index(c);
        }
    }
    fn init(self: &Rc<Self>) -> Result<()> {
        if let Some(xml) = self.input["xml"].as_str() {
            let x = Xml::parse(xml.as_bytes())?;
            if x.tag == "ColorAtlas" {
                let mut s = self.host.state.borrow_mut();
                if yes(&self.input["empty_registry"]) {
                    s.ui.colors.clear();
                    s.ui.palettes.clear();
                }
                s.ui.color_atlas(&x);
            } else {
                let n = self.host.state.borrow_mut().ui.create(&x, None, None, "")?;
                self.subject.set(n);
                self.index(n);
                if self.input.get("parent_size").is_some() {
                    let mut s = self.host.state.borrow_mut();
                    let mut p = Node::new("Container");
                    p.size = v2(&self.input["parent_size"])?;
                    p.rect = [0., 0., p.size[0], p.size[1]];
                    p.children.push(n);
                    let idx = s.ui.nodes.len();
                    s.ui.nodes.push(p);
                    s.ui.nodes[n].parent = Some(idx);
                    s.ui.root = Some(idx);
                    s.ui.layout(n);
                }
            }
        }
        if let Some(tree) = self.input["initialized_tree"].as_object() {
            let (name, children) = tree.iter().next().ok_or("tree empty")?;
            let p = self.context(name, None)?;
            for name in array(children) {
                self.context(text(name), Some(p))?;
            }
        }
        if self.input.get("contexts").is_some() {
            if self.host.state.borrow().ui.root.is_none() {
                self.host.state.borrow_mut().ui.create(
                    &Xml {
                        tag: "Container".into(),
                        ..Default::default()
                    },
                    None,
                    None,
                    "",
                )?;
            }
            let root = self.host.state.borrow().ui.root;
            for name in array(&self.input["contexts"]) {
                self.context(text(name), root)?;
            }
        }
        if self.subject.get() == usize::MAX
            && (self.input.get("context").is_some()
                || self.input.get("initialized_context").is_some())
        {
            let name = self
                .input
                .get("context")
                .unwrap_or(&self.input["initialized_context"]);
            self.context(text(name), None)?;
        }
        if let Some(name) = self.input["control"].as_str() {
            let mut x = Xml {
                tag: "GridButton".into(),
                ..Default::default()
            };
            x.attr.insert("ID".into(), name.into());
            let n = self.host.state.borrow_mut().ui.create(&x, None, None, "")?;
            let r = rect(&self.input["rect"])?;
            {
                let mut s = self.host.state.borrow_mut();
                let node = &mut s.ui.nodes[n];
                node.size = [r[2], r[3]];
                node.offset = [r[0], r[1]];
                node.voids = [
                    num(&self.input["void1"]) as i32,
                    num(&self.input["void2"]) as i32,
                ];
                node.initialized = true;
                s.ui.layout(n);
            }
            self.subject.set(n);
            self.nodes.borrow_mut().insert(name.into(), n);
            self.host.environment(n)?;
        }
        if self.subject.get() == usize::MAX {
            self.context("VectorContext", None)?;
        }
        if self.input.get("initial_hidden").is_some() {
            self.host.state.borrow_mut().ui.nodes[self.subject.get()].hidden =
                yes(&self.input["initial_hidden"]);
        }
        let nodes = self.nodes.borrow().clone();
        for (name, n) in nodes {
            if self.input["hidden"].get(&name).is_some() {
                self.host.state.borrow_mut().ui.nodes[n].hidden = yes(&self.input["hidden"][&name]);
            }
            if yes(&self.input["all_initialized_hidden"]) {
                self.host.state.borrow_mut().ui.nodes[n].hidden = true;
            }
            if yes(&self.input["trace_show_hide"]) {
                let f = self.function(&name)?;
                self.host.state.borrow_mut().ui.nodes[n]
                    .handlers
                    .insert("show".into(), f);
            }
            for (src, slot) in [
                ("handlers", "show"),
                ("shutdown_handlers", "shutdown"),
                ("update_handlers", "update"),
            ] {
                if let Some(key) = self.input[src][&name].as_str() {
                    let f = self.function(key)?;
                    self.host.state.borrow_mut().ui.nodes[n]
                        .handlers
                        .insert(slot.into(), f);
                }
            }
            if let Some(key) = self.input["input_handlers"][&name]["name"].as_str() {
                let f = self.function(key)?;
                self.host.state.borrow_mut().ui.nodes[n]
                    .handlers
                    .insert("input".into(), f);
            }
        }
        if self.input.get("paired_lua_actions").is_some() {
            self.host.state.borrow_mut().ui.nodes[self.subject.get()].initialized = false;
            for op in array(&self.input["paired_lua_actions"]) {
                self.operation(op)?;
            }
        }
        if let Some(paths) = self.input["include_file_list"].as_array() {
            self.host.state.borrow_mut().ui.vfs.includes =
                paths.iter().map(|p| text(p).into()).collect();
            self.output.borrow_mut()["executed_paths"] = json!([]);
            let env = self.host.environment(self.subject.get())?;
            env.set("VectorIncludes", self.host.lua.create_table()?)?;
            for p in paths {
                let path = text(p);
                self.host.state.borrow_mut().fixtures.insert(
                    path.into(),
                    format!("VectorIncludes[#VectorIncludes+1]={}", json!(path)),
                );
            }
        }
        Ok(())
    }
    fn target(&self, op: &J) -> Result<usize> {
        let key = text(&op["target"]);
        if key.is_empty() {
            Ok(self.subject.get())
        } else {
            self.nodes
                .borrow()
                .get(key)
                .copied()
                .ok_or_else(|| format!("vector target missing {key}").into())
        }
    }
    fn operation(self: &Rc<Self>, op: &J) -> Result<()> {
        let call = text(&op["call"]);
        let a = &op["args"];
        let n = self.target(op)?;
        match call {
            "SetOffsetVal"|"SetSizeVal"=>{let mut s=self.host.state.borrow_mut();let v=v2(a)?;if call=="SetOffsetVal"{s.ui.nodes[n].offset=v.map(f64::floor);}else{s.ui.nodes[n].size=v;}s.ui.layout(n);},
            "SetText"=>self.host.state.borrow_mut().ui.set_text(n,text(&a[0]),false)?,"CalculateSize"=>self.host.state.borrow_mut().ui.calculate(n)?,"ReprocessAnchoring"=>self.host.state.borrow_mut().ui.layout(n),"SetAlpha"=>self.host.state.borrow_mut().ui.nodes[n].alpha=num(&a[0]),"SetHide"=>self.host.set_hide(n,yes(&a[0]))?,
            "SetShowHideHandler"|"SetUpdate"=>{let f=self.function(text(&a[0]))?;self.host.state.borrow_mut().ui.nodes[n].handlers.insert(if call=="SetUpdate"{"update"}else{"show"}.into(),f);},"ClearUpdate"=>{self.host.state.borrow_mut().ui.nodes[n].handlers.remove("update");},"RegisterCallback"=>{let f=self.function(text(&a[1]))?;self.host.state.borrow_mut().ui.nodes[n].callbacks.insert(num(&a[0]) as i32,f);},
            "initialize"=>self.host.initialize(n)?,"destroy"=>self.host.destroy(n),"tick"=>self.host.tick(n,num(&a[0])),"message"=>self.output.borrow_mut()["consumed"]=json!(self.host.input(n,num(&a[0]) as i32,num(&a[1]) as i32,num(&a[2]) as i32)),
            "mouse_move"|"left_down"|"left_up"=>{let (root,screen)={let s=self.host.state.borrow();(s.ui.root.ok_or("root missing")?,s.ui.screen)};self.host.mouse(root,match call{"mouse_move"=>512,"left_down"=>513,_=>514},v2(a)?,[0.,0.,screen[0],screen[1]]);},
            "UIManager.QueuePopup"=>{let n=*self.nodes.borrow().get(text(&a[0])).ok_or("popup missing")?;self.host.queue(n,num(&a[1]) as u32)?;},"UIManager.DequeuePopup"=>{let n=self.nodes.borrow().get(text(&a[0])).copied();self.host.dequeue(n)?;},
            "mark"=>self.trace.borrow_mut().push(json!({"mark":a[0]})),"LookUpControl"=>{let s=self.host.state.borrow();self.output.borrow_mut()["return"]=s.ui.lookup(n,text(&a[0])).map_or(J::Null,|i|json!(s.ui.nodes[i].id));},
            "mounted_lookup_key"=>self.output.borrow_mut()["lookup_key"]=json!(basename(text(&a[0]))),"read_constants"=>{let all=constants();let mut values=json!({});for key in array(&a[1]){let k=text(key);values[k]=all[text(&a[0])].get(k).ok_or("constant missing")?.clone();}self.output.borrow_mut()["constants"]=values.clone();self.output.borrow_mut()["values"]=values;},
            "read_named_color"=>self.output.borrow_mut()["rgba"]=json!(self.host.state.borrow().ui.color(text(&a[0]))),"read_palette"=>{let s=self.host.state.borrow();let p=s.ui.palettes.get(text(&a[0])).ok_or("palette missing")?;let mut out=json!({});for (i,c) in p.iter().enumerate(){out[format!("Color{i}")]=json!(c);}self.output.borrow_mut()["palette"]=out;},
            "Locale.ConvertTextKey"|"Locale.Lookup"=>match self.host.state.borrow().ui.locale.lookup(text(&a[0]),&array(a)[1..]){Ok(v)=>{self.output.borrow_mut()["return"]=json!(v);self.output.borrow_mut()["return_type"]=json!("string");},Err(e)=>if e.to_string()=="Lua argument error"{self.output.borrow_mut()["error_class"]=json!("Lua argument error");}else{return Err(e);}},
            "Locale.HasTextKey"=>{self.output.borrow_mut()["return"]=json!(self.host.state.borrow().ui.locale.rows.contains_key(text(&a[0])));self.output.borrow_mut()["return_type"]=json!("boolean");},
            "include"=>{let result=self.host.include(n,text(&a[0]),yes(&a[1]))?;self.output.borrow_mut()["return"]=json!(result);let paths=self.host.environment(n)?.get::<Table>("VectorIncludes")?.sequence_values::<String>().collect::<mlua::Result<Vec<_>>>()?;self.output.borrow_mut()["executed_paths"]=json!(paths);},
            "dispatch_pending_event"=>self.host.pump(),"assign_global"=>self.host.environment(n)?.set(text(&a[0]),value(&self.host.lua,&a[1])?)?,"read_global"=>{let v=self.host.environment(n)?.get::<Value>(text(&a[0]))?;self.output.borrow_mut()["return"]=self.host.as_json(&v);},
            "getmetatable"|"type"=>{let v=self.host.eval(n,&format!("return {call}({})",text(&a[0])))?;let mut out=self.output.borrow_mut();if out.get("returns").is_none(){out["returns"]=json!([]);}out["returns"].as_array_mut().unwrap().push(v);},
            "collectgarbage"=>self.host.lua.gc_collect()?,"release_local_reference"=>{self.functions.borrow_mut().remove(text(&a[0]));},
            "DisplayDLCButtons"=>return Err("unchanged MainMenu startup blocked by UNKNOWN external providers; promotion function NOT RUN".into()),
            _ if call.starts_with("Events.")=>{let method=call.rsplit('.').next().unwrap();let statement=if method=="Add"||method=="Remove"{let f=self.function(text(&a[0]))?;self.host.environment(self.subject.get())?.set("VectorHandler",f)?;format!("{call}(VectorHandler)")}else{format!("{call}({})",array(a).iter().map(J::to_string).collect::<Vec<_>>().join(","))};self.host.eval(self.subject.get(),&(statement+";return nil"))?;},
            _=>return Err(format!("unsupported vector stimulus {call}").into())
        }
        Ok(())
    }
    fn result(&self) -> Result<J> {
        let s = self.host.state.borrow();
        let ui = &s.ui;
        let n = &ui.nodes[self.subject.get()];
        let mut o = self.output.borrow().clone();
        o["trace"] = json!(*self.trace.borrow());
        o["pending_event_count"] = json!(s.pending.len());
        o["queue"] = json!(
            ui.popups
                .iter()
                .map(|p| &ui.nodes[p.0].id)
                .collect::<Vec<_>>()
        );
        if self.family == "C2-LIFETIME" && self.input.get("initialized_tree").is_some() {
            o["hidden"] = json!({});
            o["effectively_visible"] = json!({});
            for (k, i) in self.nodes.borrow().iter() {
                o["hidden"][k] = json!(ui.nodes[*i].hidden);
                o["effectively_visible"][k] = json!(ui.visible(*i));
            }
        } else {
            o["hidden"] = json!(n.hidden);
        }
        o["rect"] = json!(n.rect);
        o["size"] = json!(n.size);
        o["offset"] = json!(n.offset);
        o["disabled"] = json!(n.disabled);
        o["branch_alpha"] = json!(n.alpha);
        if o.get("rgba").is_none() {
            o["rgba"] = json!(n.color);
        }
        o["texture"] = if n.texture.is_empty() {
            J::Null
        } else {
            json!(n.texture)
        };
        o["texture_offset"] = json!(n.texture_offset);
        o["padding"] = if n.kind == "Stack" {
            json!(n.padding)
        } else {
            json!(pair(
                n.xml.attr.get("Padding").map_or("0,0", String::as_str),
                ui.screen
            )?)
        };
        o["auto_size"] = json!(flag(n.xml.get("AutoSize")));
        o["no_state_change"] = json!(n.no_state_change);
        o["growth"] = json!(n.growth);
        o["wrap_width"] = json!(if n.kind == "Stack" {
            n.xml.n("WrapWidth", 0.)
        } else {
            n.wrap
        });
        o["void1"] = json!(n.voids[0]);
        o["void2"] = json!(n.voids[1]);
        o["needs_mouse_over"] = json!(n.needs_mouse);
        o["defer_load"] = json!(n.defer);
        for (attr, key, default) in [
            ("AlphaStart", "alpha_start", 0.),
            ("AlphaEnd", "alpha_end", 1.),
            ("Speed", "speed", 1.),
            ("Pause", "pause", 0.),
            ("EndPause", "end_pause", 0.),
        ] {
            o[key] = json!(n.xml.n(attr, default));
        }
        o["stopped"] = json!(flag(n.xml.get("Stopped")));
        let label = n.controls.get("T").map_or(n, |i| &ui.nodes[*i]);
        o["label_font"] = json!(label.font);
        o["label_font_style"] = json!(label.font_style);
        o["truncate_width"] = json!(label.truncate);
        o["leading_offset"] = json!(label.leading);
        if n.controls.contains_key("T") {
            o["wrap_width"] = json!(label.wrap);
        }
        o["label_palette"] = json!({});
        for (i, c) in label.palette.iter().enumerate() {
            o["label_palette"][format!("Color{i}")] = json!(c);
        }
        let leaf = if n.children.len() == 1 && !n.context() {
            n.children[0]
        } else {
            self.subject.get()
        };
        o["effective_alpha_before_blend"] = json!(ui.nodes[leaf].color[3] * ui.opacity(leaf));
        o["child_positions"] = json!({});
        for c in &n.children {
            let c = &ui.nodes[*c];
            if c.flow() {
                o["child_positions"][&c.id] = json!([c.rect[0] - n.rect[0], c.rect[1] - n.rect[1]]);
            }
        }
        fn ids(ui: &Ui, i: usize, all: &mut Vec<String>, drawn: &mut Vec<String>) {
            let n = &ui.nodes[i];
            if !n.id.is_empty() {
                all.push(n.id.clone());
                if ui.visible(i) {
                    drawn.push(n.id.clone());
                }
            }
            for c in &n.children {
                ids(ui, *c, all, drawn);
            }
        }
        let (mut all, mut drawn) = (vec![], vec![]);
        ids(ui, self.subject.get(), &mut all, &mut drawn);
        o["control_ids"] = json!(all);
        o["drawn_ids"] = json!(drawn);
        o["extra_group_rectangle"] = json!(false);
        if n.assigned {
            o["text"] = json!(n.text);
            o["baseline"] = json!(n.run.baseline);
            o["glyph_codepoints"] = json!(n.run.glyphs.iter().map(|g| g.0.ch).collect::<Vec<_>>());
        }
        drop(s);
        if self.family == "C2-ENV" && self.input.get("contexts").is_some() {
            let nodes = self.nodes.borrow();
            let a = nodes[text(&self.input["contexts"][0])];
            let b = nodes[text(&self.input["contexts"][1])];
            let ea = self.host.environment(a)?;
            let eb = self.host.environment(b)?;
            o["same_controls_table"] =
                json!(ea.get::<Table>("Controls")? == eb.get::<Table>("Controls")?);
            o["same_context_ptr"] =
                json!(self.host.control(Some(a))? == self.host.control(Some(b))?);
        }
        Ok(o)
    }
}
fn evaluate(install: &str, mods: &str, family: &str, input: &J) -> Result<J> {
    let viewport = v2(&input["viewport"])?;
    let scale = num(&input["scale"]);
    let host = Host::new(Ui::new(Vfs::new(install, mods)?, viewport, scale, true)?)?;
    let f = Rc::new(Fixture {
        host,
        input: input.clone(),
        family: family.into(),
        subject: Cell::new(usize::MAX),
        nodes: RefCell::new(BTreeMap::new()),
        functions: RefCell::new(BTreeMap::new()),
        trace: RefCell::new(vec![]),
        output: RefCell::new(json!({})),
    });
    f.init()?;
    for op in array(&input["operations"]) {
        f.operation(op)?;
    }
    let mut o = f.result()?;
    let mut s = f.host.state.borrow_mut();
    let ui = &mut s.ui;
    if family == "C2-TEXT" && input.get("codepoint").is_some() {
        let font = ui.vfs.font(text(&input["font"]))?;
        let g = font.glyph(num(&input["codepoint"]) as u32)?;
        let p = v2(&input["pen"])?;
        o["advance"] = json!(g.advance());
        o["baseline"] = json!(font.baseline());
        o["ink_rect"] = json!([
            p[0] + g.a as f64,
            p[1] + (font.baseline() - g.oy) as f64,
            g.w as f64,
            g.h as f64
        ]);
        o["draw_rect"] = json!([
            p[0] + (g.a - font.spacing) as f64,
            p[1] + (font.baseline() - g.oy - font.spacing) as f64,
            (g.w + 2 * font.spacing) as f64,
            (g.h + 2 * font.spacing) as f64
        ]);
        o["uv_rect"] = json!([
            (g.u - font.spacing) as f64 / font.w as f64,
            (g.v - font.spacing) as f64 / font.h as f64,
            (g.w + 2 * font.spacing) as f64 / font.w as f64,
            (g.h + 2 * font.spacing) as f64 / font.h as f64
        ]);
    }
    if family == "C2-TEXTURE" {
        let n = &ui.nodes[f.subject.get()];
        if input.get("logical_texture_size").is_some() {
            let size = v2(&input["logical_texture_size"])?;
            let (src, dest) = ui::image_regions(n.size, size, n.texture_offset, &n.stretch)?;
            o["source_extent"] = json!([src[2], src[3]]);
            o["destination_extent"] = json!([dest[2], dest[3]]);
            o["uv_rect"] = json!([
                src[0] / size[0],
                src[1] / size[1],
                src[2] / size[0],
                src[3] / size[1]
            ]);
        } else {
            o["destination_regions"] = json!({});
            for (k, (_, dest)) in ui::nine_regions(&n.grid, n.size, ui.screen, 0)? {
                o["destination_regions"][k] = json!(dest);
            }
        }
    }
    if family == "C2-SCALE" {
        if input.get("physical_viewport").is_some() {
            let p = v2(&input["physical_viewport"])?;
            let scale = num(&input["requested_scale"]);
            o["logical_screen"] = json!(p.map(|x| (x / scale).ceil()));
            o["projection_diagonal"] = json!([2. * scale / p[0], -2. * scale / p[1]]);
        }
        if input.get("physical_point").is_some() {
            o["logical_point"] = json!(ui::mouse_point(v2(&input["physical_point"])?, scale));
        }
        if input.get("rect").is_some() {
            o["rect_physical"] = json!(rect(&input["rect"])?.map(|x| x * scale));
        }
        if input.get("font").is_some() {
            let font = ui.vfs.font(text(&input["font"]))?;
            let tx = ui
                .vfs
                .texture(font.textures.values().next().ok_or("font textures")?)?;
            o["tier"] = json!(format!("x{}", scale.ceil()));
            o["metric_extent"] = json!([font.w, font.h]);
            o["logical_page_extent"] = json!([tx.w, tx.h]);
            o["a_advance_logical"] = json!(font.glyph(65)?.advance());
            o["a_advance_physical"] = json!(font.glyph(65)?.advance() as f64 * scale);
        }
        if input.get("logical_clip_min_max").is_some() {
            let r = rect(&input["logical_clip_min_max"])?;
            let p = v2(&input["physical_sample_position"])?;
            o["survives_shader_clip"] = json!(
                p[0] / scale >= r[0]
                    && p[1] / scale >= r[1]
                    && p[0] / scale <= r[2]
                    && p[1] / scale <= r[3]
            );
        }
    }
    if family == "C2-INPUT" && input.get("logical_point").is_some() {
        o["hit"] = json!(ui::hit(
            rect(&input["rect"])?,
            v2(&input["logical_point"])?,
            rect(&input["clip_rect"])?
        ));
    }
    require(
        ui.missing.is_empty(),
        "vector generated unsupported behavior diagnostic",
    )?;
    Ok(o)
}
pub fn run(install: &str, mods: &str, doc: &J) -> J {
    let family = text(&doc["family"]);
    let mut rows = vec![];
    for vector in array(&doc["vectors"]) {
        rows.push(match evaluate(install, mods, family, &vector["input"]) {
            Ok(actual) => json!({"id":vector["id"],"actual":actual}),
            Err(e) => json!({"id":vector["id"],"error":e.to_string()}),
        });
    }
    json!({"family":family,"results":rows})
}
