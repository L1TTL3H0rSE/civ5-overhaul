import bevy_pbr::render::{mesh_functions, skinning,
    forward_io::{Vertex, decompress_vertex},
    view_transformations::position_world_to_clip};

struct Output {
    @builtin(position) position: vec4<f32>,
    @location(0) normal: vec3<f32>,
    @location(1) uv: vec2<f32>,
    @location(2) relief: f32,
};
@group(3) @binding(0) var<uniform> mode: vec4<f32>;
@group(3) @binding(1) var base: texture_2d<f32>;
@group(3) @binding(2) var bilinear_repeat: sampler;
@group(3) @binding(3) var top: texture_2d<f32>;

@vertex
fn vertex(input: Vertex) -> Output {
    let v = decompress_vertex(input, input.instance_index);
    @if(SKINNED)
    let world = skinning::skin_model(v.joint_indices, v.joint_weights, input.instance_index);
    @else
    let world = mesh_functions::get_world_from_local(input.instance_index);
    var out: Output;
    out.position = position_world_to_clip((world * vec4(v.position, 1.0)).xyz);
    // Contract normals use weighted upper 3x3, not Bevy's inverse transpose.
    out.normal = normalize(mat3x3(world[0].xyz, world[1].xyz, world[2].xyz) * v.normal);
    out.uv = v.uv;
    out.relief = v.color.x;
    return out;
}
@fragment
fn fragment(in: Output, @builtin(front_facing) front: bool) -> @location(0) vec4<f32> {
    let a = textureSampleLevel(base, bilinear_repeat, in.uv, 0.0);
    if mode.x == 3.0 && a.a < 128.0 / 255.0 { discard; }
    var albedo = a.rgb;
    if mode.x == 1.0 || mode.x == 2.0 {
        let b = textureSampleLevel(top, bilinear_repeat, in.uv, 0.0).rgb;
        var weight = 0.35 * smoothstep(0.2, 0.8, in.relief);
        if mode.x == 2.0 { weight = smoothstep(0.35, 0.8, in.relief); }
        albedo = mix(albedo, b, weight);
    }
    var normal = normalize(in.normal);
    if mode.y == 1.0 && !front { normal = -normal; }
    let light = 0.3 + 0.7 * max(dot(normal, normalize(vec3(-0.5, 1.0, 0.3))), 0.0);
    return vec4(albedo * light, 1.0);
}
