"""Build the prepared R8 source probe from the frozen commit-0 object profile."""
import concurrent.futures,hashlib,json,os,shutil,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).absolute().parents[2]
W=ROOT/'host/work/r8'
selection = '--selection' in sys.argv
raw_only = '--raw-only' in sys.argv
sys.argv = [a for a in sys.argv if a not in ('--selection', '--raw-only')]
label=sys.argv[1] if len(sys.argv)>1 else 'r8-probe'
base=ROOT/'host/out/x64-43';out=ROOT/'host/out'/label
vp=W/label/'vp';vp.parent.mkdir();shutil.copytree(W/'vp43',vp)
patch=ROOT/'host/vp_r8_diagnostic.patch'
assert subprocess.run(['git','ls-files','--error-unmatch',str(patch)],cwd=ROOT,capture_output=True).returncode==0
if not raw_only:
    subprocess.run(['git','apply','--whitespace=nowarn',str(patch)],cwd=vp,check=True)
for candidate in sys.argv[2:]:
    path=ROOT/candidate
    assert subprocess.run(['git','ls-files','--error-unmatch',str(path)],cwd=ROOT,capture_output=True).returncode==0
    subprocess.run(['git','apply','--whitespace=nowarn',str(path)],cwd=vp,check=True)
shutil.copytree(base,out)
meta=json.loads((base/'build.json').read_text())
oldvp=meta['vp'];newvp=str(vp.resolve())
meta['completed']=False
(out/'build.json').write_text(json.dumps(meta,indent=2)+'\n')
source=(ROOT/'host/host.cpp').read_text()
anchor='    ctx->GetGame()->Write(s);\n    r.game = s.take();'
assert source.count(anchor)==1
source=source.replace(anchor,r'''
    typedef void (*R8Trace)(const char*, const FDataStream*);
    R8Trace traceR8 = NULL;
    if (getenv("CIV5_R8_TRACE") && ctx->GetGame()->GetGameTurn() >= atoi(getenv("CIV5_R8_TRACE"))) {
        traceR8 = (R8Trace)GetProcAddress(GetModuleHandleA("CvGameCore_Expansion2.dll"), "Civ5R8Trace");
        if (!traceR8) { fail("R8 source trace export absent"); return r; }
        std::string prefix = std::string(g.arg("out")) + "\\r8_" + name;
        traceR8(prefix.c_str(), &s);
        if (!s.dump) s.dump = fopen((std::string(g.arg("out"))+"\\state_"+name+".bin").c_str(),"wb");
        if (!s.dump) { fail("R8 raw state dump open failed"); return r; }
    }
    ctx->GetGame()->Write(s);
    r.game = s.take();''')
source=source.replace('    r.support = s.take();','    r.support = s.take();\n    if (traceR8) traceR8(NULL, NULL);')
if raw_only:
    source=source.replace('        traceR8 = (R8Trace)GetProcAddress(GetModuleHandleA("CvGameCore_Expansion2.dll"), "Civ5R8Trace");', '')
    source=source.replace('        if (!traceR8) { fail("R8 source trace export absent"); return r; }', '')
    source=source.replace('        traceR8(prefix.c_str(), &s);', '')
anchor='if (stateHashEvery == 1 || game->GetGameTurn() % stateHashEvery == 0 || !strcmp(name, "initial") || !strcmp(name, "final"))'
assert source.count(anchor)==1
source=source.replace(anchor,anchor[:-1]+' || (getenv("CIV5_R8_TRACE") && game->GetGameTurn() >= atoi(getenv("CIV5_R8_TRACE"))))')
anchor='    if (!snapshot(ctx, name.c_str())) { err = "R4 checkpoint write failed"; return false; }'
assert source.count(anchor)==1
source=source.replace(anchor,anchor+r'''
    if (getenv("CIV5_R8_TRACE") && turn == 100 && !strcmp(g.arg("mode"), "new")) {
        std::string checkpoint = std::string(g.arg("out")) + "\\midpoint.c5rt";
        std::string commands = std::string(g.arg("out")) + "\\commands_turn100.jsonl";
        if (!CopyFileA((g_logDir+"\\commands.jsonl").c_str(), commands.c_str(), TRUE)) {
            err = "R8 cannot freeze midpoint command journal"; return false;
        }
        stateHash(ctx, "save_boundary_100");
        if (!SetEnvironmentVariableA("CIV5_R8_JOURNAL",commands.c_str())) { err="R8 journal path setup failed"; return false; }
        bool saved = writeRuntimeSave(ctx, checkpoint.c_str(), err, turn);
        if (!SetEnvironmentVariableA("CIV5_R8_JOURNAL",NULL)) { err="R8 journal path cleanup failed"; return false; }
        if (!saved) return false;
        stateHash(ctx, "saved_100");
    }''')
