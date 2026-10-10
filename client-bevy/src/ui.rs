use crate::{
    Result,
    assets::{Font, Glyph, Texture, Vfs, Xml, text},
    locale::Locale,
    require,
};
use serde_json::{Value as J, json};
use std::{collections::BTreeMap, rc::Rc};
pub type V = [f64; 2];
pub type Rect = [f64; 4];
pub type Color = [f64; 4];
pub fn tokens(s: &str) -> Vec<&str> {
    s.split([' ', '.', ',', 'x', '*', '|'])
        .filter(|s| !s.is_empty())
        .collect()
}
fn integer(s: &str) -> f64 {
    let digits: String = s
        .chars()
        .take_while(|c| c.is_ascii_digit() || *c == '-' || *c == '+')
        .collect();
    digits.parse().unwrap_or(0.)
}
pub fn pair(s: &str, screen: V) -> Result<V> {
    let t = tokens(s);
    require(t.len() >= 2, &format!("UNKNOWN incomplete pair {s}"))?;
    Ok(std::array::from_fn(|i| {
        if t[i].starts_with(['F', 'f']) {
            screen[i]
        } else {
            integer(t[i])
        }
    }))
}
pub fn flag(s: &str) -> bool {
    s.starts_with(['T', 't', '1'])
}
pub fn anchor(p: f64, size: f64, off: f64, a: char, outside: bool) -> f64 {
    match a.to_ascii_uppercase() {
        'C' => ((p - size) / 2.).round() + off,
        'R' | 'B' => {
            if outside {
                p + off
            } else {
                p - size - off
            }
        }
        _ => {
            if outside {
                -off - size
            } else {
                off
            }
        }
    }
}
pub fn intersect(a: Rect, b: Rect) -> Rect {
    let x = a[0].max(b[0]);
    let y = a[1].max(b[1]);
    [
        x,
        y,
        (a[0] + a[2]).min(b[0] + b[2]).sub(x).max(0.),
        (a[1] + a[3]).min(b[1] + b[3]).sub(y).max(0.),
    ]
}
use std::ops::Sub;
pub fn hit(r: Rect, p: V, c: Rect) -> bool {
    p[0] >= r[0]
        && p[1] >= r[1]
        && p[0] < r[0] + r[2]
        && p[1] < r[1] + r[3]
        && p[0] >= c[0]
        && p[1] >= c[1]
        && p[0] < c[0] + c[2]
        && p[1] < c[1] + c[3]
}
pub fn mouse_point(p: V, s: f64) -> V {
    p.map(|x| ((x as i16) as f64 * (65536. / s).ceil() / 65536.).floor())
}
#[derive(Clone, Default)]
pub struct TextRun {
    pub size: V,
    pub baseline: i32,
    pub glyphs: Vec<(Glyph, V)>,
}
pub fn measure(
    f: &Font,
    text: &str,
    mut wrap: f64,
    truncate: f64,
    leading: f64,
) -> Result<TextRun> {
    require(
        !(wrap > 0. && truncate <= 0. && text.contains(' ')),
        "UNKNOWN word-boundary wrapping beyond C2's unbroken-word contract",
    )?;
    let mut chars = vec![];
    let mut rest = text;
    while !rest.is_empty() {
        if let Some(s) = rest.strip_prefix("[NEWLINE]") {
            chars.push('\n');
            rest = s;
        } else if let Some(s) = rest.strip_prefix("[[") {
            chars.push('[');
            rest = s;
        } else {
            let ch = rest.chars().next().unwrap();
            require(ch != '[', "UNKNOWN inline font color/icon markup")?;
            chars.push(ch);
            rest = &rest[ch.len_utf8()..];
        }
    }
    let mut width = 0.;
    for ch in &chars {
        if *ch != '\n' {
            width += f.glyph(*ch as u32)?.advance() as f64;
        }
    }
    if truncate > 0. {
        wrap = -1.;
        if !chars.contains(&'\n') && width > truncate {
            let mut pen = 0.;
            let marker = f.glyph('.' as u32)?.advance() as f64 * 3.;
            let mut n = 0;
            while n < chars.len()
                && pen + f.glyph(chars[n] as u32)?.advance() as f64 + marker <= truncate
            {
                pen += f.glyph(chars[n] as u32)?.advance() as f64;
                n += 1;
            }
            chars.truncate(n);
            chars.extend(['.', '.', '.']);
        }
    }
    let mut run = TextRun {
        baseline: f.baseline(),
        ..Default::default()
    };
    let (mut x, mut y, mut max) = (0f64, 0f64, 0f64);
    for ch in chars {
        if ch == '\n' {
            max = max.max(x);
            x = 0.;
            y += f.line_step() as f64 + leading;
            continue;
        }
        let g = f.glyph(ch as u32)?;
        if wrap > 0. && x > 0. && x + g.advance() as f64 > wrap {
            max = max.max(x);
            x = 0.;
            y += f.line_step() as f64 + leading;
        }
        run.glyphs.push((g.clone(), [x, y]));
        x += g.advance() as f64;
    }
    run.size = [max.max(x), f.baseline() as f64 + y];
    Ok(run)
}
pub fn image_regions(size: V, texture: V, off: V, stretch: &str) -> Result<(Rect, Rect)> {
    require(texture[0] > 0. && texture[1] > 0., "texture extent")?;
    let mut src = [off[0], off[1], size[0], size[1]];
    let mut dest = [0., 0., size[0], size[1]];
    match stretch {
        "None" => {
            for i in 0..2 {
                src[i + 2] = size[i].min(texture[i]);
                dest[i + 2] = src[i + 2];
            }
        }
        "Fill" | "Uniform" => {
            src[2] = texture[0];
            src[3] = texture[1];
            if stretch == "Uniform" {
                let s = (size[0] / texture[0]).min(size[1] / texture[1]);
                dest[2] = texture[0] * s;
                dest[3] = texture[1] * s;
            }
        }
        "UniformToFill" => {
            let s = (size[0] / texture[0]).max(size[1] / texture[1]);
            require(s > 0., "UniformToFill zero extent")?;
            src[2] = size[0] / s;
            src[3] = size[1] / s;
        }
        "" => {}
        _ => return Err(format!("unknown StretchMode {stretch}").into()),
    }
    Ok((src, dest))
}
pub fn nine_regions(
    data: &Xml,
    size: V,
    screen: V,
    state: i32,
) -> Result<BTreeMap<String, (Rect, Rect)>> {
    let names = ["UL", "UC", "UR", "L", "C", "R", "LL", "LC", "LR"];
    let get = |k: &str| {
        pair(
            if data.attr.contains_key(k) {
                data.get(k)
            } else {
                "0,0"
            },
            screen,
        )
    };
    let inc = get("StateOffsetIncrement")?;
    let off = get("TextureOffset")?;
    let mut s = [[0.; 2]; 9];
    let mut t = s;
    for i in 0..9 {
        s[i] = get(&format!("{}Size", names[i]))?;
        t[i] = get(&format!("{}TexStart", names[i]))?;
    }
    let d = [
        [0., 0., s[0][0], s[0][1]],
        [s[0][0], 0., size[0] - s[0][0] - s[2][0], s[1][1]],
        [size[0] - s[2][0], 0., s[2][0], s[2][1]],
        [0., s[0][1], s[3][0], size[1] - s[0][1] - s[6][1]],
        [
            s[3][0],
            s[1][1],
            size[0] - s[3][0] - s[5][0],
            size[1] - s[1][1] - s[7][1],
        ],
        [
            size[0] - s[5][0],
            s[2][1],
            s[5][0],
            size[1] - s[2][1] - s[8][1],
        ],
        [0., size[1] - s[6][1], s[6][0], s[6][1]],
        [
            s[6][0],
            size[1] - s[7][1],
            size[0] - s[6][0] - s[8][0],
            s[7][1],
        ],
        [size[0] - s[8][0], size[1] - s[8][1], s[8][0], s[8][1]],
    ];
    Ok((0..9)
        .map(|i| {
            (
                names[i].into(),
                (
                    [
                        t[i][0] + off[0] + inc[0] * state as f64,
                        t[i][1] + off[1] + inc[1] * state as f64,
                        s[i][0],
                        s[i][1],
                    ],
                    d[i],
                ),
            )
        })
        .collect())
}
#[derive(Clone)]
pub struct Node {
    pub kind: String,
    pub id: String,
    pub instance: String,
    pub source: String,
    pub lua_source: String,
    pub font: String,
    pub font_style: String,
    pub text: String,
    pub texture: String,
    pub stretch: String,
    pub growth: String,
    pub xml: Xml,
    pub grid: Xml,
    pub parent: Option<usize>,
    pub owner: Option<usize>,
    pub children: Vec<usize>,
    pub controls: BTreeMap<String, usize>,
    pub styles: BTreeMap<String, Xml>,
    pub callbacks: BTreeMap<i32, mlua::Function>,
    pub handlers: BTreeMap<String, mlua::Function>,
    pub size: V,
    pub offset: V,
    pub texture_offset: V,
    pub text_offset: V,
    pub rect: Rect,
    pub color: Color,
    pub palette: [Color; 4],
    pub hidden: bool,
    pub disabled: bool,
    pub hover_only: bool,
    pub hover: bool,
    pub armed: bool,
    pub defer: bool,
    pub initialized: bool,
    pub lua_failed: bool,
    pub alive: bool,
    pub popup_active: bool,
    pub no_clip: bool,
    pub needs_mouse: bool,
    pub consume: bool,
    pub consume_button: bool,
    pub consume_over: bool,
    pub consume_wheel: bool,
    pub no_state_change: bool,
    pub assigned: bool,
    pub outside: [bool; 2],
    pub anchors: [char; 2],
    pub alpha: f64,
    pub padding: f64,
    pub wrap: f64,
    pub truncate: f64,
    pub leading: f64,
    pub voids: [i32; 2],
    pub run: TextRun,
}
impl Node {
    pub fn new(kind: &str) -> Self {
        Self {
            kind: kind.into(),
            id: String::new(),
            instance: String::new(),
            source: String::new(),
            lua_source: String::new(),
            font: String::new(),
            font_style: String::new(),
            text: String::new(),
            texture: String::new(),
            stretch: String::new(),
            growth: "Bottom".into(),
            xml: Xml::default(),
            grid: Xml::default(),
            parent: None,
            owner: None,
            children: vec![],
            controls: BTreeMap::new(),
            styles: BTreeMap::new(),
            callbacks: BTreeMap::new(),
            handlers: BTreeMap::new(),
            size: if kind == "GridButton" {
                [256., 38.]
            } else {
                [0.; 2]
            },
            offset: [0.; 2],
            texture_offset: [0.; 2],
            text_offset: [0.; 2],
            rect: [0.; 4],
            color: [1.; 4],
            palette: [[1.; 4]; 4],
            hidden: false,
            disabled: false,
            hover_only: false,
            hover: false,
            armed: false,
            defer: false,
            initialized: false,
            lua_failed: false,
            alive: true,
            popup_active: false,
            no_clip: false,
            needs_mouse: matches!(kind, "Button" | "GridButton" | "TextButton"),
            consume: false,
            consume_button: false,
            consume_over: false,
            consume_wheel: false,
            no_state_change: false,
            assigned: false,
            outside: [false; 2],
            anchors: ['L', 'T'],
            alpha: 1.,
            padding: 0.,
            wrap: -1.,
            truncate: -1.,
            leading: 0.,
            voids: [0; 2],
            run: TextRun::default(),
        }
    }
    pub fn context(&self) -> bool {
        matches!(self.kind.as_str(), "Context" | "LuaContext")
    }
    pub fn button(&self) -> bool {
        matches!(self.kind.as_str(), "Button" | "GridButton" | "TextButton")
    }
    pub fn flow(&self) -> bool {
        !self.hidden
            && self.size[0] != 0.
            && self.size[1] != 0.
            && !self.outside[0]
            && !self.outside[1]
    }
}
pub struct Ui {
    pub vfs: Vfs,
    pub locale: Locale,
    pub screen: V,
    pub scale: f64,
    pub nodes: Vec<Node>,
    pub root: Option<usize>,
    pub missing: Vec<J>,
    pub colors: BTreeMap<String, Color>,
    pub palettes: BTreeMap<String, [Color; 4]>,
    pub styles: BTreeMap<String, Xml>,
    pub popups: Vec<(usize, u32)>,
}
impl Ui {
    pub fn new(vfs: Vfs, physical: V, scale: f64, resources: bool) -> Result<Self> {
        let mut ui = Self {
            vfs,
            locale: Locale::default(),
            screen: physical.map(|n| (n / scale).ceil()),
            scale,
            nodes: vec![],
            root: None,
            missing: vec![],
            colors: BTreeMap::new(),
            palettes: BTreeMap::new(),
            styles: BTreeMap::new(),
            popups: vec![],
        };
        if resources {
            for p in [
                "game/Assets/UI/ColorAtlas.xml",
                "game/Assets/DLC/Expansion2/UI/ColorAtlas_Expansion2.xml",
            ] {
                let x = ui.vfs.xml(p)?;
                ui.color_atlas(&x);
            }
            for p in [
                "game/Assets/UI/Styles.xml",
                "game/Assets/DLC/Expansion/UI/Styles_Expansion1.xml",
                "game/Assets/DLC/Expansion2/UI/Styles_Expansion2.xml",
            ] {
                for x in ui.vfs.xml(p)?.children {
                    ui.styles.insert(x.tag.clone(), x);
                }
            }
            ui.locale = Locale::load(&mut ui.vfs)?;
        }
        Ok(ui)
    }
    pub fn issue(&mut self, api: &str, reason: &str, n: Option<usize>) {
        let context = n.map(|i| self.nodes[i].instance.as_str()).unwrap_or("");
        eprintln!("MISSING {api}: {reason}");
        self.missing.push(
            json!({"api":api,"reason":reason,"context":context,"status":"UNIMPLEMENTED/UNKNOWN"}),
        );
    }
    pub fn visible(&self, n: usize) -> bool {
        let n = &self.nodes[n];
        n.alive
            && !n.hidden
            && (!n.hover_only || n.parent.is_some_and(|p| self.nodes[p].hover))
            && (n.popup_active || n.parent.is_none_or(|p| self.visible(p)))
    }
    pub fn opacity(&self, n: usize) -> f64 {
        self.nodes[n].alpha * self.nodes[n].parent.map_or(1., |p| self.opacity(p))
    }
    pub fn color(&self, value: &str) -> Color {
        let t = tokens(value);
        if t.is_empty() {
            return [1.; 4];
        }
        if let Some(c) = self.colors.get(t[0]) {
            let mut c = *c;
            if t.len() > 1 {
                c[3] = integer(t[1]).clamp(0., 255.) / 255.;
            }
            return c;
        }
        let mut c = [0., 0., 0., 1.];
        for (i, s) in t.iter().take(4).enumerate() {
            c[i] = integer(s).clamp(0., 255.) / 255.;
        }
        c
    }
    pub fn color_atlas(&mut self, x: &Xml) {
        for a in &x.children {
            let name = a.get("Name");
            if a.tag == "Color" && !self.colors.contains_key(name) {
                self.colors.insert(name.into(), self.color(a.get("Color")));
            } else if a.tag == "ColorSet" && !self.palettes.contains_key(name) {
                let p = std::array::from_fn(|i| {
                    let key = format!("Color{i}");
                    if a.attr.contains_key(&key) {
                        self.color(a.get(&key))
                    } else {
                        [1.; 4]
                    }
                });
                self.palettes.insert(name.into(), p);
            }
        }
    }
    pub fn styled(&self, x: &Xml, owner: Option<usize>) -> Result<Xml> {
        let name = x.get("Style");
        if name.is_empty() {
            return Ok(x.clone());
        }
        let style = owner
            .and_then(|i| self.nodes[i].styles.get(name))
            .or_else(|| self.styles.get(name))
            .ok_or_else(|| format!("style missing {name}"))?;
        let mut out = style.clone();
        out.tag = x.tag.clone();
        for (k, v) in &x.attr {
            if [
                "Hidden",
                "Disabled",
                "NoClip",
                "NeedsMouseOver",
                "ConsumeMouse",
                "ConsumeMouseButton",
                "ConsumeMouseOver",
                "ConsumeMouseWheel",
                "NoStateChange",
                "DeferLoad",
                "AutoSize",
            ]
            .contains(&k.as_str())
                && flag(out.get(k))
            {
                continue;
            }
            out.attr.insert(k.clone(), v.clone());
        }
        out.children.extend(x.children.clone());
        Ok(out)
    }
    pub fn apply(&mut self, i: usize, source: &Xml) -> Result<()> {
        let owner = self.nodes[i].owner;
        let x = self.styled(source, owner)?;
        let inherited = owner.map(|p| self.nodes[p].clone());
        let mut n = self.nodes[i].clone();
        n.xml = x.clone();
        if x.attr.contains_key("ID") {
            n.id = x.get("ID").into();
        }
        if x.attr.contains_key("Size") {
            n.size = pair(x.get("Size"), self.screen)?;
        }
        if n.context() {
            n.size = self.screen;
        }
        if x.attr.contains_key("Offset") {
            n.offset = pair(x.get("Offset"), self.screen)?;
        }
        if n.kind == "SlideAnim" && x.attr.contains_key("End") {
            n.offset = pair(x.get("End"), self.screen)?;
        }
        let a = tokens(x.get("Anchor"));
        if a.len() >= 2 {
            n.anchors = [
                match a[0].chars().next().unwrap().to_ascii_uppercase() {
                    'C' => 'C',
                    'R' => 'R',
                    _ => 'L',
                },
                match a[1].chars().next().unwrap().to_ascii_uppercase() {
                    'C' => 'C',
                    'B' => 'B',
                    _ => 'T',
                },
            ];
        }
        let a = tokens(x.get("AnchorSide"));
        if a.len() >= 2 {
            n.outside = [a[0].starts_with(['O', 'o']), a[1].starts_with(['O', 'o'])];
        }
        n.hidden |= flag(x.get("Hidden"));
        n.disabled = flag(x.get("Disabled"));
        n.defer = flag(x.get("DeferLoad"));
        n.no_clip = flag(x.get("NoClip"));
        n.needs_mouse |= flag(x.get("NeedsMouseOver"));
        n.consume = flag(x.get("ConsumeMouse"));
        n.consume_button = n.consume || flag(x.get("ConsumeMouseButton"));
        n.consume_over = n.consume || flag(x.get("ConsumeMouseOver"));
        n.consume_wheel = n.consume || flag(x.get("ConsumeMouseWheel"));
        n.no_state_change = flag(x.get("NoStateChange"));
        n.alpha = x.n("BranchAlpha", 1.);
        if n.kind == "AlphaAnim" {
            n.alpha *= x.n("AlphaEnd", 1.);
        }
        n.texture = x.get("Texture").into();
        n.texture_offset = pair(
            x.attr.get("TextureOffset").map_or("0,0", String::as_str),
            self.screen,
        )?;
        n.text_offset = pair(
            x.attr.get("TextOffset").map_or("0,0", String::as_str),
            self.screen,
        )?;
        n.stretch = x.get("StretchMode").into();
        n.font = x
            .attr
            .get("Font")
            .cloned()
            .or_else(|| inherited.as_ref().map(|n| n.font.clone()))
            .unwrap_or("TwCenMT14".into());
        if n.font.is_empty() {
            n.font = "TwCenMT14".into();
        }
        n.font_style = x
            .attr
            .get("FontStyle")
            .cloned()
            .or_else(|| inherited.as_ref().map(|n| n.font_style.clone()))
            .unwrap_or_default();
        n.palette = inherited.map_or([[1.; 4]; 4], |n| n.palette);
        if x.attr.contains_key("ColorSet") {
            n.palette = *self
                .palettes
                .get(x.get("ColorSet"))
                .ok_or_else(|| format!("missing ColorSet {}", x.get("ColorSet")))?;
        }
        if x.attr.contains_key("Color") {
            n.color = self.color(x.get("Color"));
            n.palette[0] = n.color;
        }
        for c in 0..4 {
            let k = format!("Color{c}");
            if x.attr.contains_key(&k) {
                n.palette[c] = self.color(x.get(&k));
            }
        }
        n.wrap = x.n("WrapWidth", -1.);
        n.truncate = x.n("TruncateWidth", -1.);
        if x.attr.contains_key("TruncateWidth") {
            n.wrap = -1.;
        }
        n.leading = x.n("LeadingOffset", 0.);
        n.voids = [x.n("Void1", 0.) as i32, x.n("Void2", 0.) as i32];
        n.padding = x.n("Padding", 0.);
        n.growth = match x
            .get("StackGrowth")
            .chars()
            .next()
            .unwrap_or('B')
            .to_ascii_uppercase()
        {
            'R' => "Right",
            'L' => "Left",
            'T' | 'U' => "Top",
            _ => "Bottom",
        }
        .into();
        n.grid = if let Some(g) = x.child("GridData") {
            self.styled(g, owner)?
        } else {
            x.clone()
        };
        self.nodes[i] = n;
        if x.attr.contains_key("String") {
            if let Err(e) = self.set_text(i, x.get("String"), true) {
                self.issue("Locale/XML.String", &e.to_string(), Some(i));
                self.nodes[i].text = x.get("String").into();
                self.nodes[i].assigned = true;
            }
        }
        Ok(())
    }
    pub fn append(&mut self, i: usize, children: &[Xml], hover: bool) -> Result<()> {
        for x in children {
            if x.tag == "ShowOnMouseOver" {
                self.nodes[i].needs_mouse = true;
                self.append(i, &x.children, true)?;
                continue;
            }
            if matches!(x.tag.as_str(), "GridData" | "StyleSheet" | "Instance") {
                continue;
            }
            let owner = if self.nodes[i].context() {
                Some(i)
            } else {
                self.nodes[i].owner
            };
            let instance = self.nodes[i].instance.clone();
            let c = if x.tag == "LuaContext" {
                let file = x.get("FileName");
                let stem = file.rsplit(['/', '\\']).next().unwrap_or(file);
                let id = x.attr.get("ID").map_or(stem, String::as_str);
                let path = format!("{instance}/{id}");
                match self.load_context(&path, Some(i), Some(x)) {
                    Ok(c) => c,
                    Err(e) => {
                        self.issue("LuaContext.load", &e.to_string(), Some(i));
                        self.create(x, Some(i), owner, &path)?
                    }
                }
            } else {
                self.create(x, Some(i), owner, &instance)?
            };
            self.nodes[c].hover_only = hover;
        }
        Ok(())
    }
    pub fn create(
        &mut self,
        x: &Xml,
        parent: Option<usize>,
        owner: Option<usize>,
        instance: &str,
    ) -> Result<usize> {
        let i = self.nodes.len();
        let mut n = Node::new(&x.tag);
        n.parent = parent;
        n.owner = owner;
        n.instance = instance.into();
        if n.context() {
            for sheet in x.children.iter().filter(|x| x.tag == "StyleSheet") {
                for st in &sheet.children {
                    n.styles.insert(st.tag.clone(), st.clone());
                }
            }
        }
        self.nodes.push(n);
        if let Some(p) = parent {
            self.nodes[p].children.push(i);
        } else if self.root.is_none() {
            self.root = Some(i);
        }
        if let Err(e) = self.apply(i, x) {
            self.issue("XML.attributes", &e.to_string(), Some(i));
        }
        let id = self.nodes[i].id.clone();
        if let Some(o) = owner {
            if !id.is_empty() {
                self.nodes[o].controls.insert(id, i);
            }
        }
        if !matches!(
            x.tag.as_str(),
            "Context"
                | "LuaContext"
                | "Grid"
                | "Box"
                | "Image"
                | "Label"
                | "Button"
                | "GridButton"
                | "TextButton"
                | "Stack"
                | "Container"
                | "ScrollPanel"
                | "AlphaAnim"
                | "SlideAnim"
        ) {
            self.issue(
                &x.tag,
                "P1 control semantics absent; structural handle only",
                Some(i),
            );
        }
        if !self.nodes[i].defer {
            let children = self.nodes[i].xml.children.clone();
            self.append(i, &children, false)?;
        }
        if let Err(e) = self.calculate(i) {
            self.issue("control measurement", &e.to_string(), Some(i));
        }
        self.layout(i);
        Ok(i)
    }
    pub fn load_context(
        &mut self,
        instance: &str,
        parent: Option<usize>,
        decl: Option<&Xml>,
    ) -> Result<usize> {
        if let Some(d) = decl {
            if flag(d.get("DeferLoad")) {
                let parent = parent.ok_or("deferred context requires parent")?;
                let owner = if self.nodes[parent].context() {
                    parent
                } else {
                    self.nodes[parent].owner.ok_or("deferred context owner")?
                };
                let mut n = Node::new("LuaContext");
                n.parent = Some(parent);
                n.owner = Some(owner);
                n.instance = instance.into();
                n.xml = d.clone();
                n.id = d.get("ID").into();
                n.hidden = flag(d.get("Hidden"));
                n.defer = true;
                n.size = self.screen;
                let i = self.nodes.len();
                self.nodes[owner].controls.insert(n.id.clone(), i);
                self.nodes[parent].children.push(i);
                self.nodes.push(n);
                return Ok(i);
            }
        }
        let r = self
            .vfs
            .context(instance)
            .ok_or_else(|| format!("context not in conditional manifest {instance}"))?;
        let source = text(&r["xml"]);
        require(!source.is_empty(), "ambiguous/missing context XML")?;
        let mut x = self.vfs.xml(source)?;
        if let Some(d) = decl {
            if d.attr.contains_key("ID") {
                x.attr.insert("ID".into(), d.get("ID").into());
            }
            x.attr.insert(
                "Hidden".into(),
                d.attr.get("Hidden").cloned().unwrap_or("0".into()),
            );
        }
        let i = self.create(
            &x,
            parent,
            parent.map(|p| {
                if self.nodes[p].context() {
                    p
                } else {
                    self.nodes[p].owner.unwrap_or(p)
                }
            }),
            instance,
        )?;
        self.nodes[i].source = source.into();
        self.nodes[i].kind = "Context".into();
        if let Some(lua) = r["paired_lua_candidates"].as_array() {
            if lua.len() == 1 {
                self.nodes[i].lua_source = text(&lua[0]).into();
            } else if !lua.is_empty() {
                match self.vfs.resolve(text(&lua[0])) {
                    Ok(p) => self.nodes[i].lua_source = p,
                    Err(e) => self.issue("paired Lua selection", &e.to_string(), Some(i)),
                }
            }
        }
        Ok(i)
    }
    pub fn calculate(&mut self, i: usize) -> Result<()> {
        let n = &self.nodes[i];
        if n.assigned && (n.kind == "Label" || n.button()) {
            let f = self.vfs.font(&n.font)?;
            let run = measure(&f, &n.text, n.wrap, n.truncate, n.leading)?;
            if n.kind == "Label" {
                self.nodes[i].size = run.size;
            }
            self.nodes[i].run = run;
        }
        if self.nodes[i].kind == "Stack" {
            let n = &self.nodes[i];
            let vertical = matches!(n.growth.as_str(), "Bottom" | "Top");
            let (mut along, mut cross, mut count) = (0., 0f64, 0);
            for c in n
                .children
                .iter()
                .map(|i| &self.nodes[*i])
                .filter(|c| c.flow())
            {
                along += c.size[usize::from(vertical)] + if count > 0 { n.padding } else { 0. };
                cross = cross.max(c.size[usize::from(!vertical)]);
                count += 1;
            }
            self.nodes[i].size = if vertical {
                [cross, along]
            } else {
                [along, cross]
            };
        }
        Ok(())
    }
    pub fn layout(&mut self, i: usize) {
        let n = &self.nodes[i];
        let (ps, at) = n.parent.map_or((self.screen, [0.; 2]), |p| {
            (
                self.nodes[p].size,
                [self.nodes[p].rect[0], self.nodes[p].rect[1]],
            )
        });
        let rect = [
            at[0] + anchor(ps[0], n.size[0], n.offset[0], n.anchors[0], n.outside[0]),
            at[1] + anchor(ps[1], n.size[1], n.offset[1], n.anchors[1], n.outside[1]),
            n.size[0],
            n.size[1],
        ];
        self.nodes[i].rect = rect;
        let n = self.nodes[i].clone();
        let vertical = matches!(n.growth.as_str(), "Bottom" | "Top");
        let reverse = matches!(n.growth.as_str(), "Top" | "Left");
        let axis = usize::from(vertical);
        let mut cursor = if reverse { n.size[axis] } else { 0. };
        for c in n.children {
            self.layout(c);
            if n.kind == "Stack" && self.nodes[c].flow() {
                let extent = self.nodes[c].size[axis];
                if reverse {
                    cursor -= extent;
                }
                let saved = self.nodes[c].offset;
                let mut offset = [0.; 2];
                offset[axis] = cursor;
                self.nodes[c].offset = offset;
                self.layout(c);
                self.nodes[c].offset = saved;
                cursor += if reverse {
                    -n.padding
                } else {
                    extent + n.padding
                };
            }
        }
    }
    pub fn set_text(&mut self, i: usize, text: &str, localized: bool) -> Result<()> {
        self.nodes[i].text = if localized {
            self.locale.lookup(text, &[])?
        } else {
            text.into()
        };
        self.nodes[i].assigned = true;
        self.calculate(i)?;
        self.layout(i);
        Ok(())
    }
    pub fn lookup(&self, mut n: usize, path: &str) -> Option<usize> {
        if path.starts_with('/') {
            n = self.root?;
        }
        for part in path.split('/').filter(|s| !s.is_empty()) {
            if part == ".." {
                n = self.nodes[n].parent.unwrap_or(n);
            } else if part != self.nodes[n].id {
                n = self.nodes[n].controls.get(part).copied().or_else(|| {
                    self.nodes[n]
                        .children
                        .iter()
                        .find(|i| self.nodes[**i].id == part)
                        .copied()
                })?;
            }
        }
        Some(n)
    }
    pub fn dump(&self, i: usize) -> J {
        let n = &self.nodes[i];
        let texture = if matches!(n.kind.as_str(), "Grid" | "GridButton") {
            n.grid.attr.get("Texture").unwrap_or(&n.texture)
        } else {
            &n.texture
        };
        json!({"id":n.id,"type":n.kind,"instance":n.instance,"rect":n.rect,"physical_rect":n.rect.map(|x|x*self.scale),"hidden":n.hidden,"visible":self.visible(i),"active_popup":n.popup_active,"deferred":n.defer,"initialized":n.initialized,"lua_failed":n.lua_failed,"texture":if texture.is_empty(){J::Null}else{json!(texture)},"text":if n.assigned{json!(n.text)}else{J::Null},"font":n.font,"font_style":n.font_style,"source":n.source,"lua_source":n.lua_source,"children":n.children.iter().map(|i|self.dump(*i)).collect::<Vec<_>>()})
    }
}

