"""Copy verified owner inputs and inventory the selected mod sources, without downloads."""
import argparse
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from host.cl2_probe.run import SAVES
from host.cl2_probe.run_host import info

WORK = ROOT/'host/work/cl4'


def copy(source, target):
    before = info(source)
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        shutil.copy2(source, target)
    after = info(target)
    if before != info(source) or before['sha256'] != after['sha256']:
        raise ValueError('copy/source hash mismatch; existing copies are never overwritten: '+str(target))
    return dict(source=before, copy=after)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT.with_name('civ5-cl3')/'host/work/cl3')
    parser.add_argument('--mods', type=Path, default=Path.home()/"Documents/My Games/Sid Meier's Civilization 5/MODS")
    args = parser.parse_args()
    rows = []
    for name in [*[name for name, _ in SAVES], 'modded.db', 'localization.db']:
        rows.append(copy(args.source/name, WORK/name))
        copy(args.source/name, ROOT/'host/work/cl3'/name)  # Inputs for the unchanged regression callers.
    if [r['copy']['sha256'] for r in rows[:2]] != [sha for _, sha in SAVES]:
        raise ValueError('owner save SHA256 mismatch')
    profile = json.loads((ROOT/'client/spec/m2-source-profile.json').read_text())
    paths, vpui, probe_sources = {}, [], []
    for mod in profile['mods']:
        directory = args.mods/Path(mod['directory']).name
        if not directory.is_dir():
            raise ValueError('declared owner mod missing: '+str(directory))
        for path in sorted(directory.rglob('*')):
            if not path.is_file() or path.suffix.lower() not in ('.lua', '.xml'):
                continue
            paths.setdefault(path.stem.lower(), []).append(str(path))
            if path.stem.startswith('VPUI') or path.name in ('UnitPanel.lua', 'EUI_core_library.lua'):
                row = copy(path, WORK/'ui'/path.relative_to(args.mods))
                target = vpui if path.stem.startswith('VPUI') else probe_sources
                target.append(dict(source=row['source']['path'], copy=row['copy']['path'],
                                   sha256=row['source']['sha256'], bytes=row['source']['bytes']))
    inventory = dict(vpui_sources=vpui, probe_sources=probe_sources, context_paths=paths, loader_candidates=paths.get('vpui_loader', []))
    (WORK/'ui-inventory.json').write_text(json.dumps(inventory, indent=2)+'\n', encoding='utf-8')
    (WORK/'probe-inputs.json').write_text(json.dumps(rows, indent=2)+'\n', encoding='utf-8')
    print('PASS: preserved owner inputs; VPUI files', len(vpui), '; loader candidates', inventory['loader_candidates'])


if __name__ == '__main__':
    main()
