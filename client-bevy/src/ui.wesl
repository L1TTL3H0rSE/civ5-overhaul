import bevy_sprite_render::mesh2d::vertex_output::VertexOutput;
import bevy_render::color_operations::srgb_to_linear;

struct UiMaterial {
    color: vec4<f32>,
    source: vec4<f32>,
    clip: vec4<f32>,
}
@group(constants::MATERIAL_BIND_GROUP) @binding(0) var<uniform> material: UiMaterial;
@group(constants::MATERIAL_BIND_GROUP) @binding(1) var page: texture_2d<f32>;

@fragment
fn fragment(in: VertexOutput) -> @location(0) vec4<f32> {
    let logical = in.position.xy / 2.0;
    if any(logical < material.clip.xy) || any(logical > material.clip.zw) { discard; }
    let size = vec2<f32>(textureDimensions(page));
    let uv = material.source.xy + in.uv * material.source.zw;
    let q = clamp(uv * size - 0.5, vec2(0.0), size - 1.0);
    let lo = vec2<i32>(floor(q));
    let hi = vec2<i32>(size) - 1;
    let f = fract(q);
    let a = textureLoad(page, lo, 0);
    let b = textureLoad(page, min(lo + vec2(1, 0), hi), 0);
    let c = textureLoad(page, min(lo + vec2(1, 1), hi), 0);
    let d = textureLoad(page, min(lo + vec2(0, 1), hi), 0);
    let weights = vec4((1.0-f.x)*(1.0-f.y), f.x*(1.0-f.y), f.x*f.y, (1.0-f.x)*f.y);
    let alpha = 1e-9 + dot(weights, vec4(a.a, b.a, c.a, d.a));
    let rgb = (a.rgb*a.a*weights.x + b.rgb*b.a*weights.y + c.rgb*c.a*weights.z + d.rgb*d.a*weights.w) / alpha;
    // C2-SCALE-07 samples stored channels; Bevy's target expects linear output.
    return vec4(srgb_to_linear(rgb * material.color.rgb), alpha * material.color.a);
}
