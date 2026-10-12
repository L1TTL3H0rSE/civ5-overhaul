"""Real owner T128/T129 date reads, including the unchanged TopPanel date block."""
import argparse
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from host.cl3_probe import run as cl3
from host.cl5_probe.interactive import Core, turn


def dates(core, source):
    text = source.read_text(encoding='utf-8-sig')
    begin = text.index('local date = Game.GetTurnString()')
    end = text.index('Controls.CurrentDate:SetText( date )', begin) + len('Controls.CurrentDate:SetText( date )')
    block = text[begin:end]
    # A recording text sink checks the actual source block; this is not a HUD acceptance test.
    got = core.execute('local captured; local Controls={CurrentDate={SetText=function(_,v) captured=v end}}; '
        'local gk_mode=true; local g_activePlayer=Players[Game.GetActivePlayer()]; '+block+
        '; return {turn=Game.GetGameTurn(),year=Game.GetGameTurnYear(),date=Game.GetTurnString(),top_panel=captured,'
        'initial=Game.GetDateString(0)}', 1)[0]
    assert got['date'] == got['top_panel']
    assert got['initial'] == '4000 BC'
    assert got['date'] == {128: '800 BC', 129: '775 BC'}[int(got['turn'])]
    return got


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--bundle', type=Path, default=ROOT/'host/out/cl6')
    args = parser.parse_args(); out = args.out.resolve()
    assert (ROOT/'host/work/cl6').resolve() in out.parents and not out.exists()
    out.mkdir()
    os.environ.update(cl3.ENVIRONMENT, CIV5_CL6_ROOT='D:/civ5-cl6-20261011', CIV5_CL4_DISK_GATE_LOG=str(out/'disk-gates.jsonl'))
    save = (cl3.WORK/cl3.SAVE).resolve(); mods = out/'mods.json'
    source = Path.home()/"Documents/My Games/Sid Meier's Civilization 5/MODS/(3a) VP - EUI Compatibility Files/ImprovedTopPanel/TopPanel.lua"
    cl3.write(mods, cl3.registry(save))
    report = dict(status='RUNNING', input=cl3.info(save), source=cl3.info(source), core=dict(commands=[], pending_dialogs=[]))
    cl3.write(out/'run.json', report)
    core = Core(args.bundle.resolve(), out)
    try:
        report['load'] = core.open(out/'core', save, mods)
        report['t128'] = dates(core, source)
        cl3.write(out/'run.json', report)
        turn(core, out, report)
        report['t129'] = dates(core, source)
        report['status'] = 'PASS'
    except Exception as error:
        report.update(status='FAIL', error=str(error))
        raise
    finally:
        core.close()
        report['input_unchanged'] = cl3.info(save) == report['input']
        cl3.write(out/'run.json', report)
    print(report['status'], report['t128'], report['t129'], flush=True)


if __name__ == '__main__':
    main()
