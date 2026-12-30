#!/usr/bin/env python3
"""
Taskbar Hero Lite — Prototype idle ARPG ultra-léger façon TBH: Task Bar Hero.
Conçu pour tourner sans jamais faire ramer une petite configuration.
"""
import os
import sys
import resource
import pygame

os.environ.setdefault("SDL_VIDEO_WINDOW_POS", "center")

from engine import GameEngine
from sprites import SpriteBank
from ui import BAR_H, FULL_H, UIRenderer, WIN_W


def get_ram_mb():
    # RSS approximatif en Mo sur Linux
    try:
        with open("/proc/self/statm", "r", encoding="utf-8") as f:
            pages = int(f.read().split()[1])
        return (pages * os.sysconf("SC_PAGE_SIZE")) / (1024 * 1024)
    except Exception:
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0


def main():
    headless_frames = int(os.environ.get("TBH_HEADLESS_FRAMES", "0"))
    pygame.init()
    pygame.display.set_caption("Taskbar Hero Lite — Prototype")

    screen = pygame.display.set_mode((WIN_W, FULL_H))
    clock = pygame.time.Clock()

    sprites = SpriteBank(scale=2)
    engine = GameEngine()
    ui = UIRenderer(engine, sprites)

    ram_mb = get_ram_mb()
    ram_timer = 0.0
    frame_count = 0
    running = True

    while running:
        dt = min(0.05, clock.tick(ui.fps_cap) / 1000.0)
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_ESCAPE:
                    running = False
                elif ev.key == pygame.K_m:
                    ui.expanded = not ui.expanded
                    h = FULL_H if ui.expanded else BAR_H
                    screen = pygame.display.set_mode((WIN_W, h))
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                action = ui.handle_click(ev.pos)
                if action == "resize":
                    h = FULL_H if ui.expanded else BAR_H
                    screen = pygame.display.set_mode((WIN_W, h))

        engine.update(dt)
        ram_timer += dt
        if ram_timer >= 1.5:
            ram_timer = 0.0
            ram_mb = get_ram_mb()

        ui.draw(screen, clock.get_fps(), ram_mb)
        pygame.display.flip()

        frame_count += 1
        if headless_frames > 0 and frame_count >= headless_frames:
            print(f"TEST OK: {frame_count} frames rendues, RAM={ram_mb:.1f} Mo, Stage={engine.stage}, Or={engine.gold}")
            running = False

    engine.save()
    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()
