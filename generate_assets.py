#!/usr/bin/env python3
"""
Générateur de spritesheets pixel art ultra-légers pour Taskbar Hero Lite.
Produit des personnages fantasy stylés/charmeurs en 32x32 (avec outline, ombrage,
cheveux animés, armes, poses idle/walk/attack/cast), des monstres, des boss et
des icônes d'équipement. Poids total : quelques dizaines de Ko.
"""
import os
from PIL import Image, ImageDraw

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
os.makedirs(OUT_DIR, exist_ok=True)


def hex_rgba(c, a=255):
    c = c.lstrip("#")
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), a)


def put_rect(draw, x, y, w, h, color):
    if w > 0 and h > 0:
        draw.rectangle([x, y, x + w - 1, y + h - 1], fill=hex_rgba(color))


def put_px(draw, x, y, color):
    draw.point((x, y), fill=hex_rgba(color))


def add_outline(img, outline_color="#1a1226"):
    """Ajoute un contour pixel art 1px propre autour du sprite."""
    w, h = img.size
    src = img.load()
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dst = out.load()
    oc = hex_rgba(outline_color)
    for y in range(h):
        for x in range(w):
            if src[x, y][3] > 0:
                dst[x, y] = src[x, y]
            else:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h and src[nx, ny][3] > 0:
                        dst[x, y] = oc
                        break
    return out


