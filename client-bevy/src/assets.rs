use crate::{Result, require};
use serde_json::{Value as J, json};
use sha2::{Digest, Sha256};
use std::{
    collections::{BTreeMap, BTreeSet},
    path::{Path, PathBuf},
    rc::Rc,
};

pub fn hash(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}
pub fn text(v: &J) -> &str {
    v.as_str().unwrap_or("")
}
pub fn num(v: &J) -> f64 {
    v.as_f64().unwrap_or(0.)
}
pub fn basename(path: &str) -> String {
    path.rsplit(['/', '\\', ':'])
        .next()
        .unwrap_or("")
        .to_ascii_lowercase()
}
pub fn json_file(path: impl AsRef<Path>) -> Result<J> {
    Ok(serde_json::from_slice(&std::fs::read(path)?)?)
}
fn u32le(d: &[u8], p: usize) -> Result<u32> {
    Ok(u32::from_le_bytes(
        d.get(p..p + 4).ok_or("u32 bounds")?.try_into()?,
    ))
}
fn u16le(d: &[u8], p: usize) -> Result<u16> {
    Ok(u16::from_le_bytes(
        d.get(p..p + 2).ok_or("u16 bounds")?.try_into()?,
    ))
}

#[derive(Clone, Default, Debug)]
pub struct Xml {
    pub tag: String,
    pub attr: BTreeMap<String, String>,
    pub children: Vec<Xml>,
}
impl Xml {
    pub fn get(&self, key: &str) -> &str {
        self.attr.get(key).map(String::as_str).unwrap_or("")
    }
    pub fn n(&self, key: &str, default: f64) -> f64 {
        self.attr
            .get(key)
            .and_then(|s| s.parse().ok())
            .unwrap_or(default)
    }
    pub fn child(&self, tag: &str) -> Option<&Xml> {
        self.children.iter().find(|x| x.tag == tag)
    }
    pub fn parse(bytes: &[u8]) -> Result<Self> {
        use quick_xml::events::Event;
        let mut reader = quick_xml::Reader::from_reader(bytes);
        let mut stack = vec![Xml::default()];
        loop {
            let event = reader.read_event()?;
            let empty = matches!(event, Event::Empty(_));
            match event {
                Event::Start(e) | Event::Empty(e) => {
                    require(stack.len() < 256, "XML depth limit")?;
                    let mut x = Xml {
                        tag: String::from_utf8(e.name().as_ref().to_vec())?,
                        ..Default::default()
                    };
                    for a in e.attributes().with_checks(false) {
                        let a = a?;
                        x.attr
                            .entry(String::from_utf8(a.key.as_ref().to_vec())?)
                            .or_insert(a.decode_and_unescape_value(reader.decoder())?.into_owned());
                    }
                    if empty {
                        stack.last_mut().unwrap().children.push(x);
                    } else {
                        stack.push(x);
                    }
                }
                Event::End(_) => {
                    require(stack.len() > 1, "XML unmatched end")?;
                    let x = stack.pop().unwrap();
                    stack.last_mut().unwrap().children.push(x);
                }
                Event::Eof => break,
                Event::DocType(_) => return Err("XML DTD unsupported".into()),
                _ => {}
            }
        }
        require(
            stack.len() == 1 && stack[0].children.len() == 1,
            &format!(
                "XML root/incomplete document: depth={} roots={}",
                stack.len(),
                stack[0].children.len()
            ),
        )?;
        Ok(stack[0].children.remove(0))
    }
}