if selection:
    source=source.replace('RuntimeSaveHistory captureRuntimeSaveHistory() {', 'static void r8CaptureSelection(RuntimeSaveHistory&);\nstatic void r8RestoreSelection(const RuntimeSaveHistory&);\nRuntimeSaveHistory captureRuntimeSaveHistory() {')
    source=source.replace('history.combat = g.combatEvents; history.cityDamage = g.cityDamageEvents;', 'history.combat = g.combatEvents; history.cityDamage = g.cityDamageEvents; r8CaptureSelection(history);')
    source=source.replace('g.combatEvents = history.combat; g.cityDamageEvents = history.cityDamage;', 'g.combatEvents = history.combat; g.cityDamageEvents = history.cityDamage; r8RestoreSelection(history);')
    source=source.replace('struct Engine : EngineStubs {', '''static UserInterface* r8UI = NULL;
static void r8CaptureSelection(RuntimeSaveHistory& h) {
    if (!r8UI) throw std::runtime_error("R8 UI not bound");
    h.selectedPlayer=r8UI->selectedPlayer; h.selectedUnit=r8UI->selectedUnit;
}
static void r8RestoreSelection(const RuntimeSaveHistory& h) {
    if (!r8UI) throw std::runtime_error("R8 UI not bound");
    r8UI->selectedPlayer=h.selectedPlayer; r8UI->selectedUnit=h.selectedUnit;
}
struct Engine : EngineStubs {''')
    assert source.count('    Engine engine;') == 1
    source=source.replace('    Engine engine;', '    Engine engine; r8UI = &engine.ui;')
    history=(ROOT/'host/save_history.h').read_text()
    history=history.replace('struct RuntimeSaveHistory {', 'struct RuntimeSaveHistory {\n    int selectedPlayer, selectedUnit;\n    RuntimeSaveHistory() : selectedPlayer(-1), selectedUnit(-1) {}')
    history=history.replace('void validate(int saveTurn) const {', '''void validate(int saveTurn) const {
        if (!((selectedPlayer == -1 && selectedUnit == -1) || (selectedPlayer >= 0 && selectedPlayer < 64 && selectedUnit >= 0)))
            throw std::runtime_error("invalid R8 UI selection");''')
    (W/label/'save_history.h').write_text(history)
host=W/label/'host.cpp';host.write_text(source)
save=W/label/'save.cpp';save.write_bytes((ROOT/'host/save.cpp').read_bytes())
save_header=(ROOT/'host/save_v1.h').read_text()
anchor='DWORD n = GetFullPathNameA((g_logDir + "\\\\commands.jsonl").c_str(), MAX_PATH, commands, NULL);'
assert save_header.count(anchor)==1
save_header=save_header.replace(anchor,'const char* midpointJournal = getenv("CIV5_R8_JOURNAL");\n        DWORD n = GetFullPathNameA(midpointJournal ? midpointJournal : (g_logDir + "\\\\commands.jsonl").c_str(), MAX_PATH, commands, NULL);')
if any('native_candidate' in p or 'native_complete_candidate' in p for p in sys.argv[2:]):
    guard='''struct R8NativeGuard {
    typedef void (*SetMode)(bool); SetMode mode;
    R8NativeGuard() { mode=(SetMode)GetProcAddress(GetModuleHandleA("CvGameCore_Expansion2.dll"),"Civ5R8NativeSave"); if (!mode) throw std::runtime_error("R8 native save export absent"); mode(true); }
    ~R8NativeGuard() { mode(false); }
};
'''
    save_header=guard+save_header
    for anchor in ['bool writeRuntimeSave(ICvGameContext1* ctx, const char* path, std::string& error, int completedAITurn) {', 'static bool loadRuntimeSave(ICvGameContext1* ctx, const std::vector<unsigned char>& bytes, std::string& error) {']:
        assert save_header.count(anchor)==1
        save_header=save_header.replace(anchor,anchor+'\n    R8NativeGuard nativeGuard;')