def draw_hero_frame(cls, frame_type, fidx):
    """Dessine un personnage fantasy 32x32 stylé/charmeur avec animations."""
    img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    palettes = {
        "knight": {
            "hair": "#f6c96e", "hair_d": "#c88d32", "skin": "#ffdfc4", "skin_d": "#e3b290",
            "main": "#d9e4f5", "main_d": "#7e95b8", "accent": "#e84a70", "accent_d": "#9f2342",
            "eye": "#3a86ff", "boot": "#475569", "wpn": "#eef5ff", "wpn2": "#f6c96e",
            "cape": "#c82d57",
        },
        "priest": {
            "hair": "#f2eefc", "hair_d": "#b8acd6", "skin": "#ffe2cf", "skin_d": "#e2b59c",
            "main": "#fff7fb", "main_d": "#d9c2dd", "accent": "#ffcb57", "accent_d": "#c98b24",
            "eye": "#e861b3", "boot": "#8f5ea8", "wpn": "#ffd97d", "wpn2": "#6ef0ff",
            "cape": "#a855f7",
        },
        "ranger": {
            "hair": "#ff8764", "hair_d": "#bf4a30", "skin": "#ffdec2", "skin_d": "#dfa984",
            "main": "#3fbf7f", "main_d": "#1f7a53", "accent": "#73482d", "accent_d": "#472a18",
            "eye": "#50fa7b", "boot": "#4b301f", "wpn": "#a86b3a", "wpn2": "#e2f5e9",
            "cape": "#268a5c",
        },
        "sorcerer": {
            "hair": "#8f6bff", "hair_d": "#5133b0", "skin": "#ffe4ea", "skin_d": "#e1b2c0",
            "main": "#34205c", "main_d": "#1e123a", "accent": "#ff59c7", "accent_d": "#b52088",
            "eye": "#ff79e3", "boot": "#2b1647", "wpn": "#5ef2ff", "wpn2": "#ff62d0",
            "cape": "#6d28d9",
        },
        "hunter": {
            "hair": "#364463", "hair_d": "#1b2438", "skin": "#f8d3b5", "skin_d": "#d6a07e",
            "main": "#4b5b78", "main_d": "#273145", "accent": "#f59e0b", "accent_d": "#a66304",
            "eye": "#fbbf24", "boot": "#27222b", "wpn": "#94a3b8", "wpn2": "#f59e0b",
            "cape": "#b45309",
        },
        "slayer": {
            "hair": "#ff3b5c", "hair_d": "#a81432", "skin": "#ffe0d4", "skin_d": "#dca998",
            "main": "#2c2233", "main_d": "#17111c", "accent": "#ff2d55", "accent_d": "#961230",
            "eye": "#ff4d6d", "boot": "#1f1526", "wpn": "#ff4d6d", "wpn2": "#ffe3e8",
            "cape": "#7f1d1d",
        },
    }
    p = palettes[cls]

    bob = 0
    leg_off = 0
    arm_swing = 0
    cape_wave = 0
    if frame_type == "idle":
        bob = 1 if fidx in (1, 2) else 0
        cape_wave = 1 if fidx in (1, 3) else 0
    elif frame_type == "walk":
        bob = 1 if fidx % 2 == 1 else 0
        leg_off = 2 if fidx == 0 else (-2 if fidx == 2 else 0)
        cape_wave = 2 if fidx in (0, 2) else 0
    elif frame_type == "attack":
        bob = 0 if fidx < 2 else 1
        arm_swing = -2 if fidx == 0 else (3 if fidx == 1 else (1 if fidx == 2 else 0))
        cape_wave = 2 if fidx >= 1 else 0

    by = 1 + bob

    # Cape fluide derrière
    put_rect(d, 7 - cape_wave, 13 + by, 6, 9, p["cape"])
    put_rect(d, 5 - cape_wave, 19 + by, 6, 5, p["cape"])
    if cls in ("sorcerer", "priest"):
        put_rect(d, 6 - cape_wave, 21 + by, 5, 3, p["accent_d"])

    # Jambes / cuisses + bottes hautes (silhouette élégante)
    lx1 = 12 + leg_off
    lx2 = 16 - leg_off
    put_rect(d, lx1, 22 + by, 3, 4, p["skin_d"] if cls in ("ranger", "sorcerer", "slayer") else p["main_d"])
    put_rect(d, lx2, 22 + by, 3, 4, p["skin"] if cls in ("ranger", "sorcerer", "slayer") else p["main"])
    put_rect(d, lx1, 26 + by, 3, 4, p["boot"])
    put_rect(d, lx2, 26 + by, 3, 4, p["boot"])
    put_px(d, lx1 + 2, 29 + by, p["accent"])
    put_px(d, lx2 + 2, 29 + by, p["accent"])

    # Jupe / taille cintrée / armure
    put_rect(d, 11, 18 + by, 9, 4, p["main"])
    put_rect(d, 11, 21 + by, 9, 2, p["accent"])
    put_rect(d, 12, 13 + by, 7, 5, p["main"])
    put_rect(d, 13, 14 + by, 5, 2, p["skin"] if cls in ("slayer", "sorcerer") else p["accent"])
    put_rect(d, 12, 16 + by, 7, 2, p["accent_d"])
    # Épaulières légères
    put_rect(d, 10, 13 + by, 3, 3, p["accent"])
    put_rect(d, 18, 13 + by, 3, 3, p["accent"])
    if cls == "knight":
        put_rect(d, 10, 12 + by, 4, 3, p["main"])
        put_rect(d, 17, 12 + by, 4, 3, p["main"])

    # Tête + visage mignon/expressif
    put_rect(d, 11, 6 + by, 9, 7, p["skin"])
    put_rect(d, 11, 11 + by, 2, 2, p["skin_d"])
    # Yeux lumineux
    put_rect(d, 15, 8 + by, 2, 2, p["eye"])
    put_px(d, 16, 8 + by, "#ffffff")
    put_rect(d, 18, 8 + by, 1, 2, p["eye"])
    # Joues rosées
    put_px(d, 14, 10 + by, "#ff99b5")
    put_px(d, 19, 10 + by, "#ff99b5")

    # Cheveux longs / coiffure par classe
    put_rect(d, 10, 4 + by, 11, 4, p["hair"])
    put_rect(d, 9, 6 + by, 3, 10, p["hair_d"])
    put_rect(d, 10, 6 + by, 2, 7, p["hair"])
    put_rect(d, 12, 4 + by, 6, 1, "#ffffff")
    # Frange stylée
    put_px(d, 14, 7 + by, p["hair"])
    put_px(d, 17, 7 + by, p["hair"])
    # Accessoire tête
    if cls == "knight":
        put_rect(d, 10, 3 + by, 10, 2, p["main"])
        put_rect(d, 13, 1 + by, 4, 2, p["accent"])
    elif cls == "priest":
        put_rect(d, 12, 2 + by, 7, 2, p["accent"])
        put_px(d, 15, 1 + by, p["wpn2"])
    elif cls == "ranger":
        put_rect(d, 9, 5 + by, 12, 1, p["accent"])
        put_rect(d, 18, 3 + by, 3, 2, "#80ff9c")
    elif cls == "sorcerer":
        put_rect(d, 8, 4 + by, 15, 2, p["main"])
        put_rect(d, 11, 1 + by, 9, 3, p["main"])
        put_rect(d, 13, 0 + by, 5, 2, p["accent"])
    elif cls == "hunter":
        put_rect(d, 10, 3 + by, 11, 2, p["main"])
        put_px(d, 19, 4 + by, p["accent"])
    elif cls == "slayer":
        put_px(d, 11, 2 + by, p["accent"])
        put_px(d, 19, 2 + by, p["accent"])
        put_rect(d, 12, 3 + by, 7, 1, p["accent"])

    # Bras + Arme signature
    wx = 20 + arm_swing
    wy = 15 + by
    if cls == "knight":
        # Épée + bouclier
        put_rect(d, 18, 16 + by, 3, 3, p["main"])
        put_rect(d, wx + 1, wy - 7, 2, 11, p["wpn"])
        put_rect(d, wx - 1, wy + 2, 6, 2, p["wpn2"])
        put_rect(d, 21, 15 + by, 4, 6, p["accent"])
        put_rect(d, 22, 16 + by, 2, 4, p["wpn2"])
    elif cls == "priest":
        # Sceptre lumineux
        put_rect(d, wx, wy - 6, 2, 14, p["accent_d"])
        put_rect(d, wx - 1, wy - 9, 4, 4, p["wpn"])
        put_rect(d, wx, wy - 8, 2, 2, p["wpn2"])
    elif cls == "ranger":
        # Arc recourbé
        put_rect(d, wx + 1, wy - 6, 2, 13, p["wpn"])
        put_rect(d, wx - 1, wy - 5, 2, 2, p["wpn"])
        put_rect(d, wx - 1, wy + 4, 2, 2, p["wpn"])
        put_rect(d, wx, wy - 4, 1, 9, p["wpn2"])
        if frame_type == "attack" and fidx >= 1:
            put_rect(d, wx + 1, wy, 7, 1, "#ffffff")
    elif cls == "sorcerer":
        # Bâton arcanique + orbe flottant
        put_rect(d, wx, wy - 6, 2, 14, "#5c3b8a")
        put_rect(d, wx - 2, wy - 10, 5, 5, p["wpn2"])
        put_rect(d, wx - 1, wy - 9, 3, 3, p["wpn"])
        put_px(d, wx, wy - 8, "#ffffff")
    elif cls == "hunter":
        # Arbalète
        put_rect(d, wx - 1, wy - 1, 7, 3, p["wpn"])
        put_rect(d, wx + 3, wy - 4, 2, 9, p["wpn2"])
        put_rect(d, wx + 5, wy, 3, 1, "#fef08a")
    elif cls == "slayer":
        # Grande lame écarlate
        put_rect(d, wx, wy - 9, 3, 14, p["wpn"])
        put_rect(d, wx + 1, wy - 9, 1, 12, p["wpn2"])
        put_rect(d, wx - 2, wy + 3, 6, 2, p["accent_d"])
        if frame_type == "attack" and fidx == 1:
            put_rect(d, wx + 2, wy - 6, 5, 10, "#ff4d6d")

    return add_outline(img)


