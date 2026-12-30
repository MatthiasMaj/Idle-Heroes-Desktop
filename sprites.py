"""
Chargeur d'atlas pixel art ultra-léger avec mise à l'échelle nearest-neighbor.
"""
import os
import pygame

ASSETS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")


class SpriteBank:
    def __init__(self, scale=2):
        self.scale = scale
        self.heroes = {}   # (row, anim_name) -> [Surface x4]
        self.monsters = {} # row -> [Surface x4]
        self.bosses = {}   # row -> [Surface x4]
        self._load_all()

    def _slice(self, sheet, x, y, w, h, scale):
        sub = sheet.subsurface(pygame.Rect(x, y, w, h)).copy()
        if scale != 1:
            sub = pygame.transform.scale(sub, (w * scale, h * scale))
        return sub

    def _load_all(self):
        h_path = os.path.join(ASSETS_DIR, "heroes.png")
        m_path = os.path.join(ASSETS_DIR, "monsters.png")
        b_path = os.path.join(ASSETS_DIR, "bosses.png")

        h_sheet = pygame.image.load(h_path).convert_alpha()
        h_size = h_sheet.get_height() // 6
        h_scale = 1 if h_size >= 64 else self.scale
        for row in range(6):
            for t_i, anim in enumerate(("idle", "walk", "attack")):
                frames = [
                    self._slice(h_sheet, (t_i * 4 + f) * h_size, row * h_size, h_size, h_size, h_scale)
                    for f in range(4)
                ]
                self.heroes[(row, anim)] = frames

        m_sheet = pygame.image.load(m_path).convert_alpha()
        for row in range(5):
            frames = [
                pygame.transform.flip(
                    self._slice(m_sheet, f * 32, row * 32, 32, 32, self.scale),
                    True, False,
                )
                for f in range(4)
            ]
            self.monsters[row] = frames

        b_sheet = pygame.image.load(b_path).convert_alpha()
        for row in range(5):
            frames = [
                pygame.transform.flip(
                    self._slice(b_sheet, f * 48, row * 48, 48, 48, self.scale),
                    True, False,
                )
                for f in range(4)
            ]
            self.bosses[row] = frames

    def get_hero(self, row, anim, t):
        frames = self.heroes[(row, anim)]
        if anim == "attack":
            idx = min(len(frames) - 1, int(t * 8.5))
            return frames[idx]
        speed = 5.0 if anim == "idle" else 9.0
        return frames[int(t * speed) % len(frames)]

    def get_monster(self, row, t, boss=False):
        frames = self.bosses[row] if boss else self.monsters[row]
        return frames[int(t * 5.5) % len(frames)]