pub struct Entry {
    pub name: String,
    pub offset: usize,
    pub size: usize,
    pub low: u32,
    pub high: u32,
    pub table: usize,
}
pub struct Fpk {
    pub data: Vec<u8>,
    pub entries: Vec<Entry>,
    pub table_end: usize,
}
impl Fpk {
    pub fn parse(data: Vec<u8>) -> Result<Self> {
        require(
            data.len() >= 14
                && u32le(&data, 0)? == 6
                && &data[4..8] == b"FPK_"
                && u16le(&data, 8)? == 0,
            "unsupported FPK header",
        )?;
        let count = u32le(&data, 10)? as usize;
        require(count <= data.len() / 20, "FPK entry count")?;
        let mut p = 14;
        let mut entries = vec![];
        let mut names = BTreeSet::new();
        for _ in 0..count {
            let table = p;
            let n = u32le(&data, p)? as usize;
            p += 4;
            require(n > 0 && n <= 4096 && p + n <= data.len(), "FPK name bounds")?;
            let name = String::from_utf8(data[p..p + n].to_vec())?;
            p += n;
            require(
                name.is_ascii()
                    && name == name.to_ascii_lowercase()
                    && !name.contains(['/', '\\', '\0'])
                    && names.insert(name.clone()),
                "FPK name",
            )?;
            let pad = (4 - n % 4) % 4;
            for j in 0..pad {
                require(
                    data.get(p) == Some(&(if j == 0 { pad as u8 } else { 0 })),
                    "FPK name padding",
                )?;
                p += 1;
            }
            entries.push(Entry {
                name,
                low: u32le(&data, p)?,
                high: u32le(&data, p + 4)?,
                size: u32le(&data, p + 8)? as usize,
                offset: u32le(&data, p + 12)? as usize,
                table,
            });
            p += 16;
        }
        let table_end = p;
        let mut expected = (p + 3) & !3;
        for e in &entries {
            require(
                e.offset == expected && e.offset <= data.len() && e.size <= data.len() - e.offset,
                "FPK payload range/order",
            )?;
            require(
                data[p..e.offset].iter().all(|b| *b == 0),
                "FPK alignment bytes",
            )?;
            p = e.offset + e.size;
            expected = (p + 3) & !3;
        }
        require(
            expected == data.len() && data[p..].iter().all(|b| *b == 0),
            "FPK final length/padding",
        )?;
        Ok(Self {
            data,
            entries,
            table_end,
        })
    }
    pub fn extract(&self, name: &str) -> Result<Vec<u8>> {
        let e = self
            .entries
            .iter()
            .find(|e| e.name == name)
            .ok_or_else(|| format!("FPK missing {name}"))?;
        Ok(self.data[e.offset..e.offset + e.size].to_vec())
    }
}

