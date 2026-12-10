"""Compute relative glare metrics from webcam frames and ALS readings.

usage: python analyze.py <frames_dir> <out_dir> <label> [als_file]

Reads f_*.png in frames_dir, averages the last 30 (auto-exposure has settled by
then), finds near-clipped light sources, and writes:
  <out_dir>/<label>.json            metrics
  <out_dir>/<label>_annotated.jpg   downscaled frame with sources boxed
See docs/metrics.md for what each number means.
"""
import glob
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

CLIP = 245          # luma at or above this counts as a light source (0-255)
GRID = 4            # downsample factor for grouping bright pixels
MIN_CELLS = 3       # ignore specks smaller than this many grid cells
AVG_FRAMES = 30


def load_frames(frames_dir):
    paths = sorted(glob.glob(os.path.join(frames_dir, "f_*.png")))[-AVG_FRAMES:]
    if not paths:
        sys.exit(f"no frames in {frames_dir}")
    frames = [np.asarray(Image.open(p).convert("RGB"), dtype=np.float32) for p in paths]
    return np.mean(frames, axis=0)


def find_sources(luma):
    h, w = luma.shape
    g = GRID
    small = luma[: h // g * g, : w // g * g].reshape(h // g, g, w // g, g).max(axis=(1, 3))
    mask = small >= CLIP
    seen = np.zeros_like(mask)
    sources = []
    for y0, x0 in zip(*np.nonzero(mask)):
        if seen[y0, x0]:
            continue
        stack, cells = [(y0, x0)], []
        seen[y0, x0] = True
        while stack:
            y, x = stack.pop()
            cells.append((y, x))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < mask.shape[0] and 0 <= nx < mask.shape[1] and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    stack.append((ny, nx))
        if len(cells) < MIN_CELLS:
            continue
        ys, xs = zip(*cells)
        sources.append(dict(
            area_px=int(len(cells) * g * g),
            cx=int(np.mean(xs) * g), cy=int(np.mean(ys) * g),
            box=[int(min(xs) * g), int(min(ys) * g), int((max(xs) + 1) * g), int((max(ys) + 1) * g)],
        ))
    sources.sort(key=lambda s: -s["area_px"])
    return sources


def main():
    frames_dir, out_dir, label = sys.argv[1:4]
    als_file = sys.argv[4] if len(sys.argv) > 4 else None
    als = []
    if als_file and os.path.exists(als_file):
        als = [float(x) for x in open(als_file).read().split()]

    rgb = load_frames(frames_dir)
    luma = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]
    linear = (luma / 255.0) ** 2.2
    h, w = luma.shape
    sources = find_sources(luma)

    bg = max(float(np.median(linear)), 1e-3)
    source_frac = sum(s["area_px"] for s in sources) / (h * w)
    res = dict(
        label=label,
        als_lux_mean=round(float(np.mean(als)), 1) if als else None,
        als_lux_min=min(als) if als else None,
        als_lux_max=max(als) if als else None,
        cam_mean_luma=round(float(luma.mean()), 1),
        cam_median_luma=round(float(np.median(luma)), 1),
        clipped_pct=round(100 * float((luma >= CLIP).mean()), 3),
        clipped_pct_upper_half=round(100 * float((luma[: h // 2] >= CLIP).mean()), 3),
        contrast_p995_over_median=round(float(np.percentile(linear, 99.5)) / bg, 1),
        n_light_sources=len(sources),
        glare_index_rel=round(100 * source_frac / bg, 2),
        light_sources=sources[:10],
    )

    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, f"{label}.json"), "w") as f:
        json.dump(res, f, indent=1, ensure_ascii=False)

    im = Image.fromarray(rgb.astype(np.uint8))
    draw = ImageDraw.Draw(im)
    for i, s in enumerate(sources[:10]):
        draw.rectangle(s["box"], outline=(255, 0, 0), width=6)
        draw.text((s["box"][0], s["box"][3] + 4), f"#{i + 1}", fill=(255, 0, 0))
    im.thumbnail((960, 960))
    im.save(os.path.join(out_dir, f"{label}_annotated.jpg"), quality=85)

    print(json.dumps({k: v for k, v in res.items() if k != "light_sources"}, ensure_ascii=False, indent=1))
    for i, s in enumerate(sources[:10]):
        print(f"  #{i + 1} area={s['area_px']}px center=({s['cx']},{s['cy']})")


if __name__ == "__main__":
    main()
