#!/usr/bin/env python3
"""
Create cohesive painted variants for any sprites skipped by quota limits,
and polish the tiny magenta smoke wisp on ork_base.png.
"""
from __future__ import annotations

import colorsys
import math
from pathlib import Path
from PIL import Image, ImageEnhance, ImageFilter

ROOT = Path(r"C:\Users\Admin\.gemini\antigravity\scratch\dark_angels_3d_godot")
UNITS = ROOT / "assets" / "sprites" / "units"
PROPS = ROOT / "assets" / "sprites" / "props"
TEX = ROOT / "assets" / "textures"


def clamp(v: float, lo: float = 0.0, hi: float = 255.0) -> float:
    return lo if v < lo else (hi if v > hi else v)


def clean_ork_base_smoke() -> None:
    p = PROPS / "ork_base.png"
    img = Image.open(p).convert("RGBA")
    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            # Remove magenta spill on top-right smoke plume -> dark warm charcoal soot
            if y < int(h * 0.28) and x > int(w * 0.65) and (min(r, b) - g > 14):
                lum = int(clamp((r + g + b) * 0.26))
                px[x, y] = (lum, lum, lum, int(a * 0.78))
    img.save(p)
    print("Polished ork_base.png smoke plume")


def recolor_marek() -> None:
    # Build Apothecary Marek from Iolan: emerald armor -> weathered bone-white, cyan plasma -> emerald healing glow
    img = Image.open(UNITS / "iolan.png").convert("RGBA")
    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            hh, ss, vv = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
            deg = hh * 360.0
            # Forest emerald armor (105..165 deg) -> Deathwing ivory white with subtle warm shadow
            if 95 <= deg <= 170 and ss > 0.16:
                new_v = clamp(vv * 1.48 * 255.0, 20.0, 240.0) / 255.0
                nr, ng, nb = colorsys.hsv_to_rgb(42 / 360.0, 0.14 * (1.0 - new_v * 0.4), new_v)
                px[x, y] = (int(nr * 255), int(ng * 255), int(nb * 255), a)
            # Cyan glow (171..225 deg) -> vivid healing emerald
            elif 170 < deg <= 225 and ss > 0.30 and vv > 0.35:
                nr, ng, nb = colorsys.hsv_to_rgb(142 / 360.0, min(1.0, ss * 1.1), min(1.0, vv * 1.05))
                px[x, y] = (int(nr * 255), int(ng * 255), int(nb * 255), a)
    img.save(UNITS / "marek.png")
    print("Created marek.png (Apothecary ivory-emerald)")


def recolor_ork_warboss() -> None:
    # Build Warboss Grimjaw from Ork Nob: gunmetal/olive plates -> brutal crimson-red mega-armor, 640px
    img = Image.open(UNITS / "ork_nob.png").convert("RGBA").resize((640, 640), Image.Resampling.LANCZOS)
    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            hh, ss, vv = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
            deg = hh * 360.0
            # Keep green Ork skin intact (70..145 deg, high sat), paint neutral armor dark blood-red!
            is_skin = (65 <= deg <= 145 and ss > 0.30 and vv > 0.22)
            if is_skin:
                # Deeper richer warlord green
                nr, ng, nb = colorsys.hsv_to_rgb(hh, min(1.0, ss * 1.08), vv * 0.92)
                px[x, y] = (int(nr * 255), int(ng * 255), int(nb * 255), a)
            elif ss < 0.26 and vv > 0.20:
                # Steel/iron armor plates -> brutal weathered Goff/Evil-Sunz crimson-red
                nr, ng, nb = colorsys.hsv_to_rgb(6 / 360.0, 0.72, clamp(vv * 0.98 * 255.0, 22, 215) / 255.0)
                px[x, y] = (int(nr * 255), int(ng * 255), int(nb * 255), a)
            elif 30 <= deg <= 62 and ss > 0.35:
                # Yellow hazard stripes -> fierce fiery orange-gold
                nr, ng, nb = colorsys.hsv_to_rgb(24 / 360.0, 0.88, min(1.0, vv * 1.05))
                px[x, y] = (int(nr * 255), int(ng * 255), int(nb * 255), a)
    img = ImageEnhance.Contrast(img).enhance(1.14)
    img.save(UNITS / "ork_warboss.png")
    print("Created ork_warboss.png (Warboss Grimjaw 640px)")


