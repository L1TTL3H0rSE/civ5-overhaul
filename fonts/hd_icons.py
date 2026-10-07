"""Redraw the icons used inside text with the image generation of the user's Codex CLI (gpt-6-astra).

The icons are 22x22; sent as strips of 2 rows x 11 icons, pixel-doubled 8x, the model gives back a clean strip in
the same layout. Each cell is then aligned to the original (small shifts and scales), cut out, given the alpha of
the original and saved under work/upscale/hd/<sheet>/<n>.png (176x176); build_fonts.py picks those up.
The model sometimes invents (a wheat sheaf came back as crystals), and shrunk to 22 px such an icon still agrees
with the original, so every strip gets a review image under work/upscale/review/ for a human look; put the
numbers of rejected icons in work/upscale/hd/<sheet>/reject.txt and run `cut` again.

    python hd_icons.py strips     write the input strips (work/upscale/strips)
    python hd_icons.py run        send every strip without a result through Codex (slow, spends the user's quota)
    python hd_icons.py cut        align, cut and score the results; write the review images
"""
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image

import build_fonts as bf

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, 'work', 'upscale')
VP = os.path.expanduser(r"~\Documents\My Games\Sid Meier's Civilization 5\MODS\(1) Community Patch\Assets\FontIcons")
SHEETS = bf.ICONS + ((VP, 'CommunityFontIconAtlas'),)
BG = (24, 28, 36)                   # the dark of the game's panels
K, PER_ROW, ROWS = 8, 11, 2         # 176 px cells, 22 icons per strip
BRIEF = '''# Task: upscale a strip of small game icons with image generation (one attempt)

The attached image is a strip of small icons from Sid Meier's Civilization V: {rows} rows of {per_row} cells,
each icon originally 22x22 pixels, here enlarged 8 times without smoothing (every cell is 176x176 with big square
pixels), on a plain dark background. {empty}

Use your image generation tool to make a faithful high-resolution version of the same strip:
- same layout: {rows} rows of {per_row} cells, every icon in its own cell, same order, same size within the cell;
- the same picture in every cell (same object, shape, colours, framing): do not redesign, restyle, add or drop
  anything, only replace the square pixels with clean detail, as if the icon had been painted at 176x176;
- same plain dark background, no text, no borders, no extra elements; empty cells stay empty;
- output size {w}x{h} if the tool allows, otherwise the closest size with the same proportion.

Save the result as `{out}` (overwrite if it exists). Make one attempt. Do not touch any other file.
Final message: the saved file name and its pixel size.
'''


