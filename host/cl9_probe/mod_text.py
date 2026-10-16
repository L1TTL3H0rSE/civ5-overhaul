"""One attached client root reads the repaired dictionary and native formatter."""
import argparse
import ctypes as c
import json
import sqlite3
from common import WORK, BUNDLE, cl3, configure, memory_gate
from host.cl5_probe.interactive import Core
from stand.save_registry import registry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name', default='mod-text-01')
    args = parser.parse_args()
    configure()
    out = WORK/args.name
    memory_gate.disk_wait('CL9 mod text probe', WORK/'disk-gates.jsonl')
    out.mkdir()
    save = WORK/'inputs'/cl3.SAVE
    before = cl3.info(save)
    mods = out/'mods.json'; cl3.write(mods, registry(save))
    report = dict(status='RUNNING', input=before, cases=[])
    core = Core(BUNDLE, out)
    cl3.signature(core.dll, 'civ5core_lua_install_locale', c.c_int, [c.c_uint64, c.c_void_p])
    try:
        for name, source in [('pinned', WORK/'inputs'), ('repaired', WORK/'snapshot-04')]:
            cl3.WORK = source
            loaded = core.open(out/name, save, mods)
            core.checked(core.dll.civ5core_lua_install_locale(core.handle, core.state))
            native = core.execute('return Locale.ConvertTextKey("TXT_KEY_IGE_IGE"), Game.GetGameTurn()',2)
            with sqlite3.connect((source/'localization.db').as_uri()+'?mode=ro',uri=True) as db:
                dictionary = dict(db.execute('SELECT Tag,Text FROM Language_en_US'))
            expected = dictionary.get('TXT_KEY_IGE_IGE', 'TXT_KEY_IGE_IGE')
            assert native == [expected,128]
            assert (expected == 'TXT_KEY_IGE_IGE') == (name == 'pinned')
            report['cases'].append(dict(name=name, loaded=loaded, native=native,
                client_dictionary=expected, equal=True, snapshot=cl3.info(source/'localization.db')))
            core.close()
        report['input_after'] = cl3.info(save)
        assert before == report['input_after']
        report['binaries'] = [cl3.info(BUNDLE/n) for n in ('civ5core64.dll','civ5host64.exe','CvGameCore_Expansion2.dll','r1_lua.dll')]
        report['status'] = 'PASS'
    finally:
        core.close()
        if report['status'] == 'RUNNING': report['status'] = 'FAIL'
        cl3.write(out/'run.json', report)
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
