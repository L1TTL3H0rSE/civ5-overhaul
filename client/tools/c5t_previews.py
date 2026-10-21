"""C5t previews (1917x1060) of one run's M4/save/banner frames into host/work/astra/20261020-c5t/NAME (E:).

python client/tools/c5t_previews.py RUN_OUT_DIR NAME [GLOB ...] -> client/out/c5t-frames-NAME.json (phase, source, preview).
"""
from pathlib import Path
import sys

from PIL import Image

from c4b_profile import OUT, REPO, identity
from sv_gate import disk_gate
from sv_storage import write


def main():
    out, name = Path(sys.argv[1]), sys.argv[2]
    patterns = sys.argv[3:] or ['m3-frame-*.png', 'm4-frame-*.png', 'm2-frame-*.png', 'c5t-map-*.png']
    target = REPO / 'host/work/astra' / ('20261021-c5x' if REPO.name == 'civ5-c5x' else '20261020-c5w' if REPO.name == 'civ5-c5w' else '20261020-c5v' if REPO.name == 'civ5-c5v' else '20261020-c5u' if REPO.name == 'civ5-c5u' else '20261020-c5t') / name
    assert target.parent.parent.resolve().drive.upper() == 'E:', 'previews belong on E:'
    target.mkdir(parents=True, exist_ok=True)
    rows = []
    for pattern in patterns:
        for source in sorted(out.glob(pattern)):
            preview = target / source.name.replace('-frame-', '-preview-', 1).replace('c5t-map-', 'c5t-map-preview-', 1)
            disk_gate('C5t preview')
            with Image.open(source) as frame:
                assert frame.size == (3834, 2120), 'P2 source required: ' + str(source)
                frame.resize((1917, 1060), Image.Resampling.LANCZOS).save(preview)
            rows.append(dict(phase=source.stem.split('-frame-', 1)[-1], source=identity(source), preview=identity(preview)))
    write(OUT / ('c5t-frames-' + name + '.json'), rows)
    print(len(rows), 'previews in', target)


if __name__ == '__main__':
    main()
