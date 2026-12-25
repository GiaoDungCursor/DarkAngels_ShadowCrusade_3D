#!/usr/bin/env python3
"""
Process AI-generated chroma-key sprites and painted terrain textures
for Dark Angels: Shadow Crusade 3D (Godot 4.4 Forward+ Vulkan PBR).

Uses only Python stdlib + Pillow (PIL).
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import os
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image, ImageDraw, ImageFilter


def clamp(v: float, lo: float = 0.0, hi: float = 255.0) -> float:
    return lo if v < lo else (hi if v > hi else v)


def color_dist_magenta(r: int, g: int, b: int) -> float:
    """Perceptual chroma-key affinity to pure magenta (#FF00FF)."""
    # Excess magenta above green channel is super robust against slight JPEG/lighting drift
    excess = min(r, b) - g
    rb_balance = abs(r - b)
    if excess <= 0:
        return 999.0
    # Lower is more magenta-like
    return max(0.0, 255.0 - excess * 1.15 + rb_balance * 0.45)


def color_dist_green(r: int, g: int, b: int) -> float:
    """Perceptual chroma-key affinity to pure neon green (#00FF00)."""
    excess = g - max(r, b)
    rb_balance = abs(r - b)
    if excess <= 0:
        return 999.0
    return max(0.0, 255.0 - excess * 1.18 + rb_balance * 0.25)


def estimate_bg_color(img: Image.Image) -> Tuple[int, int, int]:
    """Sample the 4 corners (8x8 patches) to estimate actual chroma key color."""
    w, h = img.size
    px = img.load()
    rs, gs, bs = [], [], []
    patch = min(8, w // 4, h // 4)
    corners = [(0, 0), (w - patch, 0), (0, h - patch), (w - patch, h - patch)]
    for cx, cy in corners:
        for y in range(cy, cy + patch):
            for x in range(cx, cx + patch):
                r, g, b = px[x, y][:3]
                rs.append(r)
                gs.append(g)
                bs.append(b)
    rs.sort()
    gs.sort()
    bs.sort()
    mid = len(rs) // 2
    return (rs[mid], gs[mid], bs[mid])


def remove_chroma_key(
    src_path: str,
    mode: str,
    out_size: int = 512,
    pad_frac: float = 0.04,
) -> Image.Image:
    """
    Edge flood-fill + soft distance alpha + color despill + tight crop +
    bottom-center foot anchor inside a square RGBA canvas.
    """
    img = Image.open(src_path).convert("RGB")
    w, h = img.size
    px = img.load()

    # Sample actual background hue from corners
    br, bg, bb = estimate_bg_color(img)

    # Auto-verify mode from corners if needed
    if mode == "auto":
        mode = "green" if (bg > br + 40 and bg > bb + 40) else "magenta"

    def key_score(r: int, g: int, b: int) -> float:
        # Combine euclidean distance to measured corner bg with channel excess
        de = math.sqrt((r - br) ** 2 + (g - bg) ** 2 + (b - bb) ** 2)
        if mode == "magenta":
            ex = min(r, b) - g
            if ex > 35:
                return min(de, color_dist_magenta(r, g, b))
            return de + 80.0
        else:
            ex = g - max(r, b)
            if ex > 32:
                return min(de, color_dist_green(r, g, b))
            return de + 80.0

    # Thresholds tuned for AI JPEG chroma-key images
    hard_bg = 135.0 if mode == "magenta" else 130.0
    soft_edge = 185.0 if mode == "magenta" else 178.0

    # Flood-fill exterior background from border pixels so internal accents stay safe
    is_bg = bytearray(w * h)
    q = collections.deque()

    def try_seed(x: int, y: int) -> None:
        idx = y * w + x
        if is_bg[idx]:
            return
        r, g, b = px[x, y]
        if key_score(r, g, b) < soft_edge:
            is_bg[idx] = 1
            q.append((x, y))

    for x in range(w):
        try_seed(x, 0)
        try_seed(x, h - 1)
    for y in range(h):
        try_seed(0, y)
        try_seed(w - 1, y)

    while q:
        x, y = q.popleft()
        if x > 0:
            idx = y * w + (x - 1)
            if not is_bg[idx] and key_score(*px[x - 1, y]) < hard_bg:
                is_bg[idx] = 1
                q.append((x - 1, y))
        if x < w - 1:
            idx = y * w + (x + 1)
            if not is_bg[idx] and key_score(*px[x + 1, y]) < hard_bg:
                is_bg[idx] = 1
                q.append((x + 1, y))
        if y > 0:
            idx = (y - 1) * w + x
            if not is_bg[idx] and key_score(*px[x, y - 1]) < hard_bg:
                is_bg[idx] = 1
                q.append((x, y - 1))
        if y < h - 1:
            idx = (y + 1) * w + x
            if not is_bg[idx] and key_score(*px[x, y + 1]) < hard_bg:
                is_bg[idx] = 1
                q.append((x, y + 1))

    # Also remove very pure enclosed chroma-key holes (e.g. gaps between legs/arms/staff!)
    hole_thresh = 72.0 if mode == "magenta" else 68.0
    for y in range(h):
        row = y * w
        for x in range(w):
            if not is_bg[row + x]:
                r, g, b = px[x, y]
                if mode == "magenta":
                    if min(r, b) - g > 95 and abs(r - b) < 75 and key_score(r, g, b) < hole_thresh:
                        is_bg[row + x] = 1
                else:
                    if g - max(r, b) > 95 and abs(r - b) < 65 and key_score(r, g, b) < hole_thresh:
                        is_bg[row + x] = 1

    # Build RGBA output with soft edge transition & aggressive chroma despill
    rgba = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    opx = rgba.load()

    # Track pixels within 2px of background for despill & dark rim polish
    for y in range(h):
        row = y * w
        for x in range(w):
            idx = row + x
            if is_bg[idx]:
                opx[x, y] = (0, 0, 0, 0)
                continue

            r, g, b = px[x, y]
            # Check if adjacent to background (1-2 px boundary)
            near_bg = False
            for dy in (-2, -1, 0, 1, 2):
                ny = y + dy
                if ny < 0 or ny >= h:
                    near_bg = True
                    break
                nrow = ny * w
                for dx in (-2, -1, 0, 1, 2):
                    nx = x + dx
                    if nx < 0 or nx >= w or is_bg[nrow + nx]:
                        near_bg = True
                        break
                if near_bg:
                    break

            a = 255
            if near_bg:
                sc = key_score(r, g, b)
                if sc < soft_edge:
                    t = clamp((sc - hard_bg * 0.65) / max(1.0, soft_edge - hard_bg * 0.65), 0.0, 1.0)
                    a = int(t * 255.0)
                # Despill chromatic bleed from background
                if mode == "magenta":
                    excess = min(r, b) - g
                    if excess > 8:
                        spill = min(excess, 150) * (0.95 if a < 245 else 0.70)
                        r = int(clamp(r - spill))
                        b = int(clamp(b - spill))
                        # Gently darken outer semi-transparent halo so it blends like dark rim ink
                        if a < 210:
                            r = int(r * 0.65)
                            g = int(g * 0.65)
                            b = int(b * 0.65)
                else:
                    excess = g - max(r, b)
                    if excess > 8:
                        spill = min(excess, 150) * (0.95 if a < 245 else 0.70)
                        g = int(clamp(g - spill))
                        if a < 210:
                            r = int(r * 0.65)
                            g = int(g * 0.65)
                            b = int(b * 0.65)
                # Drop near-invisible specks
                if a < 36:
                    a = 0
            else:
                # Subtle interior despill for tiny bleed near edges
                if mode == "magenta":
                    excess = min(r, b) - g
                    if excess > 70 and abs(r - b) < 60:
                        spill = (excess - 70) * 0.55
                        r = int(clamp(r - spill))
                        b = int(clamp(b - spill))
                else:
                    excess = g - max(r, b)
                    if excess > 70 and abs(r - b) < 55:
                        g = int(clamp(g - (excess - 70) * 0.55))

            opx[x, y] = (r, g, b, a)

    # Remove tiny isolated dust speckles (< 35px connected components via fast bbox)
    alpha_mask = rgba.split()[3].point(lambda v: 255 if v > 40 else 0)
    # Tight bounding box on alpha > 40
    bbox = alpha_mask.getbbox()
    if bbox is None:
        return Image.new("RGBA", (out_size, out_size), (0, 0, 0, 0))

    cropped = rgba.crop(bbox)
    cw, ch = cropped.size

    # Fit inside out_size square anchored strictly at bottom-center (feet sit on y = out_size - bottom_pad)
    usable = int(out_size * (1.0 - pad_frac * 2.0))
    scale = min(usable / max(1, cw), usable / max(1, ch))
    nw = max(1, int(round(cw * scale)))
    nh = max(1, int(round(ch * scale)))
    resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)

    canvas = Image.new("RGBA", (out_size, out_size), (0, 0, 0, 0))
    ox = (out_size - nw) // 2
    bottom_pad = int(out_size * 0.025)
    oy = max(0, out_size - bottom_pad - nh)
    canvas.paste(resized, (ox, oy), resized)
    return canvas


def make_seamless_texture(src_path: str, size: int = 512) -> Tuple[Image.Image, Image.Image, Image.Image]:
    """
    Convert an AI overhead painted terrain texture into a seamless 512x512 PBR trio:
    (albedo_rgb, normal_rgb, roughness_l).
    """
    img = Image.open(src_path).convert("RGB").resize((size, size), Image.Resampling.LANCZOS)

    # Offset-and-crossfade technique guarantees seamless edges on both X and Y
    half = size // 2
    shifted = Image.new("RGB", (size, size))
    shifted.paste(img.crop((half, half, size, size)), (0, 0))
    shifted.paste(img.crop((0, half, half, size)), (half, 0))
    shifted.paste(img.crop((half, 0, size, half)), (0, half))
    shifted.paste(img.crop((0, 0, half, half)), (half, half))

    # Build smooth radial/diamond mask favoring original center and hiding offset seam
    mask = Image.new("L", (size, size), 0)
    mpx = mask.load()
    for y in range(size):
        dy = abs((y - half) / half)
        for x in range(size):
            dx = abs((x - half) / half)
            # Blend band near center cross where shifted seam sits
            d = max(dx, dy)
            # d=0 center (use original), d=1 edges (use shifted so wraps match!)
            t = clamp((1.0 - d) * 2.1, 0.0, 1.0)
            # Smoothstep
            t = t * t * (3.0 - 2.0 * t)
            mpx[x, y] = int(t * 255.0)

    albedo = Image.composite(img, shifted, mask)

    # Compute heightmap from luminance (subtle blur removes JPEG micro-noise)
    gray = albedo.convert("L")
    gray_smooth = gray.filter(ImageFilter.GaussianBlur(radius=0.8))
    gp = gray_smooth.load()

    # Tangent-space Sobel normal map (OpenGL +Y up)
    normal = Image.new("RGB", (size, size))
    n_px = normal.load()
    strength = 2.6
    for y in range(size):
        ym = (y - 1) % size
        yp = (y + 1) % size
        for x in range(size):
            xm = (x - 1) % size
            xp = (x + 1) % size
            tl = gp[xm, ym] / 255.0
            tc = gp[x, ym] / 255.0
            tr = gp[xp, ym] / 255.0
            ml = gp[xm, y] / 255.0
            mr = gp[xp, y] / 255.0
            bl = gp[xm, yp] / 255.0
            bc = gp[x, yp] / 255.0
            br = gp[xp, yp] / 255.0
            gx = (tr + 2.0 * mr + br) - (tl + 2.0 * ml + bl)
            gy = (bl + 2.0 * bc + br) - (tl + 2.0 * tc + tr)
            nx = -gx * strength
            ny = gy * strength
            nz = 1.0
            inv_len = 1.0 / math.sqrt(nx * nx + ny * ny + nz * nz)
            n_px[x, y] = (
                int(clamp((nx * inv_len * 0.5 + 0.5) * 255.0)),
                int(clamp((ny * inv_len * 0.5 + 0.5) * 255.0)),
                int(clamp((nz * inv_len * 0.5 + 0.5) * 255.0)),
            )

    # Roughness map: darker crevices are rougher (matte grime), brighter edges smoother
    rough = Image.new("L", (size, size))
    r_px = rough.load()
    for y in range(size):
        for x in range(size):
            lum = gp[x, y] / 255.0
            rv = clamp(232.0 - lum * 95.0, 95.0, 240.0)
            r_px[x, y] = int(rv)

    return albedo, normal, rough


def build_contact_sheet(entries: List[Tuple[str, Image.Image]], out_path: str) -> None:
    cols = 5
    cell = 220
    pad = 14
    label_h = 26
    rows = max(1, math.ceil(len(entries) / cols))
    sheet = Image.new("RGBA", (cols * (cell + pad) + pad, rows * (cell + label_h + pad) + pad), (20, 24, 30, 255))
    draw = ImageDraw.Draw(sheet)

    for i, (name, sprite) in enumerate(entries):
        col = i % cols
        row = i // cols
        x0 = pad + col * (cell + pad)
        y0 = pad + row * (cell + label_h + pad)
        # Checker dark background inside each cell so edge artifacts/halos are super obvious
        draw.rectangle([x0, y0, x0 + cell, y0 + cell], fill=(34, 38, 46, 255), outline=(120, 100, 48, 255), width=1)
        sq = 22
        for cy in range(0, cell, sq):
            for cx in range(0, cell, sq):
                if ((cx // sq) + (cy // sq)) % 2 == 0:
                    draw.rectangle([x0 + cx, y0 + cy, min(x0 + cx + sq, x0 + cell), min(y0 + cy + sq, y0 + cell)], fill=(26, 29, 36, 255))
        thumb = sprite.resize((cell - 8, cell - 8), Image.Resampling.LANCZOS)
        sheet.paste(thumb, (x0 + 4, y0 + 4), thumb)
        # Ground baseline indicator
        draw.line([x0 + 16, y0 + cell - 6, x0 + cell - 16, y0 + cell - 6], fill=(212, 175, 55, 180), width=1)
        draw.text((x0 + 6, y0 + cell + 6), name, fill=(235, 224, 195, 255))

    sheet.convert("RGB").save(out_path)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True, help="JSON mapping asset specs")
    parser.add_argument("--project-root", required=True)
    parser.add_argument("--contact-sheet", required=True)
    args = parser.parse_args()

    with open(args.manifest, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    root = Path(args.project_root)
    units_dir = root / "assets" / "sprites" / "units"
    props_dir = root / "assets" / "sprites" / "props"
    tex_dir = root / "assets" / "textures"
    units_dir.mkdir(parents=True, exist_ok=True)
    props_dir.mkdir(parents=True, exist_ok=True)
    tex_dir.mkdir(parents=True, exist_ok=True)

    sheet_entries: List[Tuple[str, Image.Image]] = []

    for item in manifest.get("units", []):
        name = item["name"]
        src = item["src"]
        mode = item.get("mode", "auto")
        size = int(item.get("size", 512))
        out_img = remove_chroma_key(src, mode=mode, out_size=size)
        out_path = units_dir / f"{name}.png"
        out_img.save(out_path)
        sheet_entries.append((name, out_img))
        print(f"[UNIT] {name} ({mode}, {size}px) -> {out_path}")

    for item in manifest.get("props", []):
        name = item["name"]
        src = item["src"]
        mode = item.get("mode", "auto")
        size = int(item.get("size", 512))
        out_img = remove_chroma_key(src, mode=mode, out_size=size)
        out_path = props_dir / f"{name}.png"
        out_img.save(out_path)
        sheet_entries.append((name, out_img))
        print(f"[PROP] {name} ({mode}, {size}px) -> {out_path}")

    for item in manifest.get("textures", []):
        name = item["name"]
        src = item["src"]
        alb, nrm, rgh = make_seamless_texture(src, size=512)
        alb.save(tex_dir / f"{name}_albedo.png")
        nrm.save(tex_dir / f"{name}_normal.png")
        rgh.save(tex_dir / f"{name}_rough.png")
        print(f"[TEX ] {name} -> albedo/normal/rough (512x512 seamless)")

    os.makedirs(os.path.dirname(args.contact_sheet), exist_ok=True)
    build_contact_sheet(sheet_entries, args.contact_sheet)
    print(f"[SHEET] Saved contact sheet -> {args.contact_sheet}")


if __name__ == "__main__":
    main()