#[derive(Clone, Default)]
pub struct Texture {
    pub w: usize,
    pub h: usize,
    pub tile: usize,
    pub bpp: usize,
    pub format: String,
    pub raw: Vec<u8>,
    pub rgba: Vec<u8>,
    pub header: J,
}
impl Texture {
    pub fn decode(d: &[u8], pixels: bool) -> Result<Self> {
        require(d.len() >= 128 && &d[..4] == b"DDS ", "DDS signature/size")?;
        let (header, pf, four, bits) = (u32le(d, 4)?, u32le(d, 80)?, u32le(d, 84)?, u32le(d, 88)?);
        let (w, h) = (u32le(d, 16)? as usize, u32le(d, 12)? as usize);
        require(
            (header == 124 || header == 24)
                && u32le(d, 76)? == 32
                && w > 0
                && h > 0
                && w <= 16384
                && h <= 16384,
            "DDS header/dimensions",
        )?;
        let masks = [u32le(d, 92)?, u32le(d, 96)?, u32le(d, 100)?, u32le(d, 104)?];
        let format = if pf & 4 != 0 && four != 0 {
            match four {
                0x31545844 => "DXT1".into(),
                0x33545844 => "DXT3".into(),
                0x35545844 => "DXT5".into(),
                0..256 => format!("D3DFMT_{four}"),
                _ => return Err("unsupported DDS FourCC".into()),
            }
        } else if pf == 2 && bits == 8 && masks[3] == 255 {
            "A8".into()
        } else if pf & 0x20000 != 0 && bits == 8 && masks[0] == 255 {
            "L8".into()
        } else if pf & 0x20000 != 0 && bits == 16 && masks[0] == 65535 {
            "L16".into()
        } else if bits == 32 && masks == [0xff0000, 0xff00, 0xff, 0xff000000] {
            "BGRA8".into()
        } else {
            "MASKED_UNKNOWN".into()
        };
        let tile = if &d[116..118] == b"BC" {
            let n = usize::from_str_radix(std::str::from_utf8(&d[118..121])?, 16)?;
            require(n.is_power_of_two(), "DDS tile marker")?;
            n
        } else {
            0
        };
        let mut t = Self {
            w,
            h,
            tile,
            format,
            ..Default::default()
        };
        t.header = json!({"pixel_format_size":32,"pixel_flags":pf,"fourcc_hex":hex(&d[84..88]),"rgb_bit_count":bits,"masks":masks,"caps":u32le(d,108)?,"caps2":u32le(d,112)?,"reserved_116_120_hex":hex(&d[116..121]),"format":t.format});
        for (i, name) in [
            "header_size",
            "flags",
            "height",
            "width",
            "pitch_or_linear_size",
            "depth",
            "mip_count",
        ]
        .iter()
        .enumerate()
        {
            t.header[name] = json!(u32le(d, 4 + 4 * i)?);
        }
        if tile > 0 {
            t.header["tile_size"] = json!(tile);
        }
        if header != 124 {
            t.header["nonstandard_header_size"] = json!(true);
        }
        if !pixels {
            return Ok(t);
        }
        require(
            matches!(
                t.format.as_str(),
                "DXT1" | "DXT3" | "DXT5" | "BGRA8" | "A8" | "L8" | "L16" | "D3DFMT_36"
            ),
            "UNKNOWN DDS/FIC pixel interpretation; no success fallback",
        )?;
        let dxt = t.format.starts_with("DXT");
        let stride = if t.format == "DXT1" { 8 } else { 16 };
        t.bpp = match t.format.as_str() {
            "BGRA8" => 4,
            "L16" => 2,
            "D3DFMT_36" => 8,
            _ => 1,
        };
        let count = if dxt {
            w.div_ceil(4) * h.div_ceil(4) * stride
        } else {
            w * h * t.bpp
        };
        require(count <= d.len() - 128, "DDS base payload truncated")?;
        t.raw = d[128..128 + count].to_vec();
        t.rgba = vec![0; w * h * 4];
        if !dxt {
            for (src, out) in t.raw.chunks_exact(t.bpp).zip(t.rgba.chunks_exact_mut(4)) {
                match t.format.as_str() {
                    "BGRA8" => out.copy_from_slice(&[src[2], src[1], src[0], src[3]]),
                    "A8" => out.copy_from_slice(&[255, 255, 255, src[0]]),
                    "D3DFMT_36" => out.copy_from_slice(&[src[1], src[3], src[5], src[7]]),
                    _ => {
                        out.copy_from_slice(&[src[t.bpp - 1], src[t.bpp - 1], src[t.bpp - 1], 255])
                    }
                }
            }
        } else {
            for by in 0..h.div_ceil(4) {
                for bx in 0..w.div_ceil(4) {
                    let p = (by * w.div_ceil(4) + bx) * stride;
                    let cp = p + if stride == 8 { 0 } else { 8 };
                    let c0 = u16le(&t.raw, cp)?;
                    let c1 = u16le(&t.raw, cp + 2)?;
                    let indices = u32le(&t.raw, cp + 4)?;
                    let rgb = |c: u16| {
                        [
                            (((c as u32 >> 11) & 31) * 255 / 31) as u8,
                            (((c as u32 >> 5) & 63) * 255 / 63) as u8,
                            ((c as u32 & 31) * 255 / 31) as u8,
                            255,
                        ]
                    };
                    let mut colors = [rgb(c0), rgb(c1), [0, 0, 0, 255], [0; 4]];
                    if c0 > c1 || stride != 8 {
                        for k in 0..3 {
                            colors[2][k] =
                                ((2 * colors[0][k] as u16 + colors[1][k] as u16) / 3) as u8;
                            colors[3][k] =
                                ((colors[0][k] as u16 + 2 * colors[1][k] as u16) / 3) as u8;
                        }
                        colors[3][3] = 255;
                    } else {
                        for k in 0..3 {
                            colors[2][k] = ((colors[0][k] as u16 + colors[1][k] as u16) / 2) as u8;
                        }
                    }
                    let mut alpha = [0u8; 8];
                    let mut ai = 0u64;
                    if t.format == "DXT5" {
                        alpha[0] = t.raw[p];
                        alpha[1] = t.raw[p + 1];
                        for k in 0..6 {
                            ai |= (t.raw[p + 2 + k] as u64) << (8 * k);
                        }
                        let n = if alpha[0] > alpha[1] { 7 } else { 5 };
                        for k in 1..n {
                            alpha[k + 1] =
                                (((n - k) * alpha[0] as usize + k * alpha[1] as usize) / n) as u8;
                        }
                        if n == 5 {
                            alpha[7] = 255;
                        }
                    }
                    for i in 0..16 {
                        let (x, y) = (bx * 4 + i % 4, by * 4 + i / 4);
                        if x >= w || y >= h {
                            continue;
                        }
                        let out = &mut t.rgba[(y * w + x) * 4..(y * w + x + 1) * 4];
                        out.copy_from_slice(&colors[((indices >> (2 * i)) & 3) as usize]);
                        if t.format == "DXT3" {
                            out[3] = ((t.raw[p + i / 2] >> (4 * (i % 2))) & 15) * 17;
                        } else if t.format == "DXT5" {
                            out[3] = alpha[((ai >> (3 * i)) & 7) as usize];
                        }
                    }
                }
            }
        }
        Ok(t)
    }
    pub fn reconstruct(a: &Self, idx: &Self, zero: bool) -> Result<Self> {
        require(
            a.tile > 0
                && idx.tile == a.tile
                && matches!(a.format.as_str(), "A8" | "BGRA8")
                && a.w % a.tile == 0
                && a.h % a.tile == 0
                && matches!(idx.format.as_str(), "L8" | "L16"),
            "tile pair dimensions/format",
        )?;
        let (w, h) = (idx.w * a.tile, idx.h * a.tile);
        require(w <= 16384 && h <= 16384, "logical texture limit")?;
        let mut t = Self {
            w,
            h,
            bpp: a.bpp,
            format: a.format.clone(),
            raw: vec![0; w * h * a.bpp],
            rgba: vec![0; w * h * 4],
            ..Default::default()
        };
        let cols = a.w / a.tile;
        for y in 0..idx.h {
            for x in 0..idx.w {
                let off = (y * idx.w + x) * idx.bpp;
                let tile = if idx.bpp == 1 {
                    idx.raw[off] as usize
                } else {
                    u16le(&idx.raw, off)? as usize
                };
                require(tile < cols * (a.h / a.tile), "tile index bounds")?;
                if zero && tile == 0 {
                    continue;
                }
                for yy in 0..a.tile {
                    for xx in 0..a.tile {
                        let dest = (y * a.tile + yy) * w + x * a.tile + xx;
                        let src = (tile / cols * a.tile + yy) * a.w + tile % cols * a.tile + xx;
                        t.rgba[dest * 4..dest * 4 + 4]
                            .copy_from_slice(&a.rgba[src * 4..src * 4 + 4]);
                        t.raw[dest * a.bpp..(dest + 1) * a.bpp]
                            .copy_from_slice(&a.raw[src * a.bpp..(src + 1) * a.bpp]);
                    }
                }
            }
        }
        Ok(t)
    }
}
fn hex(d: &[u8]) -> String {
    d.iter().map(|b| format!("{b:02x}")).collect()
}

