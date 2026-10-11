import bevy_sprite_render::mesh2d::vertex_output::VertexOutput;
@group(2) @binding(0) var source: texture_2d<f32>;
@group(2) @binding(1) var pixel_sampler: sampler;
@fragment
fn fragment(in: VertexOutput) -> @location(0) vec4<f32> {
    return textureSampleLevel(source, pixel_sampler, in.uv, 0.0);
}
