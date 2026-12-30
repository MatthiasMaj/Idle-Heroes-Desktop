#!/usr/bin/env python3
"""
Taskbar Hero Lite — Overlay bureau transparent (sans fenêtre, sans bordure).
Tourne directement au-dessus du bureau via GTK3 + Cairo (XWayland) avec
transparence alpha réelle, positionnement en bas de l'écran et click-through
sur les zones vides.
"""
import os
import sys
import time

os.environ.setdefault("GDK_BACKEND", "x11")

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk

from data import CLASSES, CLASS_ORDER, DIFFICULTIES, RARITIES, RUNES, SLOTS, SLOT_NAMES
from engine import GameEngine

ASSETS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")

WIN_W = 1040
BAR_H = 132
MENU_H = 340
FULL_H = BAR_H + MENU_H

# Palette (R, G, B en 0..1)
def rgb(t):
    return (t[0] / 255.0, t[1] / 255.0, t[2] / 255.0)


C_ACCENT = rgb((232, 82, 148))
C_TEXT = rgb((245, 240, 252))
C_MUTED = rgb((178, 170, 200))
C_GOLD = rgb((255, 212, 78))
C_CRYST = rgb((95, 225, 255))
C_GREEN = rgb((86, 232, 142))
C_RED = rgb((245, 82, 106))


class CairoSpriteBank:
    """Charge les spritesheets PNG en surfaces Cairo pré-redimensionnées (nearest-neighbor)."""

    def __init__(self, scale=2):
        self.scale = scale
        self.heroes = {}
        self.monsters = {}
        self.bosses = {}
        self._load_all()

    def _pb_to_surface(self, pb, x, y, w, h, flip=False, out_size=None):
        sub = pb.new_subpixbuf(x, y, w, h)
        if out_size is not None:
            tw, th = out_size
        else:
            tw, th = w * self.scale, h * self.scale
        scaled = sub.scale_simple(tw, th, GdkPixbuf.InterpType.NEAREST)
        if flip:
            scaled = scaled.flip(True)
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, scaled.get_width(), scaled.get_height())
        cr = cairo.Context(surf)
        Gdk.cairo_set_source_pixbuf(cr, scaled, 0, 0)
        cr.paint()
        return surf

    def _load_all(self):
        hp = GdkPixbuf.Pixbuf.new_from_file(os.path.join(ASSETS_DIR, "heroes.png"))
        h_size = hp.get_height() // 6
        h_out = (72, 72) if h_size >= 64 else (h_size * self.scale, h_size * self.scale)
        for row in range(6):
            for ti, anim in enumerate(("idle", "walk", "attack")):
                self.heroes[(row, anim)] = [
                    self._pb_to_surface(hp, (ti * 4 + f) * h_size, row * h_size, h_size, h_size, flip=False, out_size=h_out)
                    for f in range(4)
                ]
        mp = GdkPixbuf.Pixbuf.new_from_file(os.path.join(ASSETS_DIR, "monsters.png"))
        for row in range(5):
            self.monsters[row] = [
                self._pb_to_surface(mp, f * 32, row * 32, 32, 32, flip=True)
                for f in range(4)
            ]
        bp = GdkPixbuf.Pixbuf.new_from_file(os.path.join(ASSETS_DIR, "bosses.png"))
        for row in range(5):
            self.bosses[row] = [
                self._pb_to_surface(bp, f * 48, row * 48, 48, 48, flip=True)
                for f in range(4)
            ]

    def get_hero(self, row, anim, t):
        frames = self.heroes[(row, anim)]
        if anim == "attack":
            idx = min(len(frames) - 1, int(t * 8.5))
            return frames[idx]
        spd = 5.0 if anim == "idle" else 9.0
        return frames[int(t * spd) % len(frames)]

    def get_monster(self, row, t, boss=False):
        frames = self.bosses[row] if boss else self.monsters[row]
        return frames[int(t * 5.5) % len(frames)]


def round_rect(cr, x, y, w, h, r=6):
    r = min(r, w / 2, h / 2)
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -1.5708, 0)
    cr.arc(x + w - r, y + h - r, r, 0, 1.5708)
    cr.arc(x + r, y + h - r, r, 1.5708, 3.1416)
    cr.arc(x + r, y + r, r, 3.1416, 4.7124)
    cr.close_path()


