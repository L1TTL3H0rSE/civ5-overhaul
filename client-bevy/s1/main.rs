#![allow(dead_code)]
use serde_json::{Value as J, json};
use std::{
    collections::BTreeMap,
    io::{Read, Seek, SeekFrom},
    path::Path,
};
#[path = "../src/assets.rs"]
mod assets;
mod codec;
mod granny;
mod model;
mod scene;
mod scene_data;
mod terrain;
mod vectors;
pub type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
pub fn require(ok: bool, message: &str) -> Result<()> {
    if ok { Ok(()) } else { Err(message.into()) }
}
pub fn array(v: &J) -> Result<&Vec<J>> {
    v.as_array().ok_or("expected array".into())
}
pub fn number(v: &J) -> Result<f64> {
    v.as_f64()
        .filter(|x| x.is_finite())
        .ok_or("expected finite number".into())
}
pub fn integer(v: &J) -> Result<usize> {
    Ok(usize::try_from(
        v.as_u64().ok_or("expected unsigned integer")?,
    )?)
}
pub fn string(v: &J) -> Result<&str> {
    v.as_str().ok_or("expected string".into())
}
pub fn bytes(d: &[u8], p: usize, n: usize) -> Result<&[u8]> {
    d.get(p..p.checked_add(n).ok_or("extent overflow")?)
        .ok_or("byte range".into())
}
pub fn u32le(d: &[u8], p: usize) -> Result<u32> {
    Ok(u32::from_le_bytes(bytes(d, p, 4)?.try_into()?))
}
pub fn u16le(d: &[u8], p: usize) -> Result<u16> {
    Ok(u16::from_le_bytes(bytes(d, p, 2)?.try_into()?))
}
fn checked_file(path: &Path, expected: u64) -> Result<Vec<u8>> {
    require(
        std::fs::metadata(path)?.len() == expected,
        "manifest file extent before allocation",
    )?;
    let data = std::fs::read(path)?;
    require(
        data.len() as u64 == expected,
        "file extent changed during read",
    )?;
    Ok(data)
}

