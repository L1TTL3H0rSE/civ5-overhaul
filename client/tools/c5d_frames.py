"""Preserve P2 captures and produce the requested half-size C5d previews."""
import argparse
from io import BytesIO
import json
from pathlib import Path

from PIL import Image

from c4b_profile import OUT, REPO, identity
from sv_gate import disk_gate
from sv_storage import STORAGE


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkpoints', nargs='+')
    args = parser.parse_args()
    # The r3 addendum moves all new output to C:; the old preview junction stays.
    target = STORAGE.parent / 'frames'
    assert target.resolve().is_relative_to(OUT.resolve())
    target.mkdir(parents=True, exist_ok=True)
    evidence_path = REPO / 'stand/evidence/c5d-m3.json'
    evidence = json.loads(evidence_path.read_text(encoding='utf-8'))
    rows = evidence.setdefault('frame_deliverables', [])
    for name in args.checkpoints:
        assert name.replace('-', '').isalnum()
        directory = OUT / ('m2-' + name)
        render = json.loads((directory / 'm2-render.json').read_text(encoding='utf-8'))
        frames = {'T128-HUD': render['frames'][-1]}
        if (directory / 'm3-ui-run.json').exists():
            frames.update(json.loads((directory / 'm3-ui-run.json').read_text(encoding='utf-8')).get('frames', {}))
        for phase, frame in frames.items():
            assert phase.replace('-', '').isalnum()
            source = directory / Path(frame['path']).name
            before = identity(source)
            assert before['sha256'] == frame['sha256']
            destination = target / (name + '-' + phase + '-1917x1060.png')
            with Image.open(source) as full:
                assert full.size == (3834, 2120)
                preview = full.resize((1917, 1060), Image.Resampling.LANCZOS)
                encoded = BytesIO()
                preview.save(encoded, format='PNG')
                data = encoded.getvalue()
            disk_gate('C5d preview ' + name + ' ' + phase)
            if destination.exists():
                assert destination.read_bytes() == data, 'preserve the earlier preview'
            else:
                destination.write_bytes(data)
            assert identity(source) == before
            with Image.open(destination) as preview:
                assert preview.size == (1917, 1060)
                preview.verify()
            record = dict(checkpoint=name, phase=phase, source=before, preview=identity(destination),
                          physical=[3834, 2120], preview_size=[1917, 1060])
            previous = next((r for r in rows if (r['checkpoint'], r['phase']) == (name, phase)), None)
            if previous:
                assert previous == record
            else:
                rows.append(record)
    data = json.dumps(evidence, ensure_ascii=False, indent=2) + '\n'
    assert len(data.encode('utf-8')) <= 1 << 20
    evidence_path.write_text(data, encoding='utf-8')
    print('Verified', len(rows), 'P2/preview identities; visual inspection is separate')


if __name__ == '__main__':
    main()
