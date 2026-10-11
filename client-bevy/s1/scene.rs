//! Contract scene on Bevy meshes, materials, skin buffers and screenshot readback.
use crate::{
    Inputs, J, Result, assets, json, model, require,
    scene_data::{self, Scene},
};
use bevy::{
    app::AppExit,
    asset::RenderAssetUsages,
    camera::{CameraProjection, RenderTarget, SubCameraView},
    core_pipeline::{core_3d::Opaque3d, tonemapping::Tonemapping},
    diagnostic::DiagnosticsStore,
    image::{ImageAddressMode, ImageFilterMode, ImageSampler, ImageSamplerDescriptor},
    math::Vec3A,
    mesh::{
        Indices, MeshVertexBufferLayoutRef, VertexAttributeValues,
        skinning::{SkinnedMesh, SkinnedMeshInverseBindposes},
    },
    pbr::{MaterialPipeline, MaterialPipelineKey, SkinUniforms},
    prelude::*,
    render::{
        Render, RenderApp, RenderPlugin, RenderSystems,
        diagnostic::RenderDiagnosticsPlugin,
        extract_resource::{ExtractResource, ExtractResourcePlugin},
        render_asset::RenderAssets,
        render_phase::ViewBinnedRenderPhases,
        render_resource::*,
        renderer::{RenderAdapterInfo, RenderDevice, RenderQueue},
        settings::{Backends, InstanceFlags, RenderCreation, WgpuSettings},
        sync_world::MainEntity,
        texture::GpuImage,
        view::screenshot::{Screenshot, ScreenshotCaptured},
        view::{ViewDepthStencilTexture, ViewTarget},
    },
    shader::ShaderRef,
    sprite_render::{AlphaMode2d, Material2d, Material2dPlugin},
    window::{PresentMode, WindowPosition, WindowResolution},
    winit::{UpdateMode, WinitSettings},
};
use std::{
    collections::BTreeMap,
    sync::{Arc, Mutex},
    time::Instant,
};

