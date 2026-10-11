//! CPU preparation shared by scene auditing and the renderer. No GPU acceptance is inferred here.
use crate::{
    Inputs, J, Result, integer, json,
    model::{Animation, Mesh, Skeleton},
    require, string,
    terrain::{self, Map},
    vectors::Context,
};
use std::collections::BTreeMap;
pub struct Ground {
    pub kind: String,
    pub positions: Vec<[f32; 3]>,
    pub normals: Vec<[f32; 3]>,
    pub uvs: Vec<[f32; 2]>,
    pub relief: Vec<f32>,
    pub indices: Vec<u32>,
}
pub struct Placement {
    pub plot: [usize; 2],
    pub kind: String,
    pub ordinal: usize,
    pub translation: [f64; 3],
    pub yaw: f64,
}
pub struct Scene {
    pub preparation_ms: BTreeMap<String, f64>,
    pub heavy: bool,
    pub ground: Vec<Ground>,
    pub placements: Vec<Placement>,
    pub forest: Mesh,
    pub warrior: Mesh,
    pub skeleton: Skeleton,
    pub animation: Animation,
    pub population: J,
    pub crop: J,
    pub forest_anchor: [f64; 3],
    pub forest_scale: f64,
    pub unit_plots: Vec<[usize; 2]>,
    pub kinds: BTreeMap<String, usize>,
}
pub const UNIT_ANCHOR: [f64; 3] = [0., 0., -0.037816017866134644];
pub const UNIT_SCALE: f64 = 1.6 / (117.9019546508789 - (-0.037816017866134644));
pub fn bounds(mesh: &Mesh) -> ([f64; 3], [f64; 3]) {
    let mut min = [f64::INFINITY; 3];
    let mut max = [f64::NEG_INFINITY; 3];
    for v in &mesh.vertices {
        for i in 0..3 {
            min[i] = min[i].min(v.position[i]);
            max[i] = max[i].max(v.position[i]);
        }
    }
    (min, max)
}
impl Scene {
    pub fn load(inputs: &Inputs, heavy: bool) -> Result<Self> {
        let started = std::time::Instant::now();
        let mut preparation_ms = BTreeMap::new();
        let mut context = Context::new(inputs);
        let (warrior, skeleton, animation) = context.warrior()?;
        let forest = context.mesh(&json!({"model_index":0}))?;
        preparation_ms.insert(
            "gr2_mesh_skeleton_animation".into(),
            started.elapsed().as_secs_f64() * 1000.,
        );
        require(
            forest.name == "Object11" && !forest.skinned,
            "selected static forest mesh",
        )?;
        let (min, max) = bounds(&forest);
        require(max[2] > min[2], "forest height")?;
        let forest_anchor = [(min[0] + max[0]) / 2., (min[1] + max[1]) / 2., min[2]];
        let forest_scale = 0.85 / (max[2] - min[2]);
        let (unit_min, unit_max) = bounds(&warrior);
        require(
            unit_min[2] == UNIT_ANCHOR[2] && unit_max[2] == 117.9019546508789,
            "unit anchor scale profile",
        )?;
        let map = Map::parse(inputs.get(terrain::MAP)?)?;
        let ground_started = std::time::Instant::now();
        let n = if heavy { 40 } else { 7 };
        let (population, unit_plots) = map.population(n, n)?;
        let crop = map.crop([44, 55], [7, 7])?;
        let mut ground = vec![];
        let (local, indices) = terrain::topology(16)?;
        for kind in terrain::KINDS {
            let piece = context.piece(kind)?;
            let mut positions = vec![];
            let mut normals = vec![];
            let mut uvs = vec![];
            let mut relief = vec![];
            for &[x, z] in &local {
                let h = piece.height(x, z);
                positions.push([x as f32, h as f32, z as f32]);
                normals.push(piece.normal(x, z).map(|v| v as f32));
                uvs.push([
                    (2. * (x / 3f64.sqrt() + 0.5)) as f32,
                    (2. * (z / 2. + 0.5)) as f32,
                ]);
                relief.push((h / piece.amplitude) as f32);
            }
            ground.push(Ground {
                kind: kind.into(),
                positions,
                normals,
                uvs,
                relief,
                indices: indices.clone(),
            });
        }
        let mut placements = vec![];
        let mut kinds = BTreeMap::new();
        for y in 0..n {
            for x in 0..n {
                let p = map.plot(44 + x % 7, 55 + y % 7)?;
                let kind = terrain::select(string(&p["terrain"])?, integer(&p["raw"][4])?)?;
                *kinds.entry(kind.to_owned()).or_insert(0) += 1;
                let c = terrain::center(x, y, n, n, [44, 55]);
                let piece = context.piece(kind)?;
                placements.push(Placement {
                    plot: [x, y],
                    kind: kind.into(),
                    ordinal: 0,
                    translation: c,
                    yaw: 0.,
                });
                if p["feature"] == "FEATURE_FOREST" {
                    for (i, [dx, dz]) in [[-0.28, -0.15], [0.25, -0.12], [0., 0.27]]
                        .into_iter()
                        .enumerate()
                    {
                        placements.push(Placement {
                            plot: [x, y],
                            kind: "forest".into(),
                            ordinal: i,
                            translation: [c[0] + dx, piece.height(dx, dz), c[2] + dz],
                            yaw: 120. * i as f64,
                        });
                    }
                }
                if let Some(i) = unit_plots.iter().position(|&plot| plot == [x, y]) {
                    placements.push(Placement {
                        plot: [x, y],
                        kind: "warrior".into(),
                        ordinal: i,
                        translation: [c[0], piece.height(0., 0.), c[2]],
                        yaw: 0.,
                    });
                }
            }
        }
        placements.sort_by(|a, b| {
            (a.plot[1], a.plot[0], &a.kind, a.ordinal)
                .cmp(&(b.plot[1], b.plot[0], &b.kind, b.ordinal))
        });
        preparation_ms.insert(
            "terrain_and_placements".into(),
            ground_started.elapsed().as_secs_f64() * 1000.,
        );
        preparation_ms.insert(
            "all_scene_preparation".into(),
            started.elapsed().as_secs_f64() * 1000.,
        );
        Ok(Self {
            preparation_ms,
            heavy,
            ground,
            placements,
            forest,
            warrior,
            skeleton,
            animation,
            population,
            crop,
            forest_anchor,
            forest_scale,
            unit_plots,
            kinds,
        })
    }
    pub fn eye(&self) -> [f64; 3] {
        if self.heavy {
            [52., 70., 82.]
        } else {
            [9., 12., 14.]
        }
    }
    pub fn audit(&self, inputs: &Inputs, frame: usize) -> Result<J> {
        let mut units = vec![];
        for i in 0..self.unit_plots.len() {
            let time = self.animation.time(frame, i, self.unit_plots.len())?;
            let world = self.animation.pose(&self.skeleton, time)?;
            units.push(json!({"instance":i,"plot":self.unit_plots[i],"phase":i as f64*self.animation.duration/self.unit_plots.len() as f64,"time_seconds":time,"world_matrices":world,"palette":self.skeleton.palette(&world)?,"vertex0":self.skeleton.skin(&world,&self.warrior.vertices[0])?,"vertex431":self.skeleton.skin(&world,&self.warrior.vertices[431])?}));
        }
        Ok(
            json!({"profile":"S1-3D-v1","stage":"CPU preparation; GPU scene acceptance NOT RUN","workload":if self.heavy{"heavy"}else{"small"},"frame":frame,"input_hashes":inputs.hashes,"crop":self.crop,"population":self.population,"terrain_kind_counts":self.kinds,
            "warrior":self.warrior.digest(),"forest":self.forest.digest(),"bones":self.skeleton.bones.len(),"bindings":self.skeleton.binding_map,
            "placements":self.placements.iter().map(|p|json!({"plot":p.plot,"kind":p.kind,"ordinal":p.ordinal,"translation":p.translation,"yaw_degrees":p.yaw})).collect::<Vec<_>>(),
            "camera":{"eye":self.eye(),"target":[0.,0.2,0.],"up":[0.,1.,0.],"fov_degrees":50.,"near":0.1,"far":250.},
            "forest_anchor":self.forest_anchor,"forest_scale":self.forest_scale,"unit_anchor":UNIT_ANCHOR,"unit_scale":UNIT_SCALE,"units":units,
            "ground":self.ground.iter().map(|g|json!({"kind":g.kind,"vertices":g.positions.len(),"triangles":g.indices.len()/3})).collect::<Vec<_>>()}),
        )
    }
}
