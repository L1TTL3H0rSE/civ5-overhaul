"""Hash-preserving P2 previews of reached C5g checkpoints; no invented frames."""
import argparse
from io import BytesIO
import json
from pathlib import Path

from PIL import Image

from c4b_profile import OUT, REPO, identity, write
from sv_gate import disk_gate
from c5g_check import STORAGE, TASK


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directories', nargs='+', type=Path)
    args = parser.parse_args()
    target = REPO / 'host/work/astra' / (STORAGE.name[-8:] + '-' + TASK)
    assert target.resolve().is_relative_to(STORAGE)
    target.mkdir(parents=True, exist_ok=True)
    rows = []
    for directory in args.directories:
        assert directory.resolve().is_relative_to(STORAGE)
        label = directory.parents[1].name if directory.name == 'out' else directory.name  # C5q: run dirs end in client/out
        render = json.loads((directory / 'm2-render.json').read_text())
        frames = {'T128-HUD': render['frames'][-1]}
        if (directory / 'm3-ui-run.json').exists():
            frames.update(json.loads((directory / 'm3-ui-run.json').read_text()).get('frames', {}))
        for phase, frame in frames.items():
            assert phase.replace('-', '').isalnum()
            source = directory / Path(frame['path']).name
            before = identity(source)
            assert before['sha256'] == frame['sha256']
            destination = target / (label + '-' + phase + '-1917x1060.png')
            with Image.open(source) as full:
                assert full.size == (3834, 2120)
                encoded = BytesIO()
                full.resize((1917, 1060), Image.Resampling.LANCZOS).save(encoded, format='PNG')
                data = encoded.getvalue()
            disk_gate('C5g preview ' + phase)
            if destination.exists():
                assert destination.read_bytes() == data, 'preserve earlier preview'
            else:
                destination.write_bytes(data)
            assert identity(source) == before
            with Image.open(destination) as preview:
                assert preview.size == (1917, 1060)
                preview.verify()
            rows.append(dict(checkpoint=label, phase=phase, source=before, preview=identity(destination),
                physical=[3834,2120], preview_size=[1917,1060]))
    write(OUT / (TASK + '-frames-' + label + '.json'), rows)
    print('Verified', len(rows), 'frame/preview identities; visual inspection is separate')


if __name__ == '__main__':
    main()
