use crate::{J, Result, assets, bytes, codec, json, require, u16le, u32le};
use std::collections::{BTreeMap, BTreeSet};
pub type Ref = (usize, usize);
#[derive(Clone)]
pub struct Section {
    pub words: [u32; 11],
    pub data: Vec<u8>,
    pub fixups: Vec<[u32; 3]>,
}
#[derive(Clone)]
struct Member {
    kind: u32,
    name: String,
    child: Option<Ref>,
    count: usize,
    fixed_array: bool,
}
pub struct Granny {
    pub header: [u32; 18],
    pub sections: Vec<Section>,
    refs: BTreeMap<Ref, Ref>,
    dictionary: BTreeMap<u32, String>,
    types: BTreeMap<Ref, Vec<Member>>,
    sizes: BTreeMap<Ref, usize>,
    objects: BTreeMap<(Ref, Ref), J>,
    active: BTreeSet<(Ref, Ref)>,
    sizing: BTreeSet<Ref>,
    pub root: J,
}
impl Granny {
    pub fn new(data: &[u8], dictionary: BTreeMap<u32, String>) -> Result<Self> {
        require(
            bytes(data, 0, 16)?
                == [
                    0x29, 0xde, 0x6c, 0xc0, 0xba, 0xa4, 0x53, 0x2b, 0x25, 0xf5, 0xb7, 0xa5, 0xf6,
                    0x66, 0xe2, 0xee,
                ],
            "GR2 magic",
        )?;
        let mut header = [0; 18];
        for (i, v) in header.iter_mut().enumerate() {
            *v = u32le(data, 32 + 4 * i)?;
        }
        require(
            header[0] == 7 && header[1] as usize == data.len() && header[4] > 0 && header[4] <= 64,
            "GR2 version/size/sections",
        )?;
        require(
            codec::crc32(bytes(data, 104, data.len() - 104)?) == header[2],
            "GR2 CRC",
        )?;
        let table = 32usize
            .checked_add(header[3] as usize)
            .ok_or("section table overflow")?;
        bytes(data, table, header[4] as usize * 44)?;
        require(
            u32le(data, 16)? as usize >= table + header[4] as usize * 44
                && u32le(data, 16)? as usize <= data.len(),
            "header extent",
        )?;
        let mut sections = vec![];
        for i in 0..header[4] as usize {
            let mut w = [0; 11];
            for (j, v) in w.iter_mut().enumerate() {
                *v = u32le(data, table + i * 44 + j * 4)?;
            }
            require(
                w[3] <= 32 * 1024 * 1024 && w[5] <= w[6] && w[6] <= w[3],
                "section bounds",
            )?;
            let stored = bytes(data, w[1] as usize, w[2] as usize)?;
            let decoded = match w[0] {
                0 => {
                    require(w[2] == w[3], "stored section length")?;
                    stored.to_vec()
                }
                2 => {
                    if w[3] == 0 {
                        Vec::new()
                    } else {
                        codec::decode(stored, [w[5] as usize, w[6] as usize, w[3] as usize])
                            .map_err(|e| format!("section {i}: {e}"))?
                    }
                }
                _ => return Err("unsupported GR2 compression".into()),
            };
            require(
                w[8] as usize <= data.len() / 12 && w[10] as usize <= data.len() / 16,
                "section list count",
            )?;
            let fix = bytes(data, w[7] as usize, w[8] as usize * 12)?;
            let mut fixups = vec![];
            for j in 0..w[8] as usize {
                fixups.push([
                    u32le(fix, j * 12)?,
                    u32le(fix, j * 12 + 4)?,
                    u32le(fix, j * 12 + 8)?,
                ]);
            }
            // Little-endian file fields already have host byte order; marshalling is validated separately.
            bytes(data, w[9] as usize, w[10] as usize * 16)?;
            sections.push(Section {
                words: w,
                data: decoded,
                fixups,
            });
        }
        let mut refs = BTreeMap::new();
        for (s, section) in sections.iter().enumerate() {
            for &[p, d, q] in &section.fixups {
                bytes(&section.data, p as usize, 4)?;
                let dest = sections.get(d as usize).ok_or("fixup target section")?;
                require((q as usize) < dest.data.len(), "fixup target offset")?;
                require(
                    refs.insert((s, p as usize), (d as usize, q as usize))
                        .is_none(),
                    "duplicate source fixup",
                )?;
            }
            for j in 0..section.words[10] as usize {
                let p = section.words[9] as usize + j * 16;
                let count = u32le(data, p)?;
                let source = u32le(data, p + 4)?;
                require(
                    count <= 100000 && (source as usize) < section.data.len(),
                    "marshalling extent",
                )?;
                let type_section = u32le(data, p + 8)? as usize;
                let type_offset = u32le(data, p + 12)? as usize;
                require(
                    type_offset
                        < sections
                            .get(type_section)
                            .ok_or("marshalling type section")?
                            .data
                            .len(),
                    "marshalling type offset",
                )?;
            }
        }
        Ok(Self {
            header,
            sections,
            refs,
            dictionary,
            types: BTreeMap::new(),
            sizes: BTreeMap::new(),
            objects: BTreeMap::new(),
            active: BTreeSet::new(),
            sizing: BTreeSet::new(),
            root: J::Null,
        })
    }
    fn data(&self, p: Ref, count: usize) -> Result<&[u8]> {
        bytes(
            &self.sections.get(p.0).ok_or("section reference")?.data,
            p.1,
            count,
        )
    }
    fn word(&self, p: Ref) -> Result<u32> {
        u32le(self.data(p, 4)?, 0)
    }
    fn reference(&self, p: Ref) -> Result<Option<Ref>> {
        if let Some(&r) = self.refs.get(&p) {
            return Ok(Some(r));
        }
        require(self.word(p)? == 0, "unresolved nonzero reference")?;
        Ok(None)
    }
    fn required_ref(&self, p: Ref) -> Result<Ref> {
        self.reference(p)?.ok_or("null required reference".into())
    }
    fn string(&self, p: Ref) -> Result<String> {
        if let Some(&r) = self.refs.get(&p) {
            let rest = self
                .sections
                .get(r.0)
                .ok_or("string section")?
                .data
                .get(r.1..)
                .ok_or("string position")?;
            let n = rest
                .iter()
                .take(65536)
                .position(|&b| b == 0)
                .ok_or("unterminated/long string")?;
            return Ok(std::str::from_utf8(&rest[..n])?.to_owned());
        }
        let token = self.word(p)?;
        if token == 0 {
            return Ok(String::new());
        }
        self.dictionary
            .get(&token)
            .cloned()
            .ok_or_else(|| format!("missing dictionary token {token:08x}").into())
    }
    fn members(&mut self, t: Ref) -> Result<Vec<Member>> {
        if let Some(v) = self.types.get(&t) {
            return Ok(v.clone());
        }
        let mut members = vec![];
        for i in 0..=128 {
            let p = (t.0, t.1 + i * 32);
            let kind = self.word(p)?;
            if kind == 0 {
                self.types.insert(t, members.clone());
                return Ok(members);
            }
            require(
                i < 128 && (1..=22).contains(&kind) && kind != 6,
                "descriptor member kind/count",
            )?;
            let name = self.string((p.0, p.1 + 4))?;
            require(
                !members.iter().any(|m: &Member| m.name == name),
                "duplicate member name",
            )?;
            members.push(Member {
                kind,
                name,
                child: self.reference((p.0, p.1 + 8))?,
                count: (self.word((p.0, p.1 + 12))? as usize).max(1),
                fixed_array: self.word((p.0, p.1 + 12))? != 0,
            });
        }
        Err("unterminated descriptor".into())
    }
    fn member_size(&mut self, m: &Member) -> Result<usize> {
        Ok(match m.kind {
            1 => self.size(m.child.ok_or("inline child type")?)?,
            2 | 8 | 10 | 19 | 20 | 22 => 4,
            3 | 4 | 5 => 8,
            7 => 12,
            9 => 68,
            11..=14 => 1,
            15..=18 | 21 => 2,
            _ => return Err("member size".into()),
        })
    }
    fn size(&mut self, t: Ref) -> Result<usize> {
        if let Some(&n) = self.sizes.get(&t) {
            return Ok(n);
        }
        require(
            self.sizing.len() < 64 && self.sizing.insert(t),
            "cyclic/deep type size",
        )?;
        let mut n = 0usize;
        for m in self.members(t)? {
            require(m.count <= 100000, "fixed array limit")?;
            n = n
                .checked_add(
                    self.member_size(&m)?
                        .checked_mul(m.count)
                        .ok_or("type size overflow")?,
                )
                .ok_or("type size overflow")?;
        }
        self.sizing.remove(&t);
        self.sizes.insert(t, n);
        Ok(n)
    }
    fn object(&mut self, t: Ref, p: Ref, depth: usize) -> Result<J> {
        require(depth <= 64, "object traversal depth")?;
        if let Some(v) = self.objects.get(&(t, p)) {
            return Ok(v.clone());
        }
        require(self.active.insert((t, p)), "cyclic object traversal")?;
        let n = self.size(t)?;
        self.data(p, n)?;
        let mut offset = p.1;
        let mut out = serde_json::Map::new();
        for m in self.members(t)? {
            let step = self.member_size(&m)?;
            let mut values = vec![];
            for _ in 0..m.count {
                values.push(self.value(&m, (p.0, offset), depth + 1)?);
                offset += step;
            }
            out.insert(
                m.name,
                if !m.fixed_array {
                    values.remove(0)
                } else {
                    json!(values)
                },
            );
        }
        let result = J::Object(out);
        self.active.remove(&(t, p));
        self.objects.insert((t, p), result.clone());
        Ok(result)
    }
    fn value(&mut self, m: &Member, p: Ref, depth: usize) -> Result<J> {
        match m.kind {
            1 => self.object(m.child.ok_or("child type")?, p, depth),
            2 => match self.reference(p)? {
                Some(r) => self.object(m.child.ok_or("child type")?, r, depth),
                None => Ok(J::Null),
            },
            3 | 4 | 7 => {
                let (t, count, slot) = if m.kind == 7 {
                    (
                        self.reference(p)?,
                        self.word((p.0, p.1 + 4))?,
                        (p.0, p.1 + 8),
                    )
                } else {
                    (m.child, self.word(p)?, (p.0, p.1 + 4))
                };
                require(count <= 100000, "array element limit")?;
                let r = self.reference(slot)?;
                if count == 0 {
                    return Ok(json!([]));
                }
                let r = r.ok_or("null nonempty array")?;
                let t = t.ok_or("array type")?;
                let step = if m.kind == 4 { 4 } else { self.size(t)? };
                self.data(
                    r,
                    step.checked_mul(count as usize)
                        .ok_or("array byte overflow")?,
                )?;
                let mut values = vec![];
                for i in 0..count as usize {
                    let ptr = (r.0, r.1 + i * step);
                    let ptr = if m.kind == 4 {
                        self.required_ref(ptr)?
                    } else {
                        ptr
                    };
                    values.push(self.object(t, ptr, depth)?);
                }
                Ok(json!(values))
            }
            5 => {
                let t = self.reference(p)?;
                let r = self.reference((p.0, p.1 + 4))?;
                match (t, r) {
                    (Some(t), Some(r)) => self.object(t, r, depth),
                    (None, None) => Ok(J::Null),
                    _ => Err("partial variant".into()),
                }
            }
            8 => Ok(json!(self.string(p)?)),
            9 => {
                let mut f = vec![];
                for i in 0..16 {
                    f.push(self.float((p.0, p.1 + 4 + i * 4))?);
                }
                Ok(
                    json!({"Flags":self.word(p)?,"Position":f[..3],"Orientation":f[3..7],"ScaleShear":f[7..]}),
                )
            }
            10 => Ok(json!(self.float(p)?)),
            11 | 13 => Ok(json!(self.data(p, 1)?[0] as i8)),
            12 | 14 => Ok(json!(self.data(p, 1)?[0])),
            15 | 17 => Ok(json!(u16le(self.data(p, 2)?, 0)? as i16)),
            16 | 18 => Ok(json!(u16le(self.data(p, 2)?, 0)?)),
            19 => Ok(json!(self.word(p)? as i32)),
            20 => Ok(json!(self.word(p)?)),
            21 => {
                let b = u16le(self.data(p, 2)?, 0)?;
                let sign = if b & 0x8000 == 0 { 1. } else { -1. };
                let exponent = (b >> 10) & 31;
                let fraction = (b & 1023) as f64;
                require(exponent != 31, "nonfinite half")?;
                Ok(json!(
                    sign * if exponent == 0 {
                        fraction * 2f64.powi(-24)
                    } else {
                        (1. + fraction / 1024.) * 2f64.powi(exponent as i32 - 15)
                    }
                ))
            }
            22 => {
                self.reference(p)?;
                Ok(J::Null)
            }
            _ => Err("unsupported member".into()),
        }
    }
    fn float(&self, p: Ref) -> Result<f64> {
        let f = f32::from_bits(self.word(p)?) as f64;
        require(f.is_finite(), "nonfinite GR2 float")?;
        Ok(f)
    }
    pub fn graph(&mut self) -> Result<&J> {
        if self.root.is_null() {
            self.root = self.object(
                (self.header[5] as usize, self.header[6] as usize),
                (self.header[7] as usize, self.header[8] as usize),
                0,
            )?;
        }
        Ok(&self.root)
    }
    pub fn dictionary(&mut self) -> Result<(BTreeMap<u32, String>, Vec<String>)> {
        let root = self.graph()?;
        require(root["DatabaseCRC"] == 2, "GSD pairing marker")?;
        let mut map = BTreeMap::new();
        let mut values = vec![];
        for row in crate::array(&root["Strings"])? {
            let value = if row.is_string() {
                row.as_str().unwrap()
            } else {
                row.as_object()
                    .ok_or("GSD string row")?
                    .values()
                    .next()
                    .and_then(J::as_str)
                    .ok_or("GSD string member")?
            };
            require(
                map.insert(!codec::crc32(value.as_bytes()), value.to_owned())
                    .is_none(),
                "dictionary hash collision",
            )?;
            values.push(value.to_owned());
        }
        Ok((map, values))
    }
    pub fn section_result(&self, n: usize) -> Result<J> {
        let s = self.sections.get(n).ok_or("section index")?;
        Ok(
            json!({"compression":s.words[0],"decoded_bytes":s.data.len(),"sha256":assets::hash(&s.data),"stops":[s.words[5],s.words[6],s.words[3]]}),
        )
    }
    pub fn fixup_result(&self, n: usize) -> Result<J> {
        let s = self.sections.get(n).ok_or("section index")?;
        let data: Vec<u8> = s
            .fixups
            .iter()
            .flatten()
            .flat_map(|v| v.to_le_bytes())
            .collect();
        Ok(
            json!({"count":s.fixups.len(),"sha256":assets::hash(&data),"all_references_in_bounds":true,"duplicate_sources":0}),
        )
    }
}
pub fn scalar(v: &J) -> &J {
    if let Some(o) = v.as_object() {
        if o.len() == 1 {
            return o.values().next().unwrap();
        }
    }
    v
}
pub fn values(v: &J) -> Result<Vec<f64>> {
    crate::array(v)?
        .iter()
        .map(|x| crate::number(scalar(x)))
        .collect()
}
