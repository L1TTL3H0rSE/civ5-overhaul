"""Native T128-to-T129 setup, then read-only SDK path/mode/consumer regression."""
import argparse
import ctypes as c
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from host.cl4_probe.run import Input
from host.cl5_probe.interactive import Core, turn
from host.cl3_probe import run as cl3


def identity(path):
    path = Path(path)
    return dict(path=str(path), bytes=path.stat().st_size,
                sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def exercise(core, ui_source):
    cl3.signature(core.dll, 'civ5core_ui_pathfinder_updates', c.c_char_p,
                  [c.c_uint64, c.c_int, c.c_int])
    cl3.signature(core.dll, 'civ5core_ui_enable_c5p_stream', c.c_int, [c.c_uint64])
    core.execute('UI={}')
    core.checked(core.dll.civ5core_lua_install_ui(core.handle, core.state))
    core.checked(core.dll.civ5core_ui_enable_c5p_stream(core.handle))
    initial = core.json('observe')
    setup = dict(core=dict(commands=[], pending_dialogs=[]))
    if not any(unit['moves'] > 0 for unit in initial['own']['units']):
        assert initial['turn'] == 128, 'only the pinned exhausted T128 setup may advance'
        turn(core, core.out, setup)
        assert core.json('observe')['turn'] == 129
        assert all(row['kind'] not in ('move', 'move_to', 'group_move_to') for row in setup['core']['commands'])
    cl3.write(core.out/'setup.json', setup)
    before = core.json('observe')
    cl3.write(core.out/'observation-before.json', before)
    legal = core.json('legal_commands')
    moves = [row for row in legal['commands'] if row['type'] == 'move']
    assert moves, 'loaded checkpoint must offer an actual adjacent move'
    positive = None
    for move in moves:
        core.checked(core.dll.civ5core_ui_select_unit(core.handle, legal['player'], move['unit']))
        cached = core.execute('local u=UI.GetHeadSelectedUnit();return u:GetActivePath()', 1)
        rows = core.json('ui_pathfinder_updates', move['x'], move['y'])
        assert core.execute('local u=UI.GetHeadSelectedUnit();return u:GetActivePath()', 1) == cached
        if rows:
            unit = core.execute('local u=UI.GetHeadSelectedUnit();return {x=u:GetX(),y=u:GetY(),id=u:GetID()}', 1)[0]
            assert len(rows) == 2 and rows[0]['x'] == unit['x'] and rows[0]['y'] == unit['y']
            assert rows[1]['x'] == move['x'] and rows[1]['y'] == move['y']
            assert all(set(row) == {'x', 'y', 'turn'} and all(isinstance(v, int) for v in row.values()) for row in rows)
            positive = dict(move=move, rows=rows, unit=unit, cached_mission_path=cached)
            break
    assert positive, 'no real SDK direct preview for any offered adjacent move'
    cl3.write(core.out/'positive-path.json', positive)
    assert core.json('ui_pathfinder_updates', -1, -1) == []
    bounds = core.execute('local w,h=Map.GetGridSize();return {w=w,h=h}', 1)[0]
    assert core.json('ui_pathfinder_updates', int(bounds['w']), int(bounds['h'])) == []
    hidden = core.execute('local t=Players[Game.GetActivePlayer()]:GetTeam();for i=0,Map.GetNumPlots()-1 do local p=Map.GetPlotByIndex(i);if not p:IsVisible(t,false) then return {p:GetX(),p:GetY()} end end', 1)[0]
    assert hidden and core.json('ui_pathfinder_updates', int(hidden[0]), int(hidden[1])) == []
    far = core.execute('local u=UI.GetHeadSelectedUnit();local t=u:GetTeam();for i=0,Map.GetNumPlots()-1 do local p=Map.GetPlotByIndex(i);if p:IsVisible(t,false) and Map.PlotDistance(u:GetX(),u:GetY(),p:GetX(),p:GetY())>1 then return {p:GetX(),p:GetY()} end end', 1)[0]
    assert far and core.json('ui_pathfinder_updates', int(far[0]), int(far[1])) == []

    # A state snapshot must not invoke the imperative same-mode toggle.
    snapshot = Input(c.sizeof(Input), 3, 0, 0, 0, 0, 0, 0, 0, 0)
    core.execute('UI.SetInterfaceMode(1)', 0)
    core.checked(core.dll.civ5core_ui_set_input(core.handle, c.byref(snapshot)))
    assert core.json('ui_read')['interface_mode'] == 3
    # Each pull is capped at 4096; setup can leave several batches of callbacks.
    while core.json('ui_drain_callbacks'):
        pass
    for alt, shift, ctrl in ((0, 0, 0), (1, 0, 0), (0, 1, 1)):
        snapshot.alt, snapshot.shift, snapshot.ctrl = alt, shift, ctrl
        core.checked(core.dll.civ5core_ui_set_input(core.handle, c.byref(snapshot)))
        assert core.json('ui_read')['interface_mode'] == 3
    def callbacks():
        result = []
        while True:
            rows = core.json('ui_drain_callbacks')
            if not rows:
                return result
            result.extend(rows)
    replay = callbacks()
    assert not any(row['name'] == 'CL19.InterfaceModeChanged' for row in replay)
    core.execute('UI.SetInterfaceMode(3)', 0)
    assert core.json('ui_read')['interface_mode'] == 1
    explicit = callbacks()
    assert any(row['name'] == 'CL19.InterfaceModeChanged' for row in explicit)

    # Execute the unchanged original callback consumers on the loaded native Lua.
    consumers = [ui_source/'(1) Community Patch/Core Files/Overrides/PathHelpManager.lua',
                 ui_source/'(1) Community Patch/Core Files/New Lua/Destination.lua',
                 ui_source/'(2) Vox Populi/Core Files/Overrides/WorldView.lua']
    core.execute('''PathfinderConsumers={labels={},positions={},highlights=0,resets=0}
        include=function() end
        Events=setmetatable({}, {__index=function(t,k) local handlers={} local e={}
          e.Add=function(f) handlers[#handlers+1]=f end
          e.Remove=function(f) for i=#handlers,1,-1 do if handlers[i]==f then table.remove(handlers,i) end end end
          setmetatable(e,{__call=function(_,...) for _,f in ipairs(handlers) do f(...) end end}) rawset(t,k,e) return e end})
        local log=PathfinderConsumers
        Events.SerialEventHexHighlight.Add(function() log.highlights=log.highlights+1 end)
        CPK={Misc={CustomModOptionEnabled=function(name) return Game.IsCustomModOption(name) end}}
        GameInfo={Buildings=function() return function() end end}
        GameDefines={MOVE_DENOMINATOR=60}
        Controls={Container={SetHide=function(_,hidden) log.hidden=hidden end}}
        InstanceManager={new=function() return {
          ResetInstances=function() log.resets=log.resets+1 end,
          GetInstance=function() return {
            TurnLabel={SetText=function(_,v) log.labels[#log.labels+1]=tostring(v) end},
            RemainingMoves={SetText=function() end,LocalizeAndSetText=function() end},
            Anchor={SetWorldPositionVal=function(_,x,y,z) log.positions[#log.positions+1]={x,y,z} end}}
          end} end}
        GridToWorld=function(x,y) return x,y,0 end
        Vector4=function(...) return {...} end
        ToHexFromGrid=function(p) return p end''')
    for path in consumers[:2]:
        core.execute(path.read_text(encoding='utf-8-sig'))
    # Only the original non-waypoint callback and its connected display function;
    # unrelated WorldView input handlers need the full client and are tested live.
    world = consumers[2].read_text(encoding='utf-8-sig')
    display = world[world.index('function UpdatePathFromSelectedUnitToMouse()'):world.index('function UpdatePathFromWaypointToMouse()')]
    handler_start = world.index('function OnUIPathFinderUpdate()')
    handler_end = world.index('Events.UIPathFinderUpdate.Add( OnUIPathFinderUpdate );', handler_start)+len('Events.UIPathFinderUpdate.Add( OnUIPathFinderUpdate );')
    core.execute('local rButtonDown=false;local UIManager={GetShift=function() return false end};'+display+world[handler_start:handler_end])
    snapshot.alt = snapshot.shift = snapshot.ctrl = 0
    core.checked(core.dll.civ5core_ui_set_input(core.handle, c.byref(snapshot)))
    rows = positive['rows']
    # Serialization transports actual native integers; the production client owns event scheduling.
    encoded = '{'+','.join('{x=%d,y=%d,turn=%d}' % (r['x'], r['y'], r['turn']) for r in rows)+'}'
    core.execute('Events.UIPathFinderUpdate('+encoded+');Events.UIPathFinderUpdate({})')
    consumer = core.execute('return PathfinderConsumers', 1)[0]
    assert len(consumer['labels']) == len(rows) and len(consumer['positions']) == len(rows) and consumer['resets'] == 2 and consumer['hidden'] is False
    core.checked(core.dll.civ5core_ui_select_unit(core.handle, -1, -1))
    assert core.json('ui_pathfinder_updates', positive['move']['x'], positive['move']['y']) == []
    assert core.dll.civ5core_ui_pathfinder_updates(0, 0, 0) is None
    assert core.dll.civ5core_last_error()
    after = core.json('observe')
    cl3.write(core.out/'observation-after.json', after)
    assert before == after, 'preview or input replay changed gameplay observation'
    return dict(status='PASS', positive=positive, hidden=hidden, unsupported_visible=far,
                setup=identity(core.out/'setup.json'), measured_turn=before['turn'],
                no_selection='[]', invalid_handle='NULL with last_error', observation_equal=True,
                observation_before=identity(core.out/'observation-before.json'),
                observation_after=identity(core.out/'observation-after.json'),
                cached_mission_path_unchanged=True, snapshot_replay_kept_mode=3,
                explicit_same_mode_toggled_to=1, replay_callbacks=replay,
                explicit_callbacks=explicit, consumers=[identity(p) for p in consumers], consumer_result=consumer)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('bundle', 'inputs', 'save', 'mods', 'ui-source', 'out'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    assert not args.out.exists()
    args.out.mkdir(parents=True)
    os.environ.update(cl3.ENVIRONMENT)
    cl3.WORK = args.inputs.resolve()
    report = dict(status='RUNNING', bundle=identity(args.bundle/'SHA256SUMS'),
                  save=identity(args.save), mods=identity(args.mods), source=identity(__file__))
    core = Core(args.bundle.resolve(), args.out.resolve())
    try:
        report['load'] = core.open(args.out.resolve()/'core', args.save.resolve(), args.mods.resolve())
        report['regression'] = exercise(core, args.ui_source.resolve())
        report['status'] = 'PASS'
    except BaseException as error:
        report.update(status='FAIL', error=str(error))
        raise
    finally:
        core.close()
        (args.out.resolve()/'report.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(dict(status=report['status'], out=str(args.out))))


if __name__ == '__main__':
    main()
