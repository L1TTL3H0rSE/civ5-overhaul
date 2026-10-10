"""C1 data-header measurements, not image decoders or production loaders."""
import hashlib
import struct
import xml.etree.ElementTree as ET


def dds_header(data):
    if len(data) < 128 or data[:4] != b'DDS ':
        raise ValueError('not a complete DDS header')
    words = struct.unpack_from('<31I', data, 4)
    if words[0] not in (24, 124) or words[18] != 32 or not words[2] or not words[3]:
        raise ValueError('invalid DDS header sizes')
    fourcc = data[84:88]
    result = dict(header_size=words[0], flags=words[1], height=words[2], width=words[3],
                  pitch_or_linear_size=words[4], depth=words[5], mip_count=words[6],
                  pixel_format_size=words[18], pixel_flags=words[19], fourcc_hex=fourcc.hex(),
                  rgb_bit_count=words[21], masks=list(words[22:26]), caps=words[26], caps2=words[27],
                  reserved_116_120_hex=data[116:121].hex())
    if words[0] == 24:
        result['nonstandard_header_size'] = True
    if fourcc == b'DX10':
        if len(data) < 148:
            raise ValueError('truncated DDS DX10 extension')
        result['dx10'] = list(struct.unpack_from('<5I', data, 128))
    if data[116:118] == b'BC':
        try:
            result['tile_size'] = int(data[118:121], 16)
        except ValueError as error:
            raise ValueError('invalid measured BC tile tag') from error
    if result['pixel_flags'] & 4:
        number = int.from_bytes(fourcc, 'little')
        result['format'] = f'D3DFMT_{number}' if number < 256 else fourcc.decode('ascii', errors='backslashreplace')
    elif result['pixel_flags'] == 2 and result['rgb_bit_count'] == 8:
        result['format'] = 'A8'
    elif result['pixel_flags'] == 131072 and result['rgb_bit_count'] == 16:
        result['format'] = 'L16'
    elif result['pixel_flags'] == 131072 and result['rgb_bit_count'] == 8:
        result['format'] = 'L8'
    elif result['rgb_bit_count'] == 32 and result['masks'] == [16711680, 65280, 255, 4278190080]:
        result['format'] = 'BGRA8'
    else:
        result['format'] = 'MASKED_UNKNOWN'
    return result


def glyph_metrics(data):
    root = ET.fromstring(data)
    textures, glyphs = root.find('textures'), root.find('glyphs')
    if root.tag != 'glyphgen' or textures is None or glyphs is None:
        raise ValueError('unmeasured glyph metric schema')
    numeric = [{k: int(v) for k, v in g.attrib.items()} for g in glyphs.findall('glyph')]
    return dict(root=root.tag, dimensions={k: int(v) for k, v in textures.attrib.items()},
                textures=[t.attrib for t in textures], glyph_attributes=glyphs.attrib,
                actual_glyph_count=len(numeric),
                glyph_fields=sorted({k for g in numeric for k in g}),
                glyph_samples=numeric[:2] + [g for g in numeric if g.get('ch') == 65],
                styles=[dict(s.attrib, layers=[e.attrib for e in s.iter('layer')]) for s in root.findall('./styles/style')],
                imports=[e.attrib for e in root.findall('./imports/*')])


