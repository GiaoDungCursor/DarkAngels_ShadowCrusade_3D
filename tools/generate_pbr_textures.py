"""Procedural seamless PBR texture generator for Dark Angels: Shadow Crusade 3D.

Uses only Python stdlib + Pillow (no numpy required).
Generates 18 textures into assets/textures/:
  - ash_stone_{albedo,normal,rough}.png (512x512)
  - catacomb_steel_{albedo,normal,rough}.png (512x512)
  - basilica_marble_{albedo,normal,rough}.png (512x512)
  - warp_obsidian_{albedo,normal,rough}.png (512x512)
  - gothic_wall_{albedo,normal,rough}.png (512x512)
  - ceramite_{normal,rough}.png (512x512)
  - crater_decal.png (256x256 RGBA)
"""

from __future__ import annotations

import math
import os
import random
import time
from PIL import Image, ImageChops, ImageDraw, ImageFilter

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
OUT_DIR = os.path.join(PROJECT_ROOT, "assets", "textures")

SIZE = 512
DECAL_SIZE = 256


# ---------------------------------------------------------------------------
# Fast tileable noise & image utilities
# ---------------------------------------------------------------------------

def clamp01(v: float) -> float:
    if v < 0.0:
        return 0.0
    if v > 1.0:
        return 1.0
    return v


def clamp_byte(v: float) -> int:
    iv = int(v + 0.5)
    if iv < 0:
        return 0
    if iv > 255:
        return 255
    return iv


def smoothstep(e0: float, e1: float, x: float) -> float:
    if e1 == e0:
        return 0.0
    t = clamp01((x - e0) / (e1 - e0))
    return t * t * (3.0 - 2.0 * t)


def tileable_value_layer(size: int, grid: int, rng: random.Random) -> bytes:
    """Create a perfectly seamless tileable noise layer of size x size (bytes 0..255).

    Uses wrap-padded bicubic upsampling so opposite edges match continuously.
    Requires grid to divide size cleanly for exact periodicity.
    """
    if grid >= size:
        return bytes(rng.randrange(256) for _ in range(size * size))

    base = [rng.randrange(256) for _ in range(grid * grid)]
    pad = 2
    pw = grid + 2 * pad
    padded = bytearray(pw * pw)
    for y in range(pw):
        sy = (y - pad) % grid
        row_off = y * pw
        s_off = sy * grid
        for x in range(pw):
            sx = (x - pad) % grid
            padded[row_off + x] = base[s_off + sx]

    img = Image.frombytes("L", (pw, pw), bytes(padded))
    scale = size / grid
    up_w = int(round(pw * scale))
    up = img.resize((up_w, up_w), Image.Resampling.BICUBIC)
    c0 = int(round(pad * scale))
    cropped = up.crop((c0, c0, c0 + size, c0 + size))
    return cropped.tobytes()


def tileable_fbm(
    size: int,
    octaves: list[tuple[int, float]],
    seed: int,
) -> list[float]:
    """Return normalized [0..1] tileable fBm noise list of length size*size."""
    rng = random.Random(seed)
    total_w = sum(w for _, w in octaves)
    acc = [0.0] * (size * size)
    for grid, weight in octaves:
        layer = tileable_value_layer(size, grid, rng)
        factor = (weight / total_w) / 255.0
        for i in range(size * size):
            acc[i] += layer[i] * factor
    return acc


def tileable_directional_streak(
    size: int,
    gx: int,
    gy: int,
    seed: int,
) -> bytes:
    """Create anisotropic tileable brushed streaks (gx != gy)."""
    rng = random.Random(seed)
    base = [rng.randrange(256) for _ in range(gx * gy)]
    pad = 2
    pw = gx + 2 * pad
    ph = gy + 2 * pad
    padded = bytearray(pw * ph)
    for y in range(ph):
        sy = (y - pad) % gy
        for x in range(pw):
            sx = (x - pad) % gx
            padded[y * pw + x] = base[sy * gx + sx]
    img = Image.frombytes("L", (pw, ph), bytes(padded))
    sx_f = size / gx
    sy_f = size / gy
    up = img.resize((int(round(pw * sx_f)), int(round(ph * sy_f))), Image.Resampling.BICUBIC)
    cx = int(round(pad * sx_f))
    cy = int(round(pad * sy_f))
    return up.crop((cx, cy, cx + size, cy + size)).tobytes()


def tileable_gaussian_blur(img: Image.Image, radius: float) -> Image.Image:
    """Gaussian blur that wraps seamlessly across image edges."""
    if radius <= 0.0:
        return img
    w, h = img.size
    pad = max(4, int(math.ceil(radius * 3.0)))
    big = Image.new(img.mode, (w + 2 * pad, h + 2 * pad))
    # Tile 3x3 and crop centered padded window
    for oy in (-h, 0, h):
        for ox in (-w, 0, w):
            big.paste(img, (pad + ox, pad + oy))
    blurred = big.filter(ImageFilter.GaussianBlur(radius=radius))
    return blurred.crop((pad, pad, pad + w, pad + h))


def height_to_normal(height: list[float], size: int, strength: float) -> Image.Image:
    """Compute seamless OpenGL tangent-space (+X right, +Y up, +Z out) normal map."""
    out = bytearray(size * size * 3)
    s = size
    # Scale gradient so strength feels intuitive (~2-12)
    k = strength
    for y in range(s):
        ym = ((y - 1) % s) * s
        y0 = y * s
        yp = ((y + 1) % s) * s
        row_out = y * s * 3
        for x in range(s):
            xm = (x - 1) % s
            xp = (x + 1) % s
            tl = height[ym + xm]
            tc = height[ym + x]
            tr = height[ym + xp]
            ml = height[y0 + xm]
            mr = height[y0 + xp]
            bl = height[yp + xm]
            bc = height[yp + x]
            br = height[yp + xp]

            dx = (tr + 2.0 * mr + br) - (tl + 2.0 * ml + bl)
            dy = (bl + 2.0 * bc + br) - (tl + 2.0 * tc + tr)

            # OpenGL normal: nx = -dH/dx, ny = +dH/dy_image (since +Y is up), nz = 1
            nx = -dx * k
            ny = dy * k
            nz = 1.0
            inv_len = 1.0 / math.sqrt(nx * nx + ny * ny + nz * nz)
            oi = row_out + x * 3
            out[oi] = clamp_byte((nx * inv_len * 0.5 + 0.5) * 255.0)
            out[oi + 1] = clamp_byte((ny * inv_len * 0.5 + 0.5) * 255.0)
            out[oi + 2] = clamp_byte((nz * inv_len * 0.5 + 0.5) * 255.0)
    return Image.frombytes("RGB", (s, s), bytes(out))