if selection:
    save_header=save_header.replace('host-events-v1', 'host-events-r8-selection')
    save_header=save_header.replace('        if (historyBytes.size() + 4 >', '        saveU32(historyBytes, (unsigned)history.selectedPlayer);\n        saveU32(historyBytes, (unsigned)history.selectedUnit);\n        if (historyBytes.size() + 4 >')
    save_header=save_header.replace('size > (16u << 20) + 8', 'size > (16u << 20) + 16')
    save_header=save_header.replace('        if (!events.ok || events.o != rawSize - 4)', '        header.history.selectedPlayer = (int)events.u32();\n        header.history.selectedUnit = (int)events.u32();\n        if (!events.ok || events.o != rawSize - 4)')
(W/label/'save_v1.h').write_text(save_header)
tc=Path(r'C:\Dev\_Personal\_Mods\civ5\toolchain')
env=dict(os.environ,INCLUDE=str(tc/'sdk7.0/Program Files/Microsoft SDKs/Windows/v7.0/Include')+';'+str(tc/'sdk7.0/Program Files/Microsoft Visual Studio 9.0/Vc7/include'))
commands=[]
def call(name,args):
    p=subprocess.run(args,env=env,capture_output=True)
    (out/(name+'.log')).write_bytes(p.stdout+p.stderr)
    commands.append(dict(name=name,argv=list(map(str,args)),exit=p.returncode))
    if p.returncode:raise RuntimeError(name+' failed: '+(p.stdout+p.stderr).decode(errors='replace')[-3500:])
    print(name,'PASS',flush=True)
def rewrite(s):return s.replace(str(base),str(out)).replace(oldvp,newvp)
changed=['CvGameCoreDLL','CvGame','CvMap','CvPlot','CvTeam','CvPlayer','CvTreasury','CvCity','CvDangerPlots','CvTacticalAI','CvTradeClasses','CvUnit','CvRandom','CvCityConnections','CvCityCitizens','CvCityStrategyAI','CvEconomicAI','CvMilitaryAI','CvMinorCivAI','CvEspionageClasses','CvWonderProductionAI','CvCultureClasses','CvCitySpecializationAI','CvUnitClasses','CvHomelandAI','CvBuilderTaskingAI','CvTraitClasses']
try:
    recipe=next(c['argv'] for c in meta['commands'] if c['name']=='vp-_precompile')
    call('vp-_precompile',[rewrite(a) for a in recipe])
    def compile_one(stem):
        name='vp-'+stem
        recipe=next(c['argv'] for c in meta['commands'] if c['name']==name)
        call(name,[rewrite(a) for a in recipe])
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:list(pool.map(compile_one,changed))
    recipe=next(c['argv'] for c in meta['commands'] if c['name']=='host')
    call('host',[str(host) if a.endswith('host\\host.cpp') else rewrite(a) for a in recipe])
    recipe=next(c['argv'] for c in meta['commands'] if c['name']=='save')
    call('save',[str(save) if a.endswith('host\\save.cpp') else rewrite(a) for a in recipe])
    for stem in ('CvGameCore_Expansion2','civ5host64'):
        rsp=out/(stem+'.rsp');rsp.write_text(rewrite((base/(stem+'.rsp')).read_text()))
        call(stem+'-link-final',[str(tc/'llvm19/bin/lld-link.exe'),'@'+str(rsp),str(out/(stem+'-abort.obj'))])
    meta.update(vp=newvp,completed=True,raw_only=raw_only,diagnostic_patch_sha256=None if raw_only else hashlib.sha256(patch.read_bytes()).hexdigest(),diagnostic_commands=commands,
        host_source=dict(path=str(host),sha256=hashlib.sha256(host.read_bytes()).hexdigest()),
        save_sources=[dict(path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in (save,W/label/'save_v1.h')])
finally:
    (out/'r8-build.json').write_text(json.dumps(dict(completed=meta['completed'],commands=commands,source=str(vp),host=str(host)),indent=2)+'\n')
(out/'build.json').write_text(json.dumps(meta,indent=2)+'\n')
