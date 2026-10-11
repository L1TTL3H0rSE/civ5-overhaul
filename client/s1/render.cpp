#include "render.h"
#include <d3dcommon.h>
#include <ctime>
#include <cstddef>
#include <tlhelp32.h>
namespace s1 {
static void hr(HRESULT value, const char *name) {
    if (FAILED(value)) {
        char message[160];
        sprintf(message, "%s HRESULT %08lx", name, (unsigned long)value);
        throw std::runtime_error(message);
    }
}
double seconds() {
    LARGE_INTEGER now, frequency;
    require(QueryPerformanceCounter(&now) && QueryPerformanceFrequency(&frequency), "QPC unavailable");
    return double(now.QuadPart) / frequency.QuadPart;
}
void memoryGate(const char *command) {
    fprintf(stderr, "MEMORY query %s\n", command); fflush(stderr);
    for (;;) {
        FILE *pipe = _popen("powershell -NoProfile -Command \"(Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory | % { ($_.CommitLimit - $_.CommittedBytes)/1MB })\"", "r");
        require(pipe != NULL, "memory gate query start");
        char buffer[256] = {0};
        bool read = fgets(buffer, sizeof(buffer), pipe) != NULL;
        int code = _pclose(pipe);
        require(read && code == 0, "memory gate query failed");
        for (size_t i = 0; buffer[i]; ++i) if (buffer[i] == ',') buffer[i] = '.';
        double free = atof(buffer);
        require(free > 0 && _finite(free), "invalid free commit");
        J row = J::object();
        row["command"] = command; row["time"] = (double)time(NULL);
        row["free_commit_mb"] = free; row["wait_seconds"] = free >= 6144 ? 0 : 60;
        FILE *log = fopen("client/s1/out/memory-gates.jsonl", "ab");
        require(log != NULL, "memory gate log");
        std::string text = row.dump() + "\n";
        bool written = fwrite(text.data(), 1, text.size(), log) == text.size();
        fclose(log); require(written, "memory gate log write");
        fprintf(stderr, "MEMORY %s: %.2f MiB; %s\n", command, free, free >= 6144 ? "PASS" : "WAIT 60 s");
        if (free >= 6144) return;
        Sleep(60000);
    }
}
static LRESULT CALLBACK windowProc(HWND window, UINT message, WPARAM w, LPARAM l) {
    if (message == WM_GETMINMAXINFO) {
        MINMAXINFO *info = (MINMAXINFO *)l;
        info->ptMaxTrackSize.x = info->ptMaxTrackSize.y = 16384;
        return 0;
    }
    return DefWindowProcW(window, message, w, l);
}
struct Vertex {
    float position[3], normal[3], uv[2], relief;
    Byte weights[4], bindings[4];
    Vertex() { memset(this, 0, sizeof(*this)); }
};
struct ObjectConstants { float translationScale[4], anchorYaw[4]; unsigned kind, terrain; float pad[2]; };
static void vector3(float *out, V3 v) { out[0] = (float)v.x; out[1] = (float)v.y; out[2] = (float)v.z; }
static void matrix(float *out, const Matrix &m) {
    for (int r = 0; r < 4; ++r) for (int c = 0; c < 4; ++c) out[r * 4 + c] = (float)m.m[r][c];
}
ID3D11Buffer *Renderer::buffer(unsigned bytes, unsigned bind, const void *data, bool staging) {
    require(bytes != 0, "empty GPU buffer");
    D3D11_BUFFER_DESC desc = {};
    desc.ByteWidth = bytes; desc.BindFlags = bind;
    desc.Usage = staging ? D3D11_USAGE_STAGING : D3D11_USAGE_DEFAULT;
    desc.CPUAccessFlags = staging ? D3D11_CPU_ACCESS_READ : 0;
    D3D11_SUBRESOURCE_DATA initial = {}; initial.pSysMem = data;
    ID3D11Buffer *out = NULL;
    hr(device->CreateBuffer(&desc, data ? &initial : NULL, &out), "CreateBuffer");
    return resources.keep(out);
}
GpuMesh Renderer::mesh(const Mesh &source) {
    std::vector<Vertex> vertices(source.vertices.a.size());
    for (size_t i = 0; i < vertices.size(); ++i) {
        const J &s = source.vertices[i]; Vertex &v = vertices[i];
        vector3(v.position, V3(s["Position"])); vector3(v.normal, V3(s["Normal"]));
        v.uv[0] = (float)s["TextureCoordinates0"][0].num();
        v.uv[1] = (float)s["TextureCoordinates0"][1].num();
        if (s.has("BoneWeights")) for (int j = 0; j < 4; ++j) {
            v.weights[j] = (Byte)s["BoneWeights"][j].num();
            v.bindings[j] = (Byte)s["BoneIndices"][j].num();
        }
    }
    GpuMesh out;
    out.vertexCount = (unsigned)vertices.size(); out.indexCount = (unsigned)source.indices.size();
    out.vertices = buffer(out.vertexCount * sizeof(Vertex), D3D11_BIND_VERTEX_BUFFER, &vertices[0]);
    out.indices = buffer(out.indexCount * 4, D3D11_BIND_INDEX_BUFFER, &source.indices[0]);
    return out;
}
Renderer::Renderer(Scene &s, unsigned w, unsigned h)
    : scene(s), window(NULL), width(w), height(h), report(J::object()) {
    SetProcessDPIAware();
    WNDCLASSW wc = {};
    wc.lpfnWndProc = windowProc; wc.hInstance = GetModuleHandleW(NULL); wc.lpszClassName = L"S1bOwnScene";
    require(RegisterClassW(&wc) != 0, "register scene window");
    RECT rect = {0, 0, (LONG)w, (LONG)h};
    require(AdjustWindowRect(&rect, WS_OVERLAPPEDWINDOW, FALSE) != 0, "window rect");
    window = CreateWindowW(wc.lpszClassName, L"S1b scene acceptance", WS_OVERLAPPEDWINDOW,
                          0, 0, rect.right - rect.left, rect.bottom - rect.top, NULL, NULL, wc.hInstance, NULL);
    require(window != NULL, "create scene window");
    require(SetWindowPos(window, NULL, 0, 0, rect.right - rect.left, rect.bottom - rect.top,
                         SWP_NOZORDER | SWP_NOACTIVATE) != 0, "scene window extent");
    RECT actual; require(GetClientRect(window, &actual) != 0, "client rect");
    require(actual.right == (LONG)w && actual.bottom == (LONG)h, "physical scene client mismatch");
    DXGI_SWAP_CHAIN_DESC swapDesc = {};
    swapDesc.BufferDesc.Width = w; swapDesc.BufferDesc.Height = h;
    swapDesc.BufferDesc.Format = DXGI_FORMAT_R8G8B8A8_UNORM;
    swapDesc.SampleDesc.Count = 1; swapDesc.BufferUsage = DXGI_USAGE_RENDER_TARGET_OUTPUT;
    swapDesc.BufferCount = 2; swapDesc.OutputWindow = window; swapDesc.Windowed = TRUE;
    swapDesc.SwapEffect = DXGI_SWAP_EFFECT_DISCARD;
    D3D_FEATURE_LEVEL requested = D3D_FEATURE_LEVEL_11_0, received;
    hr(D3D11CreateDeviceAndSwapChain(NULL, D3D_DRIVER_TYPE_HARDWARE, NULL, 0, &requested, 1,
        D3D11_SDK_VERSION, &swapDesc, &swap, &device, &received, &context), "D3D11 hardware device");
    resources.keep(device); resources.keep(context); resources.keep(swap);
    IDXGIDevice1 *dxgi = NULL;
    hr(device->QueryInterface(__uuidof(IDXGIDevice1), (void **)&dxgi), "DXGI device"); resources.keep(dxgi);
    hr(dxgi->SetMaximumFrameLatency(2), "maximum frame latency");
    UINT latency = 0; hr(dxgi->GetMaximumFrameLatency(&latency), "get frame latency");
    IDXGIAdapter *adapter = NULL; hr(dxgi->GetAdapter(&adapter), "adapter"); resources.keep(adapter);
    DXGI_ADAPTER_DESC adapterDesc; hr(adapter->GetDesc(&adapterDesc), "adapter description");
    report["adapter"] = J::object(); report["adapter"]["name"] = utf8(adapterDesc.Description);
    report["adapter"]["vendor_id"] = adapterDesc.VendorId; report["adapter"]["device_id"] = adapterDesc.DeviceId;
    report["adapter"]["luid_low"] = (unsigned)adapterDesc.AdapterLuid.LowPart;
    report["adapter"]["luid_high"] = (int)adapterDesc.AdapterLuid.HighPart;
    report["adapter"]["dedicated_video_bytes"] = (double)adapterDesc.DedicatedVideoMemory;
    LARGE_INTEGER driver; hr(adapter->CheckInterfaceSupport(__uuidof(IDXGIDevice), &driver), "driver version");
    report["adapter"]["driver_high"] = (unsigned)driver.HighPart;
    report["adapter"]["driver_low"] = (unsigned)driver.LowPart;
    report["backend"] = "D3D11 hardware"; report["feature_level"] = (unsigned)received;
    report["physical_client"] = numbers(actual.right, actual.bottom);
    report["present"] = "hidden-window DISCARD, two buffers, interval 0; acceptance only, throughput NOT VALID";
    report["maximum_frame_latency"] = latency;
    hr(swap->GetBuffer(0, __uuidof(ID3D11Texture2D), (void **)&back), "back buffer"); resources.keep(back);
    hr(device->CreateRenderTargetView(back, NULL, &target), "target"); resources.keep(target);
    D3D11_TEXTURE2D_DESC td = {}; td.Width = w; td.Height = h; td.MipLevels = td.ArraySize = 1;
    td.Format = DXGI_FORMAT_D32_FLOAT; td.SampleDesc.Count = 1; td.BindFlags = D3D11_BIND_DEPTH_STENCIL;
    ID3D11Texture2D *depthTexture = NULL;
    hr(device->CreateTexture2D(&td, NULL, &depthTexture), "depth texture"); resources.keep(depthTexture);
    hr(device->CreateDepthStencilView(depthTexture, NULL, &depth), "depth view"); resources.keep(depth);
    D3D11_DEPTH_STENCIL_DESC dd = {}; dd.DepthEnable = TRUE; dd.DepthWriteMask = D3D11_DEPTH_WRITE_MASK_ALL;
    dd.DepthFunc = D3D11_COMPARISON_LESS;
    hr(device->CreateDepthStencilState(&dd, &depthState), "depth state"); resources.keep(depthState);
    D3D11_BLEND_DESC bd = {}; bd.RenderTarget[0].RenderTargetWriteMask = D3D11_COLOR_WRITE_ENABLE_ALL;
    hr(device->CreateBlendState(&bd, &blend), "blend state"); resources.keep(blend);
    D3D11_RASTERIZER_DESC rd = {}; rd.FillMode = D3D11_FILL_SOLID; rd.CullMode = D3D11_CULL_BACK;
    rd.FrontCounterClockwise = TRUE; rd.DepthClipEnable = TRUE;
    hr(device->CreateRasterizerState(&rd, &groundRaster), "ground raster"); resources.keep(groundRaster);
    rd.CullMode = D3D11_CULL_NONE;
    hr(device->CreateRasterizerState(&rd, &artRaster), "art raster"); resources.keep(artRaster);
    D3D11_SAMPLER_DESC sd = {}; sd.Filter = D3D11_FILTER_MIN_MAG_LINEAR_MIP_POINT;
    sd.AddressU = sd.AddressV = sd.AddressW = D3D11_TEXTURE_ADDRESS_WRAP; sd.MaxLOD = D3D11_FLOAT32_MAX;
    hr(device->CreateSamplerState(&sd, &sampler), "color sampler"); resources.keep(sampler);
    Bytes shader = readFile("client/s1/scene.hlsl"); report["shader_sha256"] = hash(shader);
    wchar_t system[MAX_PATH]; require(GetSystemDirectoryW(system, MAX_PATH) != 0, "system directory");
    std::wstring compilerPath = std::wstring(system) + L"\\d3dcompiler_47.dll";
    resources.compiler = LoadLibraryW(compilerPath.c_str()); require(resources.compiler != NULL, "system shader compiler");
    typedef HRESULT(WINAPI *Compile)(LPCVOID, SIZE_T, LPCSTR, const D3D10_SHADER_MACRO *, ID3D10Include *,
                                    LPCSTR, LPCSTR, UINT, UINT, ID3D10Blob **, ID3D10Blob **);
    Compile compile = (Compile)GetProcAddress(resources.compiler, "D3DCompile");
    require(compile != NULL, "D3DCompile export");
    const char *entries[] = {"vertex", "pixel", "capture"}, *targets[] = {"vs_5_0", "ps_5_0", "gs_5_0"};
    ID3D10Blob *compiled[3] = {};
    for (int i = 0; i < 3; ++i) {
        memoryGate((std::string("D3DCompile ") + entries[i]).c_str());
        ID3D10Blob *error = NULL;
        HRESULT code = compile(&shader[0], shader.size(), "s1-scene", NULL, NULL, entries[i], targets[i],
                               (1u << 11) | (1u << 15), 0, &compiled[i], &error);
        if (error) { fprintf(stderr, "%s\n", (char *)error->GetBufferPointer()); error->Release(); }
        hr(code, "shader compile");
        resources.keep(compiled[i]);
    }
    report["shader_compiler"] = utf8(compilerPath); report["shader_flags"] = "STRICTNESS | OPTIMIZATION_LEVEL3; no fast math";
    hr(device->CreateVertexShader(compiled[0]->GetBufferPointer(), compiled[0]->GetBufferSize(), NULL, &vs), "vertex shader"); resources.keep(vs);
    hr(device->CreatePixelShader(compiled[1]->GetBufferPointer(), compiled[1]->GetBufferSize(), NULL, &ps), "pixel shader"); resources.keep(ps);
    D3D11_INPUT_ELEMENT_DESC elements[] = {
        {"POSITION", 0, DXGI_FORMAT_R32G32B32_FLOAT, 0, offsetof(Vertex, position), D3D11_INPUT_PER_VERTEX_DATA, 0},
        {"NORMAL", 0, DXGI_FORMAT_R32G32B32_FLOAT, 0, offsetof(Vertex, normal), D3D11_INPUT_PER_VERTEX_DATA, 0},
        {"TEXCOORD", 0, DXGI_FORMAT_R32G32_FLOAT, 0, offsetof(Vertex, uv), D3D11_INPUT_PER_VERTEX_DATA, 0},
        {"TEXCOORD", 1, DXGI_FORMAT_R32_FLOAT, 0, offsetof(Vertex, relief), D3D11_INPUT_PER_VERTEX_DATA, 0},
        {"BLENDWEIGHT", 0, DXGI_FORMAT_R8G8B8A8_UNORM, 0, offsetof(Vertex, weights), D3D11_INPUT_PER_VERTEX_DATA, 0},
        {"BLENDINDICES", 0, DXGI_FORMAT_R8G8B8A8_UINT, 0, offsetof(Vertex, bindings), D3D11_INPUT_PER_VERTEX_DATA, 0}};
    hr(device->CreateInputLayout(elements, 6, compiled[0]->GetBufferPointer(), compiled[0]->GetBufferSize(), &layout), "vertex layout"); resources.keep(layout);
    D3D11_SO_DECLARATION_ENTRY so[] = {{0, "POSITION", 0, 0, 3, 0}, {0, "NORMAL", 0, 0, 3, 0}};
    unsigned captureStride = 24;
    hr(device->CreateGeometryShaderWithStreamOutput(compiled[2]->GetBufferPointer(), compiled[2]->GetBufferSize(),
        so, 2, &captureStride, 1, D3D11_SO_NO_RASTERIZED_STREAM, NULL, &captureShader), "skin capture shader"); resources.keep(captureShader);
    cameraBuffer = buffer(64, D3D11_BIND_CONSTANT_BUFFER); objectBuffer = buffer(sizeof(ObjectConstants), D3D11_BIND_CONSTANT_BUFFER);
    poseBuffer = buffer(20 * 64, D3D11_BIND_CONSTANT_BUFFER);
    float cameraFloats[16]; matrix(cameraFloats, camera(scene.width == 7 ? V3(9, 12, 14) : V3(52, 70, 82), w, h));
    context->UpdateSubresource(cameraBuffer, 0, NULL, cameraFloats, 0, 0);
    unit = mesh(scene.unit); tree = mesh(scene.tree);
    captureBuffer = buffer(unit.vertexCount * captureStride, D3D11_BIND_STREAM_OUTPUT);
    captureRead = buffer(unit.vertexCount * captureStride, 0, NULL, true);
    for (size_t i = 0; i < scene.pieces.size(); ++i) {
        const Piece &piece = scene.pieces[i]; std::vector<Vertex> vertices(scene.topology.vertices.size());
        for (size_t j = 0; j < vertices.size(); ++j) {
            V3 p = scene.topology.vertices[j]; p.y = piece.height(p.x, p.z);
            vector3(vertices[j].position, p); vector3(vertices[j].normal, piece.normal(p.x, p.z));
            vertices[j].uv[0] = (float)(2 * (p.x / sqrt(3.) + .5)); vertices[j].uv[1] = (float)(p.z + 1);
            vertices[j].relief = (float)(p.y / piece.amplitude);
        }
        GpuMesh m; m.vertexCount = (unsigned)vertices.size(); m.indexCount = (unsigned)scene.topology.indices.size();
        m.vertices = buffer(m.vertexCount * sizeof(Vertex), D3D11_BIND_VERTEX_BUFFER, &vertices[0]);
        m.indices = ground.empty() ? buffer(m.indexCount * 4, D3D11_BIND_INDEX_BUFFER, &scene.topology.indices[0]) : ground[0].indices;
        ground.push_back(m);
    }
    report["textures"] = J::array(); unsigned textureBytes = 0;
    const char *colors[] = {"warrior_diff.dds", "forest_europe.dds", "euro_grassland_d.dds", "euro_plain_d.dds", "euro_mountain_base_d.dds", "euro_mountain_top_d.dds"};
    for (int i = 0; i < 6; ++i) {
        std::string path = scene.models.inputs.named(colors[i]); const Bytes &bytes = scene.models.inputs.get(path);
        Texture source = decodeDds(bytes, false); unsigned mips = (unsigned)source.header["mip_count"].num();
        require(source.format == "DXT5" && mips && mips <= 16 && source.header["caps2"].num() == 0, "scene color DDS");
        std::vector<D3D11_SUBRESOURCE_DATA> data(mips); size_t offset = 128; unsigned mw = source.w, mh = source.h;
        for (unsigned mip = 0; mip < mips; ++mip) {
            unsigned pitch = std::max(1u, (mw + 3) / 4) * 16, size = pitch * std::max(1u, (mh + 3) / 4);
            bounds(offset, size, bytes.size(), "DDS mip extent"); memset(&data[mip], 0, sizeof(data[mip]));
            data[mip].pSysMem = &bytes[offset]; data[mip].SysMemPitch = pitch; data[mip].SysMemSlicePitch = size;
            offset += size; mw = std::max(1u, mw / 2); mh = std::max(1u, mh / 2);
        }
        require(offset == bytes.size(), "DDS full mip extent");
        D3D11_TEXTURE2D_DESC desc = {}; desc.Width = source.w; desc.Height = source.h; desc.MipLevels = mips;
        desc.ArraySize = 1; desc.Format = DXGI_FORMAT_BC3_UNORM; desc.SampleDesc.Count = 1;
        desc.Usage = D3D11_USAGE_IMMUTABLE; desc.BindFlags = D3D11_BIND_SHADER_RESOURCE;
        ID3D11Texture2D *texture = NULL; hr(device->CreateTexture2D(&desc, &data[0], &texture), "BC3 upload"); resources.keep(texture);
        ID3D11ShaderResourceView *view = NULL; hr(device->CreateShaderResourceView(texture, NULL, &view), "BC3 view"); resources.keep(view);
        textures[colors[i]] = view; textureBytes += (unsigned)(offset - 128);
        J row = source.header; row["asset"] = path; row["uploaded_format"] = "BC3_UNORM"; row["uploaded_mips"] = mips;
        row["uploaded_bytes"] = (unsigned)(offset - 128); report["textures"].add(row);
    }
    report["resources"] = J::object(); report["resources"]["texture_bytes"] = textureBytes;
    report["resources"]["vertex_bytes"] = (unsigned)((5 * ground[0].vertexCount + unit.vertexCount + tree.vertexCount) * sizeof(Vertex));
    report["resources"]["index_bytes"] = (ground[0].indexCount + unit.indexCount + tree.indexCount) * 4;
    report["resources"]["constant_bytes"] = (unsigned)(64 + sizeof(ObjectConstants) + 20 * 64);
    report["resources"]["acceptance_skin_readback_bytes"] = unit.vertexCount * captureStride * 2;
    report["resources"]["render_target_requested_bytes"] = double(w) * h * (4 * 2 + 4);
    report["resources"]["transient_screenshot_staging_bytes"] = double(w) * h * 4;
    report["resources"]["gpu_residency"] = "NOT AVAILABLE; resource sizes are requested bytes only";
    report["states"] = J::object(); J &state = report["states"];
    state["output"] = "RGBA8_UNORM"; state["samples"] = 1; state["depth"] = "D32_FLOAT, LESS, write ALL, clear 1";
    state["blend"] = "disabled"; state["ground_cull"] = "BACK, front CCW"; state["art_cull"] = "NONE";
    state["sampler"] = "bilinear repeat, explicit LOD 0"; state["srgb"] = false;
    state["clear"] = numbers(.08, .10, .14, 1); state["postprocess"] = "none";
    report["batching"] = "shared static resources; one draw per semantic instance"; report["culling"] = "none";
    report["gpu_skinning"] = "four UNORM8 weights, 20 binding palette matrices, vertex shader";
    report["frames"] = J::array();
    D3D11_QUERY_DESC qd = {}; qd.Query = D3D11_QUERY_TIMESTAMP_DISJOINT;
    hr(device->CreateQuery(&qd, &disjoint), "disjoint query"); resources.keep(disjoint);
    qd.Query = D3D11_QUERY_TIMESTAMP;
    hr(device->CreateQuery(&qd, &beginStamp), "begin timestamp"); resources.keep(beginStamp);
    hr(device->CreateQuery(&qd, &endStamp), "end timestamp"); resources.keep(endStamp);
    qd.Query = D3D11_QUERY_EVENT;
    hr(device->CreateQuery(&qd, &complete), "completion query"); resources.keep(complete);
}
Renderer::~Renderer() { context->ClearState(); context->Flush(); if (IsWindow(window)) DestroyWindow(window); }
void Renderer::bind(const GpuMesh &m) {
    unsigned stride = sizeof(Vertex), offset = 0;
    context->IASetVertexBuffers(0, 1, &m.vertices, &stride, &offset);
    context->IASetIndexBuffer(m.indices, DXGI_FORMAT_R32_UINT, 0);
}
void Renderer::object(const Instance &i, unsigned kind, unsigned terrainKind) {
    ObjectConstants c = {}; vector3(c.translationScale, i.position);
    c.translationScale[3] = (float)(kind == 1 ? scene.treeScale : kind == 2 ? scene.unitScale : 1);
    vector3(c.anchorYaw, kind == 1 ? scene.treeAnchor : kind == 2 ? V3(0, 0, -.037816017866134644) : V3());
    c.anchorYaw[3] = (float)(i.yaw * 3.14159265358979323846 / 180); c.kind = kind; c.terrain = terrainKind;
    context->UpdateSubresource(objectBuffer, 0, NULL, &c, 0, 0);
}
void Renderer::texturePair(const std::string &a, const std::string &b) {
    require(textures.count(a) && textures.count(b), "unbound scene texture");
    ID3D11ShaderResourceView *views[] = {textures[a], textures[b]}; context->PSSetShaderResources(0, 2, views);
}
void Renderer::frame(unsigned frameNumber, const std::string &capturePath) {
    double started = seconds(); palettes.clear();
    for (unsigned i = 0; i < scene.warriors.size(); ++i)
        palettes.push_back(scene.skeleton.palette(scene.idle.pose(scene.skeleton, scene.idle.time(frameNumber, i, (unsigned)scene.warriors.size()))));
    double posed = seconds();
    context->Begin(disjoint); context->End(beginStamp);
    context->OMSetRenderTargets(1, &target, depth); context->OMSetDepthStencilState(depthState, 0);
    context->OMSetBlendState(blend, NULL, ~0u);
    float clear[] = {.08f, .10f, .14f, 1}; context->ClearRenderTargetView(target, clear);
    context->ClearDepthStencilView(depth, D3D11_CLEAR_DEPTH, 1, 0);
    D3D11_VIEWPORT vp = {0, 0, (float)width, (float)height, 0, 1}; context->RSSetViewports(1, &vp);
    context->IASetInputLayout(layout); context->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
    context->VSSetShader(vs, NULL, 0); context->PSSetShader(ps, NULL, 0); context->GSSetShader(NULL, NULL, 0);
    ID3D11Buffer *constants[] = {cameraBuffer, objectBuffer, poseBuffer};
    context->VSSetConstantBuffers(0, 3, constants); context->PSSetConstantBuffers(0, 3, constants);
    context->PSSetSamplers(0, 1, &sampler); context->RSSetState(groundRaster);
    unsigned draws = 0, triangles = 0, vertices = 0;
    for (size_t i = 0; i < scene.ground.size(); ++i) {
        const Instance &instance = scene.ground[i]; unsigned kind = 0;
        while (kind < scene.pieces.size() && scene.pieces[kind].kind != instance.kind) ++kind;
        require(kind < ground.size(), "ground mesh kind"); bind(ground[kind]); object(instance, 0, kind);
        std::string primary = kind < 2 ? "euro_grassland_d.dds" : kind < 4 ? "euro_plain_d.dds" : "euro_mountain_base_d.dds";
        std::string secondary = kind == 4 ? "euro_mountain_top_d.dds" : (kind == 1 || kind == 3) ? "euro_mountain_base_d.dds" : primary;
        texturePair(primary, secondary); context->DrawIndexed(ground[kind].indexCount, 0, 0);
        ++draws; triangles += ground[kind].indexCount / 3; vertices += ground[kind].vertexCount;
    }
    context->RSSetState(artRaster); bind(tree); texturePair("forest_europe.dds", "forest_europe.dds");
    for (size_t i = 0; i < scene.trees.size(); ++i) {
        object(scene.trees[i], 1, 0); context->DrawIndexed(tree.indexCount, 0, 0);
        ++draws; triangles += tree.indexCount / 3; vertices += tree.vertexCount;
    }
    bind(unit); texturePair("warrior_diff.dds", "warrior_diff.dds");
    unsigned paletteUploads = 0; Bytes paletteBytes;
    for (size_t i = 0; i < scene.warriors.size(); ++i) {
        require(palettes[i].size() == 20, "GPU palette size"); float pose[20 * 16];
        for (unsigned j = 0; j < 20; ++j) matrix(pose + j * 16, palettes[i][j]);
        const Byte *raw = (const Byte *)pose; paletteBytes.insert(paletteBytes.end(), raw, raw + sizeof(pose));
        context->UpdateSubresource(poseBuffer, 0, NULL, pose, 0, 0); ++paletteUploads;
        object(scene.warriors[i], 2, 0); context->DrawIndexed(unit.indexCount, 0, 0);
        ++draws; triangles += unit.indexCount / 3; vertices += unit.vertexCount;
    }
    context->End(endStamp); context->End(disjoint); context->End(complete);
    double submitted = seconds();
    if (!capturePath.empty()) capture(capturePath);
    double presenting = seconds(); HRESULT present = swap->Present(0, 0); hr(present, "Present"); double presented = seconds();
    // shortcut: serialized query read is acceptance instrumentation only; replace with a delayed ring for S1d.
    BOOL ready = FALSE;
    while (context->GetData(complete, &ready, sizeof(ready), 0) == S_FALSE) { require(seconds() - submitted < 30, "GPU completion timeout"); Sleep(0); }
    require(ready, "GPU completion query failed");
    D3D11_QUERY_DATA_TIMESTAMP_DISJOINT timing = {}; UINT64 begin = 0, end = 0;
    require(context->GetData(disjoint, &timing, sizeof(timing), 0) == S_OK &&
            context->GetData(beginStamp, &begin, sizeof(begin), 0) == S_OK &&
            context->GetData(endStamp, &end, sizeof(end), 0) == S_OK, "GPU timestamps unavailable after completion");
    J row = J::object(); row["frame"] = frameNumber; row["draws"] = draws; row["triangles"] = triangles; row["vertices"] = vertices;
    row["palettes_evaluated"] = (unsigned)palettes.size(); row["palettes_uploaded"] = paletteUploads;
    row["palette_bytes"] = (unsigned)paletteBytes.size(); row["uploaded_palette_sha256"] = hash(paletteBytes);
    row["culled_instances"] = 0; row["present_hresult"] = (unsigned)present;
    row["timing_status"] = "NOT VALID - interference; hidden acceptance window, serialized GPU query";
    if (frameNumber == 0) {
        row["animation_ms"] = (posed - started) * 1000; row["submission_ms"] = (submitted - posed) * 1000;
        row["present_ms"] = (presented - presenting) * 1000; row["gpu_disjoint"] = timing.Disjoint != FALSE;
        row["gpu_ms"] = !timing.Disjoint && timing.Frequency && end >= begin ? J(double(end - begin) / timing.Frequency * 1000) : J();
    }
    report["frames"].add(row);
}
J Renderer::verifySkin(unsigned frameNumber) {
    require(palettes.size() == scene.warriors.size(), "skin verification requires rendered poses");
    double positionError = 0, normalError = 0; unsigned samples = 0;
    bind(unit); context->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_POINTLIST);
    context->GSSetShader(captureShader, NULL, 0); context->PSSetShader(NULL, NULL, 0);
    for (unsigned instance = 0; instance < scene.warriors.size(); ++instance) {
        object(scene.warriors[instance], 2, 0); float pose[20 * 16];
        for (unsigned j = 0; j < 20; ++j) matrix(pose + j * 16, palettes[instance][j]);
        context->UpdateSubresource(poseBuffer, 0, NULL, pose, 0, 0);
        unsigned offset = 0; context->SOSetTargets(1, &captureBuffer, &offset); context->Draw(unit.vertexCount, 0);
        ID3D11Buffer *none = NULL; context->SOSetTargets(1, &none, &offset);
        context->CopyResource(captureRead, captureBuffer); D3D11_MAPPED_SUBRESOURCE mapped;
        hr(context->Map(captureRead, 0, D3D11_MAP_READ, 0, &mapped), "skin readback");
        const float *values = (const float *)mapped.pData;
        for (unsigned v = 0; v < unit.vertexCount; ++v) {
            const J &source = scene.unit.vertices[v]; V3 p, n, normal(source["Normal"]);
            for (unsigned j = 0; j < 4; ++j) {
                double weight = source["BoneWeights"][j].num() / 255;
                if (weight) {
                    const Matrix &bone = palettes[instance][(unsigned)source["BoneIndices"][j].num()];
                    p = p + bone.point(V3(source["Position"])) * weight;
                    n = n + (bone.point(normal) - bone.point(V3())) * weight;
                }
            }
            p = p - V3(0, 0, -.037816017866134644); p = V3(p.x, p.z, -p.y) * scene.unitScale + scene.warriors[instance].position;
            n = n.unit(); n = V3(n.x, n.z, -n.y);
            V3 dp = p - V3(values[v * 6], values[v * 6 + 1], values[v * 6 + 2]);
            V3 dn = n - V3(values[v * 6 + 3], values[v * 6 + 4], values[v * 6 + 5]);
            require(_finite(dp.dot(dp)) && _finite(dn.dot(dn)), "nonfinite GPU skin output");
            positionError = std::max(positionError, std::max(fabs(dp.x), std::max(fabs(dp.y), fabs(dp.z))));
            normalError = std::max(normalError, std::max(fabs(dn.x), std::max(fabs(dn.y), fabs(dn.z)))); ++samples;
        }
        context->Unmap(captureRead, 0);
    }
    context->GSSetShader(NULL, NULL, 0);
    require(positionError <= .00005 && normalError <= .0001, "GPU skin differs from CPU pose");
    J out = J::object(); out["frame"] = frameNumber; out["vertices_checked"] = samples;
    out["world_position_max_error"] = positionError; out["world_normal_max_error"] = normalError;
    out["position_tolerance"] = .00005; out["normal_tolerance"] = .0001; out["status"] = "PASS";
    return out;
}
void Renderer::capture(const std::string &path) {
    Resources temporary;
    D3D11_TEXTURE2D_DESC desc; back->GetDesc(&desc); desc.Usage = D3D11_USAGE_STAGING;
    desc.BindFlags = 0; desc.CPUAccessFlags = D3D11_CPU_ACCESS_READ; desc.MiscFlags = 0;
    ID3D11Texture2D *copy = NULL; hr(device->CreateTexture2D(&desc, NULL, &copy), "capture texture");
    temporary.keep(copy); context->CopyResource(copy, back); D3D11_MAPPED_SUBRESOURCE mapped;
    hr(context->Map(copy, 0, D3D11_MAP_READ, 0, &mapped), "capture map");
    Bytes rgba(size_t(width) * height * 4);
    for (unsigned y = 0; y < height; ++y) memcpy(&rgba[size_t(y) * width * 4], (Byte *)mapped.pData + size_t(y) * mapped.RowPitch, width * 4);
    context->Unmap(copy, 0); writeFile(path, rgba);
}
static std::string outputPath(const std::string &path) {
    char root[MAX_PATH], full[MAX_PATH];
    require(GetFullPathNameA("client/s1/out", MAX_PATH, root, NULL) < MAX_PATH &&
            GetFullPathNameA(path.c_str(), MAX_PATH, full, NULL) < MAX_PATH, "scene output path length");
    std::string prefix = lower(std::string(root)) + "\\", value = lower(std::string(full));
    require(value.substr(0, prefix.size()) == prefix && GetFileAttributesA(full) != INVALID_FILE_ATTRIBUTES,
            "scene output must be an existing directory inside client/s1/out");
    return full;
}
int runScene(const std::map<std::string, std::string> &args) {
    require(args.count("--out") && args.count("--physical") && args.count("--scene"), "scene arguments");
    std::string out = outputPath(args.find("--out")->second), workload = args.find("--scene")->second;
    require(workload == "small" || workload == "heavy", "scene workload");
    unsigned w = 0, h = 0; char extra;
    require(sscanf(args.find("--physical")->second.c_str(), "%ux%u%c", &w, &h, &extra) == 2 &&
        ((w == 3834 && h == 2120) || (w == 1920 && h == 1080)), "scene viewport");
    memoryGate("scene run"); double start = seconds();
    Inputs inputs(args.find("--install")->second, true, false); double loaded = seconds();
    Models models(inputs); Scene scene(models, workload == "heavy"); double decoded = seconds();
    Renderer renderer(scene, w, h); double uploaded = seconds();
    J result = J::object(); result["captures"] = J::array();
    unsigned finalFrame = workload == "small" ? 180 : 1;
    for (unsigned frame = 0; frame <= finalFrame; ++frame) {
        bool capture = frame == 0 || (workload == "small" && (frame == 90 || frame == 180));
        std::string stem = out + "/frame-" + J(frame).dump();
        renderer.frame(frame, capture ? stem + ".rgba" : "");
        if (capture) {
            J audit = scene.audit(w, h, frame); audit["gpu_skin_check"] = renderer.verifySkin(frame);
            writeText(stem + ".audit.json", audit.dump());
            J record = J::object(); record["frame"] = frame; record["stem"] = stem;
            record["gpu_skin_check"] = audit["gpu_skin_check"]; result["captures"].add(record);
        }
    }
    result["renderer"] = renderer.report;
    result["asset_io_bytes"] = (double)inputs.ioBytes;
    result["hashed_scene_payload_bytes"] = (double)inputs.hashedPayloadBytes;
    result["asset_io_scope"] = "C1 reader loads whole FPK containers; only 23 scene payloads extracted/hashed/decoded; no cache";
    result["startup_smoke"] = J::object(); result["startup_smoke"]["status"] = "NOT VALID - interference; acceptance only";
    result["startup_smoke"]["io_hash_ms"] = (loaded - start) * 1000;
    result["startup_smoke"]["decode_scene_ms"] = (decoded - loaded) * 1000;
    result["startup_smoke"]["pipeline_upload_ms"] = (uploaded - decoded) * 1000;
    result["startup_smoke"]["includes_memory_gate_queries"] = true;
    J modules = J::array(); HANDLE snapshot = CreateToolhelp32Snapshot(TH32CS_SNAPMODULE, GetCurrentProcessId());
    require(snapshot != INVALID_HANDLE_VALUE, "module snapshot"); MODULEENTRY32W entry = {}; entry.dwSize = sizeof(entry);
    if (Module32FirstW(snapshot, &entry)) do { modules.add(utf8(entry.szExePath)); } while (Module32NextW(snapshot, &entry));
    CloseHandle(snapshot); result["loaded_module_paths"] = modules;
    writeText(out + "/run.json", result.dump());
    return 0;
}
} // namespace s1