#[derive(Asset, TypePath, AsBindGroup, Debug, Clone)]
#[bind_group_data(SurfaceKey)]
struct Surface {
    #[uniform(0)]
    mode: Vec4,
    #[texture(1)]
    #[sampler(2)]
    base: Handle<Image>,
    #[texture(3)]
    top: Handle<Image>,
}
#[derive(Clone, Copy, Hash, PartialEq, Eq)]
struct SurfaceKey(bool);
impl From<&Surface> for SurfaceKey {
    fn from(m: &Surface) -> Self {
        Self(m.mode.y == 1.)
    }
}
impl Material for Surface {
    fn vertex_shader() -> ShaderRef {
        "embedded://civ5_s1/scene.wesl".into()
    }
    fn fragment_shader() -> ShaderRef {
        Self::vertex_shader()
    }
    fn enable_prepass() -> bool {
        false
    }
    fn enable_shadows() -> bool {
        false
    }
    fn enable_oit() -> bool {
        false
    }
    fn specialize(
        _: &MaterialPipeline,
        d: &mut RenderPipelineDescriptor,
        _: &MeshVertexBufferLayoutRef,
        key: MaterialPipelineKey<Self>,
    ) -> std::result::Result<(), SpecializedMeshPipelineError> {
        d.primitive.cull_mode = if key.bind_group_data.0 {
            None
        } else {
            Some(Face::Back)
        };
        let depth = d.depth_stencil.as_mut().unwrap();
        depth.depth_write_enabled = Some(true);
        depth.depth_compare = Some(CompareFunction::GreaterEqual);
        for target in d.fragment.as_mut().unwrap().targets.iter_mut().flatten() {
            target.blend = None;
        }
        Ok(())
    }
}
#[derive(Asset, TypePath, AsBindGroup, Debug, Clone)]
struct Preview {
    #[texture(0)]
    #[sampler(1)]
    image: Handle<Image>,
}
impl Material2d for Preview {
    fn fragment_shader() -> ShaderRef {
        "embedded://civ5_s1/preview.wesl".into()
    }
    fn alpha_mode(&self) -> AlphaMode2d {
        AlphaMode2d::Opaque
    }
}
#[derive(Debug, Clone)]
struct FiniteProjection(PerspectiveProjection);
impl CameraProjection for FiniteProjection {
    fn get_clip_from_view(&self) -> Mat4 {
        Mat4::perspective_rh(self.0.fov, self.0.aspect_ratio, self.0.far, self.0.near)
    }
    fn get_clip_from_view_for_sub(&self, _: &SubCameraView) -> Mat4 {
        self.get_clip_from_view()
    }
    fn update(&mut self, w: f32, h: f32) {
        self.0.update(w, h);
    }
    fn far(&self) -> f32 {
        self.0.far
    }
    fn get_frustum_corners(&self, n: f32, f: f32) -> [Vec3A; 8] {
        self.0.get_frustum_corners(n, f)
    }
}
fn matrix(m: model::Matrix) -> Mat4 {
    Mat4::from_cols_array(&std::array::from_fn(|i| m[i % 4][i / 4] as f32))
}
fn placement(p: &scene_data::Placement, anchor: [f64; 3], scale: f64) -> Mat4 {
    Mat4::from_translation(Vec3::from_array(p.translation.map(|x| x as f32)))
        * Mat4::from_rotation_y((p.yaw as f32).to_radians())
        * Mat4::from_rotation_x(-std::f32::consts::FRAC_PI_2)
        * Mat4::from_scale(Vec3::splat(scale as f32))
        * Mat4::from_translation(-Vec3::from_array(anchor.map(|x| x as f32)))
}
pub fn self_test() -> Result<()> {
    let projection = FiniteProjection(PerspectiveProjection {
        fov: 50f32.to_radians(),
        aspect_ratio: 16. / 9.,
        near: 0.1,
        far: 250.,
        ..default()
    });
    let clip = projection.get_clip_from_view();
    require(
        (clip.project_point3(Vec3::new(0., 0., -0.1)).z - 1.).abs() < 1e-6,
        "finite reverse near plane",
    )?;
    require(
        clip.project_point3(Vec3::new(0., 0., -250.)).z.abs() < 1e-6,
        "finite reverse far plane",
    )?;
    let edge = 0.1 * (25f32.to_radians()).tan();
    require(
        (clip.project_point3(Vec3::new(0., edge, -0.1)).y - 1.).abs() < 1e-6,
        "contract vertical field of view",
    )?;
    let p = scene_data::Placement {
        plot: [0, 0],
        kind: "self-test".into(),
        ordinal: 0,
        translation: [0.; 3],
        yaw: 0.,
    };
    require(
        (placement(&p, [0.; 3], 1.).transform_point3(Vec3::new(1., 2., 3.))
            - Vec3::new(1., 3., -2.))
        .length()
            < 1e-6,
        "right-handed source axes",
    )?;
    Ok(())
}
fn model_mesh(m: &model::Mesh) -> Mesh {
    let mut mesh = Mesh::new(
        PrimitiveTopology::TriangleList,
        RenderAssetUsages::default(),
    );
    mesh.insert_attribute(
        Mesh::ATTRIBUTE_POSITION,
        m.vertices
            .iter()
            .map(|v| v.position.map(|x| x as f32))
            .collect::<Vec<_>>(),
    );
    mesh.insert_attribute(
        Mesh::ATTRIBUTE_NORMAL,
        m.vertices
            .iter()
            .map(|v| v.normal.map(|x| x as f32))
            .collect::<Vec<_>>(),
    );
    mesh.insert_attribute(
        Mesh::ATTRIBUTE_UV_0,
        m.vertices
            .iter()
            .map(|v| [v.uv[0] as f32, v.uv[1] as f32])
            .collect::<Vec<_>>(),
    );
    mesh.insert_attribute(
        Mesh::ATTRIBUTE_COLOR,
        vec![[0., 0., 0., 0.]; m.vertices.len()],
    );
    mesh.insert_indices(Indices::U16(m.indices.clone()));
    if m.skinned {
        mesh.insert_attribute(
            Mesh::ATTRIBUTE_JOINT_INDEX,
            VertexAttributeValues::Uint16x4(
                m.vertices
                    .iter()
                    .map(|v| v.bindings.map(u16::from))
                    .collect(),
            ),
        );
        mesh.insert_attribute(
            Mesh::ATTRIBUTE_JOINT_WEIGHT,
            m.vertices
                .iter()
                .map(|v| v.weights.map(|x| x as f32 / 255.))
                .collect::<Vec<_>>(),
        );
    }
    mesh
}
fn texture(inputs: &Inputs, name: &str) -> Result<(Image, J)> {
    let (path, data) = inputs.named(name)?;
    let d = assets::Texture::decode(data, false)?;
    require(
        d.format == "DXT5" && d.tile == 0,
        "native ordinary BC3 texture",
    )?;
    let mips = crate::integer(&d.header["mip_count"])?;
    require(mips > 0 && mips <= 16, "BC3 mip count")?;
    let expected = (0..mips)
        .map(|i| (d.w >> i).max(1).div_ceil(4) * (d.h >> i).max(1).div_ceil(4) * 16)
        .sum::<usize>();
    require(data.len() == 128 + expected, "complete BC3 mip extent")?;
    let mut image = Image::default();
    image.texture_descriptor.size = Extent3d {
        width: d.w as u32,
        height: d.h as u32,
        depth_or_array_layers: 1,
    };
    image.texture_descriptor.format = TextureFormat::Bc3RgbaUnorm;
    image.texture_descriptor.mip_level_count = mips as u32;
    image.texture_descriptor.usage = TextureUsages::TEXTURE_BINDING | TextureUsages::COPY_DST;
    image.data = Some(data[128..].to_vec());
    image.sampler = ImageSampler::Descriptor(ImageSamplerDescriptor {
        address_mode_u: ImageAddressMode::Repeat,
        address_mode_v: ImageAddressMode::Repeat,
        mag_filter: ImageFilterMode::Linear,
        min_filter: ImageFilterMode::Linear,
        mipmap_filter: ImageFilterMode::Nearest,
        ..default()
    });
    Ok((
        image,
        json!({"path":path,"width":d.w,"height":d.h,"mips":mips,"format":"BC3_UNORM","uploaded_bytes":expected,"lod":0,"filter":"bilinear repeat","sha256":inputs.hashes[path]}),
    ))
}
struct Unit {
    mesh: Entity,
    joints: Vec<Entity>,
    transform: Mat4,
}
#[derive(Resource)]
struct State {
    scene: Scene,
    units: Vec<Unit>,
    frame: usize,
    advance: bool,
    updates: usize,
    sample_times: Vec<f64>,
    audit: J,
    target: Handle<Image>,
    output: String,
    requested: bool,
    start: Instant,
}
#[derive(Resource, Clone, Default)]
struct Shared(Arc<Mutex<Results>>);
#[derive(Default)]
struct Results {
    capture: Option<std::result::Result<(), String>>,
    render: J,
    frames: usize,
    history: Vec<J>,
    readback: J,
}
#[derive(Resource, Clone, ExtractResource, Default)]
#[extract_app(RenderApp)]
struct Expected {
    frame: usize,
    palettes: Vec<(Entity, Vec<Mat4>)>,
    geometry: std::collections::HashMap<MainEntity, (String, usize, usize)>,
    textures: Vec<(String, Handle<Image>)>,
}
fn animate(
    mut state: ResMut<State>,
    mut transforms: Query<&mut GlobalTransform>,
    mut expected: ResMut<Expected>,
) {
    if state.requested {
        return;
    }
    let now = Instant::now();
    expected.frame = state.frame;
    expected.palettes.clear();
    for (i, unit) in state.units.iter().enumerate() {
        let t = state
            .scene
            .animation
            .time(state.frame, i, state.units.len())
            .expect("validated phase");
        let world = state
            .scene
            .animation
            .pose(&state.scene.skeleton, t)
            .expect("validated animation");
        let mut palette = vec![];
        for (j, &bone) in state.scene.skeleton.binding_map.iter().enumerate() {
            let joint = unit.transform * matrix(world[bone]);
            *transforms.get_mut(unit.joints[j]).unwrap() = GlobalTransform::from(joint);
            palette.push(joint * matrix(state.scene.skeleton.bones[bone].inverse));
        }
        expected.palettes.push((unit.mesh, palette));
    }
    state.updates += 1;
    state.sample_times.push(now.elapsed().as_secs_f64() * 1000.);
    if state.advance {
        state.frame += 1;
    }
}
fn render_audit(
    skins: Res<SkinUniforms>,
    expected: Res<Expected>,
    shared: Res<Shared>,
    adapter: Res<RenderAdapterInfo>,
    device: Res<RenderDevice>,
    queue: Res<RenderQueue>,
    cache: Res<PipelineCache>,
    phases: Res<ViewBinnedRenderPhases<Opaque3d>>,
    images: Res<RenderAssets<GpuImage>>,
    views: Query<(&ViewTarget, Option<&ViewDepthStencilTexture>)>,
) {
    let mut max_delta = 0f32;
    let mut matched = 0;
    for (entity, palette) in &expected.palettes {
        if let Some(index) = skins.skin_index(MainEntity::from(*entity)) {
            if let Some(actual) = skins
                .current_staging_buffer
                .get(index as usize..index as usize + palette.len())
            {
                for (a, b) in actual.iter().zip(palette) {
                    for (x, y) in a.to_cols_array().into_iter().zip(b.to_cols_array()) {
                        max_delta = if x.is_finite() && y.is_finite() {
                            max_delta.max((x - y).abs())
                        } else {
                            f32::INFINITY
                        };
                    }
                }
                matched += 1;
            }
        }
    }
    let mut bins = vec![];
    let mut submitted_instances = 0;
    let mut submitted_vertices = 0;
    let mut submitted_triangles = 0;
    let mut ready_pipelines = 0;
    let mut unsupported_bins = 0;
    for phase in phases.values() {
        unsupported_bins += phase.multidrawable_meshes.len()
            + phase.unbatchable_meshes.len()
            + phase.non_mesh_items.len();
        for ((key, _), bin) in &phase.batchable_meshes {
            let ready = cache.get_render_pipeline(key.pipeline).is_some();
            if ready {
                ready_pipelines += 1;
            }
            let mut kinds = BTreeMap::new();
            for entity in bin.entities().keys() {
                if let Some((kind, vertices, triangles)) = expected.geometry.get(entity) {
                    *kinds.entry(kind).or_insert(0) += 1;
                    submitted_instances += 1;
                    submitted_vertices += vertices;
                    submitted_triangles += triangles;
                }
            }
            if !ready {
                bins.push(
                    json!({"pipeline_ready":false,"instances":bin.entities().len(),"kinds":kinds}),
                );
                continue;
            }
            let d = cache.get_render_pipeline_descriptor(key.pipeline);
            bins.push(json!({"instances":bin.entities().len(),"kinds":kinds,"pipeline_ready":ready,"primitive":format!("{:?}",d.primitive),"depth":format!("{:?}",d.depth_stencil),"targets":format!("{:?}",d.fragment.as_ref().unwrap().targets),"samples":d.multisample.count}));
        }
    }
    let bytes = skins
        .current_staging_buffer
        .iter()
        .flat_map(|m| m.to_cols_array().into_iter().flat_map(f32::to_le_bytes))
        .collect::<Vec<_>>();
    let mut result = shared.0.lock().unwrap();
    if result.history.len() < 256 {
        result.history.push(json!({"frame":expected.frame,"matched":matched,"max_delta":max_delta,"staging_sha256":assets::hash(&bytes),"bytes":bytes.len()}));
    }
    result.frames += 1;
    let textures=expected.textures.iter().filter_map(|(name,handle)|images.get(handle).map(|image|json!({"name":name,"size":[image.texture.width(),image.texture.height()],"mips":image.texture.mip_level_count(),"format":format!("{:?}",image.texture.format())}))).collect::<Vec<_>>();
    let view_textures=views.iter().map(|(view,depth)|json!({"main_size":[view.main_texture().width(),view.main_texture().height()],"main_format":format!("{:?}",view.main_texture_format()),"main_pair_requested_bytes":view.main_texture().width() as u64*view.main_texture().height() as u64*8,"depth":depth.map(|d|format!("{:?}",d.texture().format())),"depth_requested_bytes":depth.map(|d|d.texture().width() as u64*d.texture().height() as u64*4)})).collect::<Vec<_>>();
    result.render = json!({"frame":expected.frame,"matched_palettes":matched,"expected_palettes":expected.palettes.len(),"palette_max_abs_delta":max_delta,"staging_bytes":skins.current_staging_buffer.len()*64,"skin_buffer_bytes":skins.current_buffer.size(),"adapter":json!({"name":adapter.name,"vendor":adapter.vendor,"device":adapter.device,"backend":format!("{:?}",adapter.backend),"driver":adapter.driver,"driver_info":adapter.driver_info}),"device_features":format!("{:?}",device.features()),"timestamp_period_ns":queue.get_timestamp_period(),"pipelines_waiting":cache.waiting_pipelines().count(),"opaque_bins":bins,"direct_draws":ready_pipelines,"unsupported_bins":unsupported_bins,"submitted_instances":submitted_instances,"submitted_vertices":submitted_vertices,"submitted_triangles":submitted_triangles,"logical_instances":expected.geometry.len(),"gpu_textures":textures,"view_textures":view_textures});
}
fn capture(
    mut commands: Commands,
    mut state: ResMut<State>,
    shared: Res<Shared>,
    window: Single<&Window>,
    diagnostics: Res<DiagnosticsStore>,
    mut exit: MessageWriter<AppExit>,
) {
    let data = shared.0.lock().unwrap();
    let ready = data.frames >= 20
        && data.render["matched_palettes"] == json!(state.units.len())
        && data.render["pipelines_waiting"] == 0
        && data.render["unsupported_bins"] == 0
        && data.render["submitted_instances"] == json!(state.scene.placements.len())
        && data.render["direct_draws"] == json!(7);
    let captured = data.capture.is_some();
    drop(data);
    if ready && !state.requested {
        state.requested = true;
        state.audit["stage"] = json!("GPU screenshot requested; see capture result");
        state.audit["window_physical"] = json!([window.physical_width(), window.physical_height()]);
        state.audit["window_scale_factor"] = json!(window.scale_factor());
        state.audit["animation_updates"] = json!(state.updates);
        state.audit["sample_and_joint_publish_ms"] = json!(state.sample_times);
        state.audit["render"] = shared.0.lock().unwrap().render.clone();
        state.audit["palette_history"] = json!(shared.0.lock().unwrap().history);
        state.audit["diagnostics"] = json!(
            diagnostics
                .iter()
                .map(|d| json!({"path":d.path().as_str(),"value":d.value(),"suffix":d.suffix}))
                .collect::<Vec<_>>()
        );
        let path = format!("{}.png", state.output);
        let shared = shared.clone();
        commands
            .spawn(Screenshot::image(state.target.clone()))
            .observe(move |captured: On<ScreenshotCaptured>| {
                let mut raw = captured.image.clone();
                if raw.texture_descriptor.format != TextureFormat::Rgba8Unorm {
                    shared.0.lock().unwrap().capture=Some(Err("unexpected readback format".into()));
                    return;
                }
                let digest=assets::hash(raw.data.as_ref().expect("screenshot bytes"));
                // Bevy's PNG adapter accepts this tag; only CPU metadata changes, never pixel bytes.
                raw.texture_descriptor.format=TextureFormat::Rgba8UnormSrgb;
                let result = raw
                    .try_into_dynamic()
                    .map_err(|e| e.to_string())
                    .and_then(|image| {
                        if assets::hash(image.as_bytes()) != digest {return Err("PNG adapter changed UNORM pixels".into());}
                        image.save(&path).map_err(|e| e.to_string())
                    });
                let mut shared=shared.0.lock().unwrap();
                shared.readback=json!({"format":"Rgba8Unorm","raw_rgba_sha256":digest,"png_transfer":"none; identical raw bytes verified before encoding"});
                shared.capture = Some(result);
            });
    }
    if captured || state.start.elapsed().as_secs() > 240 {
        state.audit["elapsed_seconds"] = json!(state.start.elapsed().as_secs_f64());
        state.audit["capture_result"] = json!(format!("{:?}", shared.0.lock().unwrap().capture));
        state.audit["readback"] = shared.0.lock().unwrap().readback.clone();
        state.audit["stage"] =
            json!("GPU readback result recorded; Python conformance audit is separate");
        state.audit["render"] = shared.0.lock().unwrap().render.clone();
        state.audit["captured_simulation_frame"] = state.audit["render"]["frame"].clone();
        state.audit["palette_history"] = json!(shared.0.lock().unwrap().history);
        std::fs::write(
            format!("{}.json", state.output),
            serde_json::to_vec_pretty(&state.audit).unwrap(),
        )
        .expect("write audit");
        exit.write(AppExit::Success);
    }
}
pub fn run(
    inputs: Inputs,
    args: &BTreeMap<String, String>,
    start: Instant,
    io_ms: f64,
) -> Result<()> {
    let width = args
        .get("--width")
        .map(|s| s.parse())
        .transpose()?
        .unwrap_or(1920u32);
    let height = args
        .get("--height")
        .map(|s| s.parse())
        .transpose()?
        .unwrap_or(1080u32);
    require(
        matches!((width, height), (1920, 1080) | (3834, 2120)),
        "prescribed physical resolution",
    )?;
    let frame = args
        .get("--frame")
        .map(|s| s.parse())
        .transpose()?
        .unwrap_or(0usize);
    let scene = Scene::load(
        &inputs,
        args.get("--workload").is_some_and(|s| s == "heavy"),
    )?;
    let mut audit = scene.audit(&inputs, frame)?;
    audit["preparation_ms"] = json!(scene.preparation_ms);
    audit["io_and_hash_ms"] = json!(io_ms);
    audit["payload_read_bytes"] = json!(inputs.files.values().map(Vec::len).sum::<usize>());
    audit["asset_read_bytes"] = json!(inputs.read_bytes);
    audit["startup_limits"] = json!(
        "Readback completion observed; first correct Present and GPU-fence startup timing NOT AVAILABLE in this smoke. NOT VALID — interference."
    );
    let shared = Shared::default();
    let mut app = App::new();
    let backend = if args.get("--backend").is_some_and(|s| s == "dx12") {
        Backends::DX12
    } else {
        Backends::VULKAN
    };
    app.add_plugins(
        DefaultPlugins
            .set(WindowPlugin {
                primary_window: Some(Window {
                    title: "S1c — NOT VALID timing: interference".into(),
                    resolution: WindowResolution::new(width, height).with_scale_factor_override(1.),
                    position: WindowPosition::At(IVec2::ZERO),
                    resizable: false,
                    decorations: false,
                    present_mode: PresentMode::AutoNoVsync,
                    desired_maximum_frame_latency: std::num::NonZeroU32::new(2),
                    ..default()
                }),
                ..default()
            })
            .set(RenderPlugin {
                render_creation: RenderCreation::Automatic(Box::new(WgpuSettings {
                    backends: Some(backend),
                    features: WgpuFeatures::TEXTURE_COMPRESSION_BC,
                    instance_flags: InstanceFlags::empty(),
                    ..default()
                })),
                synchronous_pipeline_compilation: true,
                ..default()
            })
            .disable::<bevy::render::pipelined_rendering::PipelinedRenderingPlugin>(),
    );
    app.add_plugins((
        MaterialPlugin::<Surface>::default(),
        Material2dPlugin::<Preview>::default(),
        RenderDiagnosticsPlugin,
        ExtractResourcePlugin::<Expected>::default(),
    ));
    bevy::asset::embedded_asset!(app, "s1", "scene.wesl");
    bevy::asset::embedded_asset!(app, "s1", "preview.wesl");
    app.insert_resource(WinitSettings {
        focused_mode: UpdateMode::Continuous,
        unfocused_mode: UpdateMode::Continuous,
    });
    app.insert_resource(shared.clone())
        .init_resource::<Expected>();
    app.sub_app_mut(RenderApp)
        .insert_resource(shared.clone())
        .add_systems(Render, render_audit.after(RenderSystems::PrepareResources));
    let world = app.world_mut();
    let mut textures = BTreeMap::new();
    let mut texture_audit = vec![];
    for name in [
        "euro_grassland_d.dds",
        "euro_plain_d.dds",
        "euro_mountain_base_d.dds",
        "euro_mountain_top_d.dds",
        "forest_europe.dds",
        "warrior_diff.dds",
    ] {
        let (image, row) = texture(&inputs, name)?;
        textures.insert(name, world.resource_mut::<Assets<Image>>().add(image));
        texture_audit.push(row);
    }
    audit["textures"] = json!(texture_audit);
    world.resource_mut::<Expected>().textures = textures
        .iter()
        .map(|(name, handle)| (name.to_string(), handle.clone()))
        .collect();
    let mut materials = BTreeMap::new();
    for (kind, base, top, mode, double) in [
        (
            "grass",
            "euro_grassland_d.dds",
            "euro_grassland_d.dds",
            0.,
            0.,
        ),
        (
            "grass_hill",
            "euro_grassland_d.dds",
            "euro_mountain_base_d.dds",
            1.,
            0.,
        ),
        ("plains", "euro_plain_d.dds", "euro_plain_d.dds", 0., 0.),
        (
            "plains_hill",
            "euro_plain_d.dds",
            "euro_mountain_base_d.dds",
            1.,
            0.,
        ),
        (
            "mountain",
            "euro_mountain_base_d.dds",
            "euro_mountain_top_d.dds",
            2.,
            0.,
        ),
        ("forest", "forest_europe.dds", "forest_europe.dds", 3., 1.),
        ("warrior", "warrior_diff.dds", "warrior_diff.dds", 0., 1.),
    ] {
        audit["material_bindings"][kind] = json!({"base":base,"top":top,"mode":mode,"double_sided":double==1.,"alpha_cutoff":if kind=="forest"{Some(128./255.)}else{None},"sampler":"bilinear repeat; explicit LOD 0"});
        materials.insert(
            kind.to_owned(),
            world.resource_mut::<Assets<Surface>>().add(Surface {
                mode: Vec4::new(mode, double, 0., 0.),
                base: textures[base].clone(),
                top: textures[top].clone(),
            }),
        );
    }
    audit["owned_mesh_bytes"] = json!({"vertex":5*918*48+9*48+863*72,"index":5*4608*4+24*2+2022*2,"layout":"float32 position/normal/UV/color; skin u16x4 indices and f32x4 weights","excludes":"preview quad; allocator slack and engine auxiliary buffers","color_target":width as u64*height as u64*4,"gpu_committed_resident_attribution":"NOT AVAILABLE"});
    let mut meshes = BTreeMap::new();
    for g in &scene.ground {
        let mut m = Mesh::new(
            PrimitiveTopology::TriangleList,
            RenderAssetUsages::default(),
        );
        m.insert_attribute(Mesh::ATTRIBUTE_POSITION, g.positions.clone());
        m.insert_attribute(Mesh::ATTRIBUTE_NORMAL, g.normals.clone());
        m.insert_attribute(Mesh::ATTRIBUTE_UV_0, g.uvs.clone());
        m.insert_attribute(
            Mesh::ATTRIBUTE_COLOR,
            g.relief
                .iter()
                .map(|&h| [h, 0., 0., 0.])
                .collect::<Vec<_>>(),
        );
        m.insert_indices(Indices::U32(g.indices.clone()));
        meshes.insert(g.kind.clone(), world.resource_mut::<Assets<Mesh>>().add(m));
    }
    meshes.insert(
        "forest".into(),
        world
            .resource_mut::<Assets<Mesh>>()
            .add(model_mesh(&scene.forest)),
    );
    meshes.insert(
        "warrior".into(),
        world
            .resource_mut::<Assets<Mesh>>()
            .add(model_mesh(&scene.warrior)),
    );
    let inverse = world
        .resource_mut::<Assets<SkinnedMeshInverseBindposes>>()
        .add(SkinnedMeshInverseBindposes::from(
            scene
                .skeleton
                .binding_map
                .iter()
                .map(|&i| matrix(scene.skeleton.bones[i].inverse))
                .collect::<Vec<_>>(),
        ));
    let mut units = vec![];
    let mut geometry = std::collections::HashMap::new();
    for p in &scene.placements {
        let transform = if p.kind == "forest" {
            placement(p, scene.forest_anchor, scene.forest_scale)
        } else if p.kind == "warrior" {
            placement(p, scene_data::UNIT_ANCHOR, scene_data::UNIT_SCALE)
        } else {
            Mat4::from_translation(Vec3::from_array(p.translation.map(|x| x as f32)))
        };
        let entity = world
            .spawn((
                Mesh3d(meshes[&p.kind].clone()),
                MeshMaterial3d(materials[&p.kind].clone()),
                Transform::from_matrix(transform),
            ))
            .id();
        let (vertices, triangles) = if p.kind == "warrior" {
            (
                scene.warrior.vertices.len(),
                scene.warrior.indices.len() / 3,
            )
        } else if p.kind == "forest" {
            (scene.forest.vertices.len(), scene.forest.indices.len() / 3)
        } else {
            (918, 1536)
        };
        geometry.insert(
            MainEntity::from(entity),
            (p.kind.clone(), vertices, triangles),
        );
        if p.kind == "warrior" {
            let joints = (0..scene.skeleton.binding_map.len())
                .map(|_| world.spawn(GlobalTransform::IDENTITY).id())
                .collect::<Vec<_>>();
            world.entity_mut(entity).insert((
                SkinnedMesh {
                    inverse_bindposes: inverse.clone(),
                    joints: joints.clone(),
                },
                bevy::camera::visibility::NoFrustumCulling,
            ));
            units.push((
                p.ordinal,
                Unit {
                    mesh: entity,
                    joints,
                    transform,
                },
            ));
        }
    }
    units.sort_by_key(|(i, _)| *i);
    let units = units.into_iter().map(|(_, u)| u).collect();
    let mut target_image =
        Image::new_target_texture(width, height, TextureFormat::Rgba8Unorm, None);
    target_image.sampler = ImageSampler::nearest();
    let target = world.resource_mut::<Assets<Image>>().add(target_image);
    let projection = FiniteProjection(PerspectiveProjection {
        fov: 50f32.to_radians(),
        aspect_ratio: width as f32 / height as f32,
        near: 0.1,
        far: 250.,
        ..default()
    });
    audit["projection_columns"] = json!(projection.get_clip_from_view().to_cols_array());
    world.spawn((
        Camera3d::default(),
        Camera {
            order: -1,
            clear_color: ClearColorConfig::Custom(Color::linear_rgb(0.08, 0.10, 0.14)),
            ..default()
        },
        RenderTarget::Image(target.clone().into()),
        Projection::custom(projection),
        Transform::from_translation(Vec3::from_array(scene.eye().map(|x| x as f32)))
            .looking_at(Vec3::new(0., 0.2, 0.), Vec3::Y),
        Tonemapping::None,
        bevy::core_pipeline::tonemapping::DebandDither::Disabled,
        Msaa::Off,
        bevy::render::view::NoIndirectDrawing,
    ));
    world.spawn((
        Camera2d,
        Camera::default(),
        CompositingSpace::Srgb,
        Msaa::Off,
    ));
    let quad = world
        .resource_mut::<Assets<Mesh>>()
        .add(Rectangle::new(width as f32, height as f32));
    let preview = world.resource_mut::<Assets<Preview>>().add(Preview {
        image: target.clone(),
    });
    world.spawn((Mesh2d(quad), MeshMaterial2d(preview)));
    audit["render_state"] = json!({"output":"RGBA8_UNORM","physical_target":[width,height],"samples":1,"hdr":false,"tonemapping":"None","depth":"finite reverse Z; GreaterEqual; write; clear 0","near":0.1,"far":250.,"blending":false,"sRGB":false,"interpolation":"perspective","unit_forest":"double sided; flipped backface normals","terrain":"back-face cull","preview":"1:1 extra 2 triangles; CompositingSpace::Srgb","indirect_draw":"disabled; stock direct instancing retained for observable submitted bins","skinned_frustum_culling":"disabled; all prescribed units submitted","present":"AutoNoVsync","max_frame_latency":2,"timing_validity":"NOT VALID — interference","backend":format!("{backend:?}")});
    world.resource_mut::<Expected>().geometry = geometry;
    world.insert_resource(State {
        scene,
        units,
        frame,
        advance: args.contains_key("--advance"),
        updates: 0,
        sample_times: vec![],
        audit,
        target,
        output: args.get("--scene").unwrap().clone(),
        requested: false,
        start,
    });
    app.add_systems(Update, (animate, capture).chain());
    app.run();
    let result = shared.0.lock().unwrap();
    require(
        matches!(result.capture, Some(Ok(()))),
        "scene screenshot missing or failed",
    )?;
    require(
        result.render["palette_max_abs_delta"]
            .as_f64()
            .is_some_and(|d| d < 0.0002),
        "engine skin staging differs from contract palette",
    )?;
    Ok(())
}
