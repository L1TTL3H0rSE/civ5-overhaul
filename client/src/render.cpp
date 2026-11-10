#include "render.h"
#include "sv_gate.h"
#include "c5w_memory.h"
#include <d3dcommon.h>
#include <ctime>
#define D3DCOMPILE_ENABLE_STRICTNESS (1 << 11)
namespace c3 {
// C2-SCALE-07/11–14: isolated lookup arithmetic, not blend/UNORM output or an owner-GPU prediction.
J smoothLookupReference(Vec uv, Vec extent, const J &taps) {
    require(extent.x > 0 && extent.y > 0 && taps.a.size() == 4, "smooth reference extent/taps");
    Vec q(std::max(0., std::min(extent.x - 1, uv.x * extent.x - .5)),
          std::max(0., std::min(extent.y - 1, uv.y * extent.y - .5)));
    double fx = q.x - floor(q.x), fy = q.y - floor(q.y);
    double weights[4] = {(1 - fx) * (1 - fy), fx * (1 - fy), fx * fy, (1 - fx) * fy};
    double rgba[4] = {0, 0, 0, (double)(float)1e-9};
    for (int i = 0; i < 4; ++i) {
        require(taps[i].a.size() == 4, "smooth reference RGBA tap"); double alpha = taps[i][3].num();
        for (int k = 0; k < 3; ++k) rgba[k] += taps[i][k].num() * alpha * weights[i];
        rgba[3] += alpha * weights[i];
    }
    J out = J::object(); out["clamped_texel_coordinate"] = q.json(); out["base_texel"] = numbers(floor(q.x), floor(q.y));
    out["weights"] = numbers(weights[0], weights[1], weights[2], weights[3]);
    out["reference_lookup_rgba"] = numbers(rgba[0] / rgba[3], rgba[1] / rgba[3], rgba[2] / rgba[3], rgba[3]);
    out["arithmetic_abs_tolerance"] = 1e-7; out["comparison_stage"] = "lookup-before-output-and-blend"; return out;
}
template <class T> static void release(T *&p) {
    if (p) {
        p->Release();
        p = NULL;
    }
}
static void hr(HRESULT code, const char *what) {
    if (FAILED(code)) {
        char b[80];
        sprintf(b, "%s HRESULT %08lx", what, (unsigned long)code);
        throw std::runtime_error(b);
    }
}
void memoryGate(const char *command) {
    const char *c7d = getenv("CIV5_C7D");
    const char *c5g = getenv("CIV5_C5G");
    // Run-4 policy: process launch is gated at 4096 MiB by the runner.
    const int minimum = !(c5g && std::string(c5g) == "1") && c7d && std::string(c7d) == "1" ? 1024 : 6144;
    for (;;) {
        // Decision 118: the system-expandable Z: pagefile counts when physical memory is available.
        FILE *pipe = _popen("powershell -NoProfile -Command \"$m=Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory; "
            "$z=(Get-CimInstance Win32_PageFileUsage | ? { $_.Name -like 'Z:*' }).AllocatedBaseSize; "
            "'{0} {1} {2}' -f (($m.CommitLimit-$m.CommittedBytes)/1MB), [int]$z, $m.AvailableMBytes\"", "r");
        require(pipe != NULL, "shader memory gate could not start");
        char buffer[256] = {0}; bool read = fgets(buffer, sizeof(buffer), pipe) != NULL;
        int exit = _pclose(pipe); require(read && exit == 0, "shader memory gate query failed");
        for (size_t i = 0; buffer[i]; ++i) if (buffer[i] == ',') buffer[i] = '.';
        double free = 0, z = 0, physical = 0;
        require(sscanf(buffer, "%lf %lf %lf", &free, &z, &physical) == 3 && free > 0, "invalid free commit result");
        const double expandable = free + (z > 0 && z < 49152 ? 49152 - z : 0);
        const bool admitted = free >= minimum || (expandable >= minimum && physical >= 4096);
        J gate = J::object(); gate["command"] = command; gate["time"] = (double)time(NULL);
        gate["free_commit_mb"] = free; gate["expandable_commit_mb"] = expandable; gate["available_physical_mb"] = physical;
        gate["z_pagefile_allocated_mb"] = z; gate["minimum_mb"] = minimum;
        gate["wait_seconds"] = admitted || minimum == 1024 ? 0 : 60;
        FILE *log = fopen("client/out/memory-gates.jsonl", "ab"); require(log != NULL, "memory gate log");
        std::string row = gate.dump() + "\n"; fwrite(row.data(), 1, row.size(), log); fclose(log);
        printf("MEMORY %s: %.0f MB free commit, %.0f with Z: expansion, %.0f MB physical; %s\n", command, free, expandable, physical,
            admitted ? "PASS" : minimum == 1024 ? "CLOSE" : "WAIT 60 s");
        if (admitted) return;
        require(minimum != 1024, "C7d free commit below 1024 MiB; close normally before restarting at 4096 MiB");
        Sleep(60000);
    }
}
static LRESULT CALLBACK windowProc(HWND window, UINT msg, WPARAM wp, LPARAM lp) {
    // Focus notifications are sent, not queued; use the existing input-loop cancellation route.
    if (msg == WM_KILLFOCUS || (msg == WM_ACTIVATEAPP && !wp)) PostMessageW(window,WM_CANCELMODE,0,0);
    if (msg == WM_GETMINMAXINFO) {
        MINMAXINFO *info = (MINMAXINFO *)lp;
        info->ptMaxTrackSize.x = 16384;
        info->ptMaxTrackSize.y = 16384;
        return 0;
    }
    if (msg == WM_CLOSE) {
        DestroyWindow(window);
        PostQuitMessage(0);  // User close ends the loop; replacing a renderer must not quit its successor.
        return 0;
    }
    if (msg == WM_DESTROY) {
        return 0;
    }
    return DefWindowProcW(window, msg, wp, lp);
}
static Vec clientPixels(HWND window) {
    RECT r; require(GetClientRect(window, &r) != 0, "own window client bounds");
    return Vec(r.right - r.left, r.bottom - r.top);
}
static Vec scaledPoint(Vec point, Vec from, Vec to) {
    require(from.x > 0 && from.y > 0 && to.x > 0 && to.y > 0, "nonempty window coordinate spaces");
    return Vec(point.x * to.x / from.x, point.y * to.y / from.y);
}
static bool backbufferMessage(HWND window, Vec backbuffer, MSG &message) {
    if (message.hwnd != window || message.message < WM_MOUSEFIRST || message.message > WM_MOUSELAST) return true;
    Vec client = clientPixels(window);
    if (client.x <= 0 || client.y <= 0 || IsIconic(window)) return false;
    POINT point = {(short)LOWORD(message.lParam), (short)HIWORD(message.lParam)};
    if (message.message == WM_MOUSEWHEEL || message.message == WM_MOUSEHWHEEL)
        require(ScreenToClient(window, &point) != 0, "wheel screen to own client");
    Vec mapped = scaledPoint(Vec(point.x, point.y), client, backbuffer);
    // Preserve signed outside points without wrapping them into the visible viewport.
    int x = (int)std::max(-32768., std::min(32767., floor(mapped.x)));
    int y = (int)std::max(-32768., std::min(32767., floor(mapped.y)));
    message.lParam = MAKELPARAM((short)x, (short)y);
    return true;
}
static void fitPlay(HWND window, Vec backbuffer) {
    MONITORINFO monitor = {sizeof(monitor)};
    require(GetMonitorInfoW(MonitorFromWindow(window, MONITOR_DEFAULTTONEAREST), &monitor) != 0, "play monitor work area");
    RECT outer; require(GetWindowRect(window, &outer) != 0, "play window bounds");
    Vec client = clientPixels(window), work(monitor.rcWork.right-monitor.rcWork.left, monitor.rcWork.bottom-monitor.rcWork.top);
    Vec border(outer.right-outer.left-client.x, outer.bottom-outer.top-client.y);
    require(work.x > border.x && work.y > border.y, "play work area can contain client");
    double factor = std::min(1., std::min((work.x-border.x)/backbuffer.x, (work.y-border.y)/backbuffer.y));
    int w = (int)(std::max(1., floor(backbuffer.x*factor)) + border.x);
    int h = (int)(std::max(1., floor(backbuffer.y*factor)) + border.y);
    require(SetWindowPos(window, NULL, monitor.rcWork.left+((int)work.x-w)/2, monitor.rcWork.top+((int)work.y-h)/2,
                         w, h, SWP_NOZORDER | SWP_NOACTIVATE) != 0, "fit play window to work area");
}
bool Renderer::inputMessage(MSG &message) const {
    if(message.hwnd==window && message.message==WM_MOUSEMOVE) {
        TRACKMOUSEEVENT track={sizeof(TRACKMOUSEEVENT),TME_LEAVE,window,0};TrackMouseEvent(&track);
    }
    return backbufferMessage(window, Vec(width, height), message);
}
Vec Renderer::clientPoint(Vec point) const { return scaledPoint(point, Vec(width, height), clientPixels(window)); }
void rendererWindowSelfTest() {
    WNDCLASSW wc={0};wc.lpfnWndProc=windowProc;wc.hInstance=GetModuleHandleW(NULL);wc.lpszClassName=L"C5zWindowLifecycleTest";
    require(RegisterClassW(&wc)!=0,"window lifecycle test registration");
    HWND first=CreateWindowW(wc.lpszClassName,L"",0,0,0,16,16,NULL,NULL,wc.hInstance,NULL);
    require(first!=NULL,"window lifecycle test creation");DestroyWindow(first);
    MSG msg;require(!PeekMessageW(&msg,NULL,WM_QUIT,WM_QUIT,PM_REMOVE),"renderer replacement must not post WM_QUIT");
    HWND calibration=CreateWindowW(wc.lpszClassName,L"",WS_POPUP,50,60,1917,1060,NULL,NULL,wc.hInstance,NULL);
    require(calibration!=NULL,"input calibration window");
    const UINT focusLoss[]={WM_KILLFOCUS,WM_ACTIVATEAPP};
    for (size_t i=0;i<sizeof(focusLoss)/sizeof(*focusLoss);++i) {
        SendMessageW(calibration,focusLoss[i],0,0);
        require(PeekMessageW(&msg,calibration,WM_CANCELMODE,WM_CANCELMODE,PM_REMOVE)!=0 && msg.hwnd==calibration,
            "sent focus loss queues cancellation for the owned input loop");
        DispatchMessageW(&msg);
        require(!PeekMessageW(&msg,calibration,WM_CANCELMODE,WM_CANCELMODE,PM_REMOVE),"focus cancellation does not recursively repost");
    }
    SendMessageW(calibration,WM_ACTIVATEAPP,TRUE,0);
    require(!PeekMessageW(&msg,calibration,WM_CANCELMODE,WM_CANCELMODE,PM_REMOVE),"activation does not cancel current input");
    Vec backbuffer(3834,2120);
    MSG input={};input.hwnd=calibration;input.message=WM_LBUTTONUP;input.lParam=MAKELPARAM(959,398);
    require(backbufferMessage(calibration,backbuffer,input) && (short)LOWORD(input.lParam)==1918 && (short)HIWORD(input.lParam)==796,
            "half-size client click maps to fixed backbuffer");
    Vec published=scaledPoint(Vec(1918,796),backbuffer,clientPixels(calibration));
    require(published.x==959 && published.y==398,"published control/world points use inverse client mapping");
    require(SetWindowPos(calibration,NULL,50,60,1278,530,SWP_NOZORDER|SWP_NOACTIVATE)!=0,"resize calibration window");
    input.message=WM_MOUSEMOVE;input.lParam=MAKELPARAM(-1,529);
    require(backbufferMessage(calibration,backbuffer,input) && (short)LOWORD(input.lParam)==-3 && (short)HIWORD(input.lParam)==2116,
            "resize uses current separate axes and preserves signed hover/edge points");
    POINT wheel={639,265};require(ClientToScreen(calibration,&wheel)!=0,"wheel desktop position");
    input.message=WM_MOUSEWHEEL;input.wParam=MAKEWPARAM(MK_CONTROL,(WORD)-WHEEL_DELTA);input.lParam=MAKELPARAM(wheel.x,wheel.y);
    WPARAM wheelFlags=input.wParam;
    require(backbufferMessage(calibration,backbuffer,input) && (short)LOWORD(input.lParam)==1917 && (short)HIWORD(input.lParam)==1060 && input.wParam==wheelFlags,
            "wheel screen-to-client before scaling preserves delta and modifiers");
    input.message=WM_KEYDOWN;input.wParam=VK_LEFT;input.lParam=0x014b0001;
    require(backbufferMessage(calibration,backbuffer,input) && input.lParam==0x014b0001 && input.wParam==VK_LEFT,
            "camera/menu keyboard lParam is not a pixel coordinate");
    require(SetWindowPos(calibration,NULL,0,0,0,0,SWP_NOMOVE|SWP_NOZORDER|SWP_NOACTIVATE)!=0,"zero client test");
    input.message=WM_LBUTTONDOWN;require(!backbufferMessage(calibration,backbuffer,input),"zero-sized client mouse input refused");
    require(SetWindowPos(calibration,NULL,0,0,3834,2120,SWP_NOMOVE|SWP_NOZORDER|SWP_NOACTIVATE)!=0,"fixed-size calibration window");
    input.message=WM_RBUTTONUP;input.lParam=MAKELPARAM(1918,797);
    require(backbufferMessage(calibration,backbuffer,input) && input.lParam==MAKELPARAM(1918,797),"identity-size input unchanged");
    DestroyWindow(calibration);
    HWND fitted=CreateWindowW(wc.lpszClassName,L"",WS_OVERLAPPEDWINDOW,0,0,8000,6000,NULL,NULL,wc.hInstance,NULL);
    require(fitted!=NULL,"fit play window test");fitPlay(fitted,backbuffer);
    RECT outer;MONITORINFO monitor={sizeof(monitor)};
    require(GetWindowRect(fitted,&outer) && GetMonitorInfoW(MonitorFromWindow(fitted,MONITOR_DEFAULTTONEAREST),&monitor),"fitted bounds");
    require(outer.left>=monitor.rcWork.left && outer.top>=monitor.rcWork.top && outer.right<=monitor.rcWork.right && outer.bottom<=monitor.rcWork.bottom,
            "initial play window including titlebar fits monitor work area");
    require(clientPixels(fitted).x>0 && clientPixels(fitted).y>0 && backbuffer.x==3834 && backbuffer.y==2120,"fit keeps fixed backbuffer");
    DestroyWindow(fitted);
    HWND next=CreateWindowW(wc.lpszClassName,L"",0,0,0,16,16,NULL,NULL,wc.hInstance,NULL);
    require(next!=NULL,"replacement window creation");SendMessageW(next,WM_CLOSE,0,0);
    require(!IsWindow(next) && PeekMessageW(&msg,NULL,WM_QUIT,WM_QUIT,PM_REMOVE),"user close must destroy window and post WM_QUIT");
    require(UnregisterClassW(wc.lpszClassName,wc.hInstance)!=0,"window lifecycle test cleanup");
}
struct Vertex {
    float x, y, u, v, r, g, b, a, cx, cy, cw, ch;
};
static const char *shader =
    "struct V {float2 p:POSITION;float2 uv:TEXCOORD0;float4 c:COLOR0;float4 clip:TEXCOORD1;};"
    "struct P {float4 p:SV_POSITION;float2 uv:TEXCOORD0;float4 c:COLOR0;float4 clip:TEXCOORD1;};"
    "P vertex(V v){P o;o.p=float4(v.p,0,1);o.uv=v.uv;o.c=v.c;o.clip=v.clip;return o;}"
    "Texture2D tex:register(t0);SamplerState samp:register(s0);"
    "float4 pixel(P p):SV_TARGET{if(any(p.p.xy<p.clip.xy)||any(p.p.xy>p.clip.zw))discard;"
    "uint w,h;tex.GetDimensions(w,h);float2 q=clamp(p.uv*float2(w,h)-.5,0,float2(w-1,h-1));"
    "int2 lo=int2(floor(q));float2 f=frac(q);float4 a=tex.Load(int3(lo,0));"
    "float4 b=tex.Load(int3(min(lo+int2(1,0),int2(w-1,h-1)),0));"
    "float4 c=tex.Load(int3(min(lo+int2(1,1),int2(w-1,h-1)),0));"
    "float4 d=tex.Load(int3(min(lo+int2(0,1),int2(w-1,h-1)),0));"
    "float4 weights=float4((1-f.x)*(1-f.y),f.x*(1-f.y),f.x*f.y,(1-f.x)*f.y);"
    "float alpha=1e-9+dot(weights,float4(a.a,b.a,c.a,d.a));"
    "float3 rgb=(a.rgb*a.a*weights.x+b.rgb*b.a*weights.y+c.rgb*c.a*weights.z+d.rgb*d.a*weights.w)/alpha;"
    "return float4(rgb,alpha)*p.c;}"
    "float4 pointPixel(P p):SV_TARGET{if(any(p.p.xy<p.clip.xy)||any(p.p.xy>p.clip.zw))discard;return tex.Sample(samp,p.uv)*p.c;}"
    "float4 colorPixel(P p):SV_TARGET{if(any(p.p.xy<p.clip.xy)||any(p.p.xy>p.clip.zw))discard;return p.c;}";
Renderer::Renderer(unsigned w, unsigned h, double s, bool visible, bool fitPlayWindow)
    : device(NULL), context(NULL), swap(NULL), target(NULL), vs(NULL), ps(NULL), layout(NULL), vertices(NULL),
      pointPs(NULL), colorPs(NULL), blend(NULL), screenBlend(NULL), raster(NULL), sampler(NULL), wrapSampler(NULL), window(NULL), width(w), height(h), scale(s),
      probe(J::object()) {
    SetProcessDPIAware();
    WNDCLASSW wc = {0};
    wc.lpfnWndProc = windowProc;
    wc.hInstance = GetModuleHandleW(NULL);
    wc.lpszClassName = L"C3OwnClient";
    wc.hCursor = LoadCursor(NULL, IDC_ARROW);
    RegisterClassW(&wc);
    RECT bounds = {0, 0, (LONG)w, (LONG)h};
    AdjustWindowRect(&bounds, WS_OVERLAPPEDWINDOW, FALSE);
    window = CreateWindowW(wc.lpszClassName, L"C3 — own client, conditional M1 / NOT VERIFIED",
                           WS_OVERLAPPEDWINDOW, CW_USEDEFAULT, CW_USEDEFAULT, bounds.right - bounds.left,
                           bounds.bottom - bounds.top, NULL, NULL, wc.hInstance, NULL);
    require(window != NULL, "create Win32 window");
    SetWindowPos(window, NULL, 0, 0, bounds.right - bounds.left, bounds.bottom - bounds.top,
                 SWP_NOMOVE | SWP_NOZORDER | SWP_NOACTIVATE);
    RECT actual;
    GetClientRect(window, &actual);
    require(actual.right == (LONG)w && actual.bottom == (LONG)h, "client pixels differ from M1 profile");
    // DXGI stretches this fixed backbuffer to the client area; capture/M1 geometry stays unchanged.
    if (fitPlayWindow) fitPlay(window, Vec(w, h));
    DXGI_SWAP_CHAIN_DESC desc = {0};
    desc.BufferDesc.Width = w;
    desc.BufferDesc.Height = h;
    desc.BufferDesc.Format = DXGI_FORMAT_R8G8B8A8_UNORM;
    desc.SampleDesc.Count = 1;
    desc.BufferUsage = DXGI_USAGE_RENDER_TARGET_OUTPUT;
    desc.BufferCount = 1;
    desc.OutputWindow = window;
    desc.Windowed = TRUE;
    desc.SwapEffect = DXGI_SWAP_EFFECT_DISCARD;
    D3D_FEATURE_LEVEL level;
    D3D_FEATURE_LEVEL requested[] = {D3D_FEATURE_LEVEL_11_0};
    HRESULT result =
        D3D11CreateDeviceAndSwapChain(NULL, D3D_DRIVER_TYPE_HARDWARE, NULL, 0, requested, 1,
                                      D3D11_SDK_VERSION, &desc, &swap, &device, &level, &context);
    probe["driver"] = "hardware";
    if (FAILED(result)) {
        probe["hardware_hresult"] = (double)(unsigned)result;
        result = D3D11CreateDeviceAndSwapChain(NULL, D3D_DRIVER_TYPE_WARP, NULL, 0, requested, 1,
                                               D3D11_SDK_VERSION, &desc, &swap, &device, &level, &context);
        probe["driver"] = "WARP";
    }
    hr(result, "D3D11CreateDeviceAndSwapChain");
    ID3D11Texture2D *back = NULL;
    hr(swap->GetBuffer(0, __uuidof(ID3D11Texture2D), (void **)&back), "backbuffer");
    hr(device->CreateRenderTargetView(back, NULL, &target), "render target");
    back->Release();
    wchar_t system[MAX_PATH];
    GetSystemDirectoryW(system, MAX_PATH);
    std::wstring compiler = std::wstring(system) + L"\\d3dcompiler_47.dll";
    HMODULE module = LoadLibraryW(compiler.c_str());
    require(module != NULL, "system d3dcompiler_47.dll unavailable");
    typedef HRESULT(WINAPI * Compile)(LPCVOID, SIZE_T, LPCSTR, const D3D10_SHADER_MACRO *, ID3D10Include *,
                                      LPCSTR, LPCSTR, UINT, UINT, ID3D10Blob **, ID3D10Blob **);
    Compile compile = (Compile)GetProcAddress(module, "D3DCompile");
    require(compile != NULL, "D3DCompile export");
    ID3D10Blob *vb = NULL, *pb = NULL, *error = NULL;
    svDiskGate("D3DCompile vertex"); memoryGate("D3DCompile vertex");
    result = compile(shader, strlen(shader), "c3-own-shader", NULL, NULL, "vertex", "vs_5_0",
                     D3DCOMPILE_ENABLE_STRICTNESS, 0, &vb, &error);
    if (FAILED(result) && error)
        fprintf(stderr, "%s\n", (char *)error->GetBufferPointer());
    release(error);
    hr(result, "vertex compile");
    svDiskGate("D3DCompile pixel"); memoryGate("D3DCompile pixel");
    result = compile(shader, strlen(shader), "c3-own-shader", NULL, NULL, "pixel", "ps_5_0",
                     D3DCOMPILE_ENABLE_STRICTNESS, 0, &pb, &error);
    if (FAILED(result) && error)
        fprintf(stderr, "%s\n", (char *)error->GetBufferPointer());
    release(error);
    hr(result, "pixel compile");
    hr(device->CreateVertexShader(vb->GetBufferPointer(), vb->GetBufferSize(), NULL, &vs), "vertex shader");
    hr(device->CreatePixelShader(pb->GetBufferPointer(), pb->GetBufferSize(), NULL, &ps), "pixel shader");
    D3D11_INPUT_ELEMENT_DESC elems[] = {
        {"POSITION", 0, DXGI_FORMAT_R32G32_FLOAT, 0, 0, D3D11_INPUT_PER_VERTEX_DATA, 0},
        {"TEXCOORD", 0, DXGI_FORMAT_R32G32_FLOAT, 0, 8, D3D11_INPUT_PER_VERTEX_DATA, 0},
        {"COLOR", 0, DXGI_FORMAT_R32G32B32A32_FLOAT, 0, 16, D3D11_INPUT_PER_VERTEX_DATA, 0},
        {"TEXCOORD", 1, DXGI_FORMAT_R32G32B32A32_FLOAT, 0, 32, D3D11_INPUT_PER_VERTEX_DATA, 0}};
    hr(device->CreateInputLayout(elems, 4, vb->GetBufferPointer(), vb->GetBufferSize(), &layout),
       "input layout");
    release(vb);
    release(pb);
    const char *entries[] = {"pointPixel", "colorPixel"};
    ID3D11PixelShader **outputs[] = {&pointPs, &colorPs};
    for (int i = 0; i < 2; ++i) {
        svDiskGate(entries[i]); memoryGate(entries[i]);
        result = compile(shader, strlen(shader), "c4s-progress-shader", NULL, NULL, entries[i], "ps_5_0",
                         D3DCOMPILE_ENABLE_STRICTNESS, 0, &pb, &error);
        if (FAILED(result) && error) fprintf(stderr, "%s\n", (char *)error->GetBufferPointer());
        release(error); hr(result, entries[i]);
        hr(device->CreatePixelShader(pb->GetBufferPointer(), pb->GetBufferSize(), NULL, outputs[i]), entries[i]);
        release(pb);
    }
    FreeLibrary(module);
    D3D11_BUFFER_DESC bd = {0};
    bd.ByteWidth = 6 * sizeof(Vertex);
    bd.Usage = D3D11_USAGE_DYNAMIC;
    bd.BindFlags = D3D11_BIND_VERTEX_BUFFER;
    bd.CPUAccessFlags = D3D11_CPU_ACCESS_WRITE;
    hr(device->CreateBuffer(&bd, NULL, &vertices), "vertices");
    D3D11_BLEND_DESC bl = {0};
    bl.RenderTarget[0].BlendEnable = TRUE;
    bl.RenderTarget[0].SrcBlend = D3D11_BLEND_SRC_ALPHA;
    bl.RenderTarget[0].DestBlend = D3D11_BLEND_INV_SRC_ALPHA;
    bl.RenderTarget[0].BlendOp = D3D11_BLEND_OP_ADD;
    bl.RenderTarget[0].SrcBlendAlpha = D3D11_BLEND_ONE;
    bl.RenderTarget[0].DestBlendAlpha = D3D11_BLEND_INV_SRC_ALPHA;
    bl.RenderTarget[0].BlendOpAlpha = D3D11_BLEND_OP_ADD;
    bl.RenderTarget[0].RenderTargetWriteMask = D3D11_COLOR_WRITE_ENABLE_ALL;
    hr(device->CreateBlendState(&bl, &blend), "blend");
    bl.RenderTarget[0].DestBlendAlpha = D3D11_BLEND_ONE;
    hr(device->CreateBlendState(&bl, &screenBlend), "C4s screen blend");
    D3D11_RASTERIZER_DESC rd = {};
    rd.FillMode = D3D11_FILL_SOLID;
    rd.CullMode = D3D11_CULL_NONE;
    rd.DepthClipEnable = TRUE;
    hr(device->CreateRasterizerState(&rd, &raster), "rasterizer");
    D3D11_SAMPLER_DESC sd = {};
    sd.Filter = D3D11_FILTER_MIN_MAG_MIP_POINT;
    sd.AddressU = sd.AddressV = sd.AddressW = D3D11_TEXTURE_ADDRESS_CLAMP;
    sd.MaxLOD = D3D11_FLOAT32_MAX;
    hr(device->CreateSamplerState(&sd, &sampler), "sampler");
    sd.AddressU = sd.AddressV = sd.AddressW = D3D11_TEXTURE_ADDRESS_WRAP;
    hr(device->CreateSamplerState(&sd, &wrapSampler), "C4s point/wrap sampler");
    white.w = white.h = 1;
    white.rgba.assign(4, 255);
    probe["physical_client"] = numbers(w, h);
    probe["logical_screen"] = numbers(ceil(w / s), ceil(h / s));
    probe["scale"] = s;
    probe["feature_level"] = (unsigned)level;
    probe["shader_compiler"] = utf8(compiler);
    probe["blend"] = "straight alpha candidate; C2-STYLE pixel gate UNKNOWN";
    if (visible)
        ShowWindow(window, SW_SHOWNOACTIVATE);
}
Renderer::~Renderer() {
    c5wMemoryDetach(this);  // C5z (C5x Q7): the 10 s sampler thread must not read a freed renderer
    if (context)
        context->ClearState();
    for (std::map<const Texture *, ID3D11ShaderResourceView *>::iterator i = textures.begin();
         i != textures.end(); ++i)
        release(i->second);
    release(sampler);
    release(wrapSampler);
    release(raster);
    release(blend);
    release(screenBlend);
    release(vertices);
    release(layout);
    release(ps);
    release(pointPs); release(colorPs);
    release(vs);
    release(target);
    release(swap);
    release(context);
    release(device);
    if (IsWindow(window))
        DestroyWindow(window);
}
void Renderer::begin() {
    float bg[] = {0, 0, 0, 1};
    context->OMSetRenderTargets(1, &target, NULL);
    context->ClearRenderTargetView(target, bg);
    D3D11_VIEWPORT vp = {0, 0, (float)width, (float)height, 0, 1};
    context->RSSetViewports(1, &vp);
    context->RSSetState(raster);
    float factors[] = {1, 1, 1, 1};
    context->OMSetBlendState(blend, factors, 0xffffffff);
    context->IASetInputLayout(layout);
    context->IASetPrimitiveTopology(D3D11_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
    UINT stride = sizeof(Vertex), offset = 0;
    context->IASetVertexBuffers(0, 1, &vertices, &stride, &offset);
    context->VSSetShader(vs, NULL, 0);
    context->PSSetShader(ps, NULL, 0);
    context->PSSetSamplers(0, 1, &sampler);
}
void Renderer::sprite(const Texture &t, const Rect &d, const Rect &src, const Color &col, const Rect &clip,
                      SpritePipeline pipeline, bool normalized, bool blending) {
    if (d.w <= 0 || d.h <= 0)
        return;
    ID3D11ShaderResourceView *&view = textures[&t];
    unsigned levels = 1 + (unsigned)t.rgbaMips.size();
    if (view && levels > 1 && uploadedMips[&t] != levels) release(view);
    if (!view) {
        require(t.rgba.size() == size_t(t.w) * t.h * 4, "texture RGBA size");
        D3D11_TEXTURE2D_DESC td = {0};
        td.Width = t.w;
        td.Height = t.h;
        td.MipLevels = levels; td.ArraySize = 1;
        td.Format = DXGI_FORMAT_R8G8B8A8_UNORM;
        td.SampleDesc.Count = 1;
        td.Usage = D3D11_USAGE_IMMUTABLE;
        td.BindFlags = D3D11_BIND_SHADER_RESOURCE;
        std::vector<D3D11_SUBRESOURCE_DATA> data(levels);
        unsigned w = t.w, h = t.h;
        for (unsigned i = 0; i < levels; ++i) {
            const Bytes &pixels = i ? t.rgbaMips[i-1] : t.rgba;
            require(pixels.size() == size_t(w)*h*4, "progress mip RGBA size");
            data[i].pSysMem = &pixels[0]; data[i].SysMemPitch = w*4; data[i].SysMemSlicePitch = 0;
            w = std::max(1u,w/2); h = std::max(1u,h/2);
        }
        ID3D11Texture2D *resource = NULL;
        hr(device->CreateTexture2D(&td, &data[0], &resource), "texture create");
        HRESULT result = device->CreateShaderResourceView(resource, NULL, &view);
        release(resource);
        hr(result, "texture view");
        uploadedMips[&t] = levels;
    }
    Vertex v[6];
    const int xs[] = {0, 1, 0, 0, 1, 1}, ys[] = {0, 0, 1, 1, 0, 1};
    for (int i = 0; i < 6; ++i) {
        v[i].x = float((d.x + xs[i] * d.w) * 2 * scale / width - 1);
        v[i].y = float(1 - (d.y + ys[i] * d.h) * 2 * scale / height);
        v[i].u = normalized ? (float)((float)src.x + xs[i]*(float)src.w) : float((src.x + xs[i] * src.w) / t.w);
        v[i].v = normalized ? (float)((float)src.y + ys[i]*(float)src.h) : float((src.y + ys[i] * src.h) / t.h);
        v[i].r = (float)col.r;
        v[i].g = (float)col.g;
        v[i].b = (float)col.b;
        v[i].a = (float)col.a;
        v[i].cx = float(clip.x * scale);
        v[i].cy = float(clip.y * scale);
        v[i].cw = float((clip.x + clip.w) * scale);
        v[i].ch = float((clip.y + clip.h) * scale);
    }
    D3D11_MAPPED_SUBRESOURCE mapped;
    hr(context->Map(vertices, 0, D3D11_MAP_WRITE_DISCARD, 0, &mapped), "map vertices");
    memcpy(mapped.pData, v, sizeof(v));
    context->Unmap(vertices, 0);
    context->PSSetShader(pipeline == ProgressPoint ? pointPs : pipeline == ProgressColor ? colorPs : ps, NULL, 0);
    ID3D11SamplerState *selectedSampler = pipeline == ProgressPoint ? wrapSampler : sampler;
    context->PSSetSamplers(0, 1, &selectedSampler);
    float factors[] = {1, 1, 1, 1};
    context->OMSetBlendState(!blending ? NULL : pipeline == LegacySmooth ? blend : screenBlend, factors, 0xffffffff);
    context->PSSetShaderResources(0, 1, &view);
    context->Draw(6, 0);
}
void Renderer::progressSprite(const Texture &t, const Rect &dest, const Rect &uv, Color tint,
                              float opacity, const Rect &clip, bool smooth) {
    require(t.header["paired"].boolean() || std::max(1.,t.header["mip_count"].num(1)) == 1+t.rgbaMips.size(),
        "regular TextureBar requires its complete mip chain");
    tint.a = (float)((float)tint.a * opacity);
    sprite(t, dest, uv, tint, clip, smooth ? ProgressSmooth : ProgressPoint, true);
}
void Renderer::progressBox(const Rect &dest, Color tint, float opacity, const Rect &clip) {
    tint.a = (float)((float)tint.a * opacity);
    sprite(white, dest, Rect(0, 0, 1, 1), tint, clip, ProgressColor);
}
void Renderer::box(const Rect &d, const Color &color, const Rect &clip) {
    sprite(white, d, Rect(0, 0, 1, 1), color, clip);
}
// C5w: frames written by screenshot() (savePng) and the size of the per-Texture GPU cache.
static double framesWritten = 0, frameBytes = 0;
J Renderer::memoryStats() {
    J row = J::object(); double bytes = 0;
    for (std::map<const Texture *, ID3D11ShaderResourceView *>::iterator i = textures.begin(); i != textures.end(); ++i)
        bytes += double(i->first->w) * i->first->h * 4 * (uploadedMips[i->first] > 1 ? 4. / 3 : 1);
    row["texture_views"] = (double)textures.size(); row["texture_bytes_est"] = bytes;
    row["frames_written"] = framesWritten; row["frame_png_bytes"] = frameBytes;
    J video = videoMemory(); row["gpu_local_bytes"] = video["gpu_local_bytes"]; row["gpu_shared_bytes"] = video["gpu_shared_bytes"];
    return row;
}
J Renderer::videoMemory() {
    J row = J::object();
    // IDXGIAdapter3::QueryVideoMemoryInfo by vtable slot 14 (the toolchain has no dxgi1_4.h).
    static const GUID adapter3Id = {0x645967a4, 0x1392, 0x4310, {0xa7, 0x98, 0x80, 0x53, 0xce, 0x3e, 0x93, 0xfd}};
    struct VideoMemoryInfo { unsigned long long budget, usage, available, reservation; };
    typedef HRESULT (STDMETHODCALLTYPE *Query)(IUnknown *, UINT, int, VideoMemoryInfo *);
    IDXGIDevice *dxgi = NULL; IDXGIAdapter *adapter = NULL; IUnknown *adapter3 = NULL;
    if (SUCCEEDED(device->QueryInterface(__uuidof(IDXGIDevice), (void **)&dxgi)) && SUCCEEDED(dxgi->GetAdapter(&adapter)) &&
        SUCCEEDED(adapter->QueryInterface(adapter3Id, (void **)&adapter3))) {
        Query query = (Query)(*(void ***)adapter3)[14];
        VideoMemoryInfo local = {}, shared = {};
        query(adapter3, 0, 0, &local); query(adapter3, 0, 1, &shared);
        row["gpu_local_bytes"] = (double)local.usage; row["gpu_shared_bytes"] = (double)shared.usage;
    }
    release(adapter3); release(adapter); release(dxgi);
    return row;
}
void Renderer::present() {
    hr(swap->Present(1, 0), "present");
}
void Renderer::screenshot(const std::string &path) {
    ID3D11Texture2D *back = NULL, *staging = NULL;
    hr(swap->GetBuffer(0, __uuidof(ID3D11Texture2D), (void **)&back), "capture backbuffer");
    D3D11_TEXTURE2D_DESC d;
    back->GetDesc(&d);
    d.Usage = D3D11_USAGE_STAGING;
    d.BindFlags = 0;
    d.CPUAccessFlags = D3D11_CPU_ACCESS_READ;
    hr(device->CreateTexture2D(&d, NULL, &staging), "capture staging");
    context->CopyResource(staging, back);
    D3D11_MAPPED_SUBRESOURCE m;
    hr(context->Map(staging, 0, D3D11_MAP_READ, 0, &m), "capture map");
    Bytes pixels(size_t(width) * height * 4);
    for (unsigned y = 0; y < height; ++y)
        memcpy(&pixels[size_t(y) * width * 4], (Byte *)m.pData + size_t(y) * m.RowPitch, width * 4);
    context->Unmap(staging, 0);
    release(staging);
    release(back);
    savePng(path, width, height, pixels);
}
static void be32(Bytes &b, unsigned v) {
    b.push_back(Byte(v >> 24));
    b.push_back(Byte(v >> 16));
    b.push_back(Byte(v >> 8));
    b.push_back(Byte(v));
}
static unsigned crc(const Byte *p, size_t n) {
    unsigned c = 0xffffffff;
    for (size_t i = 0; i < n; ++i) {
        c ^= p[i];
        for (int k = 0; k < 8; ++k)
            c = (c >> 1) ^ ((c & 1) ? 0xedb88320 : 0);
    }
    return c ^ 0xffffffff;
}
static void chunk(Bytes &png, const char *name, const Bytes &data) {
    be32(png, (unsigned)data.size());
    size_t start = png.size();
    png.insert(png.end(), name, name + 4);
    png.insert(png.end(), data.begin(), data.end());
    be32(png, crc(&png[start], data.size() + 4));
}
void savePng(const std::string &path, unsigned w, unsigned h, const Bytes &rgba) {
    require(rgba.size() == size_t(w) * h * 4, "PNG dimensions");
    Bytes scan;
    scan.reserve(rgba.size() + h);
    for (unsigned y = 0; y < h; ++y) {
        scan.push_back(0);
        scan.insert(scan.end(), rgba.begin() + size_t(y) * w * 4, rgba.begin() + size_t(y + 1) * w * 4);
    }
    Bytes z;
    z.push_back(0x78);
    z.push_back(0x01);
    unsigned a = 1, b = 0;
    for (size_t p = 0; p < scan.size();) {
        unsigned n = (unsigned)std::min(size_t(65535), scan.size() - p);
        z.push_back(p + n == scan.size() ? 1 : 0);
        z.push_back(Byte(n));
        z.push_back(Byte(n >> 8));
        z.push_back(Byte(~n));
        z.push_back(Byte((~n) >> 8));
        z.insert(z.end(), scan.begin() + p, scan.begin() + p + n);
        for (unsigned i = 0; i < n; ++i) {
            a = (a + scan[p + i]) % 65521;
            b = (b + a) % 65521;
        }
        p += n;
    }
    be32(z, b * 65536 + a);
    Byte sig[] = {137, 80, 78, 71, 13, 10, 26, 10};
    Bytes png(sig, sig + 8), ihdr;
    be32(ihdr, w);
    be32(ihdr, h);
    ihdr.push_back(8);
    ihdr.push_back(6);
    ihdr.insert(ihdr.end(), 3, 0);
    chunk(png, "IHDR", ihdr);
    chunk(png, "IDAT", z);
    chunk(png, "IEND", Bytes());
    writeFile(path, png);
    framesWritten += 1; frameBytes += (double)png.size();
}
} // namespace c3
