use crate::{
    Result,
    assets::Vfs,
    lua::Host,
    ui::{self, Draw, Node, Ui},
};
use bevy::{
    app::AppExit,
    asset::RenderAssetUsages,
    image::ImageSampler,
    prelude::*,
    reflect::TypePath,
    render::render_resource::AsBindGroup,
    render::{
        Render, RenderApp, RenderPlugin, RenderSystems,
        render_resource::{Extent3d, TextureDimension, TextureFormat},
        renderer::RenderAdapterInfo,
        view::screenshot::{Screenshot, ScreenshotCaptured},
    },
    shader::ShaderRef,
    sprite_render::{AlphaMode2d, Material2d, Material2dPlugin},
    window::{PresentMode, WindowPosition, WindowResolution},
    winit::{UpdateMode, WinitSettings},
};
use serde_json::{Value as J, json};
use std::{
    collections::{BTreeMap, HashMap},
    rc::Rc,
    sync::{Arc, Mutex},
    time::Instant,
};

pub struct Scene {
    host: Host,
    images: HashMap<usize, Handle<Image>>,
    entities: Vec<Entity>,
    materials: Vec<Handle<UiMaterial>>,
    mesh: Option<Handle<Mesh>>,
    screenshot: Option<String>,
    tree: String,
    requested: bool,
    finished: bool,
    last: Instant,
}
#[derive(Resource, Clone)]
struct Timing(Arc<Mutex<Measurements>>);
struct Measurements {
    start: Instant,
    first: Option<f64>,
    last: Option<Instant>,
    frames: usize,
    intervals: Vec<f64>,
    adapter: J,
    screenshot_result: Option<std::result::Result<(), String>>,
    screenshot_seconds: Option<f64>,
}
fn present_timing(timing: Res<Timing>, adapter: Res<RenderAdapterInfo>) {
    let now = Instant::now();
    let mut m = timing.0.lock().unwrap();
    if m.adapter.is_null() {
        m.adapter = json!({"name":adapter.name,"backend":format!("{:?}",adapter.backend),"device_type":format!("{:?}",adapter.device_type),"vendor":adapter.vendor,"device":adapter.device,"driver":adapter.driver,"driver_info":adapter.driver_info});
    }
    m.frames += 1;
    if m.first.is_none() {
        m.first = Some(m.start.elapsed().as_secs_f64());
    }
    if m.frames > 30 && m.intervals.len() < 300 {
        if let Some(last) = m.last {
            m.intervals
                .push(now.duration_since(last).as_secs_f64() * 1000.);
        }
    }
    m.last = Some(now);
}
fn setup(mut commands: Commands) {
    commands.spawn((Camera2d, Msaa::Off));
}
#[derive(Asset, TypePath, AsBindGroup, Debug, Clone)]
struct UiMaterial {
    #[uniform(0)]
    color: Vec4,
    #[uniform(0)]
    source: Vec4,
    #[uniform(0)]
    clip: Vec4,
    #[texture(1)]
    image: Option<Handle<Image>>,
}
impl Material2d for UiMaterial {
    fn fragment_shader() -> ShaderRef {
        "embedded://civ5_client_bevy/ui.wesl".into()
    }
    fn alpha_mode(&self) -> AlphaMode2d {
        AlphaMode2d::Blend
    }
}
fn submit(
    scene: &mut Scene,
    draws: Vec<Draw>,
    commands: &mut Commands,
    images: &mut Assets<Image>,
    meshes: &mut Assets<Mesh>,
    materials: &mut Assets<UiMaterial>,
    transforms: &mut Query<&mut Transform, With<Mesh2d>>,
) {
    let mesh = scene
        .mesh
        .get_or_insert_with(|| meshes.add(Rectangle::new(1., 1.)))
        .clone();
    let mut count = 0;
    for d in draws {
        let clipped = ui::intersect(d.dest, d.clip);
        if clipped[2] <= 0. || clipped[3] <= 0. || d.dest[2] <= 0. || d.dest[3] <= 0. {
            continue;
        }
        let (image, source) = if let Some(texture) = &d.texture {
            let key = Rc::as_ptr(texture) as usize;
            let handle = scene
                .images
                .entry(key)
                .or_insert_with(|| {
                    let mut image = Image::new(
                        Extent3d {
                            width: texture.w as u32,
                            height: texture.h as u32,
                            depth_or_array_layers: 1,
                        },
                        TextureDimension::D2,
                        texture.rgba.clone(),
                        TextureFormat::Rgba8Unorm,
                        RenderAssetUsages::MAIN_WORLD | RenderAssetUsages::RENDER_WORLD,
                    );
                    image.sampler = ImageSampler::nearest();
                    images.add(image)
                })
                .clone();
            (
                Some(handle),
                [
                    d.source[0] / texture.w as f64,
                    d.source[1] / texture.h as f64,
                    d.source[2] / texture.w as f64,
                    d.source[3] / texture.h as f64,
                ],
            )
        } else {
            (None, [0., 0., 1., 1.])
        };
        let material = UiMaterial {
            image,
            color: Vec4::from_array(d.color.map(|v| v as f32)),
            source: Vec4::from_array(source.map(|v| v as f32)),
            clip: Vec4::new(
                d.clip[0] as f32,
                d.clip[1] as f32,
                (d.clip[0] + d.clip[2]) as f32,
                (d.clip[1] + d.clip[3]) as f32,
            ),
        };
        let dest = d.dest;
        let transform = Transform::from_xyz(
            (dest[0] + dest[2] / 2. - 960.) as f32,
            (540. - dest[1] - dest[3] / 2.) as f32,
            count as f32 * 0.001,
        )
        .with_scale(Vec3::new(dest[2] as f32, dest[3] as f32, 1.));
        if let Some(entity) = scene.entities.get(count) {
            if let Ok(mut old) = transforms.get_mut(*entity) {
                *old = transform;
            }
            if let Some(mut old) = materials.get_mut(&scene.materials[count]) {
                *old = material;
            }
        } else {
            let material = materials.add(material);
            scene.materials.push(material.clone());
            scene.entities.push(
                commands
                    .spawn((Mesh2d(mesh.clone()), MeshMaterial2d(material), transform))
                    .id(),
            );
        }
        count += 1;
    }
    for e in scene.entities.drain(count..) {
        commands.entity(e).despawn();
    }
    scene.materials.truncate(count);
}
fn frame(
    mut scene: NonSendMut<Scene>,
    mut commands: Commands,
    mut images: ResMut<Assets<Image>>,
    mut meshes: ResMut<Assets<Mesh>>,
    mut materials: ResMut<Assets<UiMaterial>>,
    mut transforms: Query<&mut Transform, With<Mesh2d>>,
    window: Single<&Window>,
    mouse: Res<ButtonInput<MouseButton>>,
    keys: Res<ButtonInput<KeyCode>>,
    timing: Res<Timing>,
    mut exit: MessageWriter<AppExit>,
) {
    if scene.finished {
        return;
    }
    let now = Instant::now();
    let delta = now.duration_since(scene.last).as_secs_f64();
    scene.last = now;
    let root = scene.host.state.borrow().ui.root.unwrap();
    scene.host.tick(root, delta);
    scene.host.pump();
    if scene.screenshot.is_none() {
        if let Some(p) = window.physical_cursor_position() {
            let logical = ui::mouse_point([p.x as f64, p.y as f64], 2.);
            let receiver = scene
                .host
                .state
                .borrow()
                .ui
                .popups
                .first()
                .map_or(root, |p| p.0);
            scene
                .host
                .mouse(receiver, 512, logical, [0., 0., 1920., 1080.]);
            if mouse.just_pressed(MouseButton::Left) {
                scene
                    .host
                    .mouse(receiver, 513, logical, [0., 0., 1920., 1080.]);
            }
            if mouse.just_released(MouseButton::Left) {
                scene
                    .host
                    .mouse(receiver, 514, logical, [0., 0., 1920., 1080.]);
            }
        }
        for (key, vk) in [
            (KeyCode::Escape, 27),
            (KeyCode::Enter, 13),
            (KeyCode::Tab, 9),
            (KeyCode::Space, 32),
            (KeyCode::ArrowUp, 38),
            (KeyCode::ArrowDown, 40),
        ] {
            let receiver = scene
                .host
                .state
                .borrow()
                .ui
                .popups
                .first()
                .map_or(root, |p| p.0);
            if keys.just_pressed(key) {
                scene.host.input(receiver, 256, vk, 0);
            }
            if keys.just_released(key) {
                scene.host.input(receiver, 257, vk, 0);
            }
        }
    }
    let mut draws = vec![];
    {
        let mut state = scene.host.state.borrow_mut();
        let ui = &mut state.ui;
        ui.draw(root, [0., 0., 1920., 1080.], 1., false, &mut draws);
        if !ui.missing.is_empty() {
            draws.push(Draw {
                texture: None,
                dest: [0., 0., 1920., 96.],
                source: [0.; 4],
                color: [0.16, 0., 0., 0.94],
                clip: [0., 0., 1920., 1080.],
            });
            let mut warning = Node::new("Label");
            warning.font = "TwCenMT22".into();
            warning.font_style = "Shadow".into();
            warning.assigned = true;
            warning.palette[1] = [0., 0., 0., 1.];
            warning.text="BV1 M1 PARTIAL - unchanged Lua stopped at unsupported contracts[NEWLINE]UI.GetVersionInfo / UI.CheckForCommandLineInvitation: no contract default[NEWLINE]See m1-missing.json. This is not a 1:1 acceptance screenshot.".into();
            let result = (|| -> Result<()> {
                let font = ui.vfs.font(&warning.font)?;
                warning.run = ui::measure(&font, &warning.text, -1., -1., 0.)?;
                ui.draw_text(&warning, [20., 12.], [0., 0., 1920., 1080.], 1., &mut draws)
            })();
            if let Err(e) = result {
                ui.issue("debug-overlay", &e.to_string(), None);
            }
        }
    }
    submit(
        &mut scene,
        draws,
        &mut commands,
        &mut images,
        &mut meshes,
        &mut materials,
        &mut transforms,
    );
    let ready = timing.0.lock().unwrap().intervals.len() == 300;
    if ready && !scene.requested {
        if let Some(path) = scene.screenshot.clone() {
            scene.requested = true;
            let timing = timing.clone();
            commands.spawn(Screenshot::primary_window()).observe(
                move |captured: On<ScreenshotCaptured>| {
                    let result = captured
                        .image
                        .clone()
                        .try_into_dynamic()
                        .map_err(|e| e.to_string())
                        .and_then(|image| image.save(&path).map_err(|e| e.to_string()));
                    let mut m = timing.0.lock().unwrap();
                    m.screenshot_seconds = Some(m.start.elapsed().as_secs_f64());
                    m.screenshot_result = Some(result);
                },
            );
        }
    }
    let captured = timing.0.lock().unwrap().screenshot_result.is_some();
    let timed_out = timing.0.lock().unwrap().start.elapsed().as_secs() > 240;
    if captured || timed_out || scene.host.state.borrow().close {
        scene.finished = true;
        let result = finish(&scene, &timing, &window);
        if let Err(e) = result {
            eprintln!("FAIL export: {e}");
        }
        exit.write(AppExit::Success);
    }
}
fn write(path: &str, j: &J) -> Result<()> {
    std::fs::write(path, serde_json::to_string_pretty(j)? + "\n")?;
    Ok(())
}
fn finish(scene: &Scene, timing: &Timing, window: &Window) -> Result<()> {
    let root = scene.host.state.borrow().ui.root.unwrap();
    write(&scene.tree, &scene.host.state.borrow().ui.dump(root))?;
    scene.host.destroy(root);
    let s = scene.host.state.borrow();
    for (file, j) in [
        ("m1-missing.json", json!(s.ui.missing)),
        ("m1-calls.json", json!(s.calls)),
        ("m1-lua.json", json!(s.executed)),
        ("m1-assets.json", json!(s.ui.vfs.reads)),
        ("m1-include-list.json", json!(s.ui.vfs.includes)),
        ("m1-unresolved-includes.json", json!(s.ui.vfs.unresolved)),
    ] {
        write(&format!("client-bevy/out/{file}"), &j)?;
    }
    let m = timing.0.lock().unwrap();
    let mut times = m.intervals.clone();
    times.sort_by(f64::total_cmp);
    let median = if times.len() == 300 {
        Some((times[149] + times[150]) / 2.)
    } else {
        None
    };
    write(
        "client-bevy/out/m1-profile.json",
        &json!({"adapter":m.adapter,"physical_size":[window.physical_width(),window.physical_height()],"logical_size":[window.width(),window.height()],"scale":window.scale_factor(),"first_present_seconds":m.first,"first_complete_screenshot_seconds":m.screenshot_seconds,"frame_samples":m.intervals,"median_frame_ms":median,"measured_frames":m.intervals.len(),"warmup_frames":30,"timing_definition":"CPU wall interval after Bevy render_system (submit/present), includes scheduling and presentation; GPU-only time NOT MEASURED","startup_definition":"main entry to first render_system completion; first complete pixels confirmed separately by screenshot","present_mode":"AutoVsync","synchronous_pipeline_compilation":true,"screenshot_result":format!("{:?}",m.screenshot_result),"missing_count":s.ui.missing.len(),"capture_input":"no hover/click stimulus in screenshot mode"}),
    )?;
    Ok(())
}
pub fn run(args: &BTreeMap<String, String>, start: Instant) -> Result<i32> {
    let install = args.get("--install").ok_or("--m1 requires --install")?;
    let mods = args.get("--mods").ok_or("--m1 requires --mods")?;
    let host = Host::new(Ui::new(Vfs::new(install, mods)?, [3840., 2160.], 2., true)?)?;
    let root = host
        .state
        .borrow_mut()
        .ui
        .load_context("FrontEnd", None, None)?;
    host.initialize(root)?;
    host.pump();
    host.state.borrow_mut().ui.layout(root);
    let missing = !host.state.borrow().ui.missing.is_empty();
    let timing = Timing(Arc::new(Mutex::new(Measurements {
        start,
        first: None,
        last: None,
        frames: 0,
        intervals: vec![],
        adapter: J::Null,
        screenshot_result: None,
        screenshot_seconds: None,
    })));
    let scene = Scene {
        host: host.clone(),
        images: HashMap::new(),
        entities: vec![],
        materials: vec![],
        mesh: None,
        screenshot: args.get("--screenshot").cloned(),
        tree: args
            .get("--dump-tree")
            .cloned()
            .unwrap_or("client-bevy/out/m1-tree.json".into()),
        requested: false,
        finished: false,
        last: Instant::now(),
    };
    let mut app = App::new();
    app.add_plugins(
        DefaultPlugins
            .set(WindowPlugin {
                primary_window: Some(Window {
                    title: "BV1 Bevy M1 proposal — PARTIAL".into(),
                    resolution: WindowResolution::new(3840, 2160).with_scale_factor_override(2.),
                    position: WindowPosition::At(IVec2::ZERO),
                    decorations: false,
                    resizable: false,
                    present_mode: PresentMode::AutoVsync,
                    ..default()
                }),
                ..default()
            })
            .set(RenderPlugin {
                synchronous_pipeline_compilation: true,
                ..default()
            }),
    );
    bevy::asset::embedded_asset!(app, "ui.wesl");
    app.add_plugins(Material2dPlugin::<UiMaterial>::default());
    app.insert_resource(ClearColor(Color::BLACK))
        .insert_resource(WinitSettings {
            focused_mode: UpdateMode::Continuous,
            unfocused_mode: UpdateMode::Continuous,
        })
        .insert_resource(timing.clone())
        .insert_non_send(scene)
        .add_systems(Startup, setup)
        .add_systems(Update, frame);
    app.sub_app_mut(RenderApp)
        .insert_resource(timing.clone())
        .add_systems(Render, present_timing.in_set(RenderSystems::Cleanup));
    app.run();
    if args.contains_key("--screenshot") {
        let m = timing.0.lock().unwrap();
        require_capture(&m)?;
    }
    Ok(if missing { 2 } else { 0 })
}
fn require_capture(m: &Measurements) -> Result<()> {
    match &m.screenshot_result {
        Some(Ok(())) => Ok(()),
        Some(Err(e)) => Err(e.clone().into()),
        None => Err("screenshot NOT RUN/timeout or window closed before capture".into()),
    }
}