#[derive(Clone, Debug)]
pub struct Glyph {
    pub ch: u32,
    pub u: i32,
    pub v: i32,
    pub w: i32,
    pub h: i32,
    pub a: i32,
    pub b: i32,
    pub c: i32,
    pub ox: i32,
    pub oy: i32,
}
impl Glyph {
    pub fn advance(&self) -> i32 {
        self.a + self.b + self.c
    }
}
#[derive(Clone)]
pub struct Font {
    pub xml: Xml,
    pub w: i32,
    pub h: i32,
    pub ascent: i32,
    pub descent: i32,
    pub ascadj: i32,
    pub spacing: i32,
    pub glyphs: BTreeMap<u32, Glyph>,
    pub textures: BTreeMap<String, String>,
    pub layers: BTreeMap<String, Vec<Xml>>,
}
impl Font {
    pub fn parse(bytes: &[u8]) -> Result<Self> {
        let xml = Xml::parse(bytes)?;
        require(xml.tag == "glyphgen", "ggxml root")?;
        let tx = xml.child("textures").ok_or("ggxml textures")?;
        let gs = xml.child("glyphs").ok_or("ggxml glyphs")?;
        let mut f = Self {
            w: tx.n("width", 0.) as i32,
            h: tx.n("height", 0.) as i32,
            ascent: gs.n("ascent", 0.) as i32,
            descent: gs.n("descent", 0.) as i32,
            ascadj: gs.n("ascadj", 2.) as i32,
            spacing: gs.n("spacing", 0.) as i32,
            glyphs: BTreeMap::new(),
            textures: BTreeMap::new(),
            layers: BTreeMap::new(),
            xml: xml.clone(),
        };
        require(f.w > 0 && f.h > 0, "ggxml dimensions")?;
        for x in &gs.children {
            if x.tag == "glyph" {
                let ch = x.n("ch", 0.) as u32;
                f.glyphs.insert(
                    ch,
                    Glyph {
                        ch,
                        u: x.n("u", 0.) as i32,
                        v: x.n("v", 0.) as i32,
                        w: x.n("width", 0.) as i32,
                        h: x.n("height", 0.) as i32,
                        a: x.n("a", 0.) as i32,
                        b: x.n("b", 0.) as i32,
                        c: x.n("c", 0.) as i32,
                        ox: x.n("originx", 0.) as i32,
                        oy: x.n("originy", 0.) as i32,
                    },
                );
            }
        }
        for x in &tx.children {
            f.textures.insert(x.get("name").into(), x.get("src").into());
        }
        if let Some(styles) = xml.child("styles") {
            for st in &styles.children {
                if let Some(ls) = st.child("layers") {
                    f.layers.insert(st.get("name").into(), ls.children.clone());
                }
            }
        }
        Ok(f)
    }
    pub fn glyph(&self, ch: u32) -> Result<&Glyph> {
        self.glyphs
            .get(&ch)
            .or_else(|| self.glyphs.get(&32))
            .ok_or_else(|| "font lacks requested and fallback space glyph".into())
    }
    pub fn baseline(&self) -> i32 {
        self.ascent - self.ascadj
    }
    pub fn line_step(&self) -> i32 {
        ((self.ascent + self.descent) as f64 * 1.2) as i32
    }
}