def draw_monster_frame(kind, fidx, boss=False):
    size = 48 if boss else 32
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    bob = 2 if fidx in (1, 3) else 0
    cx = size // 2
    cy = size // 2 + bob

    if kind == "slime":
        c1, c2 = ("#ff4f81", "#a31845") if boss else ("#4ef2a1", "#1d9961")
        r = 16 if boss else 10
        d.ellipse([cx - r, cy - r + 4, cx + r, cy + r], fill=hex_rgba(c1))
        d.ellipse([cx - r + 3, cy - r + 7, cx + r - 3, cy + r - 3], fill=hex_rgba(c2))
        d.ellipse([cx - r + 3, cy - r + 6, cx - 2, cy - r + 11], fill=hex_rgba("#e2fff2"))
        put_rect(d, cx - 5, cy, 3, 3, "#1a1226")
        put_rect(d, cx + 2, cy, 3, 3, "#1a1226")
        put_px(d, cx - 4, cy + 1, "#ffffff")
        put_px(d, cx + 3, cy + 1, "#ffffff")
    elif kind == "goblin":
        c1, c2 = ("#9f3a3a", "#5c1616") if boss else ("#72c949", "#3f8224")
        s = 1.4 if boss else 1.0
        w, h = int(12 * s), int(12 * s)
        put_rect(d, cx - w // 2, cy - h // 2, w, h, c1)
        put_rect(d, cx - w // 2 - 4, cy - h // 2 + 2, 4, 3, c2)
        put_rect(d, cx + w // 2, cy - h // 2 + 2, 4, 3, c2)
        put_rect(d, cx - 4, cy - 2, 3, 3, "#ffdd57")
        put_rect(d, cx + 1, cy - 2, 3, 3, "#ffdd57")
        put_rect(d, cx - w // 2 + 1, cy + h // 2, w - 2, int(6 * s), "#6b4423")
        put_rect(d, cx - w // 2 - 5, cy - 1, 5, 2, "#cbd5e1")
    elif kind == "skeleton":
        s = 1.35 if boss else 1.0
        w = int(12 * s)
        put_rect(d, cx - w // 2, cy - int(11 * s), w, int(10 * s), "#f1f5f9")
        put_rect(d, cx - 4, cy - int(7 * s), 3, 3, "#ff3b5c" if boss else "#1e293b")
        put_rect(d, cx + 1, cy - int(7 * s), 3, 3, "#ff3b5c" if boss else "#1e293b")
        put_rect(d, cx - int(4 * s), cy + 1, int(8 * s), int(8 * s), "#cbd5e1")
        put_rect(d, cx - int(3 * s), cy + 3, int(6 * s), 1, "#334155")
        put_rect(d, cx - int(3 * s), cy + 6, int(6 * s), 1, "#334155")
        put_rect(d, cx - w // 2 - 6, cy - 4, 4, 14, "#94a3b8")
    elif kind == "demon":
        s = 1.35 if boss else 1.0
        w = int(14 * s)
        put_rect(d, cx - w // 2 - 5, cy - int(10 * s), 6, int(12 * s), "#5b1533")
        put_rect(d, cx + w // 2 - 1, cy - int(10 * s), 6, int(12 * s), "#5b1533")
        put_rect(d, cx - w // 2, cy - int(10 * s), w, int(14 * s), "#e11d48")
        put_rect(d, cx - w // 2 - 2, cy - int(14 * s), 4, 5, "#fbbf24")
        put_rect(d, cx + w // 2 - 2, cy - int(14 * s), 4, 5, "#fbbf24")
        put_rect(d, cx - 5, cy - int(5 * s), 3, 3, "#fef08a")
        put_rect(d, cx + 2, cy - int(5 * s), 3, 3, "#fef08a")
        put_rect(d, cx - 4, cy + int(4 * s), 8, int(8 * s), "#9f1239")
    else:  # angel / wisp / celestial
        c1 = "#c084fc" if boss else "#67e8f9"
        c2 = "#f472b6" if boss else "#38bdf8"
        r = 14 if boss else 9
        d.ellipse([cx - r - 6, cy - 6, cx - r + 4, cy + 8], fill=hex_rgba("#f8fafc"))
        d.ellipse([cx + r - 4, cy - 6, cx + r + 6, cy + 8], fill=hex_rgba("#f8fafc"))
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=hex_rgba(c1))
        d.ellipse([cx - r + 4, cy - r + 4, cx + r - 4, cy + r - 4], fill=hex_rgba(c2))
        put_rect(d, cx - 4, cy - 2, 3, 3, "#ffffff")
        put_rect(d, cx + 2, cy - 2, 3, 3, "#ffffff")
        if boss:
            d.ellipse([cx - 10, cy - r - 8, cx + 10, cy - r - 2], outline=hex_rgba("#fde047"), width=2)

    return add_outline(img, "#140d1d")


def generate_all():
    classes = ["knight", "priest", "ranger", "sorcerer", "hunter", "slayer"]
    anim_types = ["idle", "walk", "attack"]
    # Atlas héros : 6 lignes x 12 colonnes (4 idle + 4 walk + 4 attack) en 32x32
    atlas = Image.new("RGBA", (32 * 12, 32 * len(classes)), (0, 0, 0, 0))
    for r, cls in enumerate(classes):
        for t_i, at in enumerate(anim_types):
            for f in range(4):
                spr = draw_hero_frame(cls, at, f)
                atlas.paste(spr, ((t_i * 4 + f) * 32, r * 32))
    atlas.save(os.path.join(OUT_DIR, "heroes.png"), optimize=True)

    # Atlas monstres : 5 types x 4 frames en 32x32
    kinds = ["slime", "goblin", "skeleton", "demon", "celestial"]
    m_atlas = Image.new("RGBA", (32 * 4, 32 * len(kinds)), (0, 0, 0, 0))
    for r, k in enumerate(kinds):
        for f in range(4):
            m_atlas.paste(draw_monster_frame(k, f, boss=False), (f * 32, r * 32))
    m_atlas.save(os.path.join(OUT_DIR, "monsters.png"), optimize=True)

    # Atlas boss : 5 types x 4 frames en 48x48
    b_atlas = Image.new("RGBA", (48 * 4, 48 * len(kinds)), (0, 0, 0, 0))
    for r, k in enumerate(kinds):
        for f in range(4):
            b_atlas.paste(draw_monster_frame(k, f, boss=True), (f * 48, r * 48))
    b_atlas.save(os.path.join(OUT_DIR, "bosses.png"), optimize=True)

    total = sum(
        os.path.getsize(os.path.join(OUT_DIR, fn))
        for fn in ("heroes.png", "monsters.png", "bosses.png")
    )
    print(f"Assets générés dans {OUT_DIR} — poids total : {total / 1024:.1f} Ko")


if __name__ == "__main__":
    generate_all()
