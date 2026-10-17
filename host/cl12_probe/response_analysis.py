"""Read-only diagnosis of completed client response attempts, including nested UI failures."""
from pathlib import Path
from common import ROOT, WORK, cl3, configure


def main():
    configure();rows=[]
    for name in ('cl12-native-05','cl12-native-06-fhd'):
        receipt=cl3.read(WORK/(name+'-native.json'));out=Path(receipt['out'])
        source=out/'m3-ui-run.json';run=cl3.read(source)
        attempts=[]
        for attempt in run['attempts']:
            row={k:attempt[k] for k in ('context','control','physical_click','rect','status','reason','step') if k in attempt}
            row['callbacks']=attempt['callbacks']
            row['commands']=[{k:command.get(k) for k in ('request','outcome','transport')}
                for command in attempt['commands']]
            attempts.append(row)
        rows.append(dict(name=name,source=cl3.info(source),attempts=attempts,
            last_control_query=run['last_control_query'],
            response_refusals=[{k:row.get(k) for k in ('error','outcome','request','transport','reply')}
                for row in (run['response_refusals'] or [])],
            frames=[cl3.info(p) for p in sorted(out.glob('m3-frame-T128-leader-*.png'))],
            ai_progress_failure_count=len(run['ai_update_failures'])))
    lua=Path("C:/Users/Maks/Documents/My Games/Sid Meier's Civilization 5/MODS/(3a) VP - EUI Compatibility Files/LUA/NotificationPanel.lua")
    lines=lua.read_text(encoding='utf-8-sig').splitlines()
    assert 'UI.HasMadeProposal' in lines[1590]
    report=dict(status='DIAGNOSED; corrected native rerun NOT RUN',runs=rows,
        source=dict(notification=cl3.info(lua),line=1591,text=lines[1590],
            guard=cl3.info(ROOT/'host/core/lua_bridge_deals.cpp')),
        conclusion='Final FHD Back is hit and invokes the original handler; the response is refused after nested LeaderHeadRoot/NotificationPanel reentry. It is not a missed-coordinate diagnosis.',
        source_correlation='The last completed NotificationPanel text update precedes its line-1591 UI.HasMadeProposal call. cl10Proposal excludes active responses and marks a caught refusal invalid. This source/trace diagnosis is not a corrected-run result.',
        provisional_limit='The provisional P2 answer committed despite nested show/event callback failures. Its 1/2 command count is not completion of every original Back side callback.',
        scope='No guard relaxed. Current probes execute original answer bodies through a minimal UI harness; they do not reproduce the unchanged client nested show/hide chain.',
        visual_review='Directly inspected provisional leader-2 and final FHD leader-1 PNGs: panel/button backgrounds are drawn, text is absent; this precedes the separately qualified private font-profile remedy.')
    target=WORK/'client-response-analysis.json';assert not target.exists();cl3.write(target,report)
    print(report['status'])


if __name__=='__main__':main()
