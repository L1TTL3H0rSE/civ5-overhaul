"""Read native end-state coverage diagnostics from a matching copied checkpoint."""
import argparse
import json
import os
from pathlib import Path
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from host.r12_probe import WORK, cl3


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path, required=True)
    parser.add_argument('--save', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out, save = args.out.resolve(), args.save.resolve()
    cl3.require(WORK.resolve() in out.parents and WORK.resolve() in save.parents and not out.exists(), 'private copies and fresh output required')
    out.mkdir(parents=True)
    os.environ.update(cl3.ENVIRONMENT)
    mods = out/'mods.json'
    cl3.write(mods, cl3.registry(cl3.WORK/cl3.SAVE))
    with sqlite3.connect((cl3.WORK/'modded.db').as_uri()+'?mode=ro', uri=True) as db:
        events = db.execute('SELECT ID,Type FROM Events ORDER BY ID').fetchall()
        options = db.execute("SELECT ID,Type FROM GameOptions WHERE Type LIKE '%EVENT%' OR Type='GAMEOPTION_NO_LEAGUES' ORDER BY ID").fetchall()
        congress_techs = db.execute('SELECT ID,Type FROM Technologies WHERE AllowsWorldCongress=1 ORDER BY ID').fetchall()
        event_defines = db.execute("SELECT Name,Value FROM Defines WHERE Name IN ('EVENT_PROBABILITY_EACH_TURN','CITY_EVENT_PROBABILITY_EACH_TURN','EVENT_MIN_DURATION_BETWEEN')").fetchall()
    assert events and options and congress_techs, 'missing coverage registries'
    script = out/'read-state.lua'
    script.write_text('''local p=Players[0]
local units={}
for u in p:Units() do
    units[#units+1]=string.format('{"id":%d,"level":%d,"xp100":%d,"needed_xp100":%d,"promotion_ready":%s}',
        u:GetID(),u:GetLevel(),u:GetExperienceTimes100(),u:ExperienceNeeded()*100,tostring(u:IsPromotionReady()))
end
local events={}
for _,id in ipairs({'''+','.join(str(row[0]) for row in events)+'''}) do
    events[#events+1]=string.format('{"id":%d,"cooldown":%d}',id,p:GetEventCooldown(id))
end
local options={}
for _,option in ipairs({'''+','.join('{id='+str(row[0])+',name='+json.dumps(row[1])+'}' for row in options)+'''}) do
    options[#options+1]=string.format('{"id":%d,"enabled":%s}',option.id,tostring(Game.IsOption(option.name)))
end
local majors={}
for id=0,42 do
    local other=Players[id]
    if other and other:IsAlive() then
        local team=Teams[other:GetTeam()]
        local unlocked=false
        for _,tech in ipairs({'''+','.join(str(row[0]) for row in congress_techs)+'''}) do
            if team:IsHasTech(tech) then unlocked=true end
        end
        local unmet=0
        for target=0,42 do
            if target~=id and Players[target] and Players[target]:IsAlive() and not team:IsHasMet(Players[target]:GetTeam()) then unmet=unmet+1 end
        end
        majors[#majors+1]=string.format('{"player":%d,"congress_tech":%s,"unmet_living_majors":%d}',id,tostring(unlocked),unmet)
    end
end
return string.format('{"turn":%d,"era":%d,"leagues":%d,"leagues_ever":%d,"units":[%s],"events":[%s],"options":[%s],"majors":[%s]}',
    Game.GetGameTurn(),p:GetCurrentEra(),Game.GetNumActiveLeagues(),Game.GetNumLeaguesEverFounded(),table.concat(units,','),table.concat(events,','),table.concat(options,','),table.concat(majors,','))
''', encoding='ascii')
    report = dict(status='RUNNING', input=cl3.info(save), script=cl3.info(script), event_registry=events,
                  option_registry=options, congress_techs=congress_techs, event_defines=event_defines,
                  scope='read-only full-engine diagnostics; not player-visible boundary data')
    core = cl3.Core(args.bundle.resolve(), out)
    try:
        report['load'] = core.open(out/'core', save, mods)
        before = core.json('observe')
        top = core.lua.lua_gettop(core.state)
        try:
            code = core.lua.luaL_loadfile(core.state, cl3.encoded(script))
            if not code:
                code = core.lua.lua_pcall(core.state, 0, 1, 0)
            cl3.require(not code, 'native state query: '+core.text(-1))
            report['native'] = json.loads(core.text(-1))
        finally:
            core.lua.lua_settop(core.state, top)
        cl3.require(before == core.json('observe'), 'read-only query changed observation')
        cl3.require(report['native']['turn'] == before['turn'] and report['native']['units'] and report['native']['majors']
                    and len(report['native']['options']) == len(options), 'missing native diagnostics')
        cl3.require(cl3.info(save)==report['input'], 'checkpoint changed')
        report.update(status='PASS', observation_unchanged=True, input_unchanged=True)
    except Exception as error:
        report.update(status='FAIL', error=str(error))
    finally:
        core.close()
        cl3.write(out/'state.json', report)
    return 0 if report['status']=='PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
