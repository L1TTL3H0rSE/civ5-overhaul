cbuffer Camera : register(b0) { row_major float4x4 viewProjection; };
cbuffer Object : register(b1) {
    float4 translationScale;
    float4 anchorYaw;
    uint objectKind; // 0 ground, 1 forest, 2 skinned Warrior
    uint terrainKind; // grass, grass hill, plains, plains hill, mountain
    float2 padding;
};
cbuffer Pose : register(b2) { row_major float4x4 bones[20]; };
struct Vertex {
    float3 position : POSITION;
    float3 normal : NORMAL;
    float2 uv : TEXCOORD0;
    float relief : TEXCOORD1;
    float4 weights : BLENDWEIGHT;
    uint4 bindings : BLENDINDICES;
};
struct Pixel {
    float4 position : SV_POSITION;
    float3 normal : NORMAL;
    float2 uv : TEXCOORD0;
    float relief : TEXCOORD1;
    float3 world : TEXCOORD2;
};
Pixel vertex(Vertex v) {
    float3 p = v.position, n = v.normal;
    if (objectKind == 2) {
        p = 0; n = 0;
        [unroll] for (uint i = 0; i < 4; ++i) {
            if (v.weights[i] > 0) {
                p += v.weights[i] * mul(bones[v.bindings[i]], float4(v.position, 1)).xyz;
                n += v.weights[i] * mul((float3x3)bones[v.bindings[i]], v.normal);
            }
        }
        n = normalize(n);
    }
    if (objectKind != 0) {
        p -= anchorYaw.xyz;
        p = float3(p.x, p.z, -p.y) * translationScale.w;
        n = float3(n.x, n.z, -n.y);
        float s, c; sincos(anchorYaw.w, s, c);
        p.xz = float2(c*p.x + s*p.z, -s*p.x + c*p.z);
        n.xz = float2(c*n.x + s*n.z, -s*n.x + c*n.z);
    }
    Pixel o;
    o.world = p + translationScale.xyz;
    o.position = mul(viewProjection, float4(o.world, 1));
    o.normal = n; o.uv = v.uv; o.relief = v.relief;
    return o;
}
Texture2D primaryColor : register(t0);
Texture2D secondaryColor : register(t1);
SamplerState colorSampler : register(s0);
float4 pixel(Pixel p, bool front : SV_IsFrontFace) : SV_TARGET {
    float4 albedo = primaryColor.SampleLevel(colorSampler, p.uv, 0);
    if (objectKind == 1 && albedo.a < 128.0/255.0) discard;
    if (objectKind == 0) {
        float weight = terrainKind == 4 ? smoothstep(.35, .8, p.relief) :
            ((terrainKind == 1 || terrainKind == 3) ? .35*smoothstep(.2, .8, p.relief) : 0);
        albedo.rgb = lerp(albedo.rgb, secondaryColor.SampleLevel(colorSampler, p.uv, 0).rgb, weight);
    }
    float3 n = normalize(p.normal);
    if (objectKind != 0 && !front) n = -n;
    return float4(albedo.rgb * (.3 + .7*max(dot(n, normalize(float3(-.5, 1, .3))), 0)), 1);
}
struct Captured { float3 position : POSITION; float3 normal : NORMAL; };
[maxvertexcount(1)]
void capture(point Pixel vertices[1], inout PointStream<Captured> stream) {
    Captured v; v.position = vertices[0].world; v.normal = vertices[0].normal; stream.Append(v);
}