def floats_to_l(vals: list[float], size: int) -> Image.Image:
    buf = bytearray(clamp_byte(v * 255.0) for v in vals)
    return Image.frombytes("L", (size, size), bytes(buf))


def draw_wrapped_line(
    draw: ImageDraw.ImageDraw,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    fill: int,
    width: int,
    size: int,
) -> None:
    """Draw a line wrapped across tile edges for seamlessness."""
    for oy in (-size, 0, size):
        for ox in (-size, 0, size):
            draw.line((x0 + ox, y0 + oy, x1 + ox, y1 + oy), fill=fill, width=width)


def add_tileable_cracks(
    size: int,
    num_cracks: int,
    steps_range: tuple[int, int],
    width_range: tuple[int, int],
    seed: int,
    blur: float = 0.7,
) -> list[float]:
    """Generate a seamless crack mask in [0..1] (1 = deepest crack)."""
    rng = random.Random(seed)
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    for _ in range(num_cracks):
        x = rng.uniform(0.0, size)
        y = rng.uniform(0.0, size)
        angle = rng.uniform(0.0, math.tau)
        steps = rng.randint(steps_range[0], steps_range[1])
        w = rng.randint(width_range[0], width_range[1])
        val = rng.randint(155, 255)
        for s_idx in range(steps):
            seg_len = rng.uniform(6.0, 18.0)
            angle += rng.uniform(-0.62, 0.62)
            nx = x + math.cos(angle) * seg_len
            ny = y + math.sin(angle) * seg_len
            cur_v = int(val * (1.0 - 0.55 * (s_idx / max(1, steps))))
            draw_wrapped_line(draw, x, y, nx, ny, cur_v, w, size)
            # Occasional fork branch
            if rng.random() < 0.14 and s_idx < steps - 2:
                fa = angle + rng.choice([-1.0, 1.0]) * rng.uniform(0.45, 0.95)
                fx, fy = nx, ny
                for _ in range(rng.randint(2, 5)):
                    fl = rng.uniform(5.0, 12.0)
                    fa += rng.uniform(-0.5, 0.5)
                    fnx = fx + math.cos(fa) * fl
                    fny = fy + math.sin(fa) * fl
                    draw_wrapped_line(draw, fx, fy, fnx, fny, int(cur_v * 0.72), 1, size)
                    fx, fy = fnx % size, fny % size
            x, y = nx % size, ny % size
    if blur > 0.0:
        mask = tileable_gaussian_blur(mask, blur)
    raw = mask.tobytes()
    return [b / 255.0 for b in raw]


def save_png(img: Image.Image, filename: str) -> None:
    path = os.path.join(OUT_DIR, filename)
    img.save(path, format="PNG", optimize=False)


# ---------------------------------------------------------------------------
# 1. ash_stone — weathered dark volcanic ash flagstones
# ---------------------------------------------------------------------------

