"""Make ignored half-size previews of C7d's own P2 frames; record both hashes."""
import argparse
from pathlib import Path

from PIL import Image

from c4b_profile import identity
from c7d_check import STORAGE, usage
from sv_gate import disk_gate
from sv_storage import write


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    directory = args.directory.resolve(strict=True)
    assert directory.is_relative_to(STORAGE) and directory.is_dir()
    assert usage() < 30 * 1024**3
    rows = []
    for source in sorted(directory.glob('m4-frame-*.png')):
        assert source.resolve().is_relative_to(directory)
        target = source.with_name(source.name.replace('m4-frame-', 'm4-preview-', 1))
        with Image.open(source) as frame:
            assert frame.size == (3834, 2120), 'P2 source required'
            disk_gate('C7d frame preview')
            frame.resize((1917, 1060), Image.Resampling.LANCZOS).save(target)
        with Image.open(target) as preview:
            assert preview.size == (1917, 1060)
        rows.append(dict(frame=identity(source), preview=identity(target), preview_size=[1917, 1060]))
    write(directory / 'c7d-previews.json', rows)
    print(f'{len(rows)} P2 previews; frame and preview identities recorded in {directory}')


if __name__ == '__main__':
    main()
