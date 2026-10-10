import hashlib
import struct
import unittest

from asset_formats import ani_header, dds_header, glyph_metrics, tile_measurement


def dds(width, height, flags, bits, pixels, tile=0):
    data = bytearray(128)
    data[:4] = b'DDS '
    struct.pack_into('<7I', data, 4, 124, 4096, height, width, 0, 0, 1)
    struct.pack_into('<4I', data, 76, 32, flags, 0, bits)
    if tile:
        data[116:121] = f'BC{tile:03X}'.encode()
    return data + pixels


class FormatTests(unittest.TestCase):
    def test_known_dds_and_tile_mapping(self):
        atlas = dds(4, 2, 2, 8, b'00ab00cd', 2)
        index = dds(2, 1, 131072, 16, struct.pack('<2H', 1, 0), 2)
        self.assertEqual(dds_header(atlas)['format'], 'A8')
        result = tile_measurement(atlas, index)
        self.assertEqual((result['logical_width'], result['logical_height']), (4, 2))
        self.assertEqual(result['decoded_sha256'], hashlib.sha256(b'ab\0\0cd\0\0').hexdigest())
        index[-2:] = b'\xff\xff'
        with self.assertRaises(ValueError):
            tile_measurement(atlas, index)

    def test_truncation(self):
        with self.assertRaises(ValueError):
            dds_header(b'DDS ')
        with self.assertRaises(ValueError):
            ani_header(b'RIFF' + struct.pack('<I', 12) + b'ACONanih')

    def test_measured_nonstandard_header_sizes_and_l8(self):
        data = dds(1, 1, 4, 0, b'12345678')
        struct.pack_into('<I', data, 4, 24)
        data[84:88] = b'DXT1'
        self.assertTrue(dds_header(data)['nonstandard_header_size'])
        atlas = dds(4, 2, 2, 8, b'00ab00cd', 2)
        index = dds(1, 1, 131072, 8, b'\1', 2)
        result = tile_measurement(atlas, index)
        self.assertEqual(result['index_bits'], 8)
        self.assertEqual(result['decoded_sha256'], hashlib.sha256(b'abcd').hexdigest())

    def test_glyph_numeric_fields(self):
        result = glyph_metrics(b'<glyphgen><textures width="8" height="8"/><glyphs count="1"><glyph ch="65" a="-1" u="2" v="3"/></glyphs></glyphgen>')
        self.assertEqual(result['actual_glyph_count'], 1)
        self.assertEqual(result['glyph_samples'][0]['a'], -1)

    def test_ani_header(self):
        fields = struct.pack('<9I', 36, 1, 1, 0, 0, 0, 0, 6, 1)
        body = b'ACONanih' + struct.pack('<I', len(fields)) + fields
        result = ani_header(b'RIFF' + struct.pack('<I', len(body)) + body)
        self.assertEqual(result['anih']['JifRate'], 6)
        nonstandard = b'RIFF' + struct.pack('<I', len(body) + 8) + body
        self.assertTrue(ani_header(nonstandard)['riff_size_includes_header'])


if __name__ == '__main__':
    unittest.main()