pub struct Vfs {
    pub install: PathBuf,
    pub mods: PathBuf,
    pub user: PathBuf,
    pub manifest: J,
    pub reads: Vec<J>,
    pub includes: Vec<String>,
    pub unresolved: Vec<J>,
    packages: BTreeMap<String, Fpk>,
    images: BTreeMap<String, Rc<Texture>>,
    fonts: BTreeMap<String, Rc<Font>>,
    candidates: BTreeMap<String, Vec<J>>,
    selected: BTreeMap<String, String>,
    recorded: BTreeSet<String>,
}
impl Vfs {
    pub fn new(install: &str, mods: &str) -> Result<Self> {
        let manifest = json_file("client/spec/m1-main-menu-assets.json")?;
        let mut v = Self {
            install: install.into(),
            mods: mods.into(),
            user: Path::new(mods).parent().unwrap_or(Path::new("")).into(),
            manifest,
            reads: vec![],
            includes: vec![],
            unresolved: vec![],
            packages: BTreeMap::new(),
            images: BTreeMap::new(),
            fonts: BTreeMap::new(),
            candidates: BTreeMap::new(),
            selected: BTreeMap::new(),
            recorded: BTreeSet::new(),
        };
        for f in v.manifest["files"].as_array().ok_or("M1 files")? {
            v.candidates
                .entry(basename(text(&f["path"])))
                .or_default()
                .push(f.clone());
        }
        for f in v.manifest["visible_texture_metrics"]
            .as_array()
            .ok_or("M1 visible metrics")?
        {
            v.selected
                .insert(basename(text(&f["request"])), text(&f["candidate"]).into());
        }
        for (k, p) in [
            ("frontend.xml", "game/Assets/UI/FrontEnd/FrontEnd.xml"),
            (
                "frontend.lua",
                "game/Assets/DLC/UI_bc1/FrontEnd/FrontEnd.lua",
            ),
            (
                "mainmenu.xml",
                "game/Assets/DLC/Expansion/UI/FrontEnd/MainMenu.xml",
            ),
            ("mainmenu.lua", "game/Assets/UI/FrontEnd/MainMenu.lua"),
            (
                "optionsmenu.xml",
                "game/Assets/DLC/UI_4K/Fonts/OptionsMenu.xml",
            ),
            (
                "optionsmenu.lua",
                "game/Assets/DLC/UI_4K/Fonts/OptionsMenu.lua",
            ),
        ] {
            v.selected.insert(k.into(), p.into());
        }
        v.refresh_includes();
        Ok(v)
    }
    pub fn refresh_includes(&mut self) {
        self.includes.clear();
        self.unresolved.clear();
        for k in self.candidates.keys().filter(|k| k.ends_with(".lua")) {
            match self.resolve(k) {
                Ok(p) => self.includes.push(p),
                Err(e) => self
                    .unresolved
                    .push(json!({"key":k,"reason":e.to_string(),"candidates":self.candidates[k]})),
            }
        }
    }
    pub fn physical(&self, p: &str) -> Result<PathBuf> {
        require(
            !p.contains("..") && !p.contains(':') && !p.contains('\\'),
            "VFS parent/absolute path forbidden",
        )?;
        let (root, tail) = p.split_once('/').ok_or("VFS missing root")?;
        Ok(match root {
            "game" => &self.install,
            "mods" => &self.mods,
            "user" => &self.user,
            _ => return Err("VFS unknown root".into()),
        }
        .join(tail))
    }
    pub fn read(&mut self, p: &str) -> Result<Vec<u8>> {
        let key = basename(p);
        let ext = key.rsplit('.').next().unwrap_or("");
        require(
            matches!(
                ext,
                "xml" | "lua" | "ggxml" | "dds" | "db" | "sql" | "fic" | "fpk"
            ),
            "VFS refuses non-data input",
        )?;
        let data = if let Some((pkg, entry)) = p.split_once("::") {
            if !self.packages.contains_key(pkg) {
                let file = Fpk::parse(std::fs::read(self.physical(pkg)?)?)?;
                self.packages.insert(pkg.into(), file);
            }
            self.packages[pkg].extract(entry)?
        } else {
            std::fs::read(self.physical(p)?)?
        };
        let digest = hash(&data);
        if let Some(c) = self.candidates.get(&key) {
            for e in c {
                if text(&e["path"]) == p {
                    require(
                        text(&e["sha256"]) == digest && num(&e["bytes"]) as usize == data.len(),
                        &format!("C2 source identity changed: {p}"),
                    )?;
                }
            }
        }
        if self.recorded.insert(p.into()) {
            self.reads.push(json!({"path":p,"bytes":data.len(),"sha256":digest,"selection":"conditional C2 M1 profile; native mount winner NOT VERIFIED"}));
        }
        Ok(data)
    }
    pub fn resolve(&self, request: &str) -> Result<String> {
        let key = basename(request);
        if let Some(p) = self.selected.get(&key) {
            return Ok(p.clone());
        }
        let c = self
            .candidates
            .get(&key)
            .ok_or_else(|| format!("asset absent from M1 candidate manifest: {request}"))?;
        require(
            c.iter().all(|e| e["sha256"] == c[0]["sha256"]),
            &format!("UNKNOWN mount winner for {request}"),
        )?;
        Ok(text(&c[0]["path"]).into())
    }
    pub fn texture(&mut self, request: &str) -> Result<Rc<Texture>> {
        let p = self.resolve(request)?;
        if let Some(t) = self.images.get(&p) {
            return Ok(t.clone());
        }
        let mut t = Texture::decode(&self.read(&p)?, true)?;
        if t.tile > 0 {
            let ip = format!("{}-index.dds", &p[..p.len() - 4]);
            require(
                self.candidates
                    .get(&basename(&ip))
                    .is_some_and(|c| c.iter().any(|e| text(&e["path"]) == ip)),
                "selected tiled texture lacks same-source index",
            )?;
            t = Texture::reconstruct(&t, &Texture::decode(&self.read(&ip)?, true)?, false)?;
        }
        let t = Rc::new(t);
        self.images.insert(p, t.clone());
        Ok(t)
    }
    pub fn font(&mut self, name: &str) -> Result<Rc<Font>> {
        let p = self.resolve(&format!("{name}.ggxml"))?;
        if let Some(f) = self.fonts.get(&p) {
            return Ok(f.clone());
        }
        let f = Rc::new(Font::parse(&self.read(&p)?)?);
        self.fonts.insert(p, f.clone());
        Ok(f)
    }
    pub fn xml(&mut self, p: &str) -> Result<Xml> {
        Xml::parse(&self.read(p)?).map_err(|e| format!("{p}: {e}").into())
    }
    pub fn context(&self, instance: &str) -> Option<J> {
        self.manifest["startup_postorder_conditional"]
            .as_array()?
            .iter()
            .find(|e| text(&e["instance_path"]) == instance)
            .cloned()
    }
}

