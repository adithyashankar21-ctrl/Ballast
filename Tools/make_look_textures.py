"""
Generates the three source textures the comic look needs.

These are small, deterministic, and cheap to regenerate, so they are produced
by script rather than hand-painted and committed as art. Import targets:

    T_Ramp_3Band  -> Content/_Game/VFX   (no sRGB, no mips, clamp, nearest)
    T_Halftone    -> Content/_Game/VFX   (Effects group, wrap, 512)
    T_LUT_Act01   -> Content/_Game/VFX   (no sRGB, no mips, ColorLookupTable)

Run:  python make_look_textures.py
"""

import os

import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Art", "Generated")


def ramp_3band(path):
    """
    1x64 lighting ramp with three hard bands.

    The character material dots the normal against a light direction and
    samples this. Hard steps rather than a gradient are the entire point - a
    smooth ramp here just reproduces normal shading.
    """
    width, height = 64, 1
    # Band edges along the 0..1 dot product, and the value each band outputs.
    bands = [(0.00, 0.34), (0.42, 0.68), (0.55, 1.00)]

    row = np.zeros((height, width, 3), dtype=np.uint8)
    for x in range(width):
        t = x / (width - 1)
        value = bands[0][1]
        for edge, out in bands:
            if t >= edge:
                value = out
        row[0, x] = int(round(value * 255))

    Image.fromarray(row, "RGB").save(path)


def halftone(path, size=512, dots=32):
    """
    Tiling halftone dot grid, multiplied into shadow regions at 10-15 percent
    opacity. Kept subtle on purpose: at full strength it reads as a bug.
    """
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    cell = size / dots

    # Offset every other row by half a cell for the classic staggered screen.
    row_index = np.floor(y / cell)
    x_shifted = x + (row_index % 2) * (cell * 0.5)

    fx = (x_shifted % cell) / cell - 0.5
    fy = (y % cell) / cell - 0.5
    dist = np.sqrt(fx * fx + fy * fy)

    # Soft-edged dot, so it survives minification without aliasing to noise.
    radius = 0.32
    edge = 0.06
    dot = np.clip((dist - (radius - edge)) / edge, 0.0, 1.0)

    img = (dot * 255).astype(np.uint8)
    Image.fromarray(np.dstack([img] * 3), "RGB").save(path)


def lut_act01(path):
    """
    256x16 unwrapped colour grading LUT for Act 1: cold, desaturated, lifted
    blacks - the rain-soaked dock end of the game's arc.

    Acts 2 through 4 grade from this toward neutral; Act 5 phase 2 crosses to
    warm and clear. Each act's LUT is referenced from its PDA_BossData, so the
    whole visual arc is data, not new art.
    """
    slices, dim = 16, 16
    width, height = slices * dim, dim

    out = np.zeros((height, width, 3), dtype=np.float32)
    for b in range(slices):
        for g in range(dim):
            for r in range(dim):
                out[g, b * dim + r] = (r / (dim - 1), g / (dim - 1), b / (slices - 1))

    # Desaturate toward luminance.
    lum = (out * np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)).sum(axis=2, keepdims=True)
    out = out * 0.62 + lum * 0.38

    # Cool the image: pull red back, push blue forward.
    out *= np.array([0.90, 0.97, 1.12], dtype=np.float32)

    # Lift the blacks so shadows read as fog rather than holes, and pull the
    # highlights down so nothing clips in the rain.
    out = out * 0.88 + 0.055

    out = np.clip(out, 0.0, 1.0)
    Image.fromarray((out * 255).round().astype(np.uint8), "RGB").save(path)


def main():
    os.makedirs(OUT, exist_ok=True)
    targets = [
        ("T_Ramp_3Band.png", ramp_3band),
        ("T_Halftone.png", halftone),
        ("T_LUT_Act01.png", lut_act01),
    ]
    for name, fn in targets:
        path = os.path.normpath(os.path.join(OUT, name))
        fn(path)
        print("[ballast] %s  %d bytes" % (name, os.path.getsize(path)))


if __name__ == "__main__":
    main()
