#!/usr/bin/env python3
"""
Construit l'atlas assets/heroes.png (6 héroïnes x 12 frames en 64x64)
à partir des sprites pixel art haute qualité détourés proprement par
flood-fill chroma-key magenta (#FF00FF) depuis les bords (pour préserver
les roses/violets à l'intérieur des vêtements et orbes).
"""
import collections
import os
from PIL import Image

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
os.makedirs(OUT_DIR, exist_ok=True)

ART_DIR = "/home/admin/.gemini/antigravity/brain/f121b498-299d-4ad0-ba38-16640fbfaf5c"

SOURCES = [
    ("knight",   "raw_knight_clean_1798663772727.jpg"),
    ("priest",   "raw_priest_violet_1798663783507.jpg"),
    ("ranger",   "raw_ranger_1798663760219.jpg"),
    ("sorcerer", "raw_sorcerer_1798663758217.jpg"),
    ("hunter",   "raw_hunter_1798663759695.jpg"),
    ("slayer",   "raw_slayer_1798663759299.jpg"),
]

FRAME_W = 64
FRAME_H = 64


def is_magenta_bg(r, g, b, bg_r, bg_g, bg_b, tol=95):
    dr = r - bg_r
    dg = g - bg_g
    db = b - bg_b
    dist = (dr * dr + dg * dg + db * db) ** 0.5
    if dist < tol:
        return True
    # Magenta fort (R et B élevés, G faible)
    if r > 180 and b > 170 and g < 110 and abs(r - b) < 85:
        return True
    return False


def remove_bg_floodfill(img):
    rgba = img.convert("RGBA")
    w, h = rgba.size
    px = rgba.load()

    # Échantillon de la couleur de fond aux 4 coins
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
            if is_magenta_bg(r, g, b, bg_r, bg_g, bg_b):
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
        if x > 0:
            push(x - 1, y)
        if x < w - 1:
            push(x + 1, y)
        if y > 0:
            push(x, y - 1)
        if y < h - 1:
            push(x, y + 1)

    # Supprime aussi les poches fermées de fond magenta néon pur (entre cheveux/cape)
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            if r > 205 and b > 200 and g < 90 and abs(r - b) < 75:
                px[x, y] = (0, 0, 0, 0)

    # Despill léger sur les pixels voisins de la transparence
    out = rgba.copy()
    opx = out.load()
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            near_bg = (
                px[x - 1, y][3] == 0
                or px[x + 1, y][3] == 0
                or px[x, y - 1][3] == 0
                or px[x, y + 1][3] == 0
            )
            if near_bg:
                # Si halo magenta résiduel (R & B >> G), supprimer ou désaturer
                if r > 150 and b > 140 and g < 120:
                    opx[x, y] = (0, 0, 0, 0)
                elif r > g + 35 and b > g + 35:
                    nr = int((r + g) * 0.5)
                    nb = int((b + g) * 0.5)
                    opx[x, y] = (nr, g, nb, 255)
    return out


def crop_and_fit(img, target_w=FRAME_W, target_h=FRAME_H, fit_h=60):
    bbox = img.getbbox()
    if bbox:
        img = img.crop(bbox)
    w, h = img.size
    scale = min(target_w / w, fit_h / h)
    nw = max(1, int(round(w * scale)))
    nh = max(1, int(round(h * scale)))
    # Lanczos pour réduire proprement les détails du JPEG, puis seuil alpha net
    resized = img.resize((nw, nh), Image.Resampling.LANCZOS)
    rpx = resized.load()
    for y in range(nh):
        for x in range(nw):
            r, g, b, a = rpx[x, y]
            if a < 140:
                rpx[x, y] = (0, 0, 0, 0)
            else:
                rpx[x, y] = (r, g, b, 255)

    canvas = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    px = (target_w - nw) // 2
    py = target_h - nh - 1
    canvas.paste(resized, (px, py), resized)
    return canvas


def make_anim_frame(base, anim, fidx):
    canvas = Image.new("RGBA", (FRAME_W, FRAME_H), (0, 0, 0, 0))
    spr = base

    dx, dy = 0, 0
    sx, sy = 1.0, 1.0
    angle = 0.0

    if anim == "idle":
        # Respiration souple
        sy = (1.0, 1.02, 0.985, 1.01)[fidx]
        sx = (1.0, 0.985, 1.015, 0.992)[fidx]
        dy = (0, -1, 1, 0)[fidx]
    elif anim == "walk":
        # Foulée + léger rebond
        dy = (0, -3, 0, -2)[fidx]
        angle = (-3.5, 1.5, 3.5, -1.5)[fidx]
        dx = (-1, 1, 1, -1)[fidx]
    elif anim == "attack":
        # Élan vers l'avant puis retour
        dx = (-3, 5, 3, 0)[fidx]
        dy = (0, -2, -1, 0)[fidx]
        angle = (5.0, -7.0, -3.0, 0.0)[fidx]
        sx = (0.96, 1.04, 1.02, 1.0)[fidx]

    if sx != 1.0 or sy != 1.0:
        nw = max(1, int(round(FRAME_W * sx)))
        nh = max(1, int(round(FRAME_H * sy)))
        spr = spr.resize((nw, nh), Image.Resampling.NEAREST)
    if angle != 0.0:
        spr = spr.rotate(angle, resample=Image.Resampling.NEAREST, expand=False)

    px = (FRAME_W - spr.width) // 2 + dx
    py = (FRAME_H - spr.height) + dy
    canvas.paste(spr, (px, py), spr)
    return canvas


def main():
    atlas = Image.new("RGBA", (FRAME_W * 12, FRAME_H * len(SOURCES)), (0, 0, 0, 0))
    for row, (cid, fname) in enumerate(SOURCES):
        path = os.path.join(ART_DIR, fname)
        print(f"Traitement {cid}: {fname}...")
        img = Image.open(path)
        clean = remove_bg_floodfill(img)
        base = crop_and_fit(clean, FRAME_W, FRAME_H, fit_h=60)
        # Sauvegarde aussi un aperçu individuel net pour vérification visuelle
        base.save(os.path.join(OUT_DIR, f"preview_{cid}.png"), optimize=True)
        for ti, anim in enumerate(("idle", "walk", "attack")):
            for fidx in range(4):
                fr = make_anim_frame(base, anim, fidx)
                atlas.paste(fr, ((ti * 4 + fidx) * FRAME_W, row * FRAME_H))

    out_path = os.path.join(OUT_DIR, "heroes.png")
    atlas.save(out_path, optimize=True)
    size_kb = os.path.getsize(out_path) / 1024.0
    print(f"Atlas HQ généré : {out_path} ({atlas.width}x{atlas.height}, {size_kb:.1f} Ko)")


if __name__ == "__main__":
    main()