pub fn self_test() -> Result<()> {
    require(
        Xml::parse(b"<Grid Offset='38,54' Offset='14,0'/>")?.get("Offset") == "38,54",
        "duplicate XML first wins",
    )?;
    require(
        Xml::parse(b"\xef\xbb\xbf<Context><Grid /></Context>")?
            .children
            .len()
            == 1,
        "BOM and empty XML child",
    )?;
    require(
        Xml::parse(b"<Grid>").is_err()
            && Fpk::parse(vec![0; 14]).is_err()
            && Texture::decode(&[0; 128], true).is_err(),
        "parser rejection",
    )?;
    require(
        hash(&[]) == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        "SHA256 empty",
    )?;
    for kind in [1, 3, 5] {
        let mut d = vec![0; 128 + if kind == 1 { 8 } else { 16 }];
        d[..4].copy_from_slice(b"DDS ");
        d[4] = 124;
        d[12] = 4;
        d[16] = 4;
        d[76] = 32;
        d[80] = 4;
        d[84..88].copy_from_slice(b"DXT1");
        d[87] = b'0' + kind;
        let cp = if kind == 1 { 128 } else { 136 };
        d[cp + 1] = 248;
        if kind == 3 {
            d[128..136].fill(255);
        }
        if kind == 5 {
            d[128] = 255;
        }
        let t = Texture::decode(&d, true)?;
        require(t.rgba[..4] == [255, 0, 0, 255], "DXT red block")?;
        d.truncate(128);
        require(
            Texture::decode(&d, true).is_err(),
            "truncated DXT rejection",
        )?;
    }
    let f=Font::parse(b"<glyphgen><textures width='8' height='8'/><glyphs ascent='11' descent='2'><glyph ch='32' b='3'/><glyph ch='65' a='1' b='4' c='2' width='4' height='5'/></glyphs></glyphgen>")?;
    require(
        f.baseline() == 9 && f.glyph(65)?.advance() == 7 && f.glyph(9731)?.ch == 32,
        "ggxml defaults/fallback",
    )
}
