use crate::{J, Result, array, assets, granny, integer, json, number, require, string};
use std::collections::{BTreeMap, BTreeSet};
pub type Matrix = [[f64; 4]; 4];
pub fn identity() -> Matrix {
    [
        [1., 0., 0., 0.],
        [0., 1., 0., 0.],
        [0., 0., 1., 0.],
        [0., 0., 0., 1.],
    ]
}
pub fn multiply(a: Matrix, b: Matrix) -> Matrix {
    let mut c = [[0.; 4]; 4];
    for i in 0..4 {
        for j in 0..4 {
            for k in 0..4 {
                c[i][j] += a[i][k] * b[k][j];
            }
        }
    }
    c
}
pub fn normalize(v: &mut [f64]) -> Result<()> {
    let n = v.iter().map(|v| v * v).sum::<f64>().sqrt();
    require(n > 0. && n.is_finite(), "zero/nonfinite normalization")?;
    for x in v {
        *x /= n;
    }
    Ok(())
}
pub fn transform(p: &[f64], q: &[f64], s: &[f64]) -> Result<Matrix> {
    require(
        p.len() == 3 && q.len() == 4 && s.len() == 9,
        "transform dimensions",
    )?;
    let mut q = q.to_vec();
    normalize(&mut q)?;
    let (x, y, z, w) = (q[0], q[1], q[2], q[3]);
    let r = [
        [
            1. - 2. * (y * y + z * z),
            2. * (x * y - z * w),
            2. * (x * z + y * w),
        ],
        [
            2. * (x * y + z * w),
            1. - 2. * (x * x + z * z),
            2. * (y * z - x * w),
        ],
        [
            2. * (x * z - y * w),
            2. * (y * z + x * w),
            1. - 2. * (x * x + y * y),
        ],
    ];
    let mut m = identity();
    for i in 0..3 {
        m[i][3] = p[i];
        for j in 0..3 {
            m[i][j] = (0..3).map(|k| r[i][k] * s[3 * j + k]).sum();
        }
    }
    Ok(m)
}
pub fn local(v: &J) -> Result<Matrix> {
    let f = integer(&v["Flags"])?;
    let p = if f & 1 != 0 {
        granny::values(&v["Position"])?
    } else {
        vec![0.; 3]
    };
    let q = if f & 2 != 0 {
        granny::values(&v["Orientation"])?
    } else {
        vec![0., 0., 0., 1.]
    };
    let s = if f & 4 != 0 {
        granny::values(&v["ScaleShear"])?
    } else {
        vec![1., 0., 0., 0., 1., 0., 0., 0., 1.]
    };
    transform(&p, &q, &s)
}
#[derive(Clone)]
pub struct Vertex {
    pub position: [f64; 3],
    pub normal: [f64; 3],
    pub uv: [f64; 3],
    pub tangent: [f64; 3],
    pub binormal: [f64; 3],
    pub weights: [u8; 4],
    pub bindings: [u8; 4],
}
#[derive(Clone)]
pub struct Mesh {
    pub name: String,
    pub vertices: Vec<Vertex>,
    pub indices: Vec<u16>,
    pub groups: J,
    pub material: J,
    pub binding_names: Vec<String>,
    pub vertex_bytes: Vec<u8>,
    pub skinned: bool,
}
pub fn f3(v: &J) -> Result<[f64; 3]> {
    Ok(granny::values(v)?
        .try_into()
        .map_err(|_| "expected float3")?)
}
impl Mesh {
    pub fn parse(mesh: &J) -> Result<Self> {
        let bindings = array(&mesh["BoneBindings"])?;
        let binding_names = bindings
            .iter()
            .map(|v| Ok(string(&v["BoneName"])?.to_owned()))
            .collect::<Result<Vec<_>>>()?;
        let skinned = array(&mesh["PrimaryVertexData"]["Vertices"])?
            .first()
            .is_some_and(|v| v.get("BoneWeights").is_some());
        let mut vertices = vec![];
        let mut vertex_bytes = vec![];
        for v in array(&mesh["PrimaryVertexData"]["Vertices"])? {
            let position = f3(&v["Position"])?;
            let normal = f3(&v["Normal"])?;
            let tangent = f3(&v["Tangent"])?;
            let binormal = f3(&v["Binormal"])?;
            let uv = f3(&v["TextureCoordinates0"])?;
            let weights = if skinned {
                array(&v["BoneWeights"])?
                    .iter()
                    .map(|x| Ok(u8::try_from(integer(x)?)?))
                    .collect::<Result<Vec<_>>>()?
                    .try_into()
                    .map_err(|_| "weight count")?
            } else {
                [0; 4]
            };
            let binding_indices = if skinned {
                array(&v["BoneIndices"])?
                    .iter()
                    .map(|x| Ok(u8::try_from(integer(x)?)?))
                    .collect::<Result<Vec<_>>>()?
                    .try_into()
                    .map_err(|_| "binding count")?
            } else {
                [0; 4]
            };
            if skinned {
                require(
                    weights.iter().map(|&x| x as u32).sum::<u32>() == 255,
                    "weight sum",
                )?;
                for i in 0..4 {
                    require(
                        weights[i] == 0 || (binding_indices[i] as usize) < bindings.len(),
                        "active binding index",
                    )?;
                }
            }
            vertex_bytes.extend(position.iter().flat_map(|&v| (v as f32).to_le_bytes()));
            if skinned {
                vertex_bytes.extend(weights);
                vertex_bytes.extend(binding_indices);
            }
            for values in [normal, tangent, binormal, uv] {
                vertex_bytes.extend(values.iter().flat_map(|&v| (v as f32).to_le_bytes()));
            }
            vertices.push(Vertex {
                position,
                normal,
                tangent,
                binormal,
                uv,
                weights,
                bindings: binding_indices,
            });
        }
        let indices = array(&mesh["PrimaryTopology"]["Indices16"])?
            .iter()
            .map(|v| {
                let n = granny::scalar(v).as_i64().ok_or("index integer")?;
                require((-32768..=65535).contains(&n), "u16 index storage")?;
                let index = n as u16;
                require((index as usize) < vertices.len(), "triangle vertex index")?;
                Ok(index)
            })
            .collect::<Result<Vec<_>>>()?;
        require(indices.len() % 3 == 0, "triangle index count")?;
        let groups = mesh["PrimaryTopology"]["Groups"].clone();
        let materials = array(&mesh["MaterialBindings"])?;
        for group in array(&groups)? {
            require(
                integer(&group["MaterialIndex"])? < materials.len(),
                "group material",
            )?;
            require(
                integer(&group["TriFirst"])?
                    .checked_add(integer(&group["TriCount"])?)
                    .is_some_and(|v| v <= indices.len() / 3),
                "group range",
            )?;
        }
        Ok(Self {
            name: string(&mesh["Name"])?.into(),
            vertices,
            indices,
            groups,
            material: materials.first().ok_or("mesh material")?["Material"].clone(),
            binding_names,
            vertex_bytes,
            skinned,
        })
    }
    pub fn digest(&self) -> J {
        let index_bytes: Vec<u8> = self.indices.iter().flat_map(|i| i.to_le_bytes()).collect();
        let group_bytes: Vec<u8> = self
            .groups
            .as_array()
            .unwrap()
            .iter()
            .flat_map(|g| {
                ["MaterialIndex", "TriFirst", "TriCount"]
                    .into_iter()
                    .flat_map(move |k| (g[k].as_u64().unwrap() as u32).to_le_bytes())
            })
            .collect();
        let sums: Vec<u32> = self
            .vertices
            .iter()
            .map(|v| v.weights.iter().map(|&x| x as u32).sum())
            .collect();
        json!({"name":self.name,"vertices":self.vertices.len(),"stride":if self.skinned{68}else{60},"triangles":self.indices.len()/3,"index_bits":16,"vertex_sha256":assets::hash(&self.vertex_bytes),"index_sha256":assets::hash(&index_bytes),"groups":self.groups,"group_sha256":assets::hash(&group_bytes),"weight_sum_min":sums.iter().min(),"weight_sum_max":sums.iter().max(),"max_index":self.indices.iter().max()})
    }
    pub fn vertex(&self, index: usize) -> Result<J> {
        let v = self.vertices.get(index).ok_or("vertex index")?;
        Ok(
            json!({"position":v.position,"normal":v.normal,"uv3":v.uv,"weights_u8":v.weights,"binding_indices_u8":v.bindings}),
        )
    }
}
#[derive(Clone)]
pub struct Bone {
    pub name: String,
    pub parent: i64,
    pub local: Matrix,
    pub inverse: Matrix,
}
pub struct Skeleton {
    pub bones: Vec<Bone>,
    pub binding_map: Vec<usize>,
    pub bind_world: Vec<Matrix>,
}
impl Skeleton {
    pub fn parse(data: &J, mesh: &Mesh) -> Result<Self> {
        let mut bones = vec![];
        let mut names = BTreeSet::new();
        let mut world: Vec<Matrix> = vec![];
        for (i, b) in array(&data["Bones"])?.iter().enumerate() {
            let name = string(&b["Name"])?.to_owned();
            require(names.insert(name.clone()), "duplicate bone name")?;
            let parent = b["ParentIndex"].as_i64().ok_or("bone parent")?;
            require(
                parent >= -1 && parent < i as i64,
                "cyclic/invalid bone parent",
            )?;
            let local = local(&b["LocalTransform"])?;
            let values = granny::values(&b["InverseWorldTransform"])?;
            require(values.len() == 16, "inverse bind matrix size")?;
            let mut inverse = identity();
            for r in 0..4 {
                for c in 0..4 {
                    inverse[r][c] = values[4 * c + r];
                }
            }
            world.push(if parent < 0 {
                local
            } else {
                multiply(world[parent as usize], local)
            });
            bones.push(Bone {
                name,
                parent,
                local,
                inverse,
            });
        }
        let binding_map = mesh
            .binding_names
            .iter()
            .map(|name| {
                bones
                    .iter()
                    .position(|b| &b.name == name)
                    .ok_or_else(|| format!("missing binding {name}").into())
            })
            .collect::<Result<Vec<_>>>()?;
        Ok(Self {
            bones,
            binding_map,
            bind_world: world,
        })
    }
    pub fn palette(&self, world: &[Matrix]) -> Result<Vec<Matrix>> {
        require(world.len() == self.bones.len(), "pose bone count")?;
        Ok(self
            .binding_map
            .iter()
            .map(|&b| multiply(world[b], self.bones[b].inverse))
            .collect())
    }
    pub fn skin(&self, world: &[Matrix], v: &Vertex) -> Result<[f64; 3]> {
        let palette = self.palette(world)?;
        let mut p = [0.; 3];
        for i in 0..4 {
            if v.weights[i] == 0 {
                continue;
            }
            let m = palette.get(v.bindings[i] as usize).ok_or("skin binding")?;
            for r in 0..3 {
                p[r] += (m[r][3] + (0..3).map(|c| m[r][c] * v.position[c]).sum::<f64>())
                    * v.weights[i] as f64
                    / 255.;
            }
        }
        Ok(p)
    }
}
pub struct Curve {
    pub format: usize,
    pub degree: usize,
    pub knots: Vec<f64>,
    pub controls: Vec<Vec<f64>>,
}
impl Curve {
    pub fn parse(data: &J, channel: &str) -> Result<Self> {
        let data = &data["CurveData"];
        let header = data
            .as_object()
            .ok_or("curve object")?
            .iter()
            .find(|(k, _)| k.starts_with("CurveDataHeader_"))
            .ok_or("curve concrete header")?
            .1;
        let format = integer(&header["Format"])?;
        let degree = integer(&header["Degree"])?;
        let mut knots = vec![];
        let mut controls = vec![];
        match format {
            2 => {
                controls.push(match channel {
                    "PositionCurve" => vec![0.; 3],
                    "OrientationCurve" => vec![0., 0., 0., 1.],
                    "ScaleShearCurve" => vec![1., 0., 0., 0., 1., 0., 0., 0., 1.],
                    _ => return Err("curve channel".into()),
                });
            }
            4 | 5 => controls.push(granny::values(&data["Controls"])?),
            8 | 9 => {
                let packed = granny::values(&data["KnotsControls"])?;
                require(
                    !packed.is_empty() && packed.len() % 4 == 0 && degree == 2,
                    "quaternion curve array/degree",
                )?;
                let n = packed.len() / 4;
                let scale = number(&data["OneOverKnotScale"])?;
                require(scale > 0., "knot scale")?;
                knots = packed[..n].iter().map(|v| v / scale).collect();
                let b = if format == 8 { 15 } else { 7 };
                let mask = (1usize << b) - 1;
                let selectors = integer(&data["ScaleOffsetTableEntries"])?;
                let scales = [1., 0.5, 0.25, 0.25, 0.25, 0.125, 0.125, 0.125];
                let offsets = [-0.5, -0.25, -0.375, -0.125, 0.125, -0.125, -0.0625, 0.];
                for triple in packed[n..].chunks_exact(3) {
                    let codes = triple.iter().map(|v| *v as usize).collect::<Vec<_>>();
                    let omitted = 2 * (codes[1] >> b) + (codes[2] >> b);
                    require(omitted < 4, "quaternion selector")?;
                    let mut q = vec![0.; 4];
                    for j in 0..3 {
                        let k = (omitted + j + 1) % 4;
                        let selector = (selectors >> (4 * k)) & 15;
                        let sign = if selector >= 8 { -1. } else { 1. };
                        let scale = (scales[selector % 8] * 2f64.sqrt() * sign) as f32 as f64;
                        let offset = (offsets[selector % 8] * 2f64.sqrt() * sign) as f32 as f64;
                        q[k] = (codes[j] & mask) as f64 * scale / mask as f64 + offset;
                    }
                    let residual = 1. - q.iter().map(|v| v * v).sum::<f64>();
                    require(residual >= -0.000001, "packed quaternion residual")?;
                    q[omitted] =
                        residual.max(0.).sqrt() * if codes[0] >> b == 0 { 1. } else { -1. };
                    controls.push(q);
                }
            }
            18 => {
                let packed = granny::values(&data["KnotsControls"])?;
                require(
                    !packed.is_empty() && packed.len() % 2 == 0 && degree == 2,
                    "position curve array/degree",
                )?;
                let n = packed.len() / 2;
                let scale =
                    f32::from_bits((integer(&data["OneOverKnotScaleTrunc"])? as u32) << 16) as f64;
                require(scale > 0. && scale.is_finite(), "truncated knot scale")?;
                knots = packed[..n].iter().map(|v| v / scale).collect();
                let scales = f3(&data["ControlScales"])?;
                let offsets = f3(&data["ControlOffsets"])?;
                controls = packed[n..]
                    .iter()
                    .map(|c| (0..3).map(|k| c * scales[k] + offsets[k]).collect())
                    .collect();
            }
            _ => return Err(format!("unsupported curve format {format}").into()),
        }
        require(
            knots.windows(2).all(|p| p[0] <= p[1])
                && controls.iter().flatten().all(|v| v.is_finite()),
            "curve finite/monotonic",
        )?;
        Ok(Self {
            format,
            degree,
            knots,
            controls,
        })
    }
    pub fn sample(&self, time: f64, quaternion: bool) -> Result<Vec<f64>> {
        require(time.is_finite(), "sample time")?;
        let n = self.controls.len();
        let mut result = if self.knots.is_empty() || time < self.knots[0] {
            self.controls[0].clone()
        } else if time >= self.knots[n - 1] {
            self.controls[n - 1].clone()
        } else {
            let i = self.knots.partition_point(|&k| k <= time) as isize - 1;
            let knot = |j: isize| self.knots[j.clamp(0, n as isize - 1) as usize];
            fn basis(k: &impl Fn(isize) -> f64, j: isize, d: usize, t: f64) -> f64 {
                if d == 0 {
                    return if k(j) <= t && t < k(j + 1) { 1. } else { 0. };
                }
                let a = k(j + d as isize) - k(j);
                let b = k(j + d as isize + 1) - k(j + 1);
                (if a == 0. {
                    0.
                } else {
                    (t - k(j)) / a * basis(k, j, d - 1, t)
                }) + (if b == 0. {
                    0.
                } else {
                    (k(j + d as isize + 1) - t) / b * basis(k, j + 1, d - 1, t)
                })
            }
            let mut value = vec![0.; self.controls[0].len()];
            for j in i - 2..=i {
                let weight = basis(&knot, j, 2, time);
                let control = &self.controls[(j + 1).clamp(0, n as isize - 1) as usize];
                for c in 0..value.len() {
                    value[c] += weight * control[c];
                }
            }
            value
        };
        if quaternion {
            normalize(&mut result)?;
        }
        Ok(result)
    }
    pub fn summary(&self) -> J {
        json!({"format":self.format,"degree":self.degree,"knots":self.knots,"first_control":self.controls[0],"middle_control":self.controls[self.controls.len()/2],"last_control":self.controls.last()})
    }
}
pub struct Animation {
    pub duration: f64,
    pub timestep: f64,
    pub oversampling: f64,
    pub tracks: BTreeMap<String, [Curve; 3]>,
}
impl Animation {
    pub fn parse(root: &J) -> Result<Self> {
        let clip = &root["Animations"][0];
        let group = &clip["TrackGroups"][0];
        let mut tracks = BTreeMap::new();
        for track in array(&group["TransformTracks"])? {
            let name = string(&track["Name"])?.to_owned();
            let curves = [
                Curve::parse(&track["PositionCurve"], "PositionCurve")?,
                Curve::parse(&track["OrientationCurve"], "OrientationCurve")?,
                Curve::parse(&track["ScaleShearCurve"], "ScaleShearCurve")?,
            ];
            require(
                tracks.insert(name, curves).is_none(),
                "duplicate animation track",
            )?;
        }
        let duration = number(&clip["Duration"])?;
        require(duration > 0., "clip duration")?;
        Ok(Self {
            duration,
            timestep: number(&clip["TimeStep"])?,
            oversampling: number(&clip["Oversampling"])?,
            tracks,
        })
    }
    pub fn metadata(&self) -> J {
        let mut counts = BTreeMap::new();
        for curves in self.tracks.values() {
            for c in curves {
                *counts.entry(c.format.to_string()).or_insert(0) += 1;
            }
        }
        json!({"duration":self.duration,"time_step":self.timestep,"oversampling":self.oversampling,"tracks":self.tracks.len(),"curve_format_counts":counts})
    }
    pub fn pose(&self, skeleton: &Skeleton, time: f64) -> Result<Vec<Matrix>> {
        let mut world: Vec<Matrix> = vec![];
        for b in &skeleton.bones {
            let local = if let Some(c) = self.tracks.get(&b.name) {
                transform(
                    &c[0].sample(time, false)?,
                    &c[1].sample(time, true)?,
                    &c[2].sample(time, false)?,
                )?
            } else {
                b.local
            };
            world.push(if b.parent < 0 {
                local
            } else {
                multiply(world[b.parent as usize], local)
            });
        }
        Ok(world)
    }
    pub fn time(&self, frame: usize, instance: usize, instances: usize) -> Result<f64> {
        require(instances > 0 && instance < instances, "instance phase")?;
        Ok(
            (frame as f64 / 60. + instance as f64 * self.duration / instances as f64)
                % self.duration,
        )
    }
}
