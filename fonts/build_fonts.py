"""Rebuild Civ5's Tw Cen MT glyph pages at 2x and 3x the resolution, for the scaled UI.

The .ggxml files (glyph rectangles and metrics) stay as they are: glyph UVs are relative to the page, so a
1024x1024 page under the same rectangles simply carries 2x2 texels per UI unit, i.e. one texel per screen pixel
when the UI is drawn at 2x. The letters (default and Base layers) are redrawn from the real font; the effect
layers (Shadow, Stroke, Soft) are blurs and outlines, so they are just resampled. The sheets of the icons used
inside text have the same format and are enlarged the same way, icon by icon.

The package holds one directory of pages per scale (x2, x3). Its skin lists only "Fonts", which the launcher
(civ5_uiscale.pyw) fills from the directory matching the chosen UI scale each time the game starts.

    python build_fonts.py            build ./out/UI_4K (a DLC-style UI skin package) and ./work previews
    python build_fonts.py --install  also copy it into the game's Assets/DLC (safe while the game runs)
"""
import os
import shutil
import struct
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import fontpages as fp

HERE = os.path.dirname(os.path.abspath(__file__))
TTF = r'C:\Windows\Fonts\TCM_____.TTF'      # Tw Cen MT Regular
SCALES = (2, 3)
TILE = 8                                    # 8x8 texel tiles: a 128x128 index for the 2x page, 192x192 for 3x
ICONS = tuple((folder, name) for folder, names in (         # sheets of the icons used inside text, as Brave New World has them
    (r'Assets\DLC\Expansion2\UI\Fonts\Font Icons', ('FontIcons', 'FontIcons_Expansion2')),
    (r'Assets\DLC\Shared\UI\Art\Fonts\Font Icons', ('FontIcons_DLC_07',))) for name in names)
PACKAGE = 'UI_4K'
GUID = '{3f6c2a51-7d0e-4b8a-9c41-5e2d1a7b4c90}'
SKINS = (('BaseGame', 'BaseGame', '051'), ('Expansion1Primary', 'Expansion1', '151'),
         ('Expansion2Primary', 'Expansion2', '251'))   # same sets as EUI, one step above its 050/150/250


def draw_glyphs(glyphs, dims, px, k):
    """Page with every glyph drawn at px pixels: baseline kept, ink centred on the glyph rectangle."""
    page = Image.new('L', (dims[0] * k, dims[1] * k))
    font = ImageFont.truetype(TTF, px)
    pad = int(px * 2)
    missing = font.getmask('\uffff').getbbox()
    for g in glyphs:
        if not g['width'] or not g['height']:
            continue
        ch = chr(g['ch'])
        if font.getmask(ch).getbbox() == missing and font.getmask(ch).size == font.getmask('\uffff').size:
            continue                        # not in the font: the caller keeps the resampled original
        scratch = Image.new('L', (pad * 3, pad * 3))
        ImageDraw.Draw(scratch).text((pad, pad * 2), ch, font=font, fill=255, anchor='ls')
        box = scratch.getbbox()
        if not box:
            continue
        ink = scratch.crop(box)
        x = k * g['u'] + (k * g['width'] - ink.size[0]) // 2
        y = k * (g['v'] + g['originy']) - (pad * 2 - box[1])
        region = (x, y, x + ink.size[0], y + ink.size[1])
        page.paste(ImageChops.lighter(page.crop(region), ink), region)
    return page


def match(page2x, original):
    """How well the page, shrunk back to the original resolution, agrees with the original (1 = identical)."""
    a = np.asarray(page2x.resize(original.size, Image.BOX), dtype=np.float64)
    b = np.asarray(original, dtype=np.float64)
    return float((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum()))


def build(size, k, out_dir, preview_dir):
    dims, tex, attrs, glyphs = fp.ggxml(size)
    originals = {name: fp.decode(fp.raw(src), fp.raw(src[:-4] + '-index.dds'))[0] for name, src in tex}
    base = originals[f'TwCenMT{size}Base']
    # the original rasteriser hinted the letters to whole pixels, so look for the size that reproduces them best
    px, score = max(((p, match(draw_glyphs(glyphs, dims, p, k), base))
                     for p in np.arange(0.85 * k * size, 1.155 * k * size, 0.125 * k)), key=lambda t: t[1])
    resampled = base.resize((dims[0] * k, dims[1] * k), Image.BICUBIC)
    letters = draw_glyphs(glyphs, dims, px, k)
    drawn = 0
    for g in glyphs:                        # glyphs the font lacks keep their resampled original
        r = tuple(k * v for v in (g['u'] - 3, g['v'] - 3, g['u'] + g['width'] + 3, g['v'] + g['height'] + 3))
        if g['width'] and not letters.crop(r).getbbox():
            letters.paste(resampled.crop(r), r)
        elif g['width']:
            drawn += 1
    for name, src in tex:
        if originals[name].tobytes() == base.tobytes():
            page = letters
        else:
            page = originals[name].resize((dims[0] * k, dims[1] * k), Image.BICUBIC)
        atlas, index = fp.encode(page, TILE, fp.raw(src), fp.raw(src[:-4] + '-index.dds'))
        assert fp.decode(atlas, index)[0].tobytes() == page.tobytes(), src
        open(os.path.join(out_dir, src), 'wb').write(atlas)
        open(os.path.join(out_dir, src[:-4] + '-index.dds'), 'wb').write(index)
    if preview_dir:                         # old page (pixel-doubled, as on screen now) above the new one
        strip = Image.new('L', (dims[0] * k, 260 * k))
        strip.paste(base.resize(letters.size, Image.NEAREST).crop((0, 0, letters.size[0], 130 * k)), (0, 0))
        strip.paste(letters.crop((0, 0, letters.size[0], 130 * k)), (0, 130 * k))
        strip.save(os.path.join(preview_dir, f'preview{size}x{k}.png'))
    return px, score, drawn, len([g for g in glyphs if g['width']])


