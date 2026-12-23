#!/usr/bin/env python3
"""Build a psplash boot GIF of a given size from the asteroid-media lossless frames.

Layout of the shipped GIFs (psplash-img-<panel>-<size>.gif): frames 0001-0024 of
400px-lossless-frames, logo size = 0.55 x panel width, durations 40/50 ms, one global
palette, background index = pure green (0,255,0). psplash's GIF decoder skips pixels of
the background colour, so green marks pixels that are never drawn. Only pixels that are
near black in every frame are keyed; everything else is painted in every frame, so no
frame leaves anything behind.

usage: make-psplash-gif.py <frames-dir> <size> <out.gif>
needs Python 3 with Pillow
"""
import sys, glob, os
from PIL import Image

DURATIONS = [40, 50, 40, 40, 40, 40] * 4
GREEN = (0, 255, 0)
DARK = 6  # r+g+b at or below this counts as background
KEY = 255  # palette index of the green key

def main(frames_dir, size, out):
    size = int(size)
    paths = sorted(glob.glob(os.path.join(frames_dir, "*.png")))[1:25]
    assert len(paths) == 24, len(paths)
    rgb = [Image.open(p).convert("RGB").resize((size, size), Image.LANCZOS) for p in paths]

    # pixels that are near black in every frame
    always_dark = bytearray(b"\x01") * (size * size)
    for f in rgb:
        px = f.tobytes()
        for i in range(size * size):
            if px[3 * i] + px[3 * i + 1] + px[3 * i + 2] > DARK:
                always_dark[i] = 0

    # one palette for all frames: 255 colours from a montage, slot 255 = green key
    montage = Image.new("RGB", (size, size * len(rgb)))
    for n, f in enumerate(rgb):
        montage.paste(f, (0, n * size))
    pal_img = montage.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pal = pal_img.getpalette()[:255 * 3]
    pal += [0, 0, 0] * (255 - len(pal) // 3)
    pal += list(GREEN)
    ref = Image.new("P", (1, 1)); ref.putpalette(pal)

    frames = []
    for f in rgb:
        idx = bytearray(f.quantize(palette=ref, dither=Image.Dither.NONE).tobytes())
        assert KEY not in idx
        for i in range(size * size):
            if always_dark[i]:
                idx[i] = KEY
        p = Image.frombytes("P", (size, size), bytes(idx))
        p.putpalette(pal)
        frames.append(p)
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=DURATIONS,
                   disposal=1, background=KEY, optimize=False)

if __name__ == "__main__":
    main(*sys.argv[1:])
