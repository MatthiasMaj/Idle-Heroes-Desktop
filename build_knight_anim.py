#!/usr/bin/env python3
"""
Découpe, détoure et aligne les 3 vraies planches d'animation 2D de la Chevalière
(4 frames idle + 4 frames walk/run + 4 frames attack = 12 frames distinctes)
et met à jour la ligne 0 (knight) de assets/heroes.png.
"""
import collections
import os
from PIL import Image

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
ART_DIR = "/home/admin/.gemini/antigravity/brain/f121b498-299d-4ad0-ba38-16640fbfaf5c"

SHEETS = {
    "idle":   "knight_heroine_idle_sheet_1798664011797.jpg",
    "walk":   "knight_heroine_run_spritesheet_1798664012273.jpg",
    "attack": "knight_sword_attack_spritesheet_1798664012367.jpg",
}

FRAME_W = 64
FRAME_H = 64


def is_magenta(r, g, b, bg_r, bg_g, bg_b, tol=95):
    dr, dg, db = r - bg_r, g - bg_g, b - bg_b
    if (dr * dr + dg * dg + db * db) ** 0.5 < tol:
        return True
    if r > 180 and b > 170 and g < 110 and abs(r - b) < 85:
        return True
    return False


def remove_bg(img):
    rgba = img.convert("RGBA")
    w, h = rgba.size
    px = rgba.load()
    corners = [px[4, 4], px[w - 5, 4], px[4, h - 5], px[w - 5, h - 5]]
    bg_r = sum(c[0] for c in corners) / 4
    bg_g = sum(c[1] for c in corners) / 4
    bg_b = sum(c[2] for c in corners) / 4

    visited = bytearray(w * h)
    q = collections.deque()

    def push(x, y):
        idx = y * w + x
        if not visited[idx]:
            r, g, b, _ = px[x, y]
            if is_magenta(r, g, b, bg_r, bg_g, bg_b):
                visited[idx] = 1
                q.append((x, y))

    for x in range(w):
        push(x, 0)
        push(x, h - 1)
    for y in range(h):
        push(0, y)
        push(w - 1, y)

    while q:
        x, y = q.popleft()
        px[x, y] = (0, 0, 0, 0)
        if x > 0: push(x - 1, y)
        if x < w - 1: push(x + 1, y)
        if y > 0: push(x, y - 1)
        if y < h - 1: push(x, y + 1)

    # Poches internes fermées de magenta néon pur
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a and r > 205 and b > 200 and g < 90 and abs(r - b) < 75:
                px[x, y] = (0, 0, 0, 0)

    # Despill sur les bords
    out = rgba.copy()
    opx = out.load()
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            r, g, b, a = px[x, y]
            if not a:
                continue
            if (
                px[x - 1, y][3] == 0
                or px[x + 1, y][3] == 0
                or px[x, y - 1][3] == 0
                or px[x, y + 1][3] == 0
            ):
                if r > 150 and b > 140 and g < 120:
                    opx[x, y] = (0, 0, 0, 0)
                elif r > g + 35 and b > g + 35:
                    opx[x, y] = (int((r + g) * 0.5), g, int((b + g) * 0.5), 255)
    return out


def split_horizontal_frames(rgba, expected=4):
    w, h = rgba.size
    alpha = rgba.getchannel("A")
    apx = alpha.load()
    col_has = [any(apx[x, y] > 0 for y in range(h)) for x in range(w)]

    segs = []
    in_seg = False
    start = 0
    for x, has in enumerate(col_has):
        if has and not in_seg:
            start = x
            in_seg = True
        elif not has and in_seg:
            if x - start > 25:  # ignore le bruit
                segs.append((start, x))
            in_seg = False
    if in_seg and w - start > 25:
        segs.append((start, w))

    # Fallback en découpe régulière si deux frames se touchent
    if len(segs) != expected:
        print(f"  [info] {len(segs)} segments trouvés, fallback découpe régulière x{expected}")
        step = w // expected
        segs = [(i * step, (i + 1) * step) for i in range(expected)]

    frames = []
    for sx, ex in segs:
        sub = rgba.crop((sx, 0, ex, h))
        bb = sub.getbbox()
        if bb:
            sub = sub.crop(bb)
        frames.append(sub)
    return frames


def pack_row():
    raw_groups = {}
    max_h = 1
    max_w = 1
    for anim, fname in SHEETS.items():
        path = os.path.join(ART_DIR, fname)
        print(f"Traitement planche {anim}: {fname}...")
        clean = remove_bg(Image.open(path))
        frs = split_horizontal_frames(clean, expected=4)
        raw_groups[anim] = frs
        for f in frs:
            max_h = max(max_h, f.height)
            max_w = max(max_w, f.width)

    # Échelle commune pour garder des proportions 100% constantes entre idle/walk/attack !
    scale = min((FRAME_W - 2) / max_w, (FRAME_H - 2) / max_h)
    print(f"Taille max brute: {max_w}x{max_h} -> échelle commune: {scale:.4f}")

    def fit(spr):
        nw = max(1, int(round(spr.width * scale)))
        nh = max(1, int(round(spr.height * scale)))
        res = spr.resize((nw, nh), Image.Resampling.LANCZOS)
        rpx = res.load()
        for y in range(nh):
            for x in range(nw):
                r, g, b, a = rpx[x, y]
                rpx[x, y] = (0, 0, 0, 0) if a < 140 else (r, g, b, 255)
        canvas = Image.new("RGBA", (FRAME_W, FRAME_H), (0, 0, 0, 0))
        px = (FRAME_W - nw) // 2
        py = FRAME_H - nh - 1
        canvas.paste(res, (px, py), res)
        return canvas

    # Met à jour la ligne 0 de assets/heroes.png
    atlas_path = os.path.join(OUT_DIR, "heroes.png")
    atlas = Image.open(atlas_path).convert("RGBA")
    row_frames = []
    for ti, anim in enumerate(("idle", "walk", "attack")):
        for fi, spr in enumerate(raw_groups[anim]):
            fr = fit(spr)
            atlas.paste(fr, ((ti * 4 + fi) * FRAME_W, 0))
            row_frames.append(fr)

    atlas.save(atlas_path, optimize=True)
    # Aperçu GIF fluide (2x = 128x128 pour bien voir les détails)
    gif_frames = []
    for fr in (row_frames[0:4] * 2 + row_frames[4:8] * 2 + row_frames[8:12] * 2):
        bg = Image.new("RGBA", (128, 128), (24, 20, 38, 255))
        big = fr.resize((128, 128), Image.Resampling.NEAREST)
        bg.paste(big, (0, 0), big)
        gif_frames.append(bg.convert("RGB"))
    gif_path = os.path.join(OUT_DIR, "knight_anim_preview.gif")
    gif_frames[0].save(
        gif_path, save_all=True, append_images=gif_frames[1:],
        duration=110, loop=0, optimize=True,
    )
    print(f"Chevalière HQ animée intégrée dans {atlas_path} ({os.path.getsize(atlas_path)/1024:.1f} Ko)")
    print(f"GIF aperçu : {gif_path} ({os.path.getsize(gif_path)/1024:.1f} Ko)")


if __name__ == "__main__":
    pack_row()