def icon_sheet(folder, name):
    """-> (declared size, glyphs, sheet as RGBA, [file bytes]): a plain texture next to the .ggxml, or atlas + index
    from the archives"""
    dims, tex, attrs, glyphs = fp.ggxml(None, os.path.join(fp.GAME, folder, name + '.ggxml'))
    loose = os.path.join(fp.GAME, folder, name + '.dds')
    files = [open(loose, 'rb').read()] if os.path.exists(loose) else [fp.raw(name + '.dds'), fp.raw(name + '-index.dds')]
    sheet = fp.decode(*files, 'RGBA')[0] if len(files) == 2 else Image.frombytes('RGBA', dims, files[0][128:], 'raw', 'BGRA')
    assert sheet.size == dims, (name, sheet.size, dims)
    return dims, glyphs, sheet, files


def build_icons(folder, name, k, out_dir):
    """A sheet of the icons used inside text ([ICON_GOLD] and the like), k times larger under the same glyph
    rectangles. Every icon is enlarged on its own, so that its neighbours do not bleed into it, with colour
    weighted by alpha; an icon redrawn by hd_icons.py (work/upscale/hd/<sheet>/<n>.png) is used when it is there.
    Returns (icons, of them redrawn, agreement of the shrunk result with the original)."""
    dims, glyphs, sheet, files = icon_sheet(folder, name)
    page, redrawn = Image.new('RGBA', (dims[0] * k, dims[1] * k)), 0
    for n, g in enumerate(glyphs):
        box = (g['u'], g['v'], g['u'] + g['width'], g['v'] + g['height'])
        hd = os.path.join(HERE, 'work', 'upscale', 'hd', name, f'{n:03d}.png')
        if os.path.exists(hd):
            icon = Image.open(hd).convert('RGBa').resize((g['width'] * k, g['height'] * k), Image.LANCZOS).convert('RGBA')
            redrawn += 1
        else:
            icon = sheet.crop(box).convert('RGBa').resize((g['width'] * k, g['height'] * k), Image.LANCZOS)
            icon = icon.filter(ImageFilter.UnsharpMask(radius=0.6 * k, percent=40, threshold=0)).convert('RGBA')
        page.paste(icon, (g['u'] * k, g['v'] * k))
    if len(files) == 2:
        atlas, index = fp.encode(page, TILE, *files)
        assert fp.decode(atlas, index, 'RGBA')[0].tobytes() == page.tobytes(), name
        open(os.path.join(out_dir, name + '-index.dds'), 'wb').write(index)
    else:
        atlas = files[0][:12] + struct.pack('<2I', page.size[1], page.size[0]) + files[0][20:128] + page.tobytes('raw', 'BGRA')
    open(os.path.join(out_dir, name + '.dds'), 'wb').write(atlas)
    used = Image.new('RGBA', dims)                              # the original, glyph rectangles only
    for g in glyphs:
        box = (g['u'], g['v'], g['u'] + g['width'], g['v'] + g['height'])
        used.paste(sheet.crop(box), box[:2])
    return len(glyphs), redrawn, match(page.convert('RGBa'), used.convert('RGBa'))


def package(root):
    for i, (name, skin_set, priority) in enumerate(SKINS):
        open(os.path.join(root, f'{PACKAGE}_{i}.Civ5Pkg'), 'w', encoding='utf-8').write(f'''<?xml version="1.0" encoding="utf-8"?>
<Civ5Package>
	<GUID>{GUID}</GUID>
	<Version>1</Version>
	<Priority>{priority}</Priority>
	<PTags>
		<Tag>Version</Tag>
	</PTags>
	<Name>
		<Value language="en_US">UI 4K fonts</Value>
	</Name>
	<Description>
		<Value language="en_US">Tw Cen MT glyph pages at higher resolution for the scaled UI</Value>
	</Description>

	<UISkin name="{name}" set="{skin_set}" platform="Common">
		<Skin>
			<Directory>Fonts</Directory>
		</Skin>
	</UISkin>

</Civ5Package>
''')


def main():
    root = os.path.join(HERE, 'out', PACKAGE)
    preview = os.path.join(HERE, 'work')
    shutil.rmtree(root, ignore_errors=True)
    os.makedirs(preview, exist_ok=True)
    for k in SCALES:
        pages = os.path.join(root, f'x{k}')
        os.makedirs(pages)
        for size in fp.SIZES:
            px, score, drawn, total = build(size, k, pages, preview)
            print(f'x{k} TwCenMT{size}: drawn at {px:.2f} px, agreement with the original {score:.3f}, {drawn}/{total} glyphs from the font')
        for folder, name in ICONS:
            count, redrawn, score = build_icons(folder, name, k, pages)
            assert score > 0.9, (name, score)
            print(f'x{k} {name}: {count} icons, {redrawn} redrawn, agreement with the original {score:.3f}')
        print(f'x{k}: {len(os.listdir(pages))} textures, {sum(os.path.getsize(os.path.join(pages, f)) for f in os.listdir(pages)) >> 10} KB')
    package(root)
    if '--install' in sys.argv:             # "Fonts" itself is left alone: the launcher refills it at the next start
        dst = os.path.join(fp.GAME, 'Assets', 'DLC', PACKAGE)
        for k in SCALES:
            shutil.rmtree(os.path.join(dst, f'x{k}'), ignore_errors=True)
        shutil.copytree(root, dst, dirs_exist_ok=True)
        print('installed to', dst)


if __name__ == '__main__':
    main()