def strips():
    """-> [(sheet name, strip number, [icon numbers])], writing the input images and briefs"""
    os.makedirs(os.path.join(WORK, 'strips'), exist_ok=True)
    out = []
    for folder, name in SHEETS:
        dims, glyphs, sheet, _ = bf.icon_sheet(folder, name)
        per = PER_ROW * ROWS
        for s in range(0, len(glyphs), per):
            ids = list(range(s, min(s + per, len(glyphs))))
            strip = Image.new('RGBA', (PER_ROW * 22, ROWS * 22), BG + (255,))
            for i, n in enumerate(ids):
                g = glyphs[n]
                strip.alpha_composite(sheet.crop((g['u'], g['v'], g['u'] + 22, g['v'] + 22)), (i % PER_ROW * 22, i // PER_ROW * 22))
            stem = os.path.join(WORK, 'strips', f'{name}_{s // per:02d}')
            strip.convert('RGB').resize((strip.size[0] * K, strip.size[1] * K), Image.NEAREST).save(stem + '_in.png')
            empty = f'The last {per - len(ids)} cells are empty.' if len(ids) < per else ''
            open(stem + '_brief.md', 'w', encoding='utf-8').write(BRIEF.format(
                rows=ROWS, per_row=PER_ROW, empty=empty, w=strip.size[0] * K, h=strip.size[1] * K, out=stem + '_out.png'))
            out.append((name, s // per, ids))
    return out


def run():
    """Codex once per strip that has no result yet; sequential, about a minute each"""
    for name, s, ids in strips():
        stem = os.path.join(WORK, 'strips', f'{name}_{s:02d}')
        if os.path.exists(stem + '_out.png'):
            continue
        print(name, s, len(ids), 'icons...', flush=True)
        with open(stem + '_brief.md', encoding='utf-8') as brief, open(stem + '_codex.log', 'w', encoding='utf-8') as log:
            subprocess.run(['codex', 'exec', '--skip-git-repo-check', '--color', 'never', '-C', HERE, '-i', stem + '_in.png', '-'],
                           stdin=brief, stdout=log, stderr=subprocess.STDOUT, shell=True, timeout=1200)
        print('  ', 'done' if os.path.exists(stem + '_out.png') else 'NO RESULT', flush=True)


def profile(img, axis):
    """share of pixels that are not the background, per row (axis 1) or column (axis 0)"""
    a = np.asarray(img.convert('RGB'), dtype=np.float64)
    return (np.abs(a - BG).max(axis=2) > 40).mean(axis=axis)


def fit_axis(gen, ref):
    """-> (scale, offset): where the reference profile sits in the generated one (gen[offset + scale * i] ~ ref[i])"""
    best = (-2, 1.0, 0)
    r = ref - ref.mean()
    for scale in np.arange(0.5, 1.6, 0.005):
        n = int(len(ref) * scale)
        if n < 8 or n > len(gen):
            continue
        stretched = np.interp(np.linspace(0, len(ref) - 1, n), np.arange(len(ref)), ref)
        s = stretched - stretched.mean()
        norm = np.sqrt((s * s).sum())
        for off in range(0, len(gen) - n + 1, 2):
            g = gen[off:off + n]
            g = g - g.mean()
            score = (g * s).sum() / max(norm * np.sqrt((g * g).sum()), 1e-9)
            if score > best[0]:
                best = (score, scale, off)
    return best[1], best[2]


def band(img, ref):
    """the strip inside a generated image, cut and resized to the input size. The model pads the strip with
    margins of its own, white or the same dark: two ways of finding it, the dark band and matching the row and
    column profiles of the input strip; the one that agrees better with the input wins."""
    img, size = img.convert('RGB'), (PER_ROW * 22 * K, ROWS * 22 * K)
    a = np.asarray(img, dtype=np.float64)
    dark = a.mean(axis=2) < 200
    rows = np.where(dark.mean(axis=1) > 0.5)[0]
    cols = np.where(dark[rows[0]:rows[-1] + 1].mean(axis=0) > 0.5)[0]
    boxes = [(int(cols[0]), int(rows[0]), int(cols[-1]) + 1, int(rows[-1]) + 1)]
    shrink = 4
    g, r = (im.resize((im.width // shrink, im.height // shrink), Image.BOX) for im in (img, ref))
    sy, dy = fit_axis(profile(g, 1), profile(r, 1))
    sx, dx = fit_axis(profile(g, 0), profile(r, 0))
    box = tuple(v * shrink for v in (dx, dy, dx + sx * r.width, dy + sy * r.height))
    boxes.append((max(0, box[0]), max(0, box[1]), min(img.width, box[2]), min(img.height, box[3])))
    small = ref.resize((ref.width // K, ref.height // K), Image.BOX)
    return max((img.resize(size, Image.LANCZOS, box=b) for b in boxes),
               key=lambda strip: agreement(strip.resize(small.size, Image.BOX), small))


def agreement(a, b):
    a, b = (np.asarray(x, dtype=np.float64).ravel() for x in (a, b))
    a, b = a - a.mean(), b - b.mean()
    return float((a * b).sum() / max(np.sqrt((a * a).sum() * (b * b).sum()), 1e-9))


def align(gen, ref, cell):
    """the cell of gen (at K times the size) that agrees best with ref (22x22 RGB): small shifts and scales"""
    cx, cy = cell
    best = (-2, None)
    for scale in (0.85, 0.9, 0.95, 1.0, 1.05, 1.1, 1.15):
        size = 22 * K * scale
        for dx in range(-32, 33, 4):
            for dy in range(-32, 33, 4):
                x0, y0 = cx * 22 * K + dx + (22 * K - size) / 2, cy * 22 * K + dy + (22 * K - size) / 2
                box = (x0, y0, x0 + size, y0 + size)
                if x0 < 0 or y0 < 0 or box[2] > gen.width or box[3] > gen.height:
                    continue
                small = gen.resize((22, 22), Image.BOX, box=box)
                score = agreement(small, ref)
                if score > best[0]:
                    best = (score, box)
    return best


def cut():
    """align every generated strip to its originals, cut the icons out, give them the original alpha, write the
    review images and the scores"""
    os.makedirs(os.path.join(WORK, 'review'), exist_ok=True)
    sheets = {name: bf.icon_sheet(folder, name) for folder, name in SHEETS}
    for name, s, ids in strips():
        stem = os.path.join(WORK, 'strips', f'{name}_{s:02d}')
        if not os.path.exists(stem + '_out.png'):
            continue
        dims, glyphs, sheet, _ = sheets[name]
        hd = os.path.join(WORK, 'hd', name)
        os.makedirs(hd, exist_ok=True)
        reject = set(int(x) for line in open(os.path.join(hd, 'reject.txt')) if not line.startswith('#') for x in line.split()) if os.path.exists(os.path.join(hd, 'reject.txt')) else set()
        gen = band(Image.open(stem + '_out.png'), Image.open(stem + '_in.png').convert('RGB'))
        scores = json.load(open(os.path.join(hd, 'scores.json'))) if os.path.exists(os.path.join(hd, 'scores.json')) else {}
        review = Image.new('RGB', (PER_ROW * 22 * K, ROWS * 22 * K * 2 + 8), (0, 0, 0))
        for i, n in enumerate(ids):
            g, cell = glyphs[n], (i % PER_ROW, i // PER_ROW)
            icon = sheet.crop((g['u'], g['v'], g['u'] + 22, g['v'] + 22))
            ref = Image.new('RGBA', (22, 22), BG + (255,))
            ref.alpha_composite(icon)
            score, box = align(gen, ref.convert('RGB'), cell)
            big = gen.resize((22 * K, 22 * K), Image.LANCZOS, box=box)
            alpha = np.asarray(icon.resize((22 * K, 22 * K), Image.LANCZOS), dtype=np.float64)[..., 3:4] / 255
            rgb = (np.asarray(big, dtype=np.float64) - np.array(BG) * (1 - alpha)) / np.maximum(alpha, 0.02)   # the background taken back out
            out = np.concatenate([np.clip(rgb, 0, 255), alpha * 255], axis=2).astype(np.uint8)
            path = os.path.join(hd, f'{n:03d}.png')
            if n in reject:
                if os.path.exists(path):
                    os.remove(path)
            else:
                Image.fromarray(out, 'RGBA').save(path)
            scores[f'{n:03d}'] = round(score, 3)
            x, y = cell[0] * 22 * K, cell[1] * 22 * K
            review.paste(ref.convert('RGB').resize((22 * K, 22 * K), Image.BILINEAR), (x, y))
            review.paste(big, (x, y + ROWS * 22 * K + 8))
        json.dump(scores, open(os.path.join(hd, 'scores.json'), 'w'), indent=0)
        review.save(os.path.join(WORK, 'review', f'{name}_{s:02d}.png'))
        low = [n for n in ids if scores[f'{n:03d}'] < 0.9]
        print(f'{name} strip {s}: {len(ids)} icons, lowest agreement {min(scores[f"{n:03d}"] for n in ids):.2f}' + (f', below 0.9: {low}' if low else ''))


if __name__ == '__main__':
    {'strips': lambda: print(len(strips()), 'strips'), 'run': run, 'cut': cut}[sys.argv[1]]()
