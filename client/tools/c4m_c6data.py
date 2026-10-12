"""Read the C6h source DATA through the existing own loaders; never infer loaded terrain/camera."""
import csv
from contextlib import closing
from functools import lru_cache
import hashlib
import io
import json
from pathlib import Path
import struct
import sqlite3

from asset_inventory import Corpus, GAME, MODS, parse_xml
from asset_formats import dds_header
from c4b_profile import OUT, REPO
import fpk_probe


def red_range(data):
    header = dds_header(data)
    assert header['header_size'] == 124 and header['format'] == 'D3DFMT_36', 'qualified unsigned RGBA16 height source required'
    count = header['width'] * header['height']
    assert 0 < count <= (len(data)-128)//8, 'truncated source height image'
    values = [struct.unpack_from('<H', data, 128+8*i)[0] for i in range(count)]
    return min(values), max(values)


def ini_values(data):
    values = {}
    for line in data.decode('utf-8-sig').splitlines():
        line = line.strip()
        if not line or line.startswith((';', '#', '[')) or '=' not in line:
            continue
        key, value = line.split('=', 1)
        values[key.strip()] = value.strip()
    return values


@lru_cache(maxsize=None)
def observed(kind, key):
    basis = json.loads((REPO / 'client/spec/c6h-world-basis.json').read_text(encoding='utf-8'))
    pins = {row['path']: row for row in basis['files']}
    corpus = Corpus(dict(game=GAME, mods=MODS, user=MODS.parent))
    sources = []

    def read(name):
        assert name in pins and '..' not in name
        if '::' in name:
            archive, entry = name.split('::', 1)
            path = GAME / archive.removeprefix('game/')
            corpus.record(path)
            rows = [row for row in fpk_probe.inspect(path)['entries'] if row['name'].lower() == entry.lower()]
            assert len(rows) == 1
            data = fpk_probe.payload(path, rows[0])
        else:
            root, relative = name.split('/', 1)
            data = corpus.read(corpus.roots[root] / relative)
        digest = hashlib.sha256(data).hexdigest()
        assert len(data) == pins[name]['bytes'] and digest == pins[name]['sha256'], 'C6h DATA identity changed: ' + name
        sources.append(dict(path=name, bytes=len(data), sha256=digest))
        return data

    if kind == 'source_piece':
        rows = [row for row in csv.reader(io.StringIO(read(key).decode('utf-8-sig'))) if row]
        assert rows[0][0] in ('3', '4') and Path(rows[1][0]).name == rows[1][0], 'qualified terrain descriptor layout'
        height = str(Path(key).with_name(rows[1][0])).replace('\\', '/')
        low, high = red_range(read(height))
        result = dict(red_min=low, red_max=high, loaded_plot_height=False)
    elif kind == 'coast_style':
        root = parse_xml(read('game/Resource/Common/TerrainModels.fpk::coaststyles.xml'))
        rows = [row for row in root.iter('CoastStyle') if row.attrib['type'] == key]
        assert len(rows) == 1
        result = dict(normalized_waterline=float(rows[0].find('Waterline').attrib['Height']), is_plot_world_z=False)
    elif key in ('Minimum Zoom Level', 'StraightZoom', 'configured window'):
        filename = {'Minimum Zoom Level': 'config.ini', 'StraightZoom': 'UserSettings.ini',
                    'configured window': 'GraphicsSettingsDX11.ini'}[key]
        values = ini_values(read('user/' + filename))
        result = dict(full_screen=int(values['FullScreen']) != 0,
                      extent=[int(values['WindowResX']), int(values['WindowResY'])], actual_viewport_known=False) \
            if key == 'configured window' else dict(value=float(values[key]))
    elif kind == 'setting' and key == 'city camera defines':
        profile = json.loads((OUT / 'm2-profile.json').read_text(encoding='utf-8'))
        database = Path(profile['core']['database']['path'])
        assert database.resolve().is_relative_to(OUT.resolve())
        corpus.roots['data'] = database.parent
        read('data/' + database.name)
        with closing(sqlite3.connect(database.as_uri() + '?mode=ro&immutable=1', uri=True)) as db:
            rows = dict(db.execute("SELECT Name,Value FROM Defines WHERE Name IN ('CITY_ZOOM_LEVEL_1','CITY_ZOOM_LEVEL_2','CITY_ZOOM_LEVEL_3','CITY_ZOOM_OFFSET')"))
        result = dict(levels=[rows['CITY_ZOOM_LEVEL_' + str(i)] for i in (1, 2, 3)],
                      offset=rows['CITY_ZOOM_OFFSET'], main_camera_default=False)
    else:
        return None
    corpus.check_unchanged()
    return dict(actual=result, data_sources=sources,
                qualification='Executed own DATA reader; source height/configuration is not composed terrain or a loaded camera')


def observe(stimulus):
    for kind in ('source_piece', 'coast_style', 'setting'):
        if kind in stimulus:
            try:
                return observed(kind, stimulus[kind])
            except (AssertionError, OSError, ValueError, KeyError) as error:
                return dict(not_run='C6h DATA reader: ' + str(error))
    return None


if __name__ == '__main__':
    assert ini_values(b'; comment\n[Section]\n Key = 11.000000\n') == {'Key': '11.000000'}
    for family in ('c6h-world', 'c6h-camera3d'):
        path = REPO / 'client/spec/contract-vectors' / (family + '.json')
        if not path.exists():
            continue
        for vector in json.loads(path.read_text(encoding='utf-8'))['vectors']:
            result = observe(vector['input'])
            if result is not None:
                print(vector['id'], json.dumps(result, ensure_ascii=False))
