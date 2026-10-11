use crate::{
    Inputs, J, Result, array, assets,
    granny::{self, Granny},
    integer, json,
    model::{self, Animation, Mesh, Skeleton},
    number, require, string,
    terrain::{self, Map, Piece},
};
use std::collections::BTreeMap;
pub struct Context<'a> {
    pub inputs: &'a Inputs,
    pub graphs: BTreeMap<String, Granny>,
    pub pieces: BTreeMap<String, Piece>,
}
impl<'a> Context<'a> {
    pub fn new(inputs: &'a Inputs) -> Self {
        Self {
            inputs,
            graphs: BTreeMap::new(),
            pieces: BTreeMap::new(),
        }
    }
    pub fn graph(&mut self, name: &str) -> Result<&mut Granny> {
        let name = assets::basename(name);
        if !self.graphs.contains_key(&name) {
            let (_, data) = self.inputs.named(&name)?;
            let dictionary = if name.ends_with(".gsd") {
                BTreeMap::new()
            } else {
                let dict = if name == "forest_europe.gr2" {
                    "terrainmodels_stringdatabase.gsd"
                } else {
                    "unitmodels_stringdatabase.gsd"
                };
                let (_, d) = self.inputs.named(dict)?;
                let mut g = Granny::new(d, BTreeMap::new())?;
                g.dictionary()?.0
            };
            let g = Granny::new(data, dictionary)?;
            if name.ends_with(".gr2") {
                require(g.header[14] == 2, "GR2/GSD marker pairing")?;
            }
            self.graphs.insert(name.clone(), g);
        }
        Ok(self.graphs.get_mut(&name).unwrap())
    }
    pub fn mesh(&mut self, v: &J) -> Result<Mesh> {
        if let Some(i) = v["model_index"].as_u64() {
            let root = self.graph("forest_europe.gr2")?.graph()?;
            let model = array(&root["Models"])?
                .get(i as usize)
                .ok_or("forest model index")?;
            Mesh::parse(&model["MeshBindings"][0]["Mesh"])
        } else {
            let root = self.graph("warrior.gr2")?.graph()?;
            Mesh::parse(&root["Models"][0]["MeshBindings"][0]["Mesh"])
        }
    }
    pub fn warrior(&mut self) -> Result<(Mesh, Skeleton, Animation)> {
        let mesh = self.mesh(&json!({}))?;
        let skeleton = Skeleton::parse(
            &self.graph("warrior.gr2")?.graph()?["Models"][0]["Skeleton"],
            &mesh,
        )?;
        let animation = Animation::parse(self.graph("warrior_idlea.gr2")?.graph()?)?;
        Ok((mesh, skeleton, animation))
    }
    pub fn piece(&mut self, kind: &str) -> Result<&Piece> {
        if !self.pieces.contains_key(kind) {
            self.pieces
                .insert(kind.into(), Piece::load(self.inputs, kind)?);
        }
        Ok(&self.pieces[kind])
    }
    pub fn run(&mut self, v: &J) -> Result<J> {
        let operation = string(&v["operation"])?;
        match operation {
            "header" => {
                let g = self.graph(string(&v["asset"])?)?;
                Ok(
                    json!({"version":g.header[0],"file_bytes":g.header[1],"sections":g.sections.len(),"type_tag":g.header[9],"crc32":g.header[2]}),
                )
            }
            "decode_section" => self
                .graph(string(&v["asset"])?)?
                .section_result(integer(&v["section"])?),
            "fixup_digest" => self
                .graph(string(&v["asset"])?)?
                .fixup_result(integer(&v["section"])?),
            "dictionary_digest" => {
                let (map, strings) = self.graph(string(&v["asset"])?)?.dictionary()?;
                let mut data = vec![];
                for s in &strings {
                    data.extend((s.len() as u32).to_le_bytes());
                    data.extend(s.as_bytes());
                }
                Ok(
                    json!({"strings":strings.len(),"unique_keys":map.len(),"sha256":assets::hash(&data)}),
                )
            }
            "object_path" => {
                let mut node = self.graph(string(&v["asset"])?)?.graph()?;
                for part in string(&v["path"])?.split('.') {
                    node = if let Ok(i) = part.parse::<usize>() {
                        array(node)?.get(i).ok_or("object path index")?
                    } else {
                        node.get(part)
                            .ok_or_else(|| format!("missing object path field {part}"))?
                    };
                }
                Ok(if let Some(a) = node.as_array() {
                    json!({"count":a.len()})
                } else if let Some(o) = node.as_object() {
                    json!({"keys":o.keys().collect::<Vec<_>>()})
                } else {
                    json!({"value":node})
                })
            }
            "reject_mutation" => {
                let mut data = self.inputs.get(string(&v["asset"])?)?.to_vec();
                Granny::new(&data, BTreeMap::new())?;
                match string(&v["mutation"])? {
                    "magic" => data[0] ^= 1,
                    "file_size" => {
                        let n = crate::u32le(&data, 36)? + 1;
                        data[36..40].copy_from_slice(&n.to_le_bytes());
                    }
                    "crc" => *data.last_mut().ok_or("empty mutation seed")? ^= 1,
                    "version" => data[32..36].copy_from_slice(&99u32.to_le_bytes()),
                    _ => return Err("mutation selector".into()),
                }
                Ok(
                    json!({"result":if Granny::new(&data,BTreeMap::new()).is_err(){"REJECT"}else{"ACCEPT"}}),
                )
            }
            "mesh_digest" => Ok(self.mesh(v)?.digest()),
            "vertex" => self.mesh(v)?.vertex(integer(&v["vertex"])?),
            "triangle" => {
                let m = self.mesh(v)?;
                let start = integer(&v["triangle"])?
                    .checked_mul(3)
                    .ok_or("triangle overflow")?;
                Ok(json!({"indices":m.indices.get(start..start+3).ok_or("triangle index")?}))
            }
            "binding_map" | "bind_bone" | "bind_skin_position" => {
                let m = self.mesh(&json!({}))?;
                let s = Skeleton::parse(
                    &self.graph("warrior.gr2")?.graph()?["Models"][0]["Skeleton"],
                    &m,
                )?;
                if operation == "binding_map" {
                    return Ok(
                        json!({"skeleton_bones":s.bones.len(),"binding_bones":s.binding_map.len(),"skeleton_indices":s.binding_map}),
                    );
                }
                if operation == "bind_skin_position" {
                    let vertex = m
                        .vertices
                        .get(integer(&v["vertex"])?)
                        .ok_or("skin vertex index")?;
                    return Ok(json!({"position":s.skin(&s.bind_world,vertex)?}));
                }
                let i = integer(&v["bone"])?;
                let b = s.bones.get(i).ok_or("bone index")?;
                let world = s.bind_world[i];
                Ok(
                    json!({"name":b.name,"parent":b.parent,"world_translation":[world[0][3],world[1][3],world[2][3]],"world_basis":world[..3].iter().map(|r|r[..3].to_vec()).collect::<Vec<_>>()}),
                )
            }
            "animation_metadata" | "curve_controls" | "instance_time" | "sample_pose" => {
                let a = Animation::parse(self.graph("warrior_idlea.gr2")?.graph()?)?;
                match operation {
                    "animation_metadata" => Ok(a.metadata()),
                    "instance_time" => Ok(
                        json!({"time_seconds":a.time(integer(&v["frame"] )?,integer(&v["instance"] )?,integer(&v["instances"] )?)?}),
                    ),
                    "curve_controls" => {
                        let curves = a
                            .tracks
                            .get(string(&v["track"])?)
                            .ok_or("animation track")?;
                        let i = ["PositionCurve", "OrientationCurve", "ScaleShearCurve"]
                            .iter()
                            .position(|&c| Some(c) == v["channel"].as_str())
                            .ok_or("curve channel")?;
                        Ok(curves[i].summary())
                    }
                    _ => {
                        let m = self.mesh(&json!({}))?;
                        let s = Skeleton::parse(
                            &self.graph("warrior.gr2")?.graph()?["Models"][0]["Skeleton"],
                            &m,
                        )?;
                        let t = number(&v["time_seconds"])?;
                        require(v["wrap"] == false, "raw pose wrap policy")?;
                        let world = a.pose(&s, t)?;
                        Ok(
                            json!({"pelvis_translation":a.tracks.get("Base HumanPelvis").ok_or("pelvis track")?[0].sample(t,false)?,"left_calf_quaternion":a.tracks.get("Base HumanLCalf").ok_or("calf track")?[1].sample(t,true)?,"right_foot_quaternion":a.tracks.get("Base HumanRFoot").ok_or("foot track")?[1].sample(t,true)?,"vertex0":s.skin(&world,m.vertices.first().ok_or("vertex0")?)?,"vertex431":s.skin(&world,m.vertices.get(431).ok_or("vertex431")?)?,"world_matrices":world}),
                        )
                    }
                }
            }
            "plot" | "crop" | "base_array" => {
                let map = Map::parse(self.inputs.get(string(&v["asset"])?)?)?;
                match operation {
                    "plot" => map.plot(integer(&v["x"])?, integer(&v["y"])?),
                    "crop" => map.crop(
                        [integer(&v["origin"][0])?, integer(&v["origin"][1])?],
                        [integer(&v["size"][0])?, integer(&v["size"][1])?],
                    ),
                    _ => Ok(
                        json!({"version":map.version,"width":map.width,"height":map.height,"record_count":map.width*map.height,"sha256":assets::hash(&map.raw)}),
                    ),
                }
            }
            "hex_center" => Ok(
                json!({"center":terrain::center(integer(&v["local_plot"][0])?,integer(&v["local_plot"][1])?,integer(&v["workload"][0])?,integer(&v["workload"][1])?,[integer(&v["global_origin"][0])?,integer(&v["global_origin"][1])?])}),
            ),
            "corner" => {
                let xz = terrain::corners()
                    .get(integer(&v["corner"])?)
                    .copied()
                    .ok_or("hex corner")?;
                Ok(json!({"xz":xz,"radius":(xz[0]*xz[0]+xz[1]*xz[1]).sqrt()}))
            }
            "hex_topology" => {
                let (vertices, indices) = terrain::topology(integer(&v["subdivision"])?)?;
                let data: Vec<u8> = indices.iter().flat_map(|i| i.to_le_bytes()).collect();
                Ok(
                    json!({"vertices":vertices.len(),"triangles":indices.len()/3,"first_triangles":indices[..12].chunks_exact(3).collect::<Vec<_>>(),"last_triangles":indices[indices.len()-12..].chunks_exact(3).collect::<Vec<_>>(),"indices_sha256":assets::hash(&data)}),
                )
            }
            "workload_population" => Ok(Map::parse(self.inputs.get(terrain::MAP)?)?
                .population(integer(&v["workload"][0])?, integer(&v["workload"][1])?)?
                .0),
            "project" => Ok(terrain::project(
                model::f3(&v["point"])?,
                model::f3(&v["eye"])?,
                [number(&v["viewport"][0])?, number(&v["viewport"][1])?],
            )),
            "piece_descriptor" => Ok(self.piece(string(&v["kind"])?)?.descriptor.clone()),
            "height_normal" => {
                let p = self.piece(string(&v["kind"])?)?;
                let x = number(&v["local_xz"][0])?;
                let z = number(&v["local_xz"][1])?;
                Ok(json!({"height":p.height(x,z),"normal":p.normal(x,z)}))
            }
            "select_piece" => Ok(
                json!({"kind":terrain::select(string(&v["terrain"] )?,integer(&v["elevation"] )?)?}),
            ),
            "layer_weight" => Ok(
                json!({"secondary_weight":terrain::layer_weight(string(&v["kind"] )?,number(&v["relief"] )?)}),
            ),
            "dds_header" => {
                let t = assets::Texture::decode(self.inputs.get(string(&v["asset"])?)?, false)?;
                Ok(
                    json!({"width":t.w,"height":t.h,"format":t.format,"mip_count":crate::u32le(self.inputs.get(string(&v["asset"] )?)?,28)?,"caps2":crate::u32le(self.inputs.get(string(&v["asset"] )?)?,112)?}),
                )
            }
            "lambert" => {
                let mut n = model::f3(&v["normal"])?;
                model::normalize(&mut n)?;
                if v["front_face"] == false {
                    n = n.map(|v| -v);
                }
                let light = terrain::normalize([-0.5, 1., 0.3]);
                let factor = 0.3 + 0.7 * terrain::dot(n, light).max(0.);
                Ok(json!({"rgb":model::f3(&v["albedo"] )?.map(|v|v*factor),"alpha":1.0}))
            }
            "forest_alpha_test" => Ok(json!({"discard":number(&v["sampled_alpha"])?<128./255.})),
            "unit_texture_binding" => {
                let m = self.mesh(&json!({}))?;
                let maps = array(&m.material["Maps"])?;
                let map = maps
                    .iter()
                    .find(|m| m["Usage"] == v["sampler"])
                    .ok_or("material sampler relation")?;
                let path = string(&map["Map"]["Texture"]["FromFileName"])?;
                let (name, _) = self.inputs.named(&assets::basename(path))?;
                Ok(json!({"asset":name}))
            }
            "unit_material_metadata" => {
                let m = self.mesh(&json!({}))?;
                let data = &m.material["ExtendedData"];
                let parameters = &data["ParameterSet0"];
                let names = array(&parameters["ParamNames"])?;
                let sizes = array(&parameters["ParamSize"])?;
                require(
                    names.len() == integer(&parameters["ParamCount"])?
                        && names.len() == sizes.len(),
                    "material parameter count",
                )?;
                Ok(
                    json!({"shader":data["ShaderSet"],"alpha_mode":data["AlphaMode"],"z_mode":data["ZMode"],"alpha_ref":data["AlphaRef"],"skin_bone_count":data["SkinBoneCount"],"parameter_names":names.iter().map(granny::scalar).collect::<Vec<_>>(),"parameter_sizes":sizes.iter().map(granny::scalar).collect::<Vec<_>>()}),
                )
            }
            _ => Err(format!("unsupported S1 operation {operation}").into()),
        }
    }
}
