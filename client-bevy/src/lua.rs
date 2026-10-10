use crate::{
    Result,
    assets::{Xml, hash, text},
    require,
    ui::{Rect, Ui, V, constants, hit, intersect},
};
use mlua::{
    AnyUserData, Function, Lua, MetaMethod, MultiValue, Table, Thread, UserData, UserDataMethods,
    Value,
};
use serde_json::{Value as J, json};
use std::{
    cell::RefCell,
    collections::BTreeMap,
    rc::{Rc, Weak},
};

pub struct State {
    pub ui: Ui,
    pub envs: BTreeMap<usize, (Table, Thread)>,
    pub handles: BTreeMap<usize, AnyUserData>,
    pub manager: Option<Table>,
    pub subscribers: BTreeMap<String, Vec<(usize, Function)>>,
    pub pending: Vec<(String, Vec<J>)>,
    pub calls: Vec<J>,
    pub executed: Vec<J>,
    pub close: bool,
    pub fixtures: BTreeMap<String, String>,
}
#[derive(Clone)]
pub struct Host {
    pub lua: Lua,
    pub state: Rc<RefCell<State>>,
}
#[derive(Clone)]
struct Handle(usize);
impl UserData for Handle {
    fn add_methods<M: UserDataMethods<Self>>(methods: &mut M) {
        methods.add_meta_method(MetaMethod::Index, |lua, this, key: String| {
            Host::from_lua(lua)?.function(this.0, format!("Control.{key}"))
        });
    }
}
fn err(e: impl std::fmt::Display) -> mlua::Error {
    mlua::Error::runtime(e.to_string())
}
pub fn value(lua: &Lua, j: &J) -> mlua::Result<Value> {
    Ok(match j {
        J::Null => Value::Nil,
        J::Bool(b) => Value::Boolean(*b),
        J::Number(n) => Value::Number(n.as_f64().ok_or_else(|| err("number range"))?),
        J::String(s) => Value::String(lua.create_string(s)?),
        J::Array(a) => {
            let t = lua.create_table()?;
            for (i, v) in a.iter().enumerate() {
                t.set(i + 1, value(lua, v)?)?;
            }
            Value::Table(t)
        }
        J::Object(o) => {
            let t = lua.create_table()?;
            for (k, v) in o {
                t.set(k.as_str(), value(lua, v)?)?;
            }
            Value::Table(t)
        }
    })
}
pub fn json_value(v: &Value) -> J {
    match v {
        Value::Nil => J::Null,
        Value::Boolean(b) => json!(b),
        Value::Integer(n) => json!(n),
        Value::Number(n) => json!(n),
        Value::String(s) => json!(s.to_string_lossy()),
        Value::UserData(u) => u
            .borrow::<Handle>()
            .map(|h| json!({"control_index":h.0}))
            .unwrap_or(json!({"unsupported_lua_type":"userdata"})),
        _ => json!({"unsupported_lua_type":v.type_name()}),
    }
}
impl Host {
    pub fn self_test() -> Result<()> {
        let host = Self::new(Ui::new(
            crate::assets::Vfs::new("", "")?,
            [100., 100.],
            1.,
            false,
        )?)?;
        let root = host.state.borrow_mut().ui.create(
            &Xml::parse(b"<Context ID='test'/>")?,
            None,
            None,
            "test",
        )?;
        let env = host.environment(root)?;
        let failed = b"calls=0; local function called() calls=calls+1 end; ContextPtr:SetShowHideHandler(called); ContextPtr:SetUpdate(called); ContextPtr:SetShutdown(called); error('BV1 lifecycle rejection fixture')";
        require(
            !host.initialize_chunk(root, failed, "BV1 synthetic lifecycle fixture"),
            "Lua error must fail initialization",
        )?;
        host.initialize(root)?;
        host.initialize(root)?;
        host.tick(root, 0.5);
        require(
            host.state.borrow().executed.len() == 1
                && !host.state.borrow().ui.nodes[root].initialized,
            "failed context cannot initialize or retry",
        )?;
        // A failed pcall must leave this Lua 5.1 coroutine reusable.
        require(
            host.eval(root, "return 7")?.as_f64() == Some(7.0),
            "Lua thread reuse after failure",
        )?;
        host.destroy(root);
        require(
            env.get::<i32>("calls")? == 0
                && host.state.borrow().envs.is_empty()
                && host.state.borrow().ui.nodes[root].handlers.is_empty(),
            "failed lifecycle callbacks skipped and references released",
        )
    }
    pub fn new(ui: Ui) -> Result<Self> {
        let lua = unsafe { Lua::unsafe_new() };
        let state = Rc::new(RefCell::new(State {
            ui,
            envs: BTreeMap::new(),
            handles: BTreeMap::new(),
            manager: None,
            subscribers: BTreeMap::new(),
            pending: vec![],
            calls: vec![],
            executed: vec![],
            close: false,
            fixtures: BTreeMap::new(),
        }));
        lua.set_app_data(Rc::downgrade(&state));
        Ok(Self { lua, state })
    }
    fn from_lua(lua: &Lua) -> mlua::Result<Self> {
        let weak = lua
            .app_data_ref::<Weak<RefCell<State>>>()
            .ok_or_else(|| err("UI host gone"))?;
        Ok(Self {
            lua: lua.clone(),
            state: weak.upgrade().ok_or_else(|| err("UI host gone"))?,
        })
    }
    pub fn control(&self, n: Option<usize>) -> mlua::Result<Value> {
        let Some(n) = n else { return Ok(Value::Nil) };
        if let Some(h) = self.state.borrow().handles.get(&n) {
            return Ok(Value::UserData(h.clone()));
        }
        let h = self.lua.create_userdata(Handle(n))?;
        self.state.borrow_mut().handles.insert(n, h.clone());
        Ok(Value::UserData(h))
    }
    fn issue(&self, name: &str, message: &str, n: usize) {
        self.state.borrow_mut().ui.issue(name, message, Some(n));
    }
    fn function(&self, n: usize, name: String) -> mlua::Result<Function> {
        self.lua.create_function(move |lua, a: MultiValue| {
            let h = Self::from_lua(lua)?;
            match h.dispatch(n, &name, a) {
                Ok(v) => Ok(v),
                Err(e) => {
                    // Lua argument errors propagate as errors, not UNKNOWN API diagnostics.
                    if e.downcast_ref::<mlua::Error>().is_none() {
                        h.issue(&name, &e.to_string(), n);
                    }
                    Err(err(e))
                }
            }
        })
    }
    pub fn environment(&self, n: usize) -> Result<Table> {
        if let Some((env, _)) = self.state.borrow().envs.get(&n) {
            return Ok(env.clone());
        }
        let env = self.lua.create_table()?;
        let globals = self.lua.globals();
        for k in [
            "assert",
            "collectgarbage",
            "error",
            "getmetatable",
            "ipairs",
            "loadstring",
            "next",
            "pairs",
            "pcall",
            "print",
            "select",
            "setmetatable",
            "tonumber",
            "tostring",
            "type",
            "unpack",
            "_VERSION",
            "xpcall",
        ] {
            env.set(k, globals.get::<Value>(k)?)?;
        }
        // stdout is reserved for the vectors JSON protocol.
        env.set(
            "print",
            self.lua.create_function(|_, a: MultiValue| {
                eprintln!("Lua: {:?}", a);
                Ok(())
            })?,
        )?;
        for name in ["coroutine", "string", "table", "math", "os"] {
            let proxy = self.lua.create_table()?;
            let meta = self.lua.create_table()?;
            let source: Table = globals.get(name)?;
            let source = if name == "os" {
                let t = self.lua.create_table()?;
                for k in ["clock", "date", "difftime", "time", "tmpname"] {
                    t.set(k, source.get::<Value>(k)?)?;
                }
                t
            } else {
                source
            };
            meta.set("__index", source)?;
            meta.set(
                "__newindex",
                self.lua
                    .create_function(|_, _: MultiValue| -> mlua::Result<()> {
                        Err(err("read-only UI library"))
                    })?,
            )?;
            meta.set("__metatable", false)?;
            proxy.set_metatable(Some(meta))?;
            env.set(name, proxy)?;
        }
        env.set("ContextPtr", self.control(Some(n))?)?;
        let controls = self.lua.create_table()?;
        let bindings = self.state.borrow().ui.nodes[n].controls.clone();
        for (id, i) in bindings {
            controls.set(id, self.control(Some(i))?)?;
        }
        env.set("Controls", controls)?;
        for (k, v) in constants().as_object().unwrap() {
            env.set(k.as_str(), value(&self.lua, v)?)?;
        }
        for name in [
            "UIManager",
            "UI",
            "Locale",
            "PreGame",
            "Modding",
            "ContentManager",
            "Network",
            "Matchmaking",
            "Steam",
            "OptionsManager",
            "Game",
            "Players",
            "Map",
            "GameInfo",
            "GameInfoTypes",
            "DB",
            "GameDefines",
            "MapModData",
        ] {
            if name == "UIManager" {
                if let Some(t) = self.state.borrow().manager.clone() {
                    env.set(name, t)?;
                    continue;
                }
            }
            let table = self.lua.create_table()?;
            if matches!(name, "Game" | "Players" | "Map") {
                table.set("__absent_gamecore", true)?;
            }
            let meta = self.lua.create_table()?;
            meta.set(
                "__index",
                self.lua
                    .create_function(move |lua, (_, key): (Table, Value)| {
                        let h = Self::from_lua(lua)?;
                        let Value::String(key) = key else {
                            return Err(err("absent provider indexed by non-string"));
                        };
                        let full = format!("{name}.{}", key.to_str()?);
                        if !matches!(
                            full.as_str(),
                            "Locale.ConvertTextKey"
                                | "Locale.Lookup"
                                | "Locale.HasTextKey"
                                | "UIManager.GetScreenSizeVal"
                                | "UI.GetScreenSizeVal"
                                | "UIManager.QueuePopup"
                                | "UIManager.DequeuePopup"
                        ) {
                            let reason = if matches!(name, "Game" | "Players" | "Map") {
                                "ABSENT GAMECORE: M3 provider required"
                            } else {
                                "UNKNOWN provider member: contract has no default"
                            };
                            h.issue(&full, reason, n);
                            return Err(err(format!("UNKNOWN provider member {full}")));
                        }
                        h.function(n, full)
                    })?,
            )?;
            table.set_metatable(Some(meta))?;
            if name == "UIManager" {
                self.state.borrow_mut().manager = Some(table.clone());
            }
            env.set(name, table)?;
        }
        for prefix in ["Events", "LuaEvents", "GameEvents"] {
            let table = self.lua.create_table()?;
            let mt = self.lua.create_table()?;
            mt.set(
                "__index",
                self.lua
                    .create_function(move |lua, (table, key): (Table, String)| {
                        let h = Self::from_lua(lua)?;
                        let event = lua.create_table()?;
                        for method in ["Add", "Remove", "CallImmediate"] {
                            event
                                .set(method, h.function(n, format!("{prefix}.{key}.{method}"))?)?;
                        }
                        let meta = lua.create_table()?;
                        meta.set("__call", h.function(n, format!("{prefix}.{key}.__call"))?)?;
                        event.set_metatable(Some(meta))?;
                        table.raw_set(key, event.clone())?;
                        Ok(event)
                    })?,
            )?;
            table.set_metatable(Some(mt))?;
            env.set(prefix, table)?;
        }
        env.set("include", self.function(n, "include".into())?)?;
        env.set(
            "RefreshIncludeFileList",
            self.function(n, "RefreshIncludeFileList".into())?,
        )?;
        let thread = self
            .lua
            .create_thread(self.lua.load("return function() end").eval()?)?;
        // Lua 5.1 thread globals must match its context (including C loadstring).
        unsafe {
            self.lua
                .exec_raw::<()>((thread.clone(), env.clone()), |l| {
                    let t = mlua::ffi::lua_tothread(l, 1);
                    mlua::ffi::lua_pushvalue(l, 2);
                    mlua::ffi::lua_xmove(l, t, 1);
                    mlua::ffi::lua_replace(t, mlua::ffi::LUA_GLOBALSINDEX);
                    mlua::ffi::lua_settop(l, 0);
                })?;
        }
        self.state
            .borrow_mut()
            .envs
            .insert(n, (env.clone(), thread));
        Ok(env)
    }
    pub fn eval(&self, n: usize, source: &str) -> Result<J> {
        let env = self.environment(n)?;
        let f = self
            .lua
            .load(source)
            .set_name("BV1 synthetic test fixture")
            .set_environment(env)
            .into_function()?;
        Ok(json_value(
            &self
                .call_in_context(n, f, MultiValue::new())?
                .front()
                .cloned()
                .unwrap_or(Value::Nil),
        ))
    }
    fn call_in_context(&self, n: usize, f: Function, args: MultiValue) -> Result<MultiValue> {
        self.environment(n)?;
        let (env, thread) = self.state.borrow().envs[&n].clone();
        if thread == self.lua.current_thread() {
            return Ok(f.call(args)?);
        }
        // pcall leaves a finished reusable thread even when the chunk fails.
        let driver = self
            .lua
            .load("return function(f, ...) return pcall(f, ...) end")
            .set_environment(env)
            .eval::<Function>()?;
        thread.reset(driver)?;
        let mut args = args;
        args.push_front(Value::Function(f));
        let mut result: MultiValue = thread.resume(args)?;
        if !matches!(result.pop_front(), Some(Value::Boolean(true))) {
            let error = match result.front() {
                Some(Value::Error(e)) => e.to_string(),
                Some(Value::String(s)) => s.to_string_lossy(),
                other => format!("Lua error: {other:?}"),
            };
            return Err(error.into());
        }
        Ok(result)
    }
    pub fn execute(&self, n: usize, bytes: &[u8], path: &str) -> bool {
        let result = (|| -> Result<()> {
            let env = self.environment(n)?;
            let f = self
                .lua
                .load(bytes)
                .set_name(format!("@{path}"))
                .set_environment(env)
                .into_function()?;
            self.call_in_context(n, f, MultiValue::new())?;
            Ok(())
        })();
        if let Err(e) = result {
            self.issue("Lua.execute", &format!("{path}: {e}"), n);
            false
        } else {
            true
        }
    }
    pub fn invoke(&self, n: usize, f: Function, args: &[J]) -> J {
        let owner = {
            let s = self.state.borrow();
            if s.ui.nodes[n].context() {
                n
            } else {
                s.ui.nodes[n].owner.unwrap_or(n)
            }
        };
        let result = (|| -> Result<J> {
            let mut values = MultiValue::new();
            for a in args {
                values.push_back(if a.get("control").is_some() {
                    self.control(Some(n))?
                } else {
                    value(&self.lua, a)?
                });
            }
            let result = self.call_in_context(owner, f, values)?;
            Ok(json_value(&result.front().cloned().unwrap_or(Value::Nil)))
        })();
        match result {
            Ok(v) => v,
            Err(e) => {
                self.issue("Lua.callback", &e.to_string(), n);
                J::Null
            }
        }
    }
    pub fn initialize(&self, n: usize) -> Result<()> {
        let node = self.state.borrow().ui.nodes[n].clone();
        if node.defer || node.initialized || node.lua_failed {
            return Ok(());
        }
        for c in &node.children {
            self.initialize(*c)?;
        }
        self.state.borrow_mut().ui.nodes[n].initialized = true;
        if node.context() {
            self.environment(n)?;
            if !node.lua_source.is_empty() {
                let bytes = self.state.borrow_mut().ui.vfs.read(&node.lua_source)?;
                let completed = self.initialize_chunk(n, &bytes, &node.lua_source);
                if !completed {
                    return Ok(());
                }
            }
            let handler = self.state.borrow().ui.nodes[n]
                .handlers
                .get("show")
                .cloned();
            if let Some(f) = handler {
                let hidden = self.state.borrow().ui.nodes[n].hidden;
                self.invoke(n, f, &[json!(hidden), json!(true)]);
            }
        }
        Ok(())
    }
    fn initialize_chunk(&self, n: usize, bytes: &[u8], path: &str) -> bool {
        let completed = self.execute(n, bytes, path);
        let mut s = self.state.borrow_mut();
        let instance = s.ui.nodes[n].instance.clone();
        s.executed.push(
            json!({"context":instance,"path":path,"sha256":hash(bytes),"completed":completed}),
        );
        s.ui.nodes[n].lua_failed = !completed;
        s.ui.nodes[n].initialized = completed;
        completed
    }
    pub fn set_hide(&self, n: usize, hide: bool) -> Result<()> {
        require(
            self.state.borrow().ui.nodes[n].alive,
            "SetHide destroyed/missing control",
        )?;
        self.state.borrow_mut().ui.nodes[n].hidden = hide;
        if self.state.borrow().ui.nodes[n].defer && !hide {
            {
                let mut s = self.state.borrow_mut();
                s.ui.nodes[n].defer = false;
                let instance = s.ui.nodes[n].instance.clone();
                let record =
                    s.ui.vfs
                        .context(&instance)
                        .ok_or("deferred context absent from manifest")?;
                let x = s.ui.vfs.xml(text(&record["xml"]))?;
                s.ui.apply(n, &x)?;
                s.ui.append(n, &x.children, false)?;
                if record["paired_lua_candidates"]
                    .as_array()
                    .is_some_and(|a| a.len() == 1)
                {
                    s.ui.nodes[n].lua_source = text(&record["paired_lua_candidates"][0]).into();
                }
            }
            self.initialize(n)?;
        } else {
            let node = self.state.borrow().ui.nodes[n].clone();
            if node.initialized {
                if let Some(f) = node.handlers.get("show") {
                    self.invoke(n, f.clone(), &[json!(hide)]);
                }
            }
        }
        Ok(())
    }
    pub fn destroy(&self, n: usize) {
        let node = self.state.borrow().ui.nodes[n].clone();
        if !node.alive {
            return;
        }
        if !node.lua_failed {
            if let Some(f) = node.handlers.get("shutdown") {
                self.invoke(n, f.clone(), &[]);
            }
        }
        for c in node.children {
            self.destroy(c);
        }
        let mut s = self.state.borrow_mut();
        s.ui.nodes[n].handlers.clear();
        s.ui.nodes[n].callbacks.clear();
        s.ui.nodes[n].alive = false;
        for v in s.subscribers.values_mut() {
            v.retain(|(id, _)| *id != n);
        }
        s.envs.remove(&n);
        s.handles.remove(&n);
    }
    pub fn queue(&self, n: usize, mut p: u32) -> Result<()> {
        let previous;
        let new_head;
        {
            let mut s = self.state.borrow_mut();
            let q = &mut s.ui.popups;
            if p == 10000 {
                p = 0;
            } else if p == 9999 {
                p = q.first().map_or(0, |x| x.1);
            }
            let old = q.iter().position(|x| x.0 == n);
            if let Some(old) = old {
                if p < q[old].1 {
                    return Ok(());
                }
            }
            previous = q.first().map(|x| x.0);
            new_head = q.iter().take_while(|x| x.1 > p).count() == 0;
        }
        if new_head {
            if let Some(prev) = previous {
                self.state.borrow_mut().ui.nodes[prev].popup_active = false;
                self.set_hide(prev, true)?;
            }
        }
        {
            let mut s = self.state.borrow_mut();
            s.ui.popups.retain(|x| x.0 != n);
            let pos = s.ui.popups.iter().take_while(|x| x.1 > p).count();
            s.ui.popups.insert(pos, (n, p));
        }
        if new_head {
            self.state.borrow_mut().ui.nodes[n].popup_active = true;
            self.set_hide(n, false)?;
        }
        Ok(())
    }
    pub fn dequeue(&self, n: Option<usize>) -> Result<()> {
        let Some(n) = n else { return Ok(()) };
        let index = self.state.borrow().ui.popups.iter().position(|p| p.0 == n);
        if let Some(i) = index {
            self.state.borrow_mut().ui.nodes[n].popup_active = false;
            self.set_hide(n, true)?;
            self.state.borrow_mut().ui.popups.remove(i);
            if i == 0 {
                let head = self.state.borrow().ui.popups.first().map(|p| p.0);
                if let Some(head) = head {
                    self.state.borrow_mut().ui.nodes[head].popup_active = true;
                    self.set_hide(head, false)?;
                }
            }
        }
        Ok(())
    }
    pub fn tick(&self, n: usize, delta: f64) {
        if !self.state.borrow().ui.visible(n) {
            return;
        }
        let node = self.state.borrow().ui.nodes[n].clone();
        if !node.lua_failed {
            if let Some(f) = node.handlers.get("update") {
                self.invoke(n, f.clone(), &[json!(delta)]);
            }
        }
        for c in node.children {
            if !self.state.borrow().ui.nodes[c].popup_active {
                self.tick(c, delta);
            }
        }
        let head = {
            let s = self.state.borrow();
            if Some(n) == s.ui.root {
                s.ui.popups.first().map(|p| p.0)
            } else {
                None
            }
        };
        if let Some(head) = head {
            if head != n {
                self.tick(head, delta);
            }
        }
    }
    pub fn input(&self, n: usize, msg: i32, wp: i32, lp: i32) -> bool {
        if !self.state.borrow().ui.visible(n) {
            return false;
        }
        let node = self.state.borrow().ui.nodes[n].clone();
        for c in node.children.into_iter().rev() {
            if self.input(c, msg, wp, lp) {
                return true;
            }
        }
        if node.consume {
            return true;
        }
        node.handlers.get("input").is_some_and(|f| {
            self.invoke(n, f.clone(), &[json!(msg), json!(wp), json!(lp)])
                .as_bool()
                == Some(true)
        })
    }
    pub fn mouse(&self, n: usize, msg: i32, p: V, clip: Rect) -> bool {
        if !self.state.borrow().ui.visible(n) {
            return false;
        }
        let node = self.state.borrow().ui.nodes[n].clone();
        let child_clip = if node.no_clip {
            clip
        } else {
            intersect(clip, node.rect)
        };
        for c in node.children.iter().rev() {
            if self.mouse(*c, msg, p, child_clip) {
                return true;
            }
        }
        let inside = hit(node.rect, p, clip);
        if msg == 512 {
            self.state.borrow_mut().ui.nodes[n].hover = inside;
        }
        if node.button() && !node.disabled {
            if msg == 513 && inside {
                self.state.borrow_mut().ui.nodes[n].armed = true;
                return true;
            }
            if msg == 514 {
                let click = node.armed && inside;
                self.state.borrow_mut().ui.nodes[n].armed = false;
                if click {
                    if let Some(f) = node.callbacks.get(&0) {
                        self.invoke(
                            n,
                            f.clone(),
                            &[
                                json!(node.voids[0]),
                                json!(node.voids[1]),
                                json!({"control":node.id}),
                                json!(p[0] - node.rect[0]),
                                json!(p[1] - node.rect[1]),
                            ],
                        );
                    }
                    return true;
                }
            }
        }
        inside
            && if msg == 512 {
                node.consume_over
            } else {
                node.consume_button
            }
    }
    pub fn include(&self, n: usize, pattern: &str, all: bool) -> Result<Vec<String>> {
        let find: Function = self.lua.globals().get::<Table>("string")?.get("find")?;
        let s = self.state.borrow();
        if s.fixtures.is_empty() {
            for c in &s.ui.vfs.unresolved {
                for p in c["candidates"].as_array().ok_or("include candidates")? {
                    let p = p
                        .as_str()
                        .or_else(|| p["path"].as_str())
                        .ok_or("include candidate path")?;
                    let v: Value = find.call((p, pattern))?;
                    require(v == Value::Nil, "UNKNOWN include source winner")?;
                }
            }
        }
        let paths = s.ui.vfs.includes.clone();
        drop(s);
        let mut result = vec![];
        for path in paths {
            let v: Value = find.call((path.as_str(), pattern))?;
            if v == Value::Nil {
                continue;
            }
            let bytes = {
                let mut s = self.state.borrow_mut();
                if let Some(v) = s.fixtures.get(&path) {
                    v.as_bytes().to_vec()
                } else {
                    s.ui.vfs.read(&path)?
                }
            };
            result.push(path.clone());
            let completed = self.execute(n, &bytes, &path);
            {
                let mut s = self.state.borrow_mut();
                let context = s.ui.nodes[n].instance.clone();
                s.executed.push(json!({"context":context,"path":path,"sha256":hash(&bytes),"include":true,"completed":completed}));
            }
            require(completed, &format!("include execution failed {path}"))?;
            if !all {
                break;
            }
        }
        Ok(result)
    }
    pub fn dispatch_event(&self, name: &str, args: &[J]) {
        let count = self
            .state
            .borrow()
            .subscribers
            .get(name)
            .map_or(0, Vec::len);
        for i in 0..count {
            let current = self
                .state
                .borrow()
                .subscribers
                .get(name)
                .and_then(|v| v.get(i))
                .cloned();
            if let Some((n, f)) = current {
                self.invoke(n, f, args);
            } else {
                break;
            }
        }
    }
    pub fn pump(&self) {
        let batch = std::mem::take(&mut self.state.borrow_mut().pending);
        for (name, args) in batch {
            self.dispatch_event(&name, &args);
        }
    }
    pub fn as_json(&self, v: &Value) -> J {
        if let Value::UserData(h) = v {
            if let Ok(h) = h.borrow::<Handle>() {
                return json!({"control":self.state.borrow().ui.nodes[h.0].id});
            }
        }
        json_value(v)
    }
    fn dispatch(&self, n: usize, name: &str, mut a: MultiValue) -> Result<MultiValue> {
        let args = a.iter().map(|a| self.as_json(a)).collect::<Vec<_>>();
        {
            let mut s = self.state.borrow_mut();
            let context = s.ui.nodes[n].instance.clone();
            s.calls
                .push(json!({"api":name,"context":context,"args":args}));
        }
        fn string(a: &MultiValue, i: usize) -> Result<String> {
            match a.get(i) {
                Some(Value::String(s)) => Ok(s.to_str()?.to_string()),
                Some(Value::Integer(n)) => Ok(n.to_string()),
                Some(Value::Number(n)) => Ok(n.to_string()),
                _ => Err("Lua string argument".into()),
            }
        }
        fn number(a: &MultiValue, i: usize) -> Result<f64> {
            match a.get(i) {
                Some(Value::Number(n)) => Ok(*n),
                Some(Value::Integer(n)) => Ok(*n as f64),
                value => Err(mlua::Error::FromLuaConversionError {
                    from: value.map_or("nil", Value::type_name),
                    to: "number".into(),
                    message: None,
                }
                .into()),
            }
        }
        fn boolean(a: &MultiValue, i: usize) -> bool {
            !matches!(
                a.get(i),
                None | Some(Value::Nil) | Some(Value::Boolean(false))
            )
        }
        fn control(a: &MultiValue, i: usize) -> Result<usize> {
            if let Some(Value::UserData(h)) = a.get(i) {
                return Ok(h.borrow::<Handle>()?.0);
            }
            Err("expected control handle".into())
        }
        let empty = || MultiValue::new();
        let one =
            |j: J| -> Result<MultiValue> { Ok(MultiValue::from_vec(vec![value(&self.lua, &j)?])) };
        if name == "include" {
            return one(json!(self.include(n, &string(&a, 0)?, boolean(&a, 1))?));
        }
        if name == "RefreshIncludeFileList" {
            self.state.borrow_mut().ui.vfs.refresh_includes();
            return Ok(empty());
        }
        if let Some(method) = name.strip_prefix("Control.") {
            require(
                self.state.borrow().ui.nodes[n].alive,
                "control is destroyed",
            )?;
            if matches!(a.front(), Some(Value::UserData(_))) {
                a.pop_front();
            }
            if method == "SetHide" {
                self.set_hide(n, boolean(&a, 0))?;
                return Ok(empty());
            }
            if method == "GetParent" {
                let p = self.state.borrow().ui.nodes[n].parent.unwrap_or(n);
                return Ok(MultiValue::from_vec(vec![self.control(Some(p))?]));
            }
            if method == "LookUpControl" {
                let p = self.state.borrow().ui.lookup(n, &string(&a, 0)?);
                return Ok(MultiValue::from_vec(vec![self.control(p)?]));
            }
            if method == "LoadNewContext" {
                let request = string(&a, 0)?;
                let child = {
                    let mut s = self.state.borrow_mut();
                    let mut d = Xml {
                        tag: "LuaContext".into(),
                        ..Default::default()
                    };
                    d.attr.insert("ID".into(), request.clone());
                    d.attr.insert("FileName".into(), request.clone());
                    let path = format!("{}/{request}", s.ui.nodes[n].instance);
                    s.ui.load_context(&path, Some(n), Some(&d))?
                };
                self.initialize(child)?;
                return Ok(MultiValue::from_vec(vec![self.control(Some(child))?]));
            }
            let mut s = self.state.borrow_mut();
            let ui = &mut s.ui;
            match method {
                "GetID" => return one(json!(ui.nodes[n].id)),
                "IsHidden" | "GetHide" => return one(json!(ui.nodes[n].hidden)),
                "IsHotLoad" => return one(json!(false)),
                "IsDisabled" => return one(json!(ui.nodes[n].disabled)),
                "GetAlpha" => return one(json!(ui.nodes[n].alpha)),
                "GetText" => return one(json!(ui.nodes[n].text)),
                "SetDisabled" => ui.nodes[n].disabled = boolean(&a, 0),
                "SetAlpha" => ui.nodes[n].alpha = number(&a, 0)?,
                "SetText" | "LocalizeAndSetText" => {
                    let mut text = string(&a, 0)?;
                    if method == "LocalizeAndSetText" {
                        text = ui
                            .locale
                            .lookup(&text, &a.iter().skip(1).map(json_value).collect::<Vec<_>>())?;
                    }
                    ui.set_text(n, &text, false)?;
                }
                "SetTexture" => {
                    let text = string(&a, 0)?;
                    ui.nodes[n].texture = text.clone();
                    if matches!(ui.nodes[n].kind.as_str(), "Grid" | "GridButton") {
                        ui.nodes[n].grid.attr.insert("Texture".into(), text);
                    }
                }
                "UnloadTexture" => {
                    ui.nodes[n].texture.clear();
                    ui.nodes[n].grid.attr.remove("Texture");
                }
                "SetTextureOffsetVal" => {
                    let v = [number(&a, 0)?, number(&a, 1)?];
                    ui.nodes[n].texture_offset = v;
                    ui.nodes[n]
                        .grid
                        .attr
                        .insert("TextureOffset".into(), format!("{},{}", v[0], v[1]));
                }
                "SetOffsetVal" | "SetSizeVal" => {
                    let v = [number(&a, 0)?, number(&a, 1)?];
                    if method == "SetOffsetVal" {
                        ui.nodes[n].offset = v.map(f64::floor);
                    } else {
                        ui.nodes[n].size = v;
                    }
                    ui.layout(n);
                }
                "GetSizeVal" | "GetOffsetVal" | "GetSize" | "GetOffset" => {
                    let v = if method.starts_with("GetSize") {
                        ui.nodes[n].size
                    } else {
                        ui.nodes[n].offset
                    };
                    return if method.ends_with("Val") {
                        Ok(MultiValue::from_vec(vec![
                            Value::Number(v[0]),
                            Value::Number(v[1]),
                        ]))
                    } else {
                        one(json!({"x":v[0],"y":v[1]}))
                    };
                }
                "GetSizeX" | "GetSizeY" => {
                    return one(json!(ui.nodes[n].size[usize::from(method.ends_with('Y'))]));
                }
                "SetSizeX" | "SetSizeY" => {
                    ui.nodes[n].size[usize::from(method.ends_with('Y'))] = number(&a, 0)?;
                    ui.layout(n);
                }
                "SetOffsetX" | "SetOffsetY" => {
                    ui.nodes[n].offset[usize::from(method.ends_with('Y'))] = number(&a, 0)?.floor();
                    ui.layout(n);
                }
                "CalculateSize" | "ReprocessAnchoring" => {
                    if method == "CalculateSize" {
                        ui.calculate(n)?;
                    }
                    ui.layout(n);
                }
                "SetVoid1" | "SetVoid2" => {
                    ui.nodes[n].voids[usize::from(method.ends_with('2'))] = number(&a, 0)? as i32
                }
                "GetVoid1" | "GetVoid2" => {
                    return one(json!(ui.nodes[n].voids[usize::from(method.ends_with('2'))]));
                }
                "RegisterCallback" => {
                    let slot = number(&a, 0)? as i32;
                    let Some(Value::Function(f)) = a.get(1) else {
                        return Err("callback must be function".into());
                    };
                    ui.nodes[n].callbacks.insert(slot, f.clone());
                }
                "SetShowHideHandler" | "SetInputHandler" | "SetUpdate" | "SetShutdown"
                | "SetShutdownHandler" | "ClearUpdate" => {
                    let slot = match method {
                        "SetShowHideHandler" => "show",
                        "SetInputHandler" => "input",
                        "SetUpdate" | "ClearUpdate" => "update",
                        _ => "shutdown",
                    };
                    ui.nodes[n].handlers.remove(slot);
                    if method != "ClearUpdate" && !matches!(a.front(), None | Some(Value::Nil)) {
                        let Some(Value::Function(f)) = a.front() else {
                            return Err("handler must be function".into());
                        };
                        ui.nodes[n].handlers.insert(slot.into(), f.clone());
                    }
                }
                "SetToolTipString" | "SetToolTipType" => {
                    ui.nodes[n].xml.attr.insert(
                        if method == "SetToolTipString" {
                            "ToolTip"
                        } else {
                            "ToolTipType"
                        }
                        .into(),
                        string(&a, 0)?,
                    );
                }
                "SetFont" => {
                    ui.nodes[n].font = string(&a, 0)?;
                    ui.calculate(n)?;
                    ui.layout(n);
                }
                "SetFontStyle" => ui.nodes[n].font_style = string(&a, 0)?,
                _ => return Err(format!("UNKNOWN/unsupported control method {method}").into()),
            }
            return Ok(empty());
        }
        match name {
            "Locale.ConvertTextKey" | "Locale.Lookup" => {
                return one(json!(self.state.borrow().ui.locale.lookup(
                    &string(&a, 0)?,
                    &a.iter().skip(1).map(json_value).collect::<Vec<_>>()
                )?));
            }
            "Locale.HasTextKey" => {
                return one(json!(
                    self.state
                        .borrow()
                        .ui
                        .locale
                        .rows
                        .contains_key(&string(&a, 0)?)
                ));
            }
            "UIManager.GetScreenSizeVal" | "UI.GetScreenSizeVal" => {
                let v = self.state.borrow().ui.screen;
                return Ok(MultiValue::from_vec(vec![
                    Value::Number(v[0]),
                    Value::Number(v[1]),
                ]));
            }
            "UIManager.QueuePopup" => {
                self.queue(control(&a, 0)?, number(&a, 1)? as u32)?;
                return Ok(empty());
            }
            "UIManager.DequeuePopup" => {
                self.dequeue(if matches!(a.front(), Some(Value::Nil) | None) {
                    None
                } else {
                    Some(control(&a, 0)?)
                })?;
                return Ok(empty());
            }
            _ => {}
        }
        if name.starts_with("Events.")
            || name.starts_with("LuaEvents.")
            || name.starts_with("GameEvents.")
        {
            let (event, method) = name.rsplit_once('.').ok_or("event name")?;
            if method == "Add" || method == "Remove" {
                let Some(Value::Function(f)) = a.front() else {
                    return Err("event function required".into());
                };
                let mut s = self.state.borrow_mut();
                let list = s.subscribers.entry(event.into()).or_default();
                if method == "Add" {
                    list.push((n, f.clone()));
                } else if let Some(i) = list.iter().position(|(id, func)| *id == n && func == f) {
                    list.remove(i);
                }
                return Ok(empty());
            }
            if event == "Events.UserRequestClose" {
                self.state.borrow_mut().close = true;
                return Ok(empty());
            }
            require(
                event == "Events.SystemUpdateUI",
                &format!("UNKNOWN event producer semantics {event}"),
            )?;
            if method == "__call" {
                a.pop_front();
            }
            let args = a.iter().map(json_value).collect::<Vec<_>>();
            if method == "CallImmediate" {
                self.dispatch_event(event, &args);
            } else {
                self.state.borrow_mut().pending.push((event.into(), args));
            }
            return Ok(empty());
        }
        Err(format!("UNKNOWN external provider; no contract default for {name}").into())
    }
}