def gen_ash_stone() -> None:
    s = SIZE
    rng = random.Random(101)
    n_macro = tileable_fbm(s, [(4, 0.5), (8, 0.3), (16, 0.2)], 102)
    n_mid = tileable_fbm(s, [(16, 0.45), (32, 0.35), (64, 0.20)], 103)
    n_grain = tileable_fbm(s, [(64, 0.4), (128, 0.35), (256, 0.25)], 104)
    n_scorch = tileable_fbm(s, [(8, 0.6), (16, 0.4)], 105)
    cracks = add_tileable_cracks(s, 18, (8, 18), (1, 2), seed=106, blur=0.8)

    rows = 4
    cols = 4
    row_h = s // rows
    col_w = s // cols
    # Random per-row stagger (multiples of half-tile / quarter-tile for seamless wrap)
    row_shifts = [0, col_w // 2, col_w // 4, (col_w * 3) // 4]
    stone_tone = [[rng.uniform(-0.12, 0.14) for _ in range(cols)] for _ in range(rows)]
    stone_height = [[rng.uniform(-0.08, 0.08) for _ in range(cols)] for _ in range(rows)]
    stone_warm = [[rng.uniform(-0.04, 0.06) for _ in range(cols)] for _ in range(rows)]

    # Slightly organic mortar width
    albedo = bytearray(s * s * 3)
    height = [0.0] * (s * s)
    rough = [0.0] * (s * s)

    for y in range(s):
        row = y // row_h
        ly = y % row_h
        dy_edge = min(ly, row_h - 1 - ly)
        shift = row_shifts[row]
        yoff = y * s
        for x in range(s):
            idx = yoff + x
            # Slight coordinate warp from mid noise for organic chipped seams
            w_val = (n_mid[idx] - 0.5) * 6.0
            sx = (x + shift + int(w_val * 0.55)) % s
            sy_edge = dy_edge + w_val * 0.45
            col = sx // col_w
            lx = sx % col_w
            dx_edge = min(lx, col_w - 1 - lx)
            d_edge = min(dx_edge, sy_edge)

            # Mortar & bevel profile
            mortar_w = 4.0
            bevel_w = 11.0
            if d_edge < mortar_w:
                tile_mask = 0.0
                bevel = 0.0
            elif d_edge < mortar_w + bevel_w:
                t = smoothstep(mortar_w, mortar_w + bevel_w, d_edge)
                tile_mask = t
                bevel = t
            else:
                tile_mask = 1.0
                bevel = 1.0

            st_h = stone_height[row][col]
            st_t = stone_tone[row][col]
            st_w = stone_warm[row][col]
            cr = cracks[idx]
            grain = n_grain[idx]
            macro = n_macro[idx]
            mid = n_mid[idx]
            scorch = smoothstep(0.60, 0.88, n_scorch[idx])

            # Height assembly
            surface_h = (
                0.76
                + st_h
                + (mid - 0.5) * 0.14
                + (grain - 0.5) * 0.09
                - cr * 0.34
            )
            h = (0.14 + (grain - 0.5) * 0.06) * (1.0 - bevel) + surface_h * bevel
            height[idx] = clamp01(h)

            # Warm ash dust settling in mortar, cracks, and subtle low spots
            dust = clamp01((1.0 - tile_mask) * 0.82 + cr * 0.55 + max(0.0, 0.48 - mid) * 0.45)
            # Fine mineral speckle
            speck = 1.0 + (grain - 0.5) * 0.28

            base_r = (60.0 + st_t * 68.0 + (macro - 0.5) * 26.0 + st_w * 40.0) * speck
            base_g = (58.0 + st_t * 64.0 + (macro - 0.5) * 24.0 + st_w * 20.0) * speck
            base_b = (56.0 + st_t * 60.0 + (macro - 0.5) * 22.0 - st_w * 15.0) * speck

            # Scorch darkening patches
            scorch_f = 1.0 - scorch * 0.46
            base_r *= scorch_f
            base_g *= scorch_f * 0.96
            base_b *= scorch_f * 0.92

            # Slight pale edge wear along bevel top
            edge_wear = smoothstep(mortar_w + bevel_w - 4.0, mortar_w + bevel_w, d_edge) * (
                1.0 - smoothstep(mortar_w + bevel_w, mortar_w + bevel_w + 5.0, d_edge)
            )
            base_r += edge_wear * 16.0
            base_g += edge_wear * 15.0
            base_b += edge_wear * 13.0

            # Warm ash dust color in crevices / dark mortar underneath
            mortar_ao = 0.42 + 0.58 * tile_mask
            r = base_r * mortar_ao + dust * (74.0 - base_r * mortar_ao) * 0.34
            g = base_g * mortar_ao + dust * (66.0 - base_g * mortar_ao) * 0.34
            b = base_b * mortar_ao + dust * (58.0 - base_b * mortar_ao) * 0.34

            # Deepest crack darkening
            cr_dk = 1.0 - cr * 0.62
            ai = idx * 3
            albedo[ai] = clamp_byte(r * cr_dk)
            albedo[ai + 1] = clamp_byte(g * cr_dk)
            albedo[ai + 2] = clamp_byte(b * cr_dk)

            # Roughness: matte stone, extra matte dust/mortar, slightly smoother edges
            rv = (
                0.82
                + (grain - 0.5) * 0.14
                + dust * 0.13
                + scorch * 0.08
                - edge_wear * 0.16
            )
            rough[idx] = clamp01(rv)

    save_png(Image.frombytes("RGB", (s, s), bytes(albedo)), "ash_stone_albedo.png")
    save_png(height_to_normal(height, s, strength=3.6), "ash_stone_normal.png")
    save_png(floats_to_l(rough, s), "ash_stone_rough.png")


# ---------------------------------------------------------------------------
# 2. catacomb_steel — industrial dark riveted steel deck plating + diamond tread
# ---------------------------------------------------------------------------

def gen_catacomb_steel() -> None:
    s = SIZE
    n_grime = tileable_fbm(s, [(8, 0.45), (16, 0.35), (32, 0.20)], 201)
    n_fine = tileable_fbm(s, [(32, 0.4), (64, 0.35), (128, 0.25)], 202)
    n_rust = tileable_fbm(s, [(8, 0.5), (16, 0.3), (32, 0.2)], 203)
    brush_x = tileable_directional_streak(s, 16, 256, 204)
    brush_y = tileable_directional_streak(s, 256, 16, 205)

    plates = 2
    ps = s // plates  # 256 per plate

    # Precompute rivet centers within a single plate
    rivets: list[tuple[float, float]] = []
    margin = 18.0
    n_riv = 5
    for i in range(n_riv):
        t = margin + (ps - 2.0 * margin) * (i / (n_riv - 1))
        rivets.append((t, margin))
        rivets.append((t, ps - margin))
        if 0 < i < n_riv - 1:
            rivets.append((margin, t))
            rivets.append((ps - margin, t))

    albedo = bytearray(s * s * 3)
    height = [0.0] * (s * s)
    rough = [0.0] * (s * s)

    rivet_r = 6.2
    tread_pitch = 32.0

    for y in range(s):
        py = y // ps
        ly = y % ps
        yoff = y * s
        for x in range(s):
            px = x // ps
            lx = x % ps
            idx = yoff + x

            dx_edge = min(lx, ps - 1 - lx)
            dy_edge = min(ly, ps - 1 - ly)
            d_edge = min(dx_edge, dy_edge)

            # Recessed seam between plates
            seam_w = 4.0
            border_w = 34.0
            if d_edge < seam_w:
                h_plate = 0.08
                in_seam = 1.0 - smoothstep(0.0, seam_w, d_edge)
                on_border = 0.0
                edge_wear = 0.0
            elif d_edge < seam_w + 5.0:
                t = smoothstep(seam_w, seam_w + 5.0, d_edge)
                h_plate = 0.08 + 0.56 * t
                in_seam = 1.0 - t
                on_border = 1.0
                edge_wear = t * 0.9
            elif d_edge < border_w:
                h_plate = 0.64
                in_seam = 0.0
                on_border = 1.0
                edge_wear = 1.0 - smoothstep(seam_w + 5.0, seam_w + 15.0, d_edge)
            elif d_edge < border_w + 3.0:
                # Slight recessed inner panel groove framing the tread zone
                t = abs(d_edge - (border_w + 1.5)) / 1.5
                h_plate = 0.50 + 0.08 * t
                in_seam = (1.0 - t) * 0.45
                on_border = 0.0
                edge_wear = 0.0
            else:
                h_plate = 0.58
                in_seam = 0.0
                on_border = 0.0
                edge_wear = 0.0

            # Diamond tread inside inner plate area
            tread_h = 0.0
            tread_top = 0.0
            if d_edge >= border_w + 3.0:
                gx = int(lx // tread_pitch)
                gy = int(ly // tread_pitch)
                cx = (lx % tread_pitch) / tread_pitch - 0.5
                cy = (ly % tread_pitch) / tread_pitch - 0.5
                # Alternate +45 / -45 orientation like real deck plate
                if (gx + gy + px + py) % 2 == 0:
                    u = (cx + cy) * 0.7071
                    v = (cx - cy) * 0.7071
                else:
                    u = (cx - cy) * 0.7071
                    v = (cx + cy) * 0.7071
                # Elongated lozenge diamond shape
                dist_d = abs(u) / 0.38 + abs(v) / 0.21
                if dist_d < 1.0:
                    tread_h = smoothstep(1.0, 0.30, dist_d) * 0.30
                    tread_top = smoothstep(0.78, 0.22, dist_d)

            # Hemispherical rivets along plate border
            rivet_h = 0.0
            rivet_mask = 0.0
            if on_border > 0.5:
                for rx, ry in rivets:
                    ddx = lx - rx
                    ddy = ly - ry
                    if abs(ddx) <= rivet_r + 1.5 and abs(ddy) <= rivet_r + 1.5:
                        dist = math.sqrt(ddx * ddx + ddy * ddy)
                        if dist < rivet_r:
                            nd = dist / rivet_r
                            dome = math.sqrt(max(0.0, 1.0 - nd * nd))
                            if dome > rivet_h:
                                rivet_h = dome * 0.30
                                rivet_mask = smoothstep(1.0, 0.7, nd)
                        elif dist < rivet_r + 1.4:
                            # Tiny AO collar around rivet base
                            in_seam = max(in_seam, (1.0 - (dist - rivet_r) / 1.4) * 0.45)

            # Subtle brushed metal micro-grain
            bval = brush_x[idx] if (px + py) % 2 == 0 else brush_y[idx]
            brush = (bval / 255.0 - 0.5) * 0.032
            fine = (n_fine[idx] - 0.5) * 0.04

            height[idx] = clamp01(h_plate + tread_h + rivet_h + brush + fine * 0.5)

            # Corner & seam grime/rust accumulation
            corner_prox = smoothstep(95.0, 10.0, math.sqrt(dx_edge * dx_edge + dy_edge * dy_edge))
            seam_prox = smoothstep(32.0, 3.0, d_edge)
            grime = clamp01(
                (corner_prox * 0.78 + seam_prox * 0.38) * (0.45 + n_grime[idx] * 0.9)
                - tread_top * 0.5
                - rivet_mask * 0.5
            )
            rust = clamp01(grime * smoothstep(0.46, 0.80, n_rust[idx]) * 1.25)

            # Base steel plate tone with subtle plate-to-plate variance
            plate_var = ((px * 3 + py * 5) % 4 - 1.5) * 4.5
            r = 56.0 + plate_var + (bval / 255.0 - 0.5) * 9.0 + (n_fine[idx] - 0.5) * 14.0
            g = 61.0 + plate_var + (bval / 255.0 - 0.5) * 9.0 + (n_fine[idx] - 0.5) * 14.0
            b = 67.0 + plate_var + (bval / 255.0 - 0.5) * 10.0 + (n_fine[idx] - 0.5) * 15.0

            # Bright worn metallic edges, diamond crowns, rivet tops
            wear = clamp01(edge_wear * 0.82 + tread_top * 0.65 + rivet_mask * 0.72)
            r += wear * 44.0
            g += wear * 46.0
            b += wear * 48.0

            # Apply oil grime (dark cool-brown) and subtle rust
            oil_f = 1.0 - grime * 0.42
            r *= oil_f
            g *= oil_f * 0.96
            b *= oil_f * 0.90
            r = r * (1.0 - rust * 0.62) + 86.0 * (rust * 0.62)
            g = g * (1.0 - rust * 0.62) + 46.0 * (rust * 0.62)
            b = b * (1.0 - rust * 0.62) + 28.0 * (rust * 0.62)

            # Seam AO
            ao = 1.0 - in_seam * 0.70
            ai = idx * 3
            albedo[ai] = clamp_byte(r * ao)
            albedo[ai + 1] = clamp_byte(g * ao)
            albedo[ai + 2] = clamp_byte(b * ao)

            # Roughness: worn steel shiny, deck plate satin-matte, rust/oil rough
            rv = (
                0.58
                + (n_fine[idx] - 0.5) * 0.12
                - wear * 0.25
                + grime * 0.22
                + rust * 0.28
                + in_seam * 0.22
            )
            rough[idx] = clamp01(rv)

    save_png(Image.frombytes("RGB", (s, s), bytes(albedo)), "catacomb_steel_albedo.png")
    save_png(height_to_normal(height, s, strength=4.2), "catacomb_steel_normal.png")
    save_png(floats_to_l(rough, s), "catacomb_steel_rough.png")


# ---------------------------------------------------------------------------
# 3. basilica_marble — gothic alternating obsidian & bone marble cathedral tiles
# ---------------------------------------------------------------------------

def gen_basilica_marble() -> None:
    s = SIZE
    rng = random.Random(301)
    n_warp_x = tileable_fbm(s, [(4, 0.45), (8, 0.3), (16, 0.15), (32, 0.10)], 302)
    n_warp_y = tileable_fbm(s, [(4, 0.45), (8, 0.3), (16, 0.15), (32, 0.10)], 303)
    n_cloud = tileable_fbm(s, [(8, 0.45), (16, 0.35), (32, 0.20)], 304)
    n_micro = tileable_fbm(s, [(64, 0.5), (128, 0.5)], 305)
    cracks = add_tileable_cracks(s, 14, (8, 16), (1, 1), seed=306, blur=0.55)

    tiles = 4
    ts = s // tiles  # 128 per tile
    tile_seed = [[rng.uniform(0.0, 10.0) for _ in range(tiles)] for _ in range(tiles)]
    tile_tone = [[rng.uniform(-0.07, 0.07) for _ in range(tiles)] for _ in range(tiles)]

    albedo = bytearray(s * s * 3)
    height = [0.0] * (s * s)
    rough = [0.0] * (s * s)

    tau = math.tau
    for y in range(s):
        ty = y // ts
        ly = y % ts
        dy_edge = min(ly, ts - 1 - ly)
        yoff = y * s
        for x in range(s):
            tx = x // ts
            lx = x % ts
            dx_edge = min(lx, ts - 1 - lx)
            d_edge = min(dx_edge, dy_edge)
            idx = yoff + x

            is_bone = (tx + ty) % 2 == 0
            ph = tile_seed[ty][tx]
            tt = tile_tone[ty][tx]

            # Tile bevel & mortar
            seam_w = 2.0
            bevel_w = 5.5
            if d_edge < seam_w:
                tile_m = 0.0
                h = 0.18
            elif d_edge < seam_w + bevel_w:
                t = smoothstep(seam_w, seam_w + bevel_w, d_edge)
                tile_m = t
                h = 0.18 + 0.64 * t
            else:
                tile_m = 1.0
                h = 0.82

            # Delicate inlaid brass border line inside each tile
            brass_inlay = 0.0
            if 10.0 <= d_edge <= 12.2:
                brass_inlay = smoothstep(10.0, 10.8, d_edge) * smoothstep(12.2, 11.4, d_edge)
                h += brass_inlay * 0.015

            # Organic marble veining warped by seamless fBm
            u = (x / s) * tau
            v = (y / s) * tau
            wx = (n_warp_x[idx] - 0.5) * 4.8
            wy = (n_warp_y[idx] - 0.5) * 4.8
            # Primary sinuous vein band
            vein_sig = math.sin(u * 2.0 + v * 1.0 + wx + ph)
            vein_main = math.pow(clamp01(1.0 - abs(vein_sig)), 7.0)
            # Secondary finer vein network (brass-tinted!)
            vein2_sig = math.sin(u * 3.0 - v * 2.0 + wy * 1.35 + ph * 0.7)
            vein_gold = math.pow(clamp01(1.0 - abs(vein2_sig)), 12.0)

            cloud = n_cloud[idx]
            micro = n_micro[idx]
            cr = cracks[idx]

            h += (micro - 0.5) * 0.018 - cr * 0.14
            height[idx] = clamp01(h)

            if is_bone:
                # Warm aged cathedral ivory/bone marble (kept grounded for HDR lighting)
                r = 166.0 + tt * 90.0 + (cloud - 0.5) * 32.0 + (micro - 0.5) * 10.0
                g = 156.0 + tt * 86.0 + (cloud - 0.5) * 30.0 + (micro - 0.5) * 10.0
                b = 136.0 + tt * 76.0 + (cloud - 0.5) * 28.0 + (micro - 0.5) * 9.0
                # Warm charcoal-taupe primary veins
                r = r * (1.0 - vein_main * 0.44) + 78.0 * (vein_main * 0.44)
                g = g * (1.0 - vein_main * 0.44) + 69.0 * (vein_main * 0.44)
                b = b * (1.0 - vein_main * 0.44) + 58.0 * (vein_main * 0.44)
                # Gilded brass veins
                r = r * (1.0 - vein_gold * 0.65) + 178.0 * (vein_gold * 0.65)
                g = g * (1.0 - vein_gold * 0.65) + 142.0 * (vein_gold * 0.65)
                b = b * (1.0 - vein_gold * 0.65) + 72.0 * (vein_gold * 0.65)
                base_rough = 0.24
            else:
                # Deep obsidian marble with cool sheen & faint brass veins
                r = 28.0 + tt * 36.0 + (cloud - 0.5) * 18.0 + (micro - 0.5) * 6.0
                g = 31.0 + tt * 36.0 + (cloud - 0.5) * 18.0 + (micro - 0.5) * 6.0
                b = 37.0 + tt * 40.0 + (cloud - 0.5) * 22.0 + (micro - 0.5) * 7.0
                # Pale slate-silver mineral veins
                r = r * (1.0 - vein_main * 0.48) + 84.0 * (vein_main * 0.48)
                g = g * (1.0 - vein_main * 0.48) + 86.0 * (vein_main * 0.48)
                b = b * (1.0 - vein_main * 0.48) + 92.0 * (vein_main * 0.48)
                # Gilded brass veins pop against obsidian
                r = r * (1.0 - vein_gold * 0.72) + 172.0 * (vein_gold * 0.72)
                g = g * (1.0 - vein_gold * 0.72) + 136.0 * (vein_gold * 0.72)
                b = b * (1.0 - vein_gold * 0.72) + 64.0 * (vein_gold * 0.72)
                base_rough = 0.19

            # Subtle aged brass inlay border
            if brass_inlay > 0.0:
                bf = brass_inlay * 0.78
                r = r * (1.0 - bf) + 168.0 * bf
                g = g * (1.0 - bf) + 132.0 * bf
                b = b * (1.0 - bf) + 62.0 * bf

            # Unified dark cathedral grout inside mortar seam for seamless wrap
            edge_ao = 0.72 + 0.28 * tile_m
            r *= edge_ao
            g *= edge_ao
            b *= edge_ao
            grout_mix = 1.0 - smoothstep(0.0, 0.55, tile_m)
            r = r * (1.0 - grout_mix) + 26.0 * grout_mix
            g = g * (1.0 - grout_mix) + 24.0 * grout_mix
            b = b * (1.0 - grout_mix) + 22.0 * grout_mix

            # Hairline dark cracks
            cr_f = 1.0 - cr * 0.68
            ai = idx * 3
            albedo[ai] = clamp_byte(r * cr_f)
            albedo[ai + 1] = clamp_byte(g * cr_f)
            albedo[ai + 2] = clamp_byte(b * cr_f)

            rv = (
                base_rough
                + (cloud - 0.5) * 0.10
                + vein_main * 0.08
                - vein_gold * 0.05
                - brass_inlay * 0.06
                + cr * 0.45
            )
            rv = rv * (1.0 - grout_mix) + 0.84 * grout_mix
            rough[idx] = clamp01(rv)

    save_png(Image.frombytes("RGB", (s, s), bytes(albedo)), "basilica_marble_albedo.png")
    save_png(height_to_normal(height, s, strength=3.0), "basilica_marble_normal.png")
    save_png(floats_to_l(rough, s), "basilica_marble_rough.png")


# ---------------------------------------------------------------------------
# 4. warp_obsidian — carved dark obsidian slabs with occult engraved grooves
# ---------------------------------------------------------------------------

def gen_warp_obsidian() -> None:
    s = SIZE
    n_sheen = tileable_fbm(s, [(4, 0.5), (8, 0.3), (16, 0.2)], 401)
    n_conch = tileable_fbm(s, [(16, 0.45), (32, 0.35), (64, 0.20)], 402)
    n_fine = tileable_fbm(s, [(64, 0.5), (128, 0.5)], 403)

    # Render crisp engraved occult geometric grooves via PIL ImageDraw
    groove_img = Image.new("L", (s, s), 0)
    draw = ImageDraw.Draw(groove_img)
    slabs = 2
    ss = s // slabs  # 256 per slab
    for sy in range(slabs):
        for sx in range(slabs):
            ox = sx * ss
            oy = sy * ss
            cx = ox + ss // 2
            cy = oy + ss // 2

            # Outer chamfered frame groove inside slab
            m = 24
            ch = 22
            pts = [
                (ox + m + ch, oy + m),
                (ox + ss - m - ch, oy + m),
                (ox + ss - m, oy + m + ch),
                (ox + ss - m, oy + ss - m - ch),
                (ox + ss - m - ch, oy + ss - m),
                (ox + m + ch, oy + ss - m),
                (ox + m, oy + ss - m - ch),
                (ox + m, oy + m + ch),
            ]
            for i in range(len(pts)):
                p0 = pts[i]
                p1 = pts[(i + 1) % len(pts)]
                draw.line((p0, p1), fill=225, width=4)

            # Concentric occult circles
            for rad, w, col in ((84, 3, 220), (66, 2, 180), (34, 3, 235)):
                draw.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), outline=col, width=w)

            # 8-point chaos-star / compass diamond engraving
            for k in range(8):
                ang = k * (math.pi / 4.0)
                r_in = 14 if k % 2 == 0 else 28
                r_out = 94 if k % 2 == 0 else 74
                x0 = cx + math.cos(ang) * r_in
                y0 = cy + math.sin(ang) * r_in
                x1 = cx + math.cos(ang) * r_out
                y1 = cy + math.sin(ang) * r_out
                draw.line((x0, y0, x1, y1), fill=240 if k % 2 == 0 else 190, width=3 if k % 2 == 0 else 2)

            # Inscribed rotated squares (octagram)
            for rot_deg, rad in ((0.0, 62.0), (45.0, 62.0)):
                rad_pts = []
                for k in range(4):
                    a = math.radians(rot_deg + k * 90.0)
                    rad_pts.append((cx + math.cos(a) * rad, cy + math.sin(a) * rad))
                for i in range(4):
                    draw.line((rad_pts[i], rad_pts[(i + 1) % 4]), fill=215, width=2)

            # Cardinal rune-like notch ticks around the mid ring
            for k in range(12):
                a = k * (math.tau / 12.0) + 0.12
                x0 = cx + math.cos(a) * 69
                y0 = cy + math.sin(a) * 69
                x1 = cx + math.cos(a) * 81
                y1 = cy + math.sin(a) * 81
                draw.line((x0, y0, x1, y1), fill=175, width=2)

    # Slight V-groove bevel blur (seamlessly wrapped)
    groove_img = tileable_gaussian_blur(groove_img, 1.1)
    groove_bytes = groove_img.tobytes()

    albedo = bytearray(s * s * 3)
    height = [0.0] * (s * s)
    rough = [0.0] * (s * s)

    for y in range(s):
        ly = y % ss
        dy_edge = min(ly, ss - 1 - ly)
        yoff = y * s
        for x in range(s):
            lx = x % ss
            dx_edge = min(lx, ss - 1 - lx)
            d_edge = min(dx_edge, dy_edge)
            idx = yoff + x

            # Slab joint bevel
            seam_w = 3.0
            bevel_w = 8.0
            if d_edge < seam_w:
                slab_m = 0.0
                h_slab = 0.14
            elif d_edge < seam_w + bevel_w:
                t = smoothstep(seam_w, seam_w + bevel_w, d_edge)
                slab_m = t
                h_slab = 0.14 + 0.72 * t
            else:
                slab_m = 1.0
                h_slab = 0.86

            gv = groove_bytes[idx] / 255.0
            conch = n_conch[idx]
            sheen = n_sheen[idx]
            fine = n_fine[idx]

            # Subtle conchoidal fracture ripple characteristic of volcanic obsidian
            ripple = math.sin(conch * 10.5) * 0.018
            h = h_slab - gv * 0.36 + ripple + (fine - 0.5) * 0.015
            height[idx] = clamp01(h)

            # Deep obsidian base + crimson-violet mineral sheen patches
            sh_c = smoothstep(0.42, 0.86, sheen)
            sh_v = smoothstep(0.28, 0.72, n_conch[idx]) * sh_c
            r = 22.0 + sh_c * 32.0 + sh_v * 18.0 + (fine - 0.5) * 8.0
            g = 18.0 + sh_c * 8.0 + (fine - 0.5) * 6.0
            b = 28.0 + sh_c * 24.0 + (1.0 - sh_v) * sh_c * 14.0 + (fine - 0.5) * 8.0

            # Faint dried crimson-magenta occult residue nestled inside carved grooves
            if gv > 0.08:
                gf = smoothstep(0.08, 0.85, gv)
                r = r * (1.0 - gf * 0.55) + 92.0 * (gf * 0.55)
                g = g * (1.0 - gf * 0.68) + 18.0 * (gf * 0.68)
                b = b * (1.0 - gf * 0.55) + 54.0 * (gf * 0.55)

            ao = 0.35 + 0.65 * slab_m
            ai = idx * 3
            albedo[ai] = clamp_byte(r * ao)
            albedo[ai + 1] = clamp_byte(g * ao)
            albedo[ai + 2] = clamp_byte(b * ao)

            # Glassy obsidian flats, matte carved grooves & slab seams
            rv = (
                0.19
                + (conch - 0.5) * 0.12
                + abs(ripple) * 4.5
                + gv * 0.62
                + (1.0 - slab_m) * 0.56
            )
            rough[idx] = clamp01(rv)

    save_png(Image.frombytes("RGB", (s, s), bytes(albedo)), "warp_obsidian_albedo.png")
    save_png(height_to_normal(height, s, strength=4.2), "warp_obsidian_normal.png")
    save_png(floats_to_l(rough, s), "warp_obsidian_rough.png")


# ---------------------------------------------------------------------------
# 5. gothic_wall — heavy dark fortified stone masonry blocks + gothic rib trim
# ---------------------------------------------------------------------------

def gen_gothic_wall() -> None:
    s = SIZE
    rng = random.Random(501)
    n_macro = tileable_fbm(s, [(4, 0.5), (8, 0.3), (16, 0.2)], 502)
    n_mid = tileable_fbm(s, [(16, 0.45), (32, 0.35), (64, 0.20)], 503)
    n_grain = tileable_fbm(s, [(64, 0.45), (128, 0.35), (256, 0.20)], 504)
    n_damp = tileable_fbm(s, [(4, 0.6), (8, 0.4)], 505)

    # Vertical drip streaks via anisotropic streak noise
    drip = tileable_directional_streak(s, 32, 4, 506)

    # 8 courses high (64 px per course). Courses 3 and 7 feature subtle projecting rib trim.
    courses = 8
    ch = s // courses  # 64
    block_counts = [4, 5, 4, 4, 4, 5, 4, 4]
    row_offsets = [0, 52, 64, 0, 32, 76, 64, 0]
    block_tones = [[rng.uniform(-0.14, 0.14) for _ in range(bc)] for bc in block_counts]
    block_heights = [[rng.uniform(-0.06, 0.06) for _ in range(bc)] for bc in block_counts]

    albedo = bytearray(s * s * 3)
    height = [0.0] * (s * s)
    rough = [0.0] * (s * s)

    for y in range(s):
        row = y // ch
        ly = y % ch
        dy_edge = min(ly, ch - 1 - ly)
        is_trim_row = row in (3, 7)
        bc = block_counts[row]
        bw = s / bc
        roff = row_offsets[row]
        yoff = y * s

        # Gothic horizontal rib molding profile on trim courses
        trim_h = 0.0
        trim_ao = 1.0
        if is_trim_row:
            if 10 <= ly <= 22:
                # Upper projecting bevel molding
                t = math.sin(((ly - 10.0) / 12.0) * math.pi)
                trim_h = 0.19 * t
            elif 26 <= ly <= 38:
                # Main bold gothic rib band
                t = math.sin(((ly - 26.0) / 12.0) * math.pi)
                trim_h = 0.25 * math.pow(t, 0.65)
            elif 38 < ly <= 48:
                # Shadow crease tucked under rib
                trim_ao = 0.58 + 0.42 * smoothstep(38.0, 48.0, float(ly))

        for x in range(s):
            idx = yoff + x
            w_val = (n_mid[idx] - 0.5) * 4.5
            sx = (x + roff) % s
            b_idx = int(sx // bw) % bc
            lx = sx - b_idx * bw
            dx_edge = min(lx, bw - lx) + w_val * 0.35
            dy_w = dy_edge + w_val * 0.35
            d_edge = min(dx_edge, dy_w)

            mortar_w = 3.2
            bevel_w = 7.0
            if d_edge < mortar_w:
                bm = 0.0
                bevel = 0.0
            elif d_edge < mortar_w + bevel_w:
                t = smoothstep(mortar_w, mortar_w + bevel_w, d_edge)
                bm = t
                bevel = t
            else:
                bm = 1.0
                bevel = 1.0

            bt = block_tones[row][b_idx]
            bh = block_heights[row][b_idx]
            macro = n_macro[idx]
            mid = n_mid[idx]
            grain = n_grain[idx]
            damp = smoothstep(0.45, 0.85, n_damp[idx])
            dv = drip[idx] / 255.0

            surface_h = 0.68 + bh + (mid - 0.5) * 0.14 + (grain - 0.5) * 0.10 + trim_h
            h = (0.14 + (grain - 0.5) * 0.05) * (1.0 - bevel) + surface_h * bevel
            height[idx] = clamp01(h)

            # Edge rub highlight on projecting trim rib
            rib_wear = clamp01(trim_h * 3.2)

            r = 58.0 + bt * 56.0 + (macro - 0.5) * 24.0 + (grain - 0.5) * 18.0 + rib_wear * 16.0
            g = 57.0 + bt * 54.0 + (macro - 0.5) * 22.0 + (grain - 0.5) * 17.0 + rib_wear * 15.0
            b = 60.0 + bt * 52.0 + (macro - 0.5) * 22.0 + (grain - 0.5) * 17.0 + rib_wear * 14.0

            # Vertical grime/soot rain streaks & damp darkening
            soot = clamp01(dv * 0.34 + damp * 0.24)
            r *= (1.0 - soot * 0.45)
            g *= (1.0 - soot * 0.42)
            b *= (1.0 - soot * 0.40)

            # Subtle mortar AO + trim overhang AO
            ao = (0.34 + 0.66 * bm) * trim_ao
            ai = idx * 3
            albedo[ai] = clamp_byte(r * ao)
            albedo[ai + 1] = clamp_byte(g * ao)
            albedo[ai + 2] = clamp_byte(b * ao)

            rv = (
                0.83
                + (grain - 0.5) * 0.14
                + (1.0 - bm) * 0.13
                + soot * 0.08
                - rib_wear * 0.18
            )
            rough[idx] = clamp01(rv)

    save_png(Image.frombytes("RGB", (s, s), bytes(albedo)), "gothic_wall_albedo.png")
    save_png(height_to_normal(height, s, strength=4.0), "gothic_wall_normal.png")
    save_png(floats_to_l(rough, s), "gothic_wall_rough.png")


# ---------------------------------------------------------------------------
# 6. ceramite — brushed/hammered Space Marine armor micro-grain (normal + rough)
# ---------------------------------------------------------------------------

def gen_ceramite() -> None:
    s = SIZE
    hammer = tileable_fbm(s, [(16, 0.40), (32, 0.40), (64, 0.20)], 601)
    micro_pit = tileable_fbm(s, [(64, 0.4), (128, 0.35), (256, 0.25)], 602)
    brush_h = tileable_directional_streak(s, 32, 256, 603)
    grain_fine = tileable_fbm(s, [(128, 0.5), (256, 0.5)], 604)
    scratches = add_tileable_cracks(s, 22, (3, 7), (1, 1), seed=605, blur=0.35)

    height = [0.0] * (s * s)
    rough = [0.0] * (s * s)

    for i in range(s * s):
        hm = (hammer[i] - 0.5) * 0.28
        bh = (brush_h[i] / 255.0 - 0.5) * 0.055
        gf = (grain_fine[i] - 0.5) * 0.05
        pit = smoothstep(0.76, 0.96, micro_pit[i]) * 0.14
        sc = scratches[i] * 0.24
        height[i] = clamp01(0.55 + hm + bh + gf - pit - sc)

        # Satin-gloss painted ceramite with slightly rougher brushed grain & scratches
        rv = (
            0.34
            + (hammer[i] - 0.5) * 0.12
            + (brush_h[i] / 255.0 - 0.5) * 0.06
            + pit * 1.5
            + sc * 1.3
        )
        rough[i] = clamp01(rv)

    save_png(height_to_normal(height, s, strength=1.15), "ceramite_normal.png")
    save_png(floats_to_l(rough, s), "ceramite_rough.png")


# ---------------------------------------------------------------------------
# 7. crater_decal — 256x256 RGBA radial charred scorch mark with ragged soot edges
# ---------------------------------------------------------------------------

def gen_crater_decal() -> None:
    s = DECAL_SIZE
    rng = random.Random(701)
    n_rag = tileable_fbm(s, [(8, 0.45), (16, 0.35), (32, 0.20)], 702)
    n_fine = tileable_fbm(s, [(32, 0.5), (64, 0.5)], 703)

    # Pre-generate radial soot streak angles/intensities
    rays = []
    for _ in range(38):
        ang = rng.uniform(0.0, math.tau)
        reach = rng.uniform(0.45, 0.92)
        width = rng.uniform(0.04, 0.14)
        strength = rng.uniform(0.35, 0.95)
        rays.append((ang, reach, width, strength))

    rgba = bytearray(s * s * 4)
    cx = (s - 1) * 0.5
    cy = (s - 1) * 0.5
    max_r = s * 0.46  # Leaves clean transparent border around all 4 edges

    for y in range(s):
        dy = y - cy
        yoff = y * s
        for x in range(s):
            dx = x - cx
            idx = yoff + x
            dist = math.sqrt(dx * dx + dy * dy) / max_r
            if dist >= 1.0:
                continue

            ang = math.atan2(dy, dx)
            rag = (n_rag[idx] - 0.5) * 0.36
            fine = n_fine[idx]

            # Radial soot splatter streaks
            ray_boost = 0.0
            for r_ang, reach, width, strength in rays:
                da = abs((ang - r_ang + math.pi) % math.tau - math.pi)
                if da < width:
                    w_f = 1.0 - da / width
                    r_f = smoothstep(reach, 0.12, dist)
                    val = w_f * w_f * r_f * strength
                    if val > ray_boost:
                        ray_boost = val

            # Main scorch disk alpha with ragged outer dissipation & strict edge fade
            edge_fade = smoothstep(0.99, 0.82, dist)
            base_alpha = smoothstep(0.82, 0.16, dist + rag * 0.88)
            alpha = clamp01(max(base_alpha, ray_boost * 0.95) * edge_fade)
            # Soft soot breakup near outer edge only
            if dist > 0.58:
                alpha *= smoothstep(0.08, 0.58, fine + (0.95 - dist))

            # Color profile: deep black charred pit -> subtle dusty ash ring -> dark soot rim
            pit = smoothstep(0.45, 0.05, dist + rag * 0.25)
            ash_ring = math.exp(-((dist - 0.42 - rag * 0.15) ** 2) / 0.020)
            ember = smoothstep(0.28, 0.02, dist) * smoothstep(0.76, 0.94, fine)

            r = 14.0 + (1.0 - pit) * 20.0 + ash_ring * 38.0 + ember * 95.0
            g = 12.0 + (1.0 - pit) * 18.0 + ash_ring * 33.0 + ember * 28.0
            b = 11.0 + (1.0 - pit) * 17.0 + ash_ring * 29.0 + ember * 6.0

            oi = idx * 4
            rgba[oi] = clamp_byte(r)
            rgba[oi + 1] = clamp_byte(g)
            rgba[oi + 2] = clamp_byte(b)
            rgba[oi + 3] = clamp_byte(alpha * 245.0)

    save_png(Image.frombytes("RGBA", (s, s), bytes(rgba)), "crater_decal.png")


def main() -> None:
    t0 = time.perf_counter()
    os.makedirs(OUT_DIR, exist_ok=True)
    jobs = [
        ("ash_stone", gen_ash_stone),
        ("catacomb_steel", gen_catacomb_steel),
        ("basilica_marble", gen_basilica_marble),
        ("warp_obsidian", gen_warp_obsidian),
        ("gothic_wall", gen_gothic_wall),
        ("ceramite", gen_ceramite),
        ("crater_decal", gen_crater_decal),
    ]
    for name, fn in jobs:
        jt0 = time.perf_counter()
        fn()
        print(f"Generated {name} in {time.perf_counter() - jt0:.2f}s")
    print(f"All textures generated in {time.perf_counter() - t0:.2f}s -> {OUT_DIR}")


if __name__ == "__main__":
    main()
