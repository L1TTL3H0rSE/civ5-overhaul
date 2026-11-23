// C5w: client memory journal and the permanent process memory cap.
// A sampler thread appends process counters (private/commit, working set) and DXGI video memory to
// client/out/c5w-memory.jsonl every 10 s; the main thread adds marks with the component sizes (Lua heap, GPU texture
// cache, Node objects, the in-memory J ledgers). Private bytes over CIV5_CLIENT_MEMORY_CAP_MB (default 8192) stop the
// process (exit 86) with the reason in the journal and client/out/client-memory-gate.json.
#include "c5w_memory.h"
#include "lua_host.h"
#include "render.h"
#include <psapi.h>
#include <intrin.h>
namespace c3 {
J c5tWorldMemory();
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
        // C5z (C5x Q7): the renderer is read under the lock; ~Renderer detaches it (c5wMemoryDetach) before it is freed.
        EnterCriticalSection(&lock);
        if (gpu) { J g = gpu->videoMemory(); row["gpu_local_mb"] = std::floor(g["gpu_local_bytes"].num() / 1048576); row["gpu_shared_mb"] = std::floor(g["gpu_shared_bytes"].num() / 1048576); }
        LeaveCriticalSection(&lock);
        gate(row); append(row); Sleep(10000);
    }
}
void c5wMemoryStart(Renderer *renderer) {
    if (running) { EnterCriticalSection(&lock); gpu = renderer; LeaveCriticalSection(&lock); return; }
    InitializeCriticalSection(&lock); running = true; started = now(); gpu = renderer;
    if (const char *cap = getenv("CIV5_CLIENT_MEMORY_CAP_MB")) capBytes = atof(cap) * 1024 * 1024;
    require(capBytes >= 512. * 1024 * 1024, "CIV5_CLIENT_MEMORY_CAP_MB must be at least 512");
    J row = processRow(); row["kind"] = "start"; row["cap_mb"] = capBytes / 1048576; append(row);
    CloseHandle(CreateThread(NULL, 0, sampler, NULL, 0, NULL));
    c5wAttributeLoaded();
}
void c5wMemoryDetach(Renderer *renderer) {
    if (!running) return;
    EnterCriticalSection(&lock); if (gpu == renderer) gpu = NULL; LeaveCriticalSection(&lock);
}
// C5w measurement only (CIV5_C5W_ALLOC_ATTRIBUTION=1): every loaded module importing the shared MSVCR90 heap gets its
// malloc/calloc/realloc/free/_strdup/operator new/delete imports routed through counters keyed by the calling module
// (return address), so the heap's live bytes split into client.exe / civ5core64 / gamecore / Lua / SQLite. Net bytes
// since attribution began (allocations made before it and freed after count negative; _aligned_malloc is not counted).
struct AllocModule { ULONG_PTR lo, hi; volatile LONG64 bytes; char name[64]; };
static AllocModule allocModules[48]; static volatile LONG allocCount = 0; static volatile LONG64 allocOther = 0;
static void *(__cdecl *realMalloc)(size_t), *(__cdecl *realCalloc)(size_t, size_t), *(__cdecl *realRealloc)(void *, size_t);
static void (__cdecl *realFree)(void *); static size_t (__cdecl *realMsize)(void *); static char *(__cdecl *realStrdup)(const char *);
static void *(__cdecl *realNew)(size_t), *(__cdecl *realNewArray)(size_t); static void (__cdecl *realDelete)(void *), (__cdecl *realDeleteArray)(void *);
static void count(void *ra, LONG64 delta) {
    ULONG_PTR a = (ULONG_PTR)ra; LONG n = allocCount;
    for (LONG i = 0; i < n; ++i) if (a >= allocModules[i].lo && a < allocModules[i].hi) { InterlockedAdd64(&allocModules[i].bytes, delta); return; }
    InterlockedAdd64(&allocOther, delta);
}
static size_t msize(void *p) { return p ? realMsize(p) : 0; }
static void *__cdecl hMalloc(size_t n) { void *p = realMalloc(n); if (p) count(_ReturnAddress(), (LONG64)msize(p)); return p; }
static void *__cdecl hCalloc(size_t n, size_t s) { void *p = realCalloc(n, s); if (p) count(_ReturnAddress(), (LONG64)msize(p)); return p; }
static void *__cdecl hRealloc(void *p, size_t n) {
    LONG64 before = (LONG64)msize(p); void *q = realRealloc(p, n);
    if (q) count(_ReturnAddress(), (LONG64)msize(q) - before); else if (!n) count(_ReturnAddress(), -before);
    return q;
}
static void __cdecl hFree(void *p) { if (p) count(_ReturnAddress(), -(LONG64)msize(p)); realFree(p); }
static char *__cdecl hStrdup(const char *s) { char *p = realStrdup(s); if (p) count(_ReturnAddress(), (LONG64)msize(p)); return p; }
static void *__cdecl hNew(size_t n) { void *p = realNew(n); if (p) count(_ReturnAddress(), (LONG64)msize(p)); return p; }
static void *__cdecl hNewArray(size_t n) { void *p = realNewArray(n); if (p) count(_ReturnAddress(), (LONG64)msize(p)); return p; }
static void __cdecl hDelete(void *p) { if (p) count(_ReturnAddress(), -(LONG64)msize(p)); realDelete(p); }
static void __cdecl hDeleteArray(void *p) { if (p) count(_ReturnAddress(), -(LONG64)msize(p)); realDeleteArray(p); }
static bool attribution() { static int on = -1; if (on < 0) { const char *e = getenv("CIV5_C5W_ALLOC_ATTRIBUTION"); on = e && std::string(e) == "1"; } return on == 1; }
static void patchModule(HMODULE m) {
    BYTE *base = (BYTE *)m; IMAGE_NT_HEADERS *nt = (IMAGE_NT_HEADERS *)(base + ((IMAGE_DOS_HEADER *)base)->e_lfanew);
    IMAGE_DATA_DIRECTORY dir = nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_IMPORT];
    if (!dir.VirtualAddress) return;
    bool imports = false;
    static const char *hooked[] = {"malloc", "calloc", "realloc", "free", "_strdup", "??2@YAPEAX_K@Z", "??_U@YAPEAX_K@Z", "??3@YAXPEAX@Z", "??_V@YAXPEAX@Z"};
    void *hooks[] = {(void *)hMalloc, (void *)hCalloc, (void *)hRealloc, (void *)hFree, (void *)hStrdup, (void *)hNew, (void *)hNewArray, (void *)hDelete, (void *)hDeleteArray};
    for (IMAGE_IMPORT_DESCRIPTOR *d = (IMAGE_IMPORT_DESCRIPTOR *)(base + dir.VirtualAddress); d->Name; ++d) {
        if (_stricmp((const char *)(base + d->Name), "MSVCR90.dll") != 0 || !d->OriginalFirstThunk) continue;
        imports = true;
        IMAGE_THUNK_DATA *names = (IMAGE_THUNK_DATA *)(base + d->OriginalFirstThunk), *slots = (IMAGE_THUNK_DATA *)(base + d->FirstThunk);
        for (; names->u1.AddressOfData; ++names, ++slots) {
            if (IMAGE_SNAP_BY_ORDINAL(names->u1.Ordinal)) continue;
            const char *name = (const char *)((IMAGE_IMPORT_BY_NAME *)(base + names->u1.AddressOfData))->Name;
            for (int k = 0; k < 9; ++k) if (strcmp(name, hooked[k]) == 0) {
                DWORD old; VirtualProtect(&slots->u1.Function, sizeof(void *), PAGE_READWRITE, &old);
                slots->u1.Function = (ULONG_PTR)hooks[k]; VirtualProtect(&slots->u1.Function, sizeof(void *), old, &old);
            }
        }
    }
    if (!imports || allocCount >= 48) return;
    AllocModule &row = allocModules[allocCount]; row.lo = (ULONG_PTR)base; row.hi = row.lo + nt->OptionalHeader.SizeOfImage; row.bytes = 0;
    wchar_t path[MAX_PATH] = {0}; GetModuleFileNameW(m, path, MAX_PATH); const wchar_t *file = wcsrchr(path, L'\\');
    WideCharToMultiByte(CP_UTF8, 0, file ? file + 1 : path, -1, row.name, sizeof(row.name) - 1, NULL, NULL);
    InterlockedIncrement(&allocCount);
}
void c5wAttributeLoaded() {
    if (!attribution()) return;
    HMODULE crt = GetModuleHandleW(L"msvcr90.dll"); if (!crt) return;
    if (!realMalloc) {
        realMalloc = (void *(__cdecl *)(size_t))GetProcAddress(crt, "malloc"); realCalloc = (void *(__cdecl *)(size_t, size_t))GetProcAddress(crt, "calloc");
        realRealloc = (void *(__cdecl *)(void *, size_t))GetProcAddress(crt, "realloc"); realFree = (void (__cdecl *)(void *))GetProcAddress(crt, "free");
        realMsize = (size_t (__cdecl *)(void *))GetProcAddress(crt, "_msize"); realStrdup = (char *(__cdecl *)(const char *))GetProcAddress(crt, "_strdup");
        realNew = (void *(__cdecl *)(size_t))GetProcAddress(crt, "??2@YAPEAX_K@Z"); realNewArray = (void *(__cdecl *)(size_t))GetProcAddress(crt, "??_U@YAPEAX_K@Z");
        realDelete = (void (__cdecl *)(void *))GetProcAddress(crt, "??3@YAXPEAX@Z"); realDeleteArray = (void (__cdecl *)(void *))GetProcAddress(crt, "??_V@YAXPEAX@Z");
        require(realMalloc && realCalloc && realRealloc && realFree && realMsize && realStrdup && realNew && realNewArray && realDelete && realDeleteArray, "C5w allocation attribution: MSVCR90 exports");
    }
    HMODULE list[512]; DWORD bytes = 0;
    if (!K32EnumProcessModules(GetCurrentProcess(), list, sizeof(list), &bytes)) return;
    for (DWORD i = 0; i < bytes / sizeof(HMODULE) && i < 512; ++i) {
        bool known = false;
        for (LONG k = 0; k < allocCount; ++k) known |= allocModules[k].lo == (ULONG_PTR)list[i];
        if (!known && list[i] != crt) patchModule(list[i]);
    }
}
static J allocByModule() {
    J row = J::object(); if (!attribution()) return row;
    for (LONG i = 0; i < allocCount; ++i) row[allocModules[i].name] = std::floor((double)allocModules[i].bytes / 104857.6) / 10;
    row["other"] = std::floor((double)allocOther / 104857.6) / 10;
    return row;
}
// Approximate heap bytes of the client's owned trees (MSVC x64: map node ~ 48 + key/value, vector by capacity).
double c5wJBytes(const J &v);
static double jBytes(const J &v) { return c5wJBytes(v); }
double c5wJBytes(const J &v) {
    double b = (double)v.s.capacity() + (double)v.a.capacity() * sizeof(J);
    for (size_t i = 0; i < v.a.size(); ++i) b += c5wJBytes(v.a[i]);
    for (std::map<std::string, J>::const_iterator i = v.o.begin(); i != v.o.end(); ++i)
        b += 48 + sizeof(J) + sizeof(std::string) + i->first.capacity() + c5wJBytes(i->second);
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
// The largest members of an object ledger (MB), for the per-article growth table.
static J top(const J &v, size_t keep) {
    std::vector<std::pair<double, std::string> > rows;
    for (std::map<std::string, J>::const_iterator i = v.o.begin(); i != v.o.end(); ++i) rows.push_back(std::make_pair(jBytes(i->second), i->first));
    std::sort(rows.rbegin(), rows.rend()); J out = J::object();
    for (size_t i = 0; i < rows.size() && i < keep; ++i) out[rows[i].second] = mb(rows[i].first);
    return out;
}
// Committed bytes per process heap (HeapSummary) and the private committed bytes outside the heaps (VirtualQuery).
static J heaps() {
    struct Summary { DWORD cb; SIZE_T allocated, committed, reserved, maxReserve; };
    typedef BOOL (WINAPI *Fn)(HANDLE, DWORD, Summary *);
    static Fn summary = (Fn)GetProcAddress(GetModuleHandleW(L"kernel32.dll"), "HeapSummary");
    HANDLE list[256]; DWORD n = GetProcessHeaps(256, list); J out = J::array(); double sum = 0;
    for (DWORD i = 0; i < n && i < 256; ++i) {
        Summary s = {sizeof(s)};
        if (!summary || !summary(list[i], 0, &s) || s.committed < (8u << 20)) { if (summary) sum += (double)s.committed; continue; }
        J h = J::object(); h["index"] = (double)i; h["process_heap"] = list[i] == GetProcessHeap();
        h["committed_mb"] = mb((double)s.committed); h["allocated_mb"] = mb((double)s.allocated); out.add(h); sum += (double)s.committed;
    }
    double privateCommit = 0; MEMORY_BASIC_INFORMATION m; unsigned char *at = NULL;
    while (VirtualQuery(at, &m, sizeof(m)) == sizeof(m)) {
        if (m.State == MEM_COMMIT && m.Type == MEM_PRIVATE) privateCommit += (double)m.RegionSize;
        at = (unsigned char *)m.BaseAddress + m.RegionSize;
    }
    J row = J::object(); row["heaps"] = out; row["heaps_committed_mb"] = mb(sum); row["private_commit_mb"] = mb(privateCommit);
    row["outside_heaps_mb"] = mb(privateCommit - sum);
    return row;
}
#ifndef CIV5_TERRAIN_PREVIEW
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
        double heavy = 0;
        for (size_t i = 0; i < lua->calls.a.size(); ++i) {
            const J &c = lua->calls.a[i];
            static const char *keys[] = {"args", "results", "result"};
            for (int k = 0; k < 3; ++k) { std::map<std::string, J>::const_iterator f = c.o.find(keys[k]); if (f != c.o.end()) heavy += jBytes(f->second); }
        }
        j["calls_args_results"] = mb(heavy); j["effects_top"] = top(lua->effects, 8);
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
        row["ui_mb"] = u; row["vfs"] = ui->vfs.memoryStats();
    }
    if (report) { row["report_mb"] = mb(jBytes(*report)); row["report_top"] = top(*report, 6); }
    c5wAttributeLoaded();
    row["memory_map"] = heaps(); row["world_mb"] = c5tWorldMemory(); row["alloc_by_module_mb"] = allocByModule();
    gate(row); append(row);
    return row;
}
#endif
// The optional already-open stream lets the self-test force a real CRT write failure.
static void spillHistory(J &effects,const char *name,const std::string &path,FILE *opened=NULL) {
    static std::set<std::string> uncertain;
    require(!uncertain.count(path),"C5w spill retry refused after uncertain append "+path);
    if(!effects.has(name) || effects[name].type!=J::Array || effects[name].a.empty()) return;
    J &rows=effects[name];std::string text;
    for(size_t i=0;i<rows.a.size();++i) {rows.a[i].dumpTo(text);text+='\n';}
    J &spilled=effects["c5w_spilled"][name];
    // Keep this process/path latched across Lua reloads until write AND close commit the batch.
    uncertain.insert(path);
    FILE *f=opened?opened:fopen(path.c_str(),"ab");require(f!=NULL,"C5w spill open "+path);
    bool ok=fwrite(text.data(),1,text.size(),f)==text.size();
    ok=fclose(f)==0 && ok;require(ok,"C5w spill write "+path);
    spilled=spilled.num()+(double)rows.a.size();rows=J::array();uncertain.erase(path);
}
static void compactCalls(J &calls,size_t &cursor) {
    for (; cursor < calls.a.size(); ++cursor) {
        J &c = calls.a[cursor];
        if (!c.has("exit_sequence") || (c.has("completed") && !c["completed"].boolean()) ||
            (c.has("diagnostic") && c["diagnostic"].type != J::Null)) continue;
        J kept = J::object(); kept["exit_sequence"] = c["exit_sequence"]; kept["compacted"] = true; c = kept;
    }
}
static void compactHeapPages() {
    HANDLE list[256]; DWORD n = GetProcessHeaps(256, list);
    for (DWORD i = 0; i < n && i < 256; ++i) HeapCompact(list[i], 0);
}
void c5wCompactStartupCalls(LuaHost &lua) {
    size_t cursor=0;compactCalls(lua.calls,cursor);compactHeapPages();
}
void c5wSpillCoreEvents(LuaHost &lua) {
    spillHistory(lua.effects,"civ5core_drain_events","client/out/c5w-spill-civ5core_drain_events.jsonl");
}
void c5wMemorySelfTest() {
    J calls=parseJson("[{\"exit_sequence\":1,\"completed\":true,\"results\":[1,2]},"
        "{\"exit_sequence\":2,\"completed\":false,\"diagnostic\":\"keep failure\"},{\"api\":\"active\",\"args\":[3]}]");
    J original=calls;size_t cursor=0;compactCalls(calls,cursor);
    require(calls.a.size()==3 && calls[0].dump()=="{\"compacted\":true,\"exit_sequence\":1}" &&
        calls[1].dump()==original[1].dump() && calls[2].dump()==original[2].dump(),
        "C5w startup compaction preserves indices, failed and active records");
    calls.add(parseJson("{\"exit_sequence\":4,\"completed\":true,\"results\":[5]}"));compactCalls(calls,cursor);
    require(calls[3]["compacted"].boolean() && calls[1].dump()==original[1].dump() && calls[2].dump()==original[2].dump(),
        "C5w later call compaction preserves existing windows and processes the appended tail");
    char temp[MAX_PATH],path[MAX_PATH],failedPath[MAX_PATH];
    DWORD length=GetTempPathA(MAX_PATH,temp);
    require(length>0 && length<MAX_PATH,"C5w test temp directory");
    require(GetTempFileNameA(temp,"c5w",0,path)!=0,"C5w test spill file");
    require(GetTempFileNameA(temp,"c5w",0,failedPath)!=0,"C5w test failure file");
    const char *stream="civ5core_drain_events";
    J protectedRows=parseJson("{\"civ5core_ui_drain_callbacks\":[{\"seq\":17,\"name\":\"CL22.LeaderReplyClosed\"}],"
        "\"cl4_deferred_callbacks\":[{\"name\":\"queued\"}],\"c5j_choice_responses\":[{\"outcome\":\"ok\",\"reply\":{\"choice_commands\":[{\"request\":\"real\",\"outcome\":\"ok\"}]}}],"
        "\"cl4_callbacks\":[{\"name\":\"retained\"}],\"events\":[{\"name\":\"original\"}],"
        "\"native_event_requests\":[{\"name\":\"ExitToMainMenu\"}]}");
    J effects=protectedRows;effects[stream]=J::array();effects["c5w_spilled"][stream]=7;
    std::string expected;
    for(int i=0;i<9001;++i) {
        J row=J::object();row["seq"]=i+1;row["name"]=i==5000?"CL8.LeavingLeaderViewMode":"event";
        row["payload"]=parseJson("[\"quote\\\"/newline\\n\",1.25,true,null]");
        row.dumpTo(expected);expected+='\n';effects[stream].add(row);
        if(effects[stream].a.size()==4096 || i==9000) spillHistory(effects,stream,path);
        require(effects[stream].a.size()<4096,"C5w batch retention bound");
    }
    Bytes actual=readFile(path);
    require(std::string(actual.begin(),actual.end())==expected,"C5w multibatch bytes/order parity");
    require(effects["c5w_spilled"][stream].num()==9008 && effects[stream].a.empty(),"C5w multibatch count");
    for(auto it=protectedRows.o.begin();it!=protectedRows.o.end();++it)
        require(effects[it->first].dump()==it->second.dump(),"C5w protected history unchanged");
    spillHistory(effects,stream,path);
    require(readFile(path)==actual,"C5w empty batch writes nothing");

    J failure=protectedRows;failure[stream]=parseJson("[{\"seq\":9002}]");failure["c5w_spilled"][stream]=12;
    std::string retained=failure[stream].dump();
    writeText(failedPath,"uncertain-prefix\n");Bytes prefix=readFile(failedPath);
    FILE *readOnly=fopen(failedPath,"rb");require(readOnly!=NULL,"C5w test read-only stream");
    bool refused=false;try {spillHistory(failure,stream,failedPath,readOnly);} catch(const std::exception &) {refused=true;}
    require(refused && failure[stream].dump()==retained && failure["c5w_spilled"][stream].num()==12,
        "C5w write failure retains batch/count");
    refused=false;try {spillHistory(failure,stream,failedPath);} catch(const std::exception &) {refused=true;}
    require(refused && readFile(failedPath)==prefix && failure[stream].dump()==retained &&
        failure["c5w_spilled"][stream].num()==12,"C5w uncertain append is not retried");
    J fresh=failure;refused=false;
    try {spillHistory(fresh,stream,failedPath);} catch(const std::exception &) {refused=true;}
    require(refused && readFile(failedPath)==prefix,"C5w failed path stays refused for a new history");
    for(auto it=protectedRows.o.begin();it!=protectedRows.o.end();++it)
        require(failure[it->first].dump()==it->second.dump(),"C5w failure preserves other histories");
    require(DeleteFileA(path)!=0 && DeleteFileA(failedPath)!=0,"C5w self-test temp cleanup");
}
// C5w fix: the in-memory call ledger keeps every provider call and callback of the whole run (~2.3 KB per record,
// ~180 000 records after the T128 load) although m2Trace journals each record to disk (m2-execution.jsonl). At a turn
// boundary every completed, successful record before it is reduced to its exit_sequence: indices stay valid, the open
// records (m2_bridge looks for the last record without exit_sequence) and the failed ones stay whole, and the drivers'
// windows ("callbacks"/"listeners" since a step began) lie inside one step. Then the CRT heaps decommit free pages.
void c5wCompact(LuaHost &lua) {
    static size_t cursor = 0;
    compactCalls(lua.calls,cursor);
    // The engine's drained event/callback streams and the CL4 callback rows are append-only histories nothing in the
    // client reads back (~390 MB per AI turn at T130): they move to client/out/c5w-spill-<name>.jsonl in order.
    static const char *spill[] = {"civ5core_drain_events", "civ5core_ui_drain_callbacks", "cl4_callbacks"};
    for (int k = 0; k < 3; ++k)
        spillHistory(lua.effects,spill[k],std::string("client/out/c5w-spill-")+spill[k]+".jsonl");
    // C5x (C5w Q3): histories with readers. The readers index them by size (cl5_commands, c5j_choice_responses) and
    // read only rows added inside the current step, the first command (resume gates) and the last CL4 input; so at a
    // boundary each older row goes whole to client/out/c5x-full-<name>.jsonl and keeps only its small fields in memory.
    // c5n_resume_rows: read by the idle dry run since the previous boundary only -> spilled like the streams above.
    static const char *slim[] = {"cl5_commands", "c5j_choice_responses", "cl4_inputs", "c5n_resume_rows"};
    static const char *heavy[] = {"before_ui", "after_ui", "after_legal", "input", "provider"};
    static std::map<std::string, size_t> done;
    for (int k = 0; k < 4; ++k) {
        if (!lua.effects.has(slim[k]) || lua.effects[slim[k]].type != J::Array) continue;
        J &rows = lua.effects[slim[k]]; size_t &from = done[slim[k]];
        if (from > rows.a.size()) from = 0;  // the history was reset (cl4_inputs on a fresh framework)
        size_t end = k == 2 ? (rows.a.empty() ? 0 : rows.a.size() - 1) : rows.a.size();
        if (k == 0 && from == 0) from = 1;
        if (from >= end) continue;
        std::string text;
        for (size_t i = from; i < end; ++i) { rows.a[i].dumpTo(text); text += '\n'; }
        std::string path = std::string("client/out/c5x-full-") + slim[k] + ".jsonl";
        FILE *f = fopen(path.c_str(), "ab"); require(f != NULL, "C5x spill open " + path);
        bool ok = fwrite(text.data(), 1, text.size(), f) == text.size(); ok = fclose(f) == 0 && ok; require(ok, "C5x spill write " + path);
        J &spilled = lua.effects["c5w_spilled"][slim[k]]; spilled = spilled.num() + (double)(end - from);
        if (k == 3) { rows = J::array(); from = 0; continue; }
        for (size_t i = from; i < end; ++i) {
            J &row = rows.a[i];
            if (k == 2) { row = J::object(); row["spilled"] = true; continue; }
            for (int h = 0; h < 5; ++h) row.o.erase(heavy[h]);
            row["spilled"] = true;
        }
        from = end;
    }
    compactHeapPages();
}
J c5wMemorySummary() {
    J row = processRow(); J out = J::object();
    out["peak_private_mb"] = std::floor(peakPrivate / 1048576); out["peak_commit_mb"] = row["peak_commit_mb"];
    out["cap_mb"] = capBytes / 1048576; out["journal"] = "client/out/c5w-memory.jsonl";
    return out;
}
} // namespace c3
