// C5w: client memory journal and the permanent process memory cap.
// A sampler thread appends process counters (private/commit, working set) and DXGI video memory to
// client/out/c5w-memory.jsonl every 10 s; the main thread adds marks with the component sizes (Lua heap, GPU texture
// cache, Node objects, the in-memory J ledgers). Private bytes over CIV5_CLIENT_MEMORY_CAP_MB (default 8192) stop the
// process (exit 86) with the reason in the journal and client/out/client-memory-gate.json.
#include "c5w_memory.h"
#include "lua_host.h"
#include "render.h"
#include <psapi.h>
namespace c3 {
static CRITICAL_SECTION lock;
static Renderer *gpu = NULL;
static double capBytes = 8192. * 1024 * 1024, peakPrivate = 0, started = 0;
static bool running = false;
static double now() { return GetTickCount64() / 1000.; }
static J processRow() {
    PROCESS_MEMORY_COUNTERS_EX c = {sizeof(c)};
    K32GetProcessMemoryInfo(GetCurrentProcess(), (PROCESS_MEMORY_COUNTERS *)&c, sizeof(c));
    J row = J::object();
    row["t"] = now() - started; row["private_mb"] = double(c.PrivateUsage >> 20); row["ws_mb"] = double(c.WorkingSetSize >> 20);
    row["peak_commit_mb"] = double(c.PeakPagefileUsage >> 20); row["peak_ws_mb"] = double(c.PeakWorkingSetSize >> 20);
    if ((double)c.PrivateUsage > peakPrivate) peakPrivate = (double)c.PrivateUsage;
    return row;
}
static void append(const J &row) {
    EnterCriticalSection(&lock);
    if (FILE *f = fopen("client/out/c5w-memory.jsonl", "ab")) { std::string s = row.dump() + "\n"; fwrite(s.data(), 1, s.size(), f); fclose(f); }
    LeaveCriticalSection(&lock);
}
static void gate(J &row) {
    if (row["private_mb"].num() * 1024 * 1024 <= capBytes) return;
    row["gate"] = "client private " + row["private_mb"].dump() + " MB > cap " + J(capBytes / 1024 / 1024).dump() +
                  " MB (CIV5_CLIENT_MEMORY_CAP_MB): run stopped";
    append(row);
    if (FILE *f = fopen("client/out/client-memory-gate.json", "wb")) { std::string s = row.dump() + "\n"; fwrite(s.data(), 1, s.size(), f); fclose(f); }
    fprintf(stderr, "%s\n", row["gate"].str().c_str()); fflush(stderr);
    TerminateProcess(GetCurrentProcess(), 86);
}
static DWORD WINAPI sampler(void *) {
    for (;;) {
        J row = processRow(); row["kind"] = "sample";
        if (gpu) { J g = gpu->videoMemory(); row["gpu_local_mb"] = std::floor(g["gpu_local_bytes"].num() / 1048576); row["gpu_shared_mb"] = std::floor(g["gpu_shared_bytes"].num() / 1048576); }
        gate(row); append(row); Sleep(10000);
    }
}
void c5wMemoryStart(Renderer *renderer) {
    if (running) { gpu = renderer; return; }
    InitializeCriticalSection(&lock); running = true; started = now(); gpu = renderer;
    if (const char *cap = getenv("CIV5_CLIENT_MEMORY_CAP_MB")) capBytes = atof(cap) * 1024 * 1024;
    require(capBytes >= 512. * 1024 * 1024, "CIV5_CLIENT_MEMORY_CAP_MB must be at least 512");
    J row = processRow(); row["kind"] = "start"; row["cap_mb"] = capBytes / 1048576; append(row);
    CloseHandle(CreateThread(NULL, 0, sampler, NULL, 0, NULL));
}
// Approximate heap bytes of the client's owned trees (MSVC x64: map node ~ 48 + key/value, vector by capacity).
static double jBytes(const J &v) {
    double b = (double)v.s.capacity() + (double)v.a.capacity() * sizeof(J);
    for (size_t i = 0; i < v.a.size(); ++i) b += jBytes(v.a[i]);
    for (std::map<std::string, J>::const_iterator i = v.o.begin(); i != v.o.end(); ++i)
        b += 48 + sizeof(J) + sizeof(std::string) + i->first.capacity() + jBytes(i->second);
    return b;
}
static double xmlBytes(const Xml &x) {
    double b = (double)x.tag.capacity() + (double)x.children.capacity() * sizeof(Xml);
    for (std::map<std::string, std::string>::const_iterator i = x.attr.begin(); i != x.attr.end(); ++i)
        b += 48 + 2 * sizeof(std::string) + i->first.capacity() + i->second.capacity();
    for (size_t i = 0; i < x.children.size(); ++i) b += xmlBytes(x.children[i]);
    return b;
}
static void nodeBytes(const Node *n, double &count, double &bytes, double &xml) {
    if (!n) return;
    count += 1; double x = xmlBytes(n->xml) + xmlBytes(n->grid);
    xml += x; bytes += sizeof(Node) + x + jBytes(n->replay) + jBytes(n->progressHistory) + jBytes(n->renderObservation) + n->text.capacity();
    for (size_t i = 0; i < n->children.size(); ++i) nodeBytes(n->children[i], count, bytes, xml);
    for (size_t i = 0; i < n->chrome.size(); ++i) nodeBytes(n->chrome[i], count, bytes, xml);
}
static J mb(double bytes) { return J(std::floor(bytes / 1048576 * 10) / 10); }
J c5wMemoryMark(const std::string &stage, LuaHost *lua, UI *ui, Renderer *renderer, const J *report) {
    if (!running) return J();
    J row = processRow(); row["kind"] = "mark"; row["stage"] = stage;
    if (renderer) {
        J g = renderer->memoryStats();
        row["gpu_local_mb"] = mb(g["gpu_local_bytes"].num()); row["gpu_shared_mb"] = mb(g["gpu_shared_bytes"].num());
        row["texture_views"] = g["texture_views"]; row["texture_mb_est"] = mb(g["texture_bytes_est"].num());
        row["frames_written"] = g["frames_written"]; row["frame_png_mb"] = mb(g["frame_png_bytes"].num());
    }
    if (lua) {
        row["lua_kb"] = (double)lua_gc(lua->state, LUA_GCCOUNT, 0);
        J j = J::object();
        j["calls"] = mb(jBytes(lua->calls)); j["calls_n"] = (double)lua->calls.a.size(); j["executed"] = mb(jBytes(lua->executed));
        j["effects"] = mb(jBytes(lua->effects)); j["providerState"] = mb(jBytes(lua->providerState));
        row["ledgers_mb"] = j;
    }
    if (ui) {
        double count = 0, bytes = 0, xml = 0, rc = 0, rb = 0, rx = 0;
        nodeBytes(ui->root, count, bytes, xml); nodeBytes(ui->leaderRoot, count, bytes, xml); nodeBytes(ui->tooltipContext, count, bytes, xml);
        for (size_t i = 0; i < ui->retired.size(); ++i) nodeBytes(ui->retired[i], rc, rb, rx);
        J n = J::object(); n["live"] = Node::live; n["tree"] = count; n["tree_mb"] = mb(bytes); n["tree_xml_mb"] = mb(xml);
        n["retired_roots"] = (double)ui->retired.size(); n["retired"] = rc; n["retired_mb"] = mb(rb); n["retired_xml_mb"] = mb(rx);
        row["nodes"] = n;
        J u = J::object(); u["missing"] = mb(jBytes(ui->missing)); u["contextLoads"] = mb(jBytes(ui->contextLoads));
        u["animationEvents"] = mb(jBytes(ui->animationEvents)); u["tooltipRefresh"] = mb(jBytes(ui->tooltipRefresh));
        row["ui_mb"] = u;
    }
    if (report) row["report_mb"] = mb(jBytes(*report));
    gate(row); append(row);
    return row;
}
J c5wMemorySummary() {
    J row = processRow(); J out = J::object();
    out["peak_private_mb"] = std::floor(peakPrivate / 1048576); out["peak_commit_mb"] = row["peak_commit_mb"];
    out["cap_mb"] = capBytes / 1048576; out["journal"] = "client/out/c5w-memory.jsonl";
    return out;
}
} // namespace c3
