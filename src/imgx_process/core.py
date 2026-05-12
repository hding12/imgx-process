#!/usr/bin/env python3
"""imgx-process core: find-regions, fill-regions, split_image."""

import json
import os
import subprocess
from PIL import Image, ImageDraw


def find_regions(image_path, threshold=240, min_area=5000, stride=5):
    """Find connected content regions in an image.

    Uses flood-fill to find non-background connected components,
    then merges overlapping bounding boxes.

    Returns list of {x, y, width, height} dicts, sorted top-left.
    """
    img = Image.open(image_path)
    w, h = img.size
    pixels = img.load()
    visited = [[False] * w for _ in range(h)]

    def is_content(x, y):
        r, g, b = pixels[x, y]
        return not (r > threshold and g > threshold and b > threshold)

    def flood_fill(sx, sy):
        stack = [(sx, sy)]
        component = []
        while stack:
            x, y = stack.pop()
            if x < 0 or x >= w or y < 0 or y >= h:
                continue
            if visited[y][x]:
                continue
            if not is_content(x, y):
                continue
            visited[y][x] = True
            component.append((x, y))
            stack.extend([(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)])
        return component

    components = []
    for y in range(0, h, stride):
        for x in range(0, w, stride):
            if not visited[y][x] and is_content(x, y):
                comp = flood_fill(x, y)
                if len(comp) >= min_area:
                    xs = [p[0] for p in comp]
                    ys = [p[1] for p in comp]
                    components.append((min(xs), min(ys), max(xs) + 1, max(ys) + 1))

    # Merge overlapping bounding boxes
    merged = []
    for comp in sorted(components, key=lambda b: (b[1], b[0])):
        x1, y1, x2, y2 = comp
        merged_with = None
        for i, (ex1, ey1, ex2, ey2) in enumerate(merged):
            if x1 < ex2 and x2 > ex1 and y1 < ey2 and y2 > ey1:
                merged[i] = (
                    min(ex1, x1), min(ey1, y1),
                    max(ex2, x2), max(ey2, y2),
                )
                merged_with = i
                break
        if merged_with is None:
            merged.append(comp)

    regions = [
        {"x": x1, "y": y1, "width": x2 - x1, "height": y2 - y1}
        for x1, y1, x2, y2 in merged
    ]
    regions.sort(key=lambda r: (r["y"], r["x"]))
    return regions


def fill_regions(image_path, regions, output_path, pad=3, method="sample"):
    """Fill specified regions with surrounding color.

    method='sample': sample surrounding pixels, use median color.
    method='white': fill with white.
    """
    img = Image.open(image_path)
    pix = img.load()
    draw = ImageDraw.Draw(img)
    w, h = img.size

    for r in regions:
        x, y, rw, rh = r["x"], r["y"], r["width"], r["height"]
        x, y = max(0, x), max(0, y)
        rw, rh = min(rw, w - x), min(rh, h - y)
        if rw <= 0 or rh <= 0:
            continue

        if method == "white":
            fill_color = (255, 255, 255)
        else:
            colors = []
            border = 10
            for sy in range(max(0, y - border), min(h, y + rh + border), 3):
                for sx in range(max(0, x - border), min(w, x + rw + border), 3):
                    if not (x - 2 <= sx < x + rw + 2 and y - 2 <= sy < y + rh + 2):
                        rv, gv, bv = pix[sx, sy]
                        colors.append((rv, gv, bv))
            if colors:
                colors.sort(key=lambda c: c[0] + c[1] + c[2])
                fill_color = colors[len(colors) // 2]
            else:
                fill_color = (255, 255, 255)

        draw.rectangle([x - pad, y - pad, x + rw + pad, y + rh + pad], fill=fill_color)

    img.save(output_path)


def split_image(image_path, output_dir, threshold=240, min_area=5000,
                imgx_path="imgx", output_format="png", dry_run=False):
    """Detect regions and split into individual images via imgx crop-rect."""
    os.makedirs(output_dir, exist_ok=True)

    regions = find_regions(image_path, threshold, min_area)
    basename = os.path.splitext(os.path.basename(image_path))[0]
    results = []

    for i, r in enumerate(regions):
        suffix = f"_R{i + 1}"
        cmd = [
            imgx_path, "run", image_path,
            "--use", f"crop-rect,x={r['x']},y={r['y']},width={r['width']},height={r['height']}",
            "--use", f"to-{output_format}",
            "--use", f"out-dir,path={output_dir}",
            "--use", f"suffix,value={suffix}",
        ]

        entry = {
            "file": f"{basename}_R{i + 1}.{output_format}",
            "x": r["x"], "y": r["y"],
            "width": r["width"], "height": r["height"],
        }

        if dry_run:
            print(f"[DRY RUN] {' '.join(cmd)}")
        else:
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode != 0:
                entry["error"] = result.stderr.strip()

        results.append(entry)

    return {"input": image_path, "regions": results, "output_dir": output_dir}