def tile_measurement(atlas, index):
    """Validate a measured A8/BGRA8 + L8/L16 pair and hash the logical row-major page.

    No rendered pixels are written. Index zero is a transparent cell, as in fontpages.py.
    """
    ah, ih = dds_header(atlas), dds_header(index)
    tile = ih.get('tile_size', 0)
    if not tile or ah.get('tile_size') != tile or ih['format'] not in ('L8', 'L16') or ah['format'] not in ('A8', 'BGRA8'):
        raise ValueError('unmeasured tile pair')
    channels = ah['rgb_bit_count'] // 8
    aw, height, iw, ihh = ah['width'], ah['height'], ih['width'], ih['height']
    index_bytes = ih['rgb_bit_count'] // 8
    if aw % tile or height % tile or len(atlas) < 128 + aw * height * channels or len(index) < 128 + iw * ihh * index_bytes:
        raise ValueError('tile pair dimensions or payload')
    indices = struct.unpack_from(f'<{iw * ihh}{"H" if index_bytes == 2 else "B"}', index, 128)
    if max(indices, default=0) >= (aw // tile) * (height // tile):
        raise ValueError('tile index outside atlas')
    digest = hashlib.sha256()
    for row in range(ihh):
        for dy in range(tile):
            for col in range(iw):
                index_value = indices[row * iw + col]
                if index_value:
                    x = index_value % (aw // tile) * tile
                    y = index_value // (aw // tile) * tile + dy
                    start = 128 + (y * aw + x) * channels
                    digest.update(atlas[start:start + tile * channels])
                else:
                    digest.update(bytes(tile * channels))
    return dict(tile_size=tile, index_bits=ih['rgb_bit_count'], logical_width=iw * tile, logical_height=ihh * tile,
                stored_tile_slots=(aw // tile) * (height // tile), max_index=max(indices, default=0),
                zero_cells=indices.count(0), unique_indices=len(set(indices)),
                decoded_byte_order='A' if channels == 1 else 'BGRA',
                decoded_sha256=digest.hexdigest())


def ani_header(data):
    if len(data) < 12 or data[:4] != b'RIFF' or data[8:12] != b'ACON':
        raise ValueError('unmeasured ANI header')
    size, = struct.unpack_from('<I', data, 4)
    if size not in (len(data), len(data) - 8):
        raise ValueError('ANI RIFF length')
    result = dict(riff_size=size, riff_size_includes_header=(size == len(data)), chunks=[], icons=[])

    def chunks(start, end):
        while start < end:
            if start + 8 > end:
                raise ValueError('truncated ANI chunk')
            tag, length = struct.unpack_from('<4sI', data, start)
            pos = start + 8
            if pos + length > end:
                raise ValueError('ANI chunk outside parent')
            result['chunks'].append([tag.decode('ascii'), start, length])
            if tag == b'anih':
                if length != 36:
                    raise ValueError('unmeasured ANI anih size')
                result['anih'] = dict(zip(('cbSizeof', 'cFrames', 'cSteps', 'cx', 'cy', 'cBitCount', 'cPlanes', 'JifRate', 'flags'),
                                          struct.unpack_from('<9I', data, pos)))
            elif tag == b'LIST':
                if length < 4:
                    raise ValueError('truncated ANI LIST')
                if data[pos:pos + 4] == b'fram':
                    chunks(pos + 4, pos + length)
            elif tag == b'icon':
                if length < 6:
                    raise ValueError('truncated ANI icon')
                reserved, kind, count = struct.unpack_from('<3H', data, pos)
                if 6 + count * 16 > length:
                    raise ValueError('truncated ANI icon directory')
                images = []
                for i in range(count):
                    fields = struct.unpack_from('<4B2H2I', data, pos + 6 + i * 16)
                    if fields[7] + fields[6] > length:
                        raise ValueError('ANI image outside icon')
                    image = dict(zip(('width_byte', 'height_byte', 'color_count', 'reserved',
                                      'hotspot_x_or_planes', 'hotspot_y_or_bits', 'size', 'offset'), fields))
                    start_image = pos + fields[7]
                    if fields[6] >= 40 and struct.unpack_from('<I', data, start_image)[0] == 40:
                        image['dib'] = dict(zip(('header_size', 'width', 'height', 'planes', 'bits', 'compression',
                                                 'image_size', 'x_pixels_per_meter', 'y_pixels_per_meter', 'colors_used', 'colors_important'),
                                                struct.unpack_from('<IiiHHIIiiII', data, start_image)))
                    images.append(image)
                result['icons'].append(dict(type=kind, count=count, images=images))
            elif tag in (b'seq ', b'rate'):
                if length % 4:
                    raise ValueError('ANI sequence/rate length')
                result[tag.decode('ascii').strip()] = list(struct.unpack_from(f'<{length // 4}I', data, pos))
            start = pos + length + (length & 1)
        if start != end:
            raise ValueError('ANI alignment outside parent')
    chunks(12, len(data))
    return result
