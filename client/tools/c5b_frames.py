"""Make requested half-size previews of actual C5b frames, preserving phase labels."""
import argparse
from io import BytesIO
import json
from pathlib import Path

from PIL import Image

from c4b_profile import OUT, REPO, identity
from sv_gate import disk_gate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkpoints', nargs='+')
    args = parser.parse_args()
    target = REPO / 'host/work/astra/20261012-c5b'
    assert target.resolve() == Path('D:/civ5-c5b-20261012/frames')
    rows = []
    for name in args.checkpoints:
        assert name.replace('-', '').isalnum()
        directory = OUT / ('m2-' + name)
        report = json.loads((directory / 'm3-ui-run.json').read_text())
        for phase, frame in report['frames'].items():
            source = directory / Path(frame['path']).name
            before = identity(source)
            assert before['sha256'] == frame['sha256']
            destination = target / (name + '-' + phase + '-1917x1060.png')
            with Image.open(source) as full:
                assert full.size == (3834, 2120)
                preview = full.resize((1917, 1060), Image.Resampling.LANCZOS)
                encoded = BytesIO(); preview.save(encoded, format='PNG'); data = encoded.getvalue()
            disk_gate('C5b preview ' + name + ' ' + phase)
            if destination.exists():
                assert destination.read_bytes() == data, 'preserve the earlier preview'
            else:
                destination.write_bytes(data)
            assert identity(source) == before
            with Image.open(destination) as preview:
                assert preview.size == (1917, 1060)
                preview.verify()
            rows.append(dict(checkpoint=name, phase=phase, source=before, preview=identity(destination),
                             physical=[3834, 2120], preview_size=[1917, 1060]))
    evidence_path = REPO / 'stand/evidence/c5b-m3.json'
    evidence = json.loads(evidence_path.read_text())
    evidence['frame_deliverables'] = dict(actual=rows, R129='NOT RUN', after_each_human_action='NOT RUN', H130='NOT RUN',
        reason='Original-UI resume stopped at T128; L128 frames are diagnostic evidence only')
    text = json.dumps(evidence, ensure_ascii=False, indent=2) + '\n'
    assert len(text.encode('utf-8')) <= 1 << 20
    evidence_path.write_text(text, encoding='utf-8')
    print('Verified', len(rows), 'L128 diagnostic previews; requested M3 phase frames remain NOT RUN')


if __name__ == '__main__':
    main()