class DesktopOverlay(Gtk.Window):
    def __init__(self, headless_frames=0):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.headless_frames = headless_frames
        self.frame_count = 0

        self.set_title("Taskbar Hero Desktop")
        self.set_decorated(False)
        self.set_app_paintable(True)
        self.set_keep_above(True)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.stick()
        self.set_accept_focus(True)
        self.set_focus_on_map(False)
        self._quitting = False

        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        if visual and screen.is_composited():
            self.set_visual(visual)

        self.eng = GameEngine()
        self.spr = CairoSpriteBank(scale=2)

        self.menu_open = False
        self.tab = "party"
        self.fps_cap = 24
        self.cube_slot = "weapon"
        self.cube_min_rar = 1
        self.cube_msg = ""
        self.buttons = []  # (x, y, w, h, bid, payload)
        self.dragging = False
        self.drag_off = (0, 0)

        # Position au-dessus du bas de l'écran (marge pour le dock GNOME)
        disp = Gdk.Display.get_default()
        mon = disp.get_primary_monitor() or disp.get_monitor(0)
        self.mon_geo = mon.get_geometry()
        self.win_x = self.mon_geo.x + (self.mon_geo.width - WIN_W) // 2
        self.win_y_bottom = self.mon_geo.y + self.mon_geo.height - 6

        self.area = Gtk.DrawingArea()
        self.area.set_size_request(WIN_W, BAR_H)
        self.area.add_events(
            Gdk.EventMask.BUTTON_PRESS_MASK
            | Gdk.EventMask.BUTTON_RELEASE_MASK
            | Gdk.EventMask.POINTER_MOTION_MASK
        )
        self.area.connect("draw", self.on_draw)
        self.area.connect("button-press-event", self.on_press)
        self.area.connect("button-release-event", self.on_release)
        self.area.connect("motion-notify-event", self.on_motion)
        self.add(self.area)

        self.connect("destroy", self.on_quit)
        self.connect("configure-event", self._on_configure)
        self.connect("key-press-event", self._on_key)
        self.last_t = time.monotonic()
        self.timer_id = None
        self.apply_geometry()
        self.show_all()
        GLib.idle_add(self._update_input_shape)
        self._restart_timer()

    def _on_configure(self, *_args):
        self._update_input_shape()
        return False

    def _on_key(self, _widget, ev):
        if ev.keyval == Gdk.KEY_Escape:
            if self.menu_open:
                self.menu_open = False
                self.apply_geometry()
            else:
                self.on_quit()
            return True
        return False

    def current_height(self):
        return FULL_H if self.menu_open else BAR_H

    def combat_offset_y(self):
        # Les héros marchent toujours tout en bas de la fenêtre
        return MENU_H if self.menu_open else 0

    def apply_geometry(self):
        h = self.current_height()
        self.set_size_request(WIN_W, h)
        self.area.set_size_request(WIN_W, h)
        self.resize(WIN_W, h)
        self.move(int(self.win_x), int(self.win_y_bottom - h))
        self._update_input_shape()
        GLib.idle_add(self._update_input_shape)

    def _update_input_shape(self):
        """Permet de cliquer à travers le vide transparent au-dessus de la barre."""
        gdk_win = self.get_window()
        if not gdk_win:
            return False
        if self.menu_open:
            reg = cairo.Region([
                cairo.RectangleInt(0, 0, WIN_W, FULL_H),
            ])
        else:
            reg = cairo.Region([
                cairo.RectangleInt(0, 0, WIN_W, 34),
                cairo.RectangleInt(0, BAR_H - 38, WIN_W, 38),
                cairo.RectangleInt(20, 34, 380, BAR_H - 34),
                cairo.RectangleInt(620, 34, 420, BAR_H - 34),
            ])
        try:
            gdk_win.input_shape_combine_region(reg, 0, 0)
        except Exception:
            try:
                self.input_shape_combine_region(reg)
            except Exception:
                pass
        return False

    def _restart_timer(self):
        if self.timer_id is not None:
            GLib.source_remove(self.timer_id)
        interval = max(16, int(1000 / self.fps_cap))
        self.timer_id = GLib.timeout_add(interval, self.on_tick)

    def on_tick(self):
        now = time.monotonic()
        dt = min(0.05, now - self.last_t)
        self.last_t = now
        self.eng.update(dt)
        self.area.queue_draw()

        self.frame_count += 1
        if self.headless_frames > 0 and self.frame_count >= self.headless_frames:
            print(f"OVERLAY OK: {self.frame_count} frames, Stage={self.eng.stage}, Or={self.eng.gold}")
            self.eng.save()
            Gtk.main_quit()
            return False
        return True

    def on_quit(self, *_args):
        if self._quitting:
            return
        self._quitting = True
        if self.timer_id is not None:
            GLib.source_remove(self.timer_id)
            self.timer_id = None
        try:
            self.eng.save()
        except Exception:
            pass
        self.hide()
        Gtk.main_quit()

    # ---------- SOURIS / DRAG ----------
    def on_press(self, _widget, ev):
        if ev.button != 1:
            return False
        for x, y, w, h, bid, payload in reversed(self.buttons):
            if x <= ev.x <= x + w and y <= ev.y <= y + h:
                self._dispatch(bid, payload)
                self.area.queue_draw()
                return True
        # Drag en attrapant la barre HUD
        oy = self.combat_offset_y()
        if oy <= ev.y <= oy + 32 or ev.y >= oy + BAR_H - 32:
            self.dragging = True
            wx, wy = self.get_position()
            self.drag_off = (ev.x_root - wx, ev.y_root - wy)
            return True
        return False

    def on_motion(self, _widget, ev):
        if self.dragging:
            nx = ev.x_root - self.drag_off[0]
            ny = ev.y_root - self.drag_off[1]
            self.win_x = nx
            self.win_y_bottom = ny + self.current_height()
            self.move(int(nx), int(ny))
            return True
        return False

    def on_release(self, _widget, _ev):
        self.dragging = False
        return False

    # ---------- DESSIN ----------
    def _text(self, cr, x, y, txt, size=12, color=C_TEXT, bold=False, shadow=True):
        cr.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
        cr.set_font_size(size)
        if shadow:
            cr.set_source_rgba(0.05, 0.03, 0.08, 0.85)
            cr.move_to(x + 1, y + 1)
            cr.show_text(txt)
        cr.set_source_rgba(*color, 1.0)
        cr.move_to(x, y)
        cr.show_text(txt)

    def _btn(self, cr, x, y, w, h, label, bid, payload=None, active=False, bg=(0.14, 0.12, 0.22, 0.86), fg=C_TEXT, border=(0.40, 0.34, 0.56, 0.9), size=11):
        round_rect(cr, x, y, w, h, 5)
        if active:
            cr.set_source_rgba(0.32, 0.18, 0.42, 0.94)
        else:
            cr.set_source_rgba(*bg)
        cr.fill_preserve()
        if active:
            cr.set_source_rgba(*C_ACCENT, 1.0)
        else:
            cr.set_source_rgba(*border)
        cr.set_line_width(1.2)
        cr.stroke()

        cr.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        cr.set_font_size(size)
        ext = cr.text_extents(label)
        cr.set_source_rgba(*fg, 1.0)
        cr.move_to(x + (w - ext.width) / 2 - ext.x_bearing, y + (h + ext.height) / 2 - 1)
        cr.show_text(label)
        self.buttons.append((x, y, w, h, bid, payload))

    def on_draw(self, _widget, cr):
        self.buttons.clear()
        # Effacement alpha total -> 100% transparent sur le bureau !
        cr.set_operator(cairo.OPERATOR_CLEAR)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)

        if self.menu_open:
            self._draw_menu(cr)
        self._draw_combat_strip(cr, self.combat_offset_y())
        return False

    def _draw_combat_strip(self, cr, oy):
        diff = DIFFICULTIES[self.eng.difficulty]

        # Fine ombre de sol semi-transparente pour ancrer les personnages sur le bureau
        round_rect(cr, 0, oy + 98, WIN_W, 30, 8)
        cr.set_source_rgba(0.07, 0.06, 0.11, 0.62)
        cr.fill()
        cr.set_source_rgba(*C_ACCENT, 0.45)
        cr.set_line_width(1.5)
        cr.move_to(12, oy + 99)
        cr.line_to(WIN_W - 12, oy + 99)
        cr.stroke()

        # Pilule HUD en haut à gauche (compacte, semi-transparente)
        round_rect(cr, 8, oy + 4, 650, 24, 6)
        cr.set_source_rgba(0.08, 0.06, 0.13, 0.80)
        cr.fill_preserve()
        cr.set_source_rgba(0.45, 0.36, 0.64, 0.7)
        cr.set_line_width(1)
        cr.stroke()
        hud = f"S{self.eng.stage}/{self.eng.max_stage} V{self.eng.wave} {diff['name']} | Or:{self.eng.gold} Cr:{self.eng.crystals} Cof:{self.eng.chests} Pa:{self.eng.scrolls} Ru:{self.eng.rune_points}"
        self._text(cr, 16, oy + 20, hud, size=10.5, color=C_GOLD, bold=True)
        if self.eng.chests > 0:
            self._btn(cr, 666, oy + 4, 88, 24, f"Ouvrir ({self.eng.chests})", "open_chests", bg=(0.42, 0.28, 0.12, 0.92), fg=C_GOLD, size=10)

        # Contrôles flottants en haut à droite
        self._btn(cr, WIN_W - 178, oy + 4, 50, 24, f"{self.fps_cap}fps", "toggle_fps", size=10)
        self._btn(cr, WIN_W - 122, oy + 4, 82, 24, "Fermer" if self.menu_open else "⚙ Menu", "toggle_menu", active=self.menu_open, size=11)
        self._btn(cr, WIN_W - 34, oy + 4, 26, 24, "✕", "quit", bg=(0.48, 0.14, 0.20, 0.94), size=12)

        # Colonnes de lumière de loot
        for lx, rar_id, life, _name in self.eng.loot_beams:
            rc = rgb(RARITIES[rar_id]["color"])
            a = min(0.55, life * 0.35)
            bw = 10 + rar_id * 2
            cr.set_source_rgba(*rc, a * 0.45)
            cr.rectangle(lx - bw / 2, oy + 12, bw, 88)
            cr.fill()
            cr.set_source_rgba(*rc, a)
            cr.rectangle(lx - 1.5, oy + 12, 3, 88)
            cr.fill()

        # Héros actifs (flottent directement sur le bureau)
        for cid in self.eng.active_party:
            h = self.eng.heroes[cid]
            c = CLASSES[cid]
            if h["hp"] <= 0:
                continue
            sp = self.spr.get_hero(c["row"], h["anim"], h["anim_t"])
            sx, sy = int(h["x"]) - sp.get_width() // 2, oy + 102 - sp.get_height()
            # Ombre portée
            cr.set_source_rgba(0, 0, 0, 0.45)
            cr.save()
            cr.translate(h["x"], oy + 100)
            cr.scale(16, 4)
            cr.arc(0, 0, 1, 0, 6.2832)
            cr.restore()
            cr.fill()
            cr.set_source_surface(sp, sx, sy)
            cr.paint()

            # Mini barre HP
            bw = 40
            ratio = max(0.0, min(1.0, h["hp"] / h["max_hp"]))
            bx, by = int(h["x"]) - bw // 2, sy - 5
            cr.set_source_rgba(0.05, 0.04, 0.08, 0.85)
            cr.rectangle(bx, by, bw, 5)
            cr.fill()
            cr.set_source_rgba(*C_GREEN, 1.0)
            cr.rectangle(bx + 1, by + 1, (bw - 2) * ratio, 3)
            cr.fill()

        # Monstres & Boss
        for m in self.eng.monsters:
            sp = self.spr.get_monster(m["row"], m["anim_t"], boss=m["boss"])
            sx, sy = int(m["x"]) - sp.get_width() // 2, oy + (104 if m["boss"] else 101) - sp.get_height()
            cr.set_source_rgba(0, 0, 0, 0.45)
            cr.save()
            cr.translate(m["x"], oy + 100)
            cr.scale(24 if m["boss"] else 15, 4)
            cr.arc(0, 0, 1, 0, 6.2832)
            cr.restore()
            cr.fill()
            cr.set_source_surface(sp, sx, sy)
            cr.paint()

            bw = 62 if m["boss"] else 36
            ratio = max(0.0, min(1.0, m["hp"] / m["max_hp"]))
            bx, by = int(m["x"]) - bw // 2, sy - 5
            cr.set_source_rgba(0.05, 0.04, 0.08, 0.85)
            cr.rectangle(bx, by, bw, 5)
            cr.fill()
            col = rgb((255, 185, 65)) if m["boss"] else C_RED
            if m["slow_t"] > 0:
                col = C_CRYST
            cr.set_source_rgba(*col, 1.0)
            cr.rectangle(bx + 1, by + 1, (bw - 2) * ratio, 3)
            cr.fill()

        # Projectiles
        for p in self.eng.projectiles:
            cr.set_source_rgba(*rgb(p["color"]), 0.95)
            cr.arc(p["x"], oy + p["y"], p["radius"], 0, 6.2832)
            cr.fill()
            cr.set_source_rgba(1, 1, 1, 0.95)
            cr.arc(p["x"], oy + p["y"], max(1.5, p["radius"] - 2), 0, 6.2832)
            cr.fill()

        # Particules
        for x, y, _vx, _vy, col, _life, sz in self.eng.particles:
            cr.set_source_rgba(*rgb(col), 0.9)
            cr.rectangle(x, oy + y, sz, sz)
            cr.fill()

        # Dégâts flottants
        for x, y, txt, col, _life, _max in self.eng.floating:
            self._text(cr, x - len(txt) * 3.5, oy + y, txt, size=12, color=rgb(col), bold=True)

        # Bannière centrale
        if self.eng.banner_t > 0 and self.eng.banner_text:
            round_rect(cr, WIN_W / 2 - 140, oy + 32, 280, 24, 6)
            cr.set_source_rgba(0.09, 0.07, 0.16, 0.85)
            cr.fill_preserve()
            cr.set_source_rgba(*C_ACCENT, 0.9)
            cr.stroke()
            self._text(cr, WIN_W / 2 - len(self.eng.banner_text) * 3.8, oy + 48, self.eng.banner_text, size=12, color=C_GOLD, bold=True)

        # Mini statut des 3 héros en bas
        bx = 16
        for cid in self.eng.active_party:
            h = self.eng.heroes[cid]
            c = CLASSES[cid]
            self._text(cr, bx, oy + 118, f"{c['name']} Nv.{h['level']}  HP {h['hp']}/{h['max_hp']}", size=11, color=rgb(c["color"]), bold=True)
            bx += 210
        self._text(cr, WIN_W - 110, oy + 118, f"Tués: {self.eng.kills_total}", size=11, color=C_MUTED, shadow=False)

    def _draw_menu(self, cr):
        # Tiroir translucide élégant juste au-dessus des héros
        round_rect(cr, 0, 0, WIN_W, MENU_H - 4, 10)
        cr.set_source_rgba(0.09, 0.08, 0.15, 0.92)
        cr.fill_preserve()
        cr.set_source_rgba(*C_ACCENT, 0.65)
        cr.set_line_width(1.2)
        cr.stroke()

        tabs = [
            ("party", "Équipe & Compétences"),
            ("inv", f"Inventaire ({len(self.eng.inventory)})"),
            ("cube", "Cube Hero-dric"),
            ("runes", f"Runes ({self.eng.rune_points})"),
            ("stages", "Stages & Difficulté"),
        ]
        x = 12
        for tid, label in tabs:
            w = 154 if tid in ("party", "stages") else 132
            self._btn(cr, x, 10, w, 26, label, "tab", tid, active=(self.tab == tid), size=11)
            x += w + 8

        self._btn(cr, WIN_W - 294, 10, 92, 26, f"Auto-Éq: {'ON' if self.eng.auto_equip else 'OFF'}", "toggle_autoeq", active=self.eng.auto_equip, size=10)
        self._btn(cr, WIN_W - 196, 10, 92, 26, f"Auto-Stg: {'ON' if self.eng.auto_advance else 'OFF'}", "toggle_autoadv", active=self.eng.auto_advance, size=10)
        self._btn(cr, WIN_W - 98, 10, 60, 26, "Fermer", "toggle_menu", active=True, size=10)
        self._btn(cr, WIN_W - 34, 10, 24, 26, "✕", "quit", bg=(0.48, 0.14, 0.20, 0.94), size=11)

        if self.tab == "party":
            self._draw_party(cr)
        elif self.tab == "inv":
            self._draw_inv(cr)
        elif self.tab == "cube":
            self._draw_cube(cr)
        elif self.tab == "runes":
            self._draw_runes(cr)
        elif self.tab == "stages":
            self._draw_stages(cr)

    def _draw_party(self, cr):
        for i, cid in enumerate(CLASS_ORDER):
            c = CLASSES[cid]
            h = self.eng.heroes[cid]
            in_p = cid in self.eng.active_party
            sel = self.eng.selected_hero == cid
            x = 14 + (i % 3) * 195
            y = 48 + (i // 3) * 136
            round_rect(cr, x, y, 185, 126, 6)
            cr.set_source_rgba(0.18, 0.14, 0.27, 0.92 if sel else 0.78)
            cr.fill_preserve()
            cr.set_source_rgba(*rgb(c["color"]) if in_p else (0.35, 0.30, 0.48), 1.0)
            cr.set_line_width(2 if sel or in_p else 1)
            cr.stroke()
            self.buttons.append((x, y, 185, 90, "select_hero", cid))

            sp = self.spr.get_hero(c["row"], "idle", self.eng.elapsed)
            cr.set_source_surface(sp, x + 2, y + 10)
            cr.paint()
            self._text(cr, x + 68, y + 22, c["name"], size=13, color=rgb(c["color"]), bold=True)
            self._text(cr, x + 68, y + 40, c["role"], size=10, color=C_MUTED, shadow=False)
            self._text(cr, x + 68, y + 58, f"Nv.{h['level']} ATK {h['atk']}", size=11, color=C_TEXT)
            self._text(cr, x + 68, y + 74, f"HP {h['max_hp']}", size=11, color=C_GREEN)

            self._btn(cr, x + 12, y + 92, 161, 24, "Dans l'équipe ✓" if in_p else "Déployer", "toggle_party", cid, active=in_p, size=10)

        # Détail à droite
        dx, dy = 608, 48
        round_rect(cr, dx, dy, 418, 272, 7)
        cr.set_source_rgba(0.13, 0.11, 0.21, 0.9)
        cr.fill_preserve()
        cr.set_source_rgba(0.38, 0.32, 0.52, 0.9)
        cr.stroke()

        cid = self.eng.selected_hero
        c = CLASSES[cid]
        h = self.eng.heroes[cid]
        self._text(cr, dx + 14, dy + 24, f"{c['name']} — Nv.{h['level']}  (Slots: {len(self.eng.active_party)}/{self.eng.max_party_size()})", size=14, color=rgb(c["color"]), bold=True)
        self._text(cr, dx + 14, dy + 42, f"ATK {h['atk']} | DEF {h['def']} | Crit {int(h['crit']*100)}% | VdV {int(h['lifesteal']*100)}% | ×All {h['mult_all']:.2f} ×El {h['mult_elem']:.2f}", size=9.5, color=C_MUTED, shadow=False)
        for idx, (slot, sname) in enumerate(SLOTS):
            it = h["equip"][slot]
            yy = dy + 66 + idx * 19
            if it:
                socks = it.get("sockets", {})
                sd = f" [D:{len(socks.get('deco',[]))} E:{len(socks.get('eng',[]))} I:{len(socks.get('ins',[]))}]"
                self._text(cr, dx + 14, yy, f"{sname}: {it['name']} ({RARITIES[it['rarity']]['name']}){sd}"[:56], size=9.5, color=rgb(RARITIES[it["rarity"]]["color"]), shadow=False)
            else:
                self._text(cr, dx + 14, yy, f"{sname}: — vide —", size=10, color=C_MUTED, shadow=False)

        self._text(cr, dx + 14, dy + 194, "Compétences actives :", size=11, color=C_ACCENT, bold=True)
        for idx, sk in enumerate(c["skills"]):
            cd = h["skill_cds"][idx]
            st = "Prêt" if cd <= 0 else f"{cd:.1f}s"
            self._text(cr, dx + 14, dy + 212 + idx * 16, f"• {sk['name']} [{st}] — {sk['desc']}", size=10, color=C_TEXT, shadow=False)
        self._text(cr, dx + 14, dy + 262, "Passives: " + " | ".join(c["passives"]), size=9.5, color=C_GREEN, shadow=False)

    def _draw_inv(self, cr):
        self._text(cr, 14, 62, f"Inventaire ({len(self.eng.inventory)}/48) — Équiper sur : {CLASSES[self.eng.selected_hero]['name']}", size=12, bold=True)
        self._btn(cr, 620, 46, 130, 24, "Recycler ≤ Rare", "salvage_rare", size=10)
        self._btn(cr, 760, 46, 130, 24, "Trier (Rareté)", "sort_inv", size=10)
        self._btn(cr, 900, 46, 126, 24, "Changer Héros", "cycle_hero", size=10)

        items = self.eng.inventory[:15]
        if not items:
            self._text(cr, 14, 100, "Inventaire vide — vos héros lootent automatiquement au combat !", size=12, color=C_MUTED, shadow=False)
            return
        for idx, it in enumerate(items):
            x = 14 + (idx % 3) * 340
            y = 82 + (idx // 3) * 48
            rc = rgb(RARITIES[it["rarity"]]["color"])
            round_rect(cr, x, y, 330, 42, 5)
            cr.set_source_rgba(0.14, 0.12, 0.22, 0.9)
            cr.fill_preserve()
            cr.set_source_rgba(*rc, 0.9)
            cr.stroke()
            self._text(cr, x + 8, y + 17, f"{it['name']} [{SLOT_NAMES[it['slot']]}]"[:34], size=10.5, color=rc, bold=True)
            st_txt = " ".join(f"{k.upper()}+{v}" for k, v in list(it["stats"].items())[:3])
            self._text(cr, x + 8, y + 33, f"Nv.{it['ilvl']}  {st_txt}"[:36], size=9.5, color=C_MUTED, shadow=False)
            self._btn(cr, x + 236, y + 9, 48, 24, "Équip", "equip_item", it["uid"], size=9.5)
            self._btn(cr, x + 288, y + 9, 34, 24, "×", "salvage_item", it["uid"], bg=(0.35, 0.12, 0.18, 0.9), size=10)

    def _draw_cube(self, cr):
        self._text(cr, 16, 60, "Hero-dric Cube — Forge & Sockets", size=13, color=C_GOLD, bold=True)
        for i, (sk, sname) in enumerate(SLOTS):
            self._btn(cr, 16 + (i % 3) * 150, 74 + (i // 3) * 30, 142, 24, sname, "cube_slot", sk, active=(self.cube_slot == sk), size=10.5)
        for i in range(5):
            rar = RARITIES[i]
            self._btn(cr, 16 + i * 90, 142, 84, 24, rar["name"], "cube_rar", i, active=(self.cube_min_rar == i), fg=rgb(rar["color"]), size=9.5)
        alch_disc = max(0.5, 1.0 - self.eng.runes.get("alchemy", 0) * 0.05)
        gold_cost = int((45 + self.eng.stage * 12) * (1.8 ** self.cube_min_rar) * alch_disc)
        cryst_cost = max(2, int((5 + self.cube_min_rar * 6) * alch_disc))
        self._btn(cr, 16, 174, 210, 28, f"Forger ({gold_cost}Or+{cryst_cost}Cr)", "do_cube_craft", active=True, size=10.5)
        self._btn(cr, 234, 174, 226, 28, "Alchimie : +1 Parchemin (250/15)", "do_alchemy", bg=(0.24, 0.16, 0.36, 0.9), fg=rgb((215, 140, 255)), size=10)

        # Sockets sur l'objet équipé (héros sélectionné + slot choisi)
        hname = CLASSES[self.eng.selected_hero]["name"]
        self._text(cr, 16, 220, f"Sockets sur {hname} [{SLOT_NAMES[self.cube_slot]}] (Parchemins: {self.eng.scrolls})", size=11, color=C_TEXT, bold=True)
        self._btn(cr, 16, 230, 142, 28, "Deco (60 Or)", "sock_deco", fg=rgb((255, 225, 95)), size=10)
        self._btn(cr, 166, 230, 142, 28, "Engraving (1 Mat)", "sock_eng", fg=rgb((110, 235, 145)), size=10)
        self._btn(cr, 316, 230, 144, 28, "Inscription (1 Pa)", "sock_ins", fg=rgb((210, 125, 255)), size=9.5)

        mats_s = " | ".join(f"{k.split('_')[0].title()}:{v}" for k, v in self.eng.materials.items())
        self._text(cr, 16, 276, f"Matériaux : {mats_s}", size=9.5, color=C_MUTED, shadow=False)

        self._text(cr, 504, 60, "Synthèse (3 → 1 Rareté +)", size=13, color=C_ACCENT, bold=True)
        for i in range(9):
            rar = RARITIES[i]
            cnt = sum(1 for it in self.eng.inventory if it["rarity"] == i)
            rx = 504 + (i // 5) * 260
            ry = 74 + (i % 5) * 40
            self._btn(cr, rx, ry, 250, 32, f"3× {rar['name']} ({cnt}) → {RARITIES[i+1]['name']}", "do_cube_synth", i, active=(cnt >= 3), fg=rgb(rar["color"]), size=9.5)

        if self.cube_msg:
            self._text(cr, 16, 308, self.cube_msg, size=11, color=C_GREEN, bold=True)

    def _draw_runes(self, cr):
        self._text(cr, 16, 62, f"Arbre de Runes (boussole) — Points : {self.eng.rune_points}", size=13, color=C_GOLD, bold=True)
        self._btn(cr, WIN_W - 180, 46, 164, 24, "Réinitialiser (100%)", "reset_runes", bg=(0.35, 0.14, 0.22, 0.9), size=10)
        for i, rdef in enumerate(RUNES):
            lvl = self.eng.runes.get(rdef["id"], 0)
            x = 14 + (i % 3) * 340
            y = 78 + (i // 3) * 58
            round_rect(cr, x, y, 330, 52, 6)
            cr.set_source_rgba(0.14, 0.12, 0.22, 0.9)
            cr.fill_preserve()
            cr.set_source_rgba(*rgb(rdef["color"]), 0.9 if lvl > 0 else 0.35)
            cr.stroke()
            self._text(cr, x + 10, y + 20, f"[{rdef['branch']}] {rdef['name']} ({lvl}/{rdef['max']})", size=10.5, color=rgb(rdef["color"]), bold=True)
            self._text(cr, x + 10, y + 38, rdef["desc"], size=9.5, color=C_TEXT, shadow=False)
            can = self.eng.rune_points > 0 and lvl < rdef["max"]
            self._btn(cr, x + 266, y + 13, 54, 26, "+1" if lvl < rdef["max"] else "MAX", "upgrade_rune", rdef["id"], active=can, size=10.5)

    def _draw_stages(self, cr):
        self._text(cr, 16, 64, "Difficulté :", size=14, bold=True)
        for i, d in enumerate(DIFFICULTIES):
            self._btn(cr, 16 + i * 212, 80, 200, 34, f"{d['name']} (Loot +{int(d['loot_bonus']*100)}%)", "set_diff", i, active=(self.eng.difficulty == i), fg=rgb(d["color"]), size=11)
        self._text(cr, 16, 146, f"Stage actuel : {self.eng.stage}   (Max débloqué : {self.eng.max_stage} / 120)", size=14, color=C_GOLD, bold=True)
        for i, dj in enumerate((-10, -5, -1, 1, 5, 10)):
            self._btn(cr, 16 + i * 94, 164, 84, 32, f"{dj:+d}", "jump_stage", dj, size=12)
        self._btn(cr, 594, 164, 174, 32, "Stage Max", "go_max_stage", active=True, size=12)
        act = self.eng.get_act()
        self._text(cr, 16, 232, f"Acte actif : {act['name']}", size=13, color=C_ACCENT, bold=True)
        self._text(cr, 16, 260, "Astuce : vous pouvez déplacer la barre sur votre bureau en la faisant glisser !", size=11, color=C_GREEN, shadow=False)

    def _dispatch(self, bid, payload):
        if bid == "quit":
            self.on_quit()
        elif bid == "toggle_menu":
            self.menu_open = not self.menu_open
            self.apply_geometry()
        elif bid == "toggle_fps":
            self.fps_cap = 24 if self.fps_cap == 60 else (30 if self.fps_cap == 24 else 60)
            self._restart_timer()
        elif bid == "tab":
            self.tab = payload
        elif bid == "toggle_autoeq":
            self.eng.auto_equip = not self.eng.auto_equip
        elif bid == "toggle_autoadv":
            self.eng.auto_advance = not self.eng.auto_advance
        elif bid == "select_hero":
            self.eng.selected_hero = payload
        elif bid == "toggle_party":
            self.eng.toggle_party_member(payload)
            self.eng.selected_hero = payload
        elif bid == "equip_item":
            self.eng.equip_item(payload, self.eng.selected_hero)
        elif bid == "salvage_item":
            self.eng.salvage_item(payload)
        elif bid == "salvage_rare":
            n = self.eng.salvage_below_rarity(2)
            self.eng.show_banner(f"{n} objet(s) recyclé(s)", 1.4)
        elif bid == "sort_inv":
            self.eng.inventory.sort(key=lambda x: (x["rarity"], x["power"]), reverse=True)
        elif bid == "cycle_hero":
            idx = CLASS_ORDER.index(self.eng.selected_hero)
            self.eng.selected_hero = CLASS_ORDER[(idx + 1) % len(CLASS_ORDER)]
        elif bid == "cube_slot":
            self.cube_slot = payload
        elif bid == "cube_rar":
            self.cube_min_rar = payload
        elif bid == "do_cube_craft":
            _it, msg = self.eng.cube_craft(self.cube_slot, self.cube_min_rar)
            self.cube_msg = msg
        elif bid == "do_cube_synth":
            _it, msg = self.eng.cube_synthesize(payload)
            self.cube_msg = msg
        elif bid == "open_chests":
            self.eng.open_chests(self.eng.chests)
        elif bid == "do_alchemy":
            self.cube_msg = self.eng.cube_alchemy_scroll()
        elif bid == "sock_deco":
            self.cube_msg = self.eng.cube_socket_item(self.eng.selected_hero, self.cube_slot, "deco")
        elif bid == "sock_eng":
            self.cube_msg = self.eng.cube_socket_item(self.eng.selected_hero, self.cube_slot, "eng")
        elif bid == "sock_ins":
            self.cube_msg = self.eng.cube_socket_item(self.eng.selected_hero, self.cube_slot, "ins")
        elif bid == "reset_runes":
            n = self.eng.reset_runes()
            self.eng.show_banner(f"Runes réinitialisées (+{n} pts)", 1.5)
        elif bid == "upgrade_rune":
            self.eng.upgrade_rune(payload)
        elif bid == "set_diff":
            self.eng.set_difficulty(payload)
        elif bid == "jump_stage":
            self.eng.set_stage(self.eng.stage + payload)
        elif bid == "go_max_stage":
            self.eng.set_stage(self.eng.max_stage)


def main():
    hf = int(os.environ.get("TBH_HEADLESS_FRAMES", "0"))
    DesktopOverlay(headless_frames=hf)
    Gtk.main()


if __name__ == "__main__":
    main()