pub struct Draw {
    pub texture: Option<Rc<Texture>>,
    pub dest: Rect,
    pub source: Rect,
    pub color: Color,
    pub clip: Rect,
}
impl Ui {
    pub fn draw_text(
        &mut self,
        n: &Node,
        origin: V,
        clip: Rect,
        alpha: f64,
        out: &mut Vec<Draw>,
    ) -> Result<()> {
        let f = self.vfs.font(&n.font)?;
        let style = if n.font_style.is_empty() {
            "Base"
        } else {
            &n.font_style
        };
        let layers = f
            .layers
            .get(style)
            .ok_or_else(|| format!("missing ggxml style {style}"))?;
        for (i, l) in layers.iter().enumerate().rev() {
            let tx = f
                .textures
                .get(l.get("tex"))
                .ok_or("ggxml texture reference")?;
            let t = self.vfs.texture(tx)?;
            let mut c = n.palette[i.min(3)];
            c[3] *= alpha;
            for (g, p) in &n.run.glyphs {
                if g.ch == 32 || g.w == 0 || g.h == 0 {
                    continue;
                }
                let dest = [
                    origin[0] + p[0] + (g.a - f.spacing) as f64,
                    origin[1] + p[1] + (f.baseline() - g.oy - f.spacing) as f64,
                    (g.w + 2 * f.spacing) as f64,
                    (g.h + 2 * f.spacing) as f64,
                ];
                let source = [
                    (g.u - f.spacing) as f64 * t.w as f64 / f.w as f64,
                    (g.v - f.spacing) as f64 * t.h as f64 / f.h as f64,
                    dest[2] * t.w as f64 / f.w as f64,
                    dest[3] * t.h as f64 / f.h as f64,
                ];
                out.push(Draw {
                    texture: Some(t.clone()),
                    dest,
                    source,
                    color: c,
                    clip,
                });
            }
        }
        Ok(())
    }
    pub fn draw(&mut self, i: usize, clip: Rect, alpha: f64, popup: bool, out: &mut Vec<Draw>) {
        let n = self.nodes[i].clone();
        if !n.alive || n.hidden || (n.hover_only && n.parent.is_none_or(|p| !self.nodes[p].hover)) {
            return;
        }
        let alpha = alpha * n.alpha;
        let mut c = n.color;
        c[3] *= alpha;
        let result = (|| -> Result<()> {
            if n.kind == "Box" && !flag(n.xml.get("HideBox")) {
                out.push(Draw {
                    texture: None,
                    dest: n.rect,
                    source: [0.; 4],
                    color: c,
                    clip,
                });
            }
            let grid = matches!(n.kind.as_str(), "Grid" | "GridButton");
            let texture = if grid {
                n.grid
                    .attr
                    .get("Texture")
                    .map_or(n.texture.as_str(), String::as_str)
            } else {
                &n.texture
            };
            if !texture.is_empty() {
                let t = self.vfs.texture(texture)?;
                let regions = if grid {
                    nine_regions(
                        &n.grid,
                        n.size,
                        self.screen,
                        if n.no_state_change {
                            0
                        } else if n.disabled {
                            3
                        } else if n.armed {
                            2
                        } else if n.hover {
                            1
                        } else {
                            0
                        },
                    )?
                    .into_values()
                    .collect::<Vec<_>>()
                } else {
                    vec![image_regions(
                        n.size,
                        [t.w as f64, t.h as f64],
                        n.texture_offset,
                        &n.stretch,
                    )?]
                };
                for (source, mut dest) in regions {
                    dest[0] += n.rect[0];
                    dest[1] += n.rect[1];
                    out.push(Draw {
                        texture: Some(t.clone()),
                        dest,
                        source,
                        color: c,
                        clip,
                    });
                }
            }
            if n.assigned && (n.kind == "Label" || n.button()) {
                let mut at = [n.rect[0], n.rect[1]];
                if n.button() {
                    for k in 0..2 {
                        at[k] +=
                            anchor(n.size[k], n.run.size[k], 0., 'C', false) + n.text_offset[k];
                    }
                }
                self.draw_text(&n, at, clip, alpha, out)?;
            }
            Ok(())
        })();
        if let Err(e) = result {
            self.issue("render", &e.to_string(), Some(i));
        }
        let next = if n.no_clip || n.context() {
            clip
        } else {
            intersect(clip, n.rect)
        };
        for child in n.children {
            if !self.popups.iter().any(|p| p.0 == child) {
                self.draw(child, next, alpha, popup, out);
            }
        }
        if Some(i) == self.root && !popup {
            if let Some(&(head, _)) = self.popups.first() {
                if head != i {
                    self.draw(
                        head,
                        [0., 0., self.screen[0], self.screen[1]],
                        1.,
                        true,
                        out,
                    );
                }
            }
        }
    }
}
pub fn constants() -> J {
    let mut c = json!({});
    for (i, k) in [
        "eLClick",
        "eLDblClick",
        "eRClick",
        "eMClick",
        "eWheel",
        "eMouseEnter",
        "eMouseExit",
    ]
    .iter()
    .enumerate()
    {
        c["Mouse"][k] = json!(i);
    }
    for (i, k) in [
        "MouseMove",
        "LButtonDown",
        "LButtonUp",
        "LButtonDoubleClick",
        "RButtonDown",
        "RButtonUp",
        "RButtonDoubleClick",
        "MButtonDown",
        "MButtonUp",
        "MButtonDoubleClick",
        "MouseWheel",
    ]
    .iter()
    .enumerate()
    {
        c["MouseEvents"][k] = json!(512 + i);
    }
    c["KeyEvents"] = json!({"KeyDown":256,"KeyUp":257});
    c["Keys"] =
        json!({"VK_ESCAPE":27,"VK_RETURN":13,"VK_TAB":9,"VK_SPACE":32,"VK_UP":38,"VK_DOWN":40});
    c["ButtonStates"] = json!({"eNormal":0,"eMouseOver":1,"eMouseDown":2,"eDisabled":3});
    c["PopupPriority"] = json!({"MainMenu":0,"LegalScreen":1,"SinglePlayerScreen":2,"MultiplayerSelectScreen":3,"ModsEULAScreen":4,"OtherMenu":5,"OptionsMenu":55,"Current":9999,"Default":10000});
    for (i, k) in [
        "ScreenResize",
        "ReloadUI",
        "ReprocessAnchoring",
        "BulkHideUI",
        "BulkShowUI",
        "UnloadUI",
        "RestoreUI",
    ]
    .iter()
    .enumerate()
    {
        c["SystemUpdateUIType"][k] = json!(i);
    }
    c
}
