"""Hash actual C4m HUD captures and save half-size previews, preserving the originals."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

from c4b_profile import OUT, REPO, identity
from c4h_observe import summarize
from sv_gate import disk_gate
from sv_storage import STORAGE, write


def compare(first, second):
    changed = np.any(first != second, axis=2)
    ys, xs = np.nonzero(changed)
    return dict(changed_pixels=int(changed.sum()),
                bbox=None if not len(xs) else [int(xs.min()), int(ys.min()), int(xs.max()+1), int(ys.max()+1)])


def visible(row):
    if row['draw_status'] != 'DRAWN' or row['effective_alpha'] <= 0 or row['physical_draw_rect'] is None:
        return False
    x, y, w, h = row['physical_draw_rect']; cx, cy, cw, ch = row['physical_clip']
    return max(x, cx, 0) < min(x+w, cx+cw, 3834) and max(y, cy, 0) < min(y+h, cy+ch, 2120)


def capture(directory, label, previews):
    core_path = directory / 'm2-core.json'
    core = json.loads(core_path.read_text(encoding='utf-8'))
    assert core['load_success'] and core['close_success'] and core['state']['turn'] == 128
    assert core['save_before'] == core['save_after']
    observed_path = directory / 'c4m-observed.json'
    observed = json.loads(observed_path.read_text(encoding='utf-8')) if observed_path.exists() else summarize(directory)
    if not observed_path.exists():
        write(observed_path, observed)
    frames, pixels, values = [], [], []
    for index, frame in enumerate(observed['frames'], 1):
        source = directory / Path(frame['path']).name
        original = identity(source)
        assert original['sha256'] == frame['sha256']
        with Image.open(source) as image:
            assert image.size == (3834, 2120)
            pixels.append(np.asarray(image.convert('RGBA')).copy())
            preview = previews / (label + '-' + str(index) + '-1917x1060.png')
            disk_gate('C4m half-size HUD preview')
            image.resize((1917, 1060), Image.Resampling.LANCZOS).save(preview)
        controls_path = directory / Path(frame['controls_path']).name
        controls_identity = identity(controls_path)
        assert controls_identity['sha256'] == frame['controls_sha256']
        controls = json.loads(controls_path.read_text(encoding='utf-8'))
        keys = ('context', 'id', 'type', 'ordinal', 'caption', 'text', 'display_text', 'value', 'percent', 'checked', 'physical_rect', 'physical_draw_rect')
        controls = [{key: row[key] for key in keys} for row in controls if row['included'] and visible(row)]
        values.append(dict(frame=index, controls=controls))
        frames.append(dict(original=original, preview=identity(preview), qpc_seconds=frame['qpc_seconds'],
                           controls_source=controls_identity, visible_control_count=len(controls)))
    assert len(frames) == 3
    differences = [dict(pair=[i, i+1], **compare(pixels[i-1], pixels[i])) for i in (1, 2)]
    values_path = previews / (label + '-visible-controls-with-values.json')
    data = json.dumps(dict(qualification='Drawn submissions with positive alpha and viewport/clip intersection; occlusion and native pixels are not certified',
                          frames=values), ensure_ascii=False, indent=2) + '\n'
    if len(data.encode('utf-8')) >= 1 << 20:
        disk_gate('C4m visible control values')
    values_path.write_text(data, encoding='utf-8')
    result = dict(physical=[3834, 2120], preview=[1917, 1060], frames=frames,
                stable=all(not d['changed_pixels'] for d in differences), differences=differences,
                visible_controls=values[-1]['controls'], values_artifact=identity(values_path),
                context_complete=observed['contexts']['complete'], observed=identity(observed_path),
                remaining_ids=[r['manifest_id'] for r in observed['contexts']['ledger'] if not r['complete']],
                addins_executed=observed['addins']['executed'], addins_completed=observed['addins']['completed'],
                core=identity(core_path), turn=core['state']['turn'], save_unchanged=True)
    session_path = directory / 'sv-session.json'
    if session_path.exists():
        session = json.loads(session_path.read_text(encoding='utf-8'))
        assert session['read_only_state_unchanged'] and session['resume_api'] == 'NOT CALLED'
        assert not session.get('commands')
        result['session'] = dict(artifact=identity(session_path), resume_api=session['resume_api'],
                                read_only_state_unchanged=True, commands=[])
        scene_path = directory / 'sv-draw-ownership.json'
        scene = json.loads(scene_path.read_text(encoding='utf-8'))
        result['strategic_scene'] = dict(artifact=identity(scene_path), camera=scene['camera'],
                                       layers=scene['layers'], gaps=scene['gaps'])
    effects_path = directory / 'm2-effects.json'
    effects = json.loads(effects_path.read_text(encoding='utf-8'))
    if 'c4m_legend_probe' in effects:
        result['legend_probe'] = effects['c4m_legend_probe']
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('m2_step')
    parser.add_argument('sv_step')
    parser.add_argument('--legend-step')
    args = parser.parse_args()
    assert all(value.replace('-', '').isalnum() for value in (args.m2_step, args.sv_step))
    assert REPO.name == 'civ5-c4m'
    previews = REPO / 'host/work/astra/20261012-c4m'
    assert previews.resolve() == STORAGE.parent / 'previews' and previews.is_dir()
    result = dict(T128=capture(OUT / ('m2-' + args.m2_step), 'T128', previews),
                  strategic=capture(OUT / 'sv-runs' / args.sv_step, 'strategic-T128', previews))
    if args.legend_step:
        assert args.legend_step.replace('-', '').isalnum()
        result['legend'] = capture(OUT / ('m2-' + args.legend_step), 'legend-T128', previews)
    path = REPO / 'stand/evidence/c4m-m2.json'
    evidence = json.loads(path.read_text(encoding='utf-8')); evidence['hud_captures'] = result
    data = json.dumps(evidence, ensure_ascii=False, indent=2) + '\n'
    assert len(data.encode('utf-8')) <= 1 << 20
    path.write_text(data, encoding='utf-8')
    print(json.dumps({name: dict(stable=row['stable'], differences=row['differences'],
        controls=len(row['visible_controls'])) for name, row in result.items()}, indent=2))


if __name__ == '__main__':
    unchanged = np.zeros((2, 2, 4), dtype=np.uint8)
    assert compare(unchanged, unchanged) == dict(changed_pixels=0, bbox=None)
    changed = unchanged.copy(); changed[1, 0, 2] = 1
    assert compare(unchanged, changed) == dict(changed_pixels=1, bbox=[0, 1, 1, 2])
    row = dict(draw_status='DRAWN', effective_alpha=1, physical_rect=[0, 0, 0, 0], physical_draw_rect=[3833, 10, 2, 2], physical_clip=[0, 0, 3834, 2120])
    assert visible(row)
    assert not visible(dict(row, physical_draw_rect=[3834, 10, 2, 2]))
    assert not visible(dict(row, effective_alpha=0))
    assert not visible(dict(row, effective_alpha=0, physical_draw_rect=None))
    assert not visible(dict(row, physical_draw_rect=None))
    main()
