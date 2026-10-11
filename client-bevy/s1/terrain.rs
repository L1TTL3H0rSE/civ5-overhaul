use crate::{Inputs, J, Result, assets, bytes, json, require, u16le, u32le};
use std::collections::BTreeMap;
pub const MAP: &str = "game/Assets/Maps/Mediterranean.Civ5Map";
pub const KINDS: [&str; 5] = ["grass", "grass_hill", "plains", "plains_hill", "mountain"];
const PIECES: [&str; 5] = [
    "Grass/Europe/Grass 01",
    "Grass Hill/Europe/Grass_Hill_01",
    "Plains/Europe/Plains 01",
    "Plains Hill/Europe/Plains Hill 01",
    "Mountain/Europe/Euro_Moun_1_1",
];
pub struct Map {
    pub version: u8,
    pub width: usize,
    pub height: usize,
    pub tables: Vec<Vec<String>>,
    pub raw: Vec<u8>,
}
impl Map {
    pub fn parse(d: &[u8]) -> Result<Self> {
        let version = *d.first().ok_or("map version")? & 127;
        require([7, 11, 12].contains(&version), "map version")?;
        let width = u32le(d, 1)? as usize;
        let height = u32le(d, 5)? as usize;
        let count = width.checked_mul(height).ok_or("map area overflow")?;
        require(width > 0 && height > 0 && count <= 32768, "map dimensions")?;
        let mut sizes = vec![];
        for i in 0..7 {
            sizes.push(u32le(d, 14 + 4 * i)? as usize);
        }
        let total: usize = sizes.iter().sum();
        require(total <= 1048576, "map metadata limit")?;
        let mut p = 42;
        let mut tables = vec![];
        for (i, &size) in sizes.iter().enumerate() {
            let data = bytes(d, p, size)?;
            if i < 4 {
                tables.push(
                    std::str::from_utf8(data)?
                        .split('\0')
                        .filter(|s| !s.is_empty())
                        .map(str::to_owned)
                        .collect::<Vec<_>>(),
                );
            }
            p += size;
        }
        if version >= 11 {
            let size = u32le(d, p)? as usize;
            require(size <= 64, "world type length")?;
            p += 4;
            bytes(d, p, size)?;
            p += size;
        }
        let raw = bytes(d, p, count * 8)?.to_vec();
        let m = Self {
            version,
            width,
            height,
            tables,
            raw,
        };
        for y in 0..height {
            for x in 0..width {
                m.plot(x, y)?;
            }
        }
        Ok(m)
    }
    pub fn record(&self, x: usize, y: usize) -> Result<&[u8]> {
        require(x < self.width && y < self.height, "plot bounds")?;
        bytes(&self.raw, 8 * (x + y * self.width), 8)
    }
    fn name(&self, table: usize, id: u8, optional: bool) -> Result<J> {
        if optional && id == 255 {
            Ok(J::Null)
        } else {
            Ok(json!(
                self.tables[table].get(id as usize).ok_or("map table ID")?
            ))
        }
    }
    pub fn plot(&self, x: usize, y: usize) -> Result<J> {
        let r = self.record(x, y)?;
        let flag = r[3];
        require(r[4] <= 2, "plot elevation")?;
        let mut rivers = serde_json::Map::new();
        for (i, (name, flows)) in [
            ("W_OF_RIVER", ["N", "S"]),
            ("NW_OF_RIVER", ["SW", "NE"]),
            ("NE_OF_RIVER", ["SE", "NW"]),
        ]
        .iter()
        .enumerate()
        {
            let present = flag & (1 << i) != 0;
            let flow = if present {
                json!(flows[usize::from(flag & (8 << i) != 0)])
            } else {
                J::Null
            };
            rivers.insert((*name).into(), json!({"present":present,"flow":flow}));
        }
        Ok(
            json!({"raw":r,"terrain":self.name(0,r[0],false)?,"resource":self.name(3,r[1],true)?,"feature":self.name(1,r[2],true)?,"elevation":(["flat","hills","mountains"][r[4] as usize]),"continent":r[5],"natural_wonder":self.name(2,r[6],true)?,"resource_amount":r[7],"rivers":rivers,"major_start":flag&64!=0,"minor_start":flag&128!=0}),
        )
    }
    pub fn crop(&self, origin: [usize; 2], size: [usize; 2]) -> Result<J> {
        require(
            size[0] > 0
                && size[1] > 0
                && origin[0]
                    .checked_add(size[0])
                    .is_some_and(|v| v <= self.width)
                && origin[1]
                    .checked_add(size[1])
                    .is_some_and(|v| v <= self.height),
            "crop extent",
        )?;
        let mut raw = vec![];
        let mut terrains = BTreeMap::new();
        let mut elevations = BTreeMap::new();
        let mut forests = 0;
        let mut rivers = 0;
        for y in origin[1]..origin[1] + size[1] {
            for x in origin[0]..origin[0] + size[0] {
                let r = self.record(x, y)?;
                raw.extend(r);
                let p = self.plot(x, y)?;
                *terrains
                    .entry(crate::string(&p["terrain"])?.to_owned())
                    .or_insert(0) += 1;
                *elevations.entry(r[4].to_string()).or_insert(0) += 1;
                forests += usize::from(p["feature"] == "FEATURE_FOREST");
                rivers += usize::from(r[3] & 7 != 0);
            }
        }
        Ok(
            json!({"plots":size[0]*size[1],"sha256":assets::hash(&raw),"terrain_counts":terrains,"elevation_counts":elevations,"forests":forests,"river_plots":rivers}),
        )
    }
    pub fn population(&self, w: usize, h: usize) -> Result<(J, Vec<[usize; 2]>)> {
        require(w > 0 && h > 0 && w * h <= 32768, "workload extent")?;
        let mut eligible = vec![];
        let mut trees = 0;
        for y in 0..h {
            for x in 0..w {
                let p = self.plot(44 + x % 7, 55 + y % 7)?;
                if p["feature"] == "FEATURE_FOREST" {
                    trees += 3;
                }
                if p["elevation"] == "flat" && p["feature"].is_null() {
                    eligible.push([x, y]);
                }
            }
        }
        let units = if w == 7 && h == 7 {
            vec![[3, 3]]
        } else {
            require(eligible.len() >= 50, "eligible unit plots")?;
            (0..50).map(|j| eligible[j * eligible.len() / 50]).collect()
        };
        let data: Vec<u8> = units
            .iter()
            .flatten()
            .flat_map(|&v| (v as u32).to_le_bytes())
            .collect();
        Ok((
            json!({"plots":w*h,"trees":trees,"units":units.len(),"eligible_plots":eligible.len(),"first_unit":units[0],"last_unit":units.last().unwrap(),"unit_plot_sha256":assets::hash(&data),"logical_vertices":w*h*918+trees*9+units.len()*863,"logical_triangles":w*h*1536+trees*8+units.len()*674}),
            units,
        ))
    }
}
pub fn normalize(v: [f64; 3]) -> [f64; 3] {
    let n = v.iter().map(|x| x * x).sum::<f64>().sqrt();
    v.map(|x| x / n)
}
pub fn dot(a: [f64; 3], b: [f64; 3]) -> f64 {
    a.into_iter().zip(b).map(|(x, y)| x * y).sum()
}
pub fn cross(a: [f64; 3], b: [f64; 3]) -> [f64; 3] {
    [
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    ]
}
pub fn center(x: usize, y: usize, w: usize, h: usize, origin: [usize; 2]) -> [f64; 3] {
    let sqrt = 3f64.sqrt();
    let raw = |x: usize, y: usize| [sqrt * (x as f64 + (y % 2) as f64 / 2.), -1.5 * y as f64];
    let mut min = [f64::INFINITY; 2];
    let mut max = [f64::NEG_INFINITY; 2];
    for yy in [origin[1], origin[1] + h - 1, origin[1] + usize::from(h > 1)] {
        for xx in [origin[0], origin[0] + w - 1] {
            let c = raw(xx, yy);
            for i in 0..2 {
                min[i] = min[i].min(c[i]);
                max[i] = max[i].max(c[i]);
            }
        }
    }
    let p = raw(origin[0] + x, origin[1] + y);
    [
        p[0] - (min[0] + max[0]) / 2.,
        0.,
        p[1] - (min[1] + max[1]) / 2.,
    ]
}
pub fn corners() -> [[f64; 2]; 6] {
    let s = 3f64.sqrt() / 2.;
    [
        [0., -1.],
        [-s, -0.5],
        [-s, 0.5],
        [0., 1.],
        [s, 0.5],
        [s, -0.5],
    ]
}
pub fn topology(n: usize) -> Result<(Vec<[f64; 2]>, Vec<u32>)> {
    require(n > 0 && n <= 128, "subdivision limit")?;
    let mut vertices = vec![];
    let mut indices = vec![];
    let corners = corners();
    for sector in 0..6 {
        let a = corners[sector];
        let b = corners[(sector + 1) % 6];
        let mut lookup = BTreeMap::new();
        for i in 0..=n {
            for j in 0..=n - i {
                lookup.insert((i, j), vertices.len() as u32);
                vertices.push([
                    (i as f64 * a[0] + j as f64 * b[0]) / n as f64,
                    (i as f64 * a[1] + j as f64 * b[1]) / n as f64,
                ]);
            }
        }
        for i in 0..n {
            for j in 0..n - i {
                indices.extend([lookup[&(i, j)], lookup[&(i + 1, j)], lookup[&(i, j + 1)]]);
                if i + j < n - 1 {
                    indices.extend([
                        lookup[&(i + 1, j)],
                        lookup[&(i + 1, j + 1)],
                        lookup[&(i, j + 1)],
                    ]);
                }
            }
        }
    }
    Ok((vertices, indices))
}
pub fn project(p: [f64; 3], eye: [f64; 3], viewport: [f64; 2]) -> J {
    let f = normalize([-eye[0], 0.2 - eye[1], -eye[2]]);
    let r = normalize(cross(f, [0., 1., 0.]));
    let u = cross(r, f);
    let v = [p[0] - eye[0], p[1] - eye[1], p[2] - eye[2]];
    let x = dot(r, v);
    let y = dot(u, v);
    let z = -dot(f, v);
    let c = 1. / 25f64.to_radians().tan();
    let ndc = [
        x * c / (viewport[0] / viewport[1]) / -z,
        y * c / -z,
        (z * 250. / (0.1 - 250.) + 0.1 * 250. / (0.1 - 250.)) / -z,
    ];
    json!({"ndc":ndc,"screen":[viewport[0]*(ndc[0]+1.)/2.,viewport[1]*(1.-ndc[1])/2.]})
}
pub fn select(terrain: &str, elevation: usize) -> Result<&'static str> {
    require(elevation <= 2, "terrain elevation")?;
    if elevation == 2 {
        return Ok("mountain");
    }
    Ok(match (terrain, elevation) {
        ("TERRAIN_GRASS", 0) => "grass",
        ("TERRAIN_GRASS", 1) => "grass_hill",
        ("TERRAIN_PLAINS", 0) => "plains",
        ("TERRAIN_PLAINS", 1) => "plains_hill",
        _ => return Err("scene terrain kind".into()),
    })
}
pub fn layer_weight(kind: &str, relief: f64) -> f64 {
    let smooth = |a: f64, b: f64| {
        let q = ((relief - a) / (b - a)).clamp(0., 1.);
        q * q * (3. - 2. * q)
    };
    if kind == "mountain" {
        smooth(0.35, 0.8)
    } else if kind.ends_with("_hill") {
        0.35 * smooth(0.2, 0.8)
    } else {
        0.
    }
}
pub struct Piece {
    pub kind: String,
    pub descriptor: J,
    pub red: Vec<f64>,
    pub lo: f64,
    pub hi: f64,
    pub amplitude: f64,
}
impl Piece {
    pub fn load(inputs: &Inputs, kind: &str) -> Result<Self> {
        let i = KINDS.iter().position(|&k| k == kind).ok_or("piece kind")?;
        let prefix = format!("game/Assets/terrain/pieces/{}", PIECES[i]);
        let text = std::str::from_utf8(inputs.get(&(prefix.clone() + ".csv"))?)?;
        let rows: Vec<Vec<&str>> = text
            .lines()
            .map(|line| {
                let mut fields = line.split(',').map(str::trim).collect::<Vec<_>>();
                while fields.last() == Some(&"") {
                    fields.pop();
                }
                fields
            })
            .filter(|r| !r.is_empty())
            .collect();
        require(rows.len() == 11, "piece CSV rows")?;
        require(
            rows.iter()
                .map(Vec::len)
                .eq([1, 1, 1, 1, 1, 2, 4, 4, 4, 4, 2]),
            "piece CSV columns",
        )?;
        let nums = |r: &Vec<&str>| -> Result<Vec<u64>> {
            r.iter()
                .map(|s| {
                    Ok(if let Some(hex) = s.strip_prefix("0x") {
                        u64::from_str_radix(hex, 16)?
                    } else {
                        s.parse()?
                    })
                })
                .collect()
        };
        let dependencies: Vec<_> = rows[1..5].iter().map(|r| r[0]).collect();
        let masks: Vec<_> = rows[6..10].iter().map(nums).collect::<Result<_>>()?;
        let d = inputs.get(&(prefix + "_H.dds"))?;
        let t = assets::Texture::decode(d, false)?;
        require(
            t.w == 128 && t.h == 128 && t.format == "D3DFMT_36",
            "height DDS format",
        )?;
        let mut red = vec![];
        for j in 0..128 * 128 {
            red.push(u16le(d, 128 + j * 8)? as f64);
        }
        let lo = red.iter().copied().fold(f64::INFINITY, f64::min);
        let hi = red.iter().copied().fold(f64::NEG_INFINITY, f64::max);
        let descriptor = json!({"version":rows[0][0].parse::<u64>()?,"dimensions":nums(&rows[5])?,"masks":masks,"trailer":nums(&rows[10])?,"dependencies":dependencies,"height_red_min":lo as u64,"height_red_max":hi as u64});
        Ok(Self {
            kind: kind.into(),
            descriptor,
            red,
            lo,
            hi,
            amplitude: if i == 4 {
                0.95
            } else if i == 1 || i == 3 {
                0.35
            } else {
                0.025
            },
        })
    }
    pub fn height(&self, x: f64, z: f64) -> f64 {
        let sqrt = 3f64.sqrt();
        let rho = (2. * x.abs() / sqrt)
            .max((z + x / sqrt).abs())
            .max((z - x / sqrt).abs());
        if rho >= 1. || self.hi == self.lo {
            return 0.;
        }
        let u = (x / sqrt + 0.5).clamp(0., 1.) * 127.;
        let v = (z / 2. + 0.5).clamp(0., 1.) * 127.;
        let a = u.floor() as usize;
        let b = v.floor() as usize;
        let du = u - a as f64;
        let dv = v - b as f64;
        let at = |x: usize, y: usize| self.red[y.min(127) * 128 + x.min(127)];
        let r = (at(a, b) * (1. - du) + at(a + 1, b) * du) * (1. - dv)
            + (at(a, b + 1) * (1. - du) + at(a + 1, b + 1) * du) * dv;
        self.amplitude * (r - self.lo) / (self.hi - self.lo) * (1. - rho.powi(4))
    }
    pub fn normal(&self, x: f64, z: f64) -> [f64; 3] {
        let e = 1. / 1024.;
        normalize([
            -(self.height(x + e, z) - self.height(x - e, z)) / (2. * e),
            1.,
            -(self.height(x, z + e) - self.height(x, z - e)) / (2. * e),
        ])
    }
}