pub struct Inputs {
    pub files: BTreeMap<String, Vec<u8>>,
    pub hashes: BTreeMap<String, String>,
    pub read_bytes: usize,
}
struct StreamPack {
    file: std::fs::File,
    entries: BTreeMap<String, (u64, usize)>,
    table_bytes: usize,
}
impl StreamPack {
    fn open(path: &Path) -> Result<Self> {
        let mut file = std::fs::File::open(path)?;
        let length = file.metadata()?.len();
        let mut header = [0u8; 14];
        file.read_exact(&mut header)?;
        require(
            u32le(&header, 0)? == 6 && &header[4..8] == b"FPK_" && u16le(&header, 8)? == 0,
            "FPK header",
        )?;
        let count = u32le(&header, 10)? as usize;
        require(count as u64 <= length / 20, "FPK count")?;
        let mut entries = BTreeMap::new();
        let mut ranges = vec![];
        for _ in 0..count {
            let mut size = [0; 4];
            file.read_exact(&mut size)?;
            let n = u32::from_le_bytes(size) as usize;
            require(n > 0 && n <= 4096, "FPK name extent")?;
            let mut name = vec![0; n];
            file.read_exact(&mut name)?;
            let name = String::from_utf8(name)?;
            require(
                name.is_ascii()
                    && name == name.to_ascii_lowercase()
                    && !name.contains(['/', '\\', '\0']),
                "FPK name",
            )?;
            let padding = (4 - n % 4) % 4;
            let mut pad = vec![0; padding];
            file.read_exact(&mut pad)?;
            require(
                pad.iter()
                    .enumerate()
                    .all(|(i, &b)| b == if i == 0 { padding as u8 } else { 0 }),
                "FPK name padding",
            )?;
            let mut entry = [0; 16];
            file.read_exact(&mut entry)?;
            let size = u32le(&entry, 8)? as usize;
            let offset = u32le(&entry, 12)? as u64;
            require(
                offset <= length && size as u64 <= length - offset,
                "FPK entry range",
            )?;
            require(
                entries.insert(name, (offset, size)).is_none(),
                "FPK duplicate name",
            )?;
            ranges.push((offset, size));
        }
        let table_bytes = file.stream_position()? as usize;
        let mut end = (table_bytes as u64 + 3) & !3;
        for (offset, size) in ranges {
            require(offset == end, "FPK payload order")?;
            end = (offset + size as u64 + 3) & !3;
        }
        require(end == length, "FPK file extent")?;
        Ok(Self {
            file,
            entries,
            table_bytes,
        })
    }
    fn read(&mut self, name: &str, expected: usize) -> Result<Vec<u8>> {
        let &(offset, size) = self.entries.get(name).ok_or("FPK member")?;
        require(size == expected, "manifest member extent before allocation")?;
        self.file.seek(SeekFrom::Start(offset))?;
        let mut bytes = vec![0; size];
        self.file.read_exact(&mut bytes)?;
        Ok(bytes)
    }
}
impl Inputs {
    pub fn load(root: &Path, scene_only: bool) -> Result<Self> {
        let manifest: J = serde_json::from_str(include_str!("../../client/spec/3d/assets.json"))?;
        let mut packs = BTreeMap::new();
        let mut streams = BTreeMap::new();
        let mut files = BTreeMap::new();
        let mut hashes = BTreeMap::new();
        let mut read_bytes = 0;
        for row in array(&manifest["files"])? {
            if scene_only && row["scene"] != true {
                continue;
            }
            let name = string(&row["path"])?;
            let data = if scene_only && row["container"].is_string() {
                let container = string(&row["container"])?;
                if !streams.contains_key(container) {
                    let expected = array(&manifest["containers"])?
                        .iter()
                        .find(|r| r["path"] == container)
                        .ok_or("container manifest")?;
                    require(
                        std::fs::metadata(
                            root.join(container.strip_prefix("game/").ok_or("game root")?),
                        )?
                        .len()
                            == integer(&expected["bytes"])? as u64,
                        "container extent",
                    )?;
                    streams.insert(
                        container.to_owned(),
                        StreamPack::open(
                            &root.join(container.strip_prefix("game/").ok_or("game root")?),
                        )?,
                    );
                    read_bytes += streams[container].table_bytes;
                }
                streams
                    .get_mut(container)
                    .unwrap()
                    .read(string(&row["entry"])?, integer(&row["bytes"])?)?
            } else if let Some(container) = row["container"].as_str() {
                if !packs.contains_key(container) {
                    let expected = array(&manifest["containers"])?
                        .iter()
                        .find(|r| r["path"] == container)
                        .ok_or("container manifest")?;
                    let data = checked_file(
                        &root.join(container.strip_prefix("game/").ok_or("game root")?),
                        integer(&expected["bytes"])? as u64,
                    )?;
                    read_bytes += data.len();
                    // Whole-container hashing belongs to offline preflight, not renderer startup.
                    if !scene_only {
                        let expected = array(&manifest["containers"])?
                            .iter()
                            .find(|r| r["path"] == container)
                            .ok_or("container manifest")?;
                        require(
                            assets::hash(&data) == string(&expected["sha256"])?,
                            "container identity",
                        )?;
                    }
                    packs.insert(container.to_owned(), assets::Fpk::parse(data)?);
                }
                packs[container].extract(string(&row["entry"])?)?
            } else {
                checked_file(
                    &root.join(name.strip_prefix("game/").ok_or("game root")?),
                    integer(&row["bytes"])? as u64,
                )?
            };
            if scene_only || !row["container"].is_string() {
                read_bytes += data.len();
            }
            let hash = assets::hash(&data);
            require(
                data.len() == integer(&row["bytes"])? && hash == string(&row["sha256"])?,
                &format!("asset identity {name}"),
            )?;
            hashes.insert(name.to_owned(), hash);
            files.insert(name.to_owned(), data);
        }
        Ok(Self {
            files,
            hashes,
            read_bytes,
        })
    }
    pub fn get(&self, path: &str) -> Result<&[u8]> {
        self.files
            .get(path)
            .map(Vec::as_slice)
            .ok_or_else(|| format!("unloaded asset {path}").into())
    }
    pub fn named(&self, name: &str) -> Result<(&str, &[u8])> {
        let mut matches = self
            .files
            .iter()
            .filter(|(p, _)| assets::basename(p).eq_ignore_ascii_case(name));
        let (p, d) = matches
            .next()
            .ok_or_else(|| format!("asset basename {name}"))?;
        require(matches.next().is_none(), "ambiguous manifested basename")?;
        Ok((p, d))
    }
}
fn run() -> Result<()> {
    let started = std::time::Instant::now();
    let mut args = BTreeMap::new();
    let mut words = std::env::args().skip(1);
    while let Some(key) = words.next() {
        args.insert(key, words.next().ok_or("option value")?);
    }
    if args.contains_key("--self-test") {
        scene::self_test()?;
        require(codec::crc32(b"123456789") == 0xcbf43926, "CRC32 self-check")?;
        require(bytes(&[0; 4], usize::MAX, 2).is_err(), "checked extent")?;
        require(terrain::Map::parse(&[0; 42]).is_err(), "bad map rejected")?;
        require(
            granny::Granny::new(&[0; 104], BTreeMap::new()).is_err(),
            "bad GR2 rejected",
        )?;
        let (vertices, indices) = terrain::topology(16)?;
        require(
            vertices.len() == 918 && indices.len() == 4608,
            "hex tessellation",
        )?;
        require(terrain::topology(0).is_err(), "zero subdivision rejected")?;
        let m = model::transform(
            &[1., 2., 3.],
            &[0., 0., 0., 2.],
            &[1., 0., 0., 0., 1., 0., 0., 0., 1.],
        )?;
        require(
            m[0][3] == 1. && m[1][1] == 1.,
            "normalized quaternion transform",
        )?;
        require(
            model::transform(&[0.; 3], &[0.; 4], &[0.; 9]).is_err(),
            "zero quaternion rejected",
        )?;
        println!("PASS S1 boundary and math self-checks");
        return Ok(());
    }
    let io_started = std::time::Instant::now();
    let inputs = Inputs::load(
        Path::new(args.get("--install").ok_or("--install required")?),
        args.contains_key("--audit") || args.contains_key("--scene"),
    )?;
    let io_ms = io_started.elapsed().as_secs_f64() * 1000.;
    if args.contains_key("--scene") {
        return scene::run(inputs, &args, started, io_ms);
    }
    if let Some(path) = args.get("--audit") {
        let heavy = args.get("--workload").is_some_and(|s| s == "heavy");
        let frame = args
            .get("--frame")
            .map(|s| s.parse())
            .transpose()?
            .unwrap_or(0);
        let scene = scene_data::Scene::load(&inputs, heavy)?;
        std::fs::write(
            path,
            serde_json::to_vec_pretty(&scene.audit(&inputs, frame)?)?,
        )?;
        return Ok(());
    }
    if let Some(name) = args.get("--graph") {
        let mut context = vectors::Context::new(&inputs);
        println!("{}", context.graph(name)?.graph()?);
        return Ok(());
    }
    if let Some(path) = args.get("--vectors") {
        let request: J = serde_json::from_slice(&std::fs::read(path)?)?;
        let mut rows = vec![];
        let mut context = vectors::Context::new(&inputs);
        for row in array(&request["vectors"])? {
            let actual = context.run(&row["input"]);
            rows.push(match actual {
                Ok(v) => json!({"id":row["id"],"actual":v}),
                Err(e) => json!({"id":row["id"],"error":e.to_string()}),
            });
        }
        println!("{}", json!({"results":rows,"input_hashes":inputs.hashes}));
        return Ok(());
    }
    Err("expected --vectors".into())
}
fn main() {
    if let Err(e) = run() {
        eprintln!("S1 ERROR: {e}");
        std::process::exit(1);
    }
}