def recolor_chaos_marine(src_name: str, out_name: str) -> None:
    img = Image.open(UNITS / src_name).convert("RGBA")
    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            hh, ss, vv = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
            deg = hh * 360.0
            # Dark emerald -> blackened crimson Chaos iron
            if 90 <= deg <= 170 and ss > 0.14:
                if vv > 0.34:
                    nr, ng, nb = colorsys.hsv_to_rgb(4 / 360.0, 0.68, vv * 0.82)
                else:
                    nr, ng, nb = colorsys.hsv_to_rgb(355 / 360.0, 0.35, vv * 0.72)
                px[x, y] = (int(nr * 255), int(ng * 255), int(nb * 255), a)
            # Cyan glow -> molten warp crimson-orange
            elif 170 < deg <= 230 and ss > 0.25:
                nr, ng, nb = colorsys.hsv_to_rgb(10 / 360.0, 0.95, min(1.0, vv * 1.15))
                px[x, y] = (int(nr * 255), int(ng * 255), int(nb * 255), a)
    img = ImageEnhance.Contrast(img).enhance(1.12)
    img.save(UNITS / out_name)
    print(f"Created {out_name}")


def recolor_fallen_lord() -> None:
    # Build Fallen Lord Malakor (640px) from Azrael-Varro: bone -> cracked obsidian, green cloak -> blood crimson, gold sword -> blazing warp crimson
    img = Image.open(UNITS / "azrael_varro.png").convert("RGBA").resize((640, 640), Image.Resampling.LANCZOS)
    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            hh, ss, vv = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
            deg = hh * 360.0
            # Sword glow region (left upper area, warm bright yellow/orange) -> blazing warp crimson-orange
            if x < int(w * 0.36) and y < int(h * 0.60) and vv > 0.45 and 18 <= deg <= 68:
                nr, ng, nb = colorsys.hsv_to_rgb(8 / 360.0, 0.95, min(1.0, vv * 1.18))
                px[x, y] = (int(nr * 255), int(ng * 255), int(nb * 255), a)
            # Emerald cloak -> dark blood crimson
            elif 92 <= deg <= 170 and ss > 0.16:
                nr, ng, nb = colorsys.hsv_to_rgb(356 / 360.0, 0.78, vv * 0.85)
                px[x, y] = (int(nr * 255), int(ng * 255), int(nb * 255), a)
            # Bone-ivory armor -> cracked blackened obsidian iron (keep tarnished bronze trim where sat > 0.42)
            elif ss < 0.40:
                dark_v = vv * 0.48
                nr, ng, nb = colorsys.hsv_to_rgb(240 / 360.0, 0.12, dark_v)
                px[x, y] = (int(nr * 255), int(ng * 255), int(nb * 255), a)
    img = ImageEnhance.Contrast(img).enhance(1.18)
    img.save(UNITS / "fallen_lord.png")
    print("Created fallen_lord.png (Fallen Lord Malakor 640px)")


def derive_warp_obsidian() -> None:
    alb = Image.open(TEX / "ash_stone_albedo.png").convert("RGB")
    px = alb.load()
    w, h = alb.size
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            lum = (r * 0.299 + g * 0.587 + b * 0.114) / 255.0
            # Dark volcanic obsidian with subtle violet-crimson crack veins
            vein = max(0.0, 0.34 - lum) * 2.2
            nr = int(clamp(lum * 56.0 + vein * 115.0))
            ng = int(clamp(lum * 42.0 + vein * 24.0))
            nb = int(clamp(lum * 72.0 + vein * 135.0))
            px[x, y] = (nr, ng, nb)
    alb.save(TEX / "warp_obsidian_albedo.png")
    Image.open(TEX / "ash_stone_normal.png").save(TEX / "warp_obsidian_normal.png")
    Image.open(TEX / "ash_stone_rough.png").save(TEX / "warp_obsidian_rough.png")
    print("Created warp_obsidian PBR maps")


if __name__ == "__main__":
    clean_ork_base_smoke()
    recolor_marek()
    recolor_ork_warboss()
    recolor_chaos_marine("iolan.png", "heretic_astartes.png")
    recolor_chaos_marine("soren.png", "chaos_havoc.png")
    recolor_fallen_lord()
    derive_warp_obsidian()
    print("ALL VARIANTS COMPLETE!")
