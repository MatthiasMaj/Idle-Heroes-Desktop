"""
Interface compacte et complète pour Taskbar Hero Lite.
Mode Barre (1040x128) <-> Mode Étendu (1040x510) avec tous les onglets.
"""
import math
import pygame
from data import CLASSES, CLASS_ORDER, DIFFICULTIES, RARITIES, RUNES, SLOTS, SLOT_NAMES

WIN_W = 1040
BAR_H = 128
FULL_H = 510

BG_DARK = (18, 16, 28)
PANEL_BG = (25, 22, 38)
CARD_BG = (35, 31, 52)
CARD_HOVER = (46, 41, 68)
BORDER = (72, 62, 102)
ACCENT = (232, 82, 148)
TEXT = (242, 238, 250)
MUTED = (165, 158, 188)
GOLD_COL = (255, 210, 75)
CRYST_COL = (95, 225, 255)
HP_GREEN = (82, 228, 138)
HP_RED = (242, 78, 102)


class UIRenderer:
    def __init__(self, engine, sprites):
        self.eng = engine
        self.spr = sprites
        self.expanded = True
        self.tab = "party"  # party, inv, cube, runes, stages
        self.fps_cap = 30
        self.buttons = []   # (rect, callback_id, payload)
        self.cube_slot = "weapon"
        self.cube_min_rar = 1
        self.cube_msg = ""
        self.inv_scroll = 0
        self.selected_item_uid = None

        pygame.font.init()
        self.f_xs = pygame.font.SysFont("dejavusans", 11)
        self.f_sm = pygame.font.SysFont("dejavusans", 13)
        self.f_md = pygame.font.SysFont("dejavusans", 15, bold=True)
        self.f_lg = pygame.font.SysFont("dejavusans", 18, bold=True)
        self.f_dmg = pygame.font.SysFont("dejavusans", 13, bold=True)

    def _btn(self, surf, rect, label, bid, payload=None, bg=CARD_BG, fg=TEXT, border=BORDER, active=False, font=None):
        f = font or self.f_sm
        if active:
            bg = (68, 42, 88)
            border = ACCENT
        pygame.draw.rect(surf, bg, rect, border_radius=5)
        pygame.draw.rect(surf, border, rect, width=1, border_radius=5)
        txt = f.render(label, True, fg)
        surf.blit(txt, (rect.centerx - txt.get_width() // 2, rect.centery - txt.get_height() // 2))
        self.buttons.append((rect, bid, payload))

    def draw(self, surf, fps_actual, ram_mb=0.0):
        self.buttons.clear()
        surf.fill(BG_DARK)
        self._draw_combat_strip(surf, fps_actual, ram_mb)
        if self.expanded:
            self._draw_tab_bar(surf)
            body = pygame.Rect(0, BAR_H + 34, WIN_W, FULL_H - BAR_H - 34)
            pygame.draw.rect(surf, PANEL_BG, body)
            if self.tab == "party":
                self._draw_party_tab(surf, body)
            elif self.tab == "inv":
                self._draw_inv_tab(surf, body)
            elif self.tab == "cube":
                self._draw_cube_tab(surf, body)
            elif self.tab == "runes":
                self._draw_runes_tab(surf, body)
            elif self.tab == "stages":
                self._draw_stages_tab(surf, body)

    def _draw_combat_strip(self, surf, fps_actual, ram_mb):
        act = self.eng.get_act()
        diff = DIFFICULTIES[self.eng.difficulty]

        # Fond dégradé simple (4 bandes ultra-rapides)
        top_c, bot_c = act["bg_top"], act["bg_bot"]
        for i in range(4):
            t = i / 3.0
            c = (
                int(top_c[0] + (bot_c[0] - top_c[0]) * t),
                int(top_c[1] + (bot_c[1] - top_c[1]) * t),
                int(top_c[2] + (bot_c[2] - top_c[2]) * t),
            )
            pygame.draw.rect(surf, c, (0, i * 24, WIN_W, 24))

        # Décor parallaxe minimaliste (arbres/colonnes stylisés)
        scroll = int(self.eng.bg_scroll) % 130
        deco_c = (max(0, bot_c[0] - 12), max(0, bot_c[1] - 12), max(0, bot_c[2] - 10))
        for x in range(-scroll, WIN_W + 130, 130):
            pygame.draw.rect(surf, deco_c, (x + 28, 52, 10, 44))
            pygame.draw.polygon(surf, deco_c, [(x + 8, 62), (x + 33, 26), (x + 58, 62)])

        # Sol
        pygame.draw.rect(surf, act["ground"], (0, 96, WIN_W, 32))
        pygame.draw.line(surf, (95, 86, 125), (0, 96), (WIN_W, 96), 2)
        for x in range(-(int(self.eng.bg_scroll * 1.4) % 48), WIN_W + 48, 48):
            pygame.draw.rect(surf, (min(255, act["ground"][0] + 18), min(255, act["ground"][1] + 18), min(255, act["ground"][2] + 18)), (x, 101, 18, 4))

        # Colonnes de lumière de loot
        for lx, rar_id, life, _name in self.eng.loot_beams:
            rc = RARITIES[rar_id]["color"]
            beam_w = 10 + rar_id * 2
            alpha = min(170, int(life * 110))
            bs = pygame.Surface((beam_w, 96), pygame.SRCALPHA)
            bs.fill((*rc, alpha // 2))
            pygame.draw.rect(bs, (*rc, alpha), (beam_w // 2 - 2, 0, 4, 96))
            surf.blit(bs, (int(lx) - beam_w // 2, 0))

        # Héros actifs
        for cid in self.eng.active_party:
            h = self.eng.heroes[cid]
            c = CLASSES[cid]
            if h["hp"] <= 0:
                continue
            sp = self.spr.get_hero(c["row"], h["anim"], h["anim_t"])
            sx, sy = int(h["x"]) - sp.get_width() // 2, 99 - sp.get_height()
            # Ombre
            pygame.draw.ellipse(surf, (10, 8, 16), (int(h["x"]) - 16, 94, 32, 7))
            surf.blit(sp, (sx, sy))
            if h["hurt_t"] > 0:
                pygame.draw.rect(surf, (255, 110, 120), (int(h["x"]) - 14, sy + 6, 28, 3), 0)

            # Barre HP héros
            bw = 42
            ratio = max(0.0, min(1.0, h["hp"] / h["max_hp"]))
            bx, by = int(h["x"]) - bw // 2, sy - 6
            pygame.draw.rect(surf, (15, 12, 22), (bx, by, bw, 5))
            pygame.draw.rect(surf, HP_GREEN, (bx + 1, by + 1, int((bw - 2) * ratio), 3))

        # Monstres & Boss
        for m in self.eng.monsters:
            sp = self.spr.get_monster(m["row"], m["anim_t"], boss=m["boss"])
            sx, sy = int(m["x"]) - sp.get_width() // 2, (101 if m["boss"] else 98) - sp.get_height()
            pygame.draw.ellipse(surf, (10, 8, 16), (int(m["x"]) - (24 if m["boss"] else 15), 94, 48 if m["boss"] else 30, 7))
            surf.blit(sp, (sx, sy))

            bw = 66 if m["boss"] else 38
            ratio = max(0.0, min(1.0, m["hp"] / m["max_hp"]))
            bx, by = int(m["x"]) - bw // 2, sy - 6
            pygame.draw.rect(surf, (15, 12, 22), (bx, by, bw, 5))
            col = (255, 185, 65) if m["boss"] else HP_RED
            if m["slow_t"] > 0:
                col = (95, 220, 255)
            pygame.draw.rect(surf, col, (bx + 1, by + 1, int((bw - 2) * ratio), 3))

        # Projectiles
        for p in self.eng.projectiles:
            pygame.draw.circle(surf, p["color"], (int(p["x"]), int(p["y"])), p["radius"])
            pygame.draw.circle(surf, (255, 255, 255), (int(p["x"]), int(p["y"])), max(1, p["radius"] - 2))

        # Particules
        for x, y, _vx, _vy, col, _life, sz in self.eng.particles:
            pygame.draw.rect(surf, col, (int(x), int(y), sz, sz))

        # Textes flottants (dégâts / crit / lvl)
        for x, y, txt, col, _life, _max in self.eng.floating:
            t = self.f_dmg.render(txt, True, col)
            sh = self.f_dmg.render(txt, True, (15, 10, 20))
            surf.blit(sh, (int(x) - t.get_width() // 2 + 1, int(y) + 1))
            surf.blit(t, (int(x) - t.get_width() // 2, int(y)))

        # Bannière centrale
        if self.eng.banner_t > 0 and self.eng.banner_text:
            bt = self.f_md.render(self.eng.banner_text, True, (255, 240, 175))
            bg_r = pygame.Rect(WIN_W // 2 - bt.get_width() // 2 - 14, 28, bt.get_width() + 28, 26)
            pygame.draw.rect(surf, (20, 16, 32), bg_r, border_radius=6)
            pygame.draw.rect(surf, ACCENT, bg_r, 1, border_radius=6)
            surf.blit(bt, (bg_r.x + 14, bg_r.y + 4))

        # Barre HUD en haut (super compacte)
        hud_s = f"Stage {self.eng.stage}/{self.eng.max_stage}  •  Vague {self.eng.wave}/{self.eng.waves_per_stage}  •  {diff['name']}"
        surf.blit(self.f_sm.render(hud_s, True, TEXT), (10, 5))
        res_s = f"Or: {self.eng.gold}   Cristaux: {self.eng.crystals}   Runes: {self.eng.rune_points}"
        rt = self.f_sm.render(res_s, True, GOLD_COL)
        surf.blit(rt, (370, 5))

        perf_s = f"{int(fps_actual)} FPS  |  {ram_mb:.0f} Mo"
        pt = self.f_xs.render(perf_s, True, MUTED)
        surf.blit(pt, (WIN_W - 225, 6))

        self._btn(surf, pygame.Rect(WIN_W - 122, 3, 46, 20), f"{self.fps_cap}fps", "toggle_fps", font=self.f_xs)
        toggle_lbl = "Réduire" if self.expanded else "Ouvrir"
        self._btn(surf, pygame.Rect(WIN_W - 72, 3, 64, 20), toggle_lbl, "toggle_expand", bg=(74, 38, 72), border=ACCENT, font=self.f_xs)

        # Report offline discret
        if self.eng.offline_report:
            ot = self.f_xs.render(self.eng.offline_report, True, HP_GREEN)
            r = pygame.Rect(10, 104, ot.get_width() + 26, 18)
            pygame.draw.rect(surf, (18, 28, 22), r, border_radius=4)
            surf.blit(ot, (16, 106))
            self._btn(surf, pygame.Rect(r.right - 16, r.y + 1, 14, 16), "×", "close_offline", font=self.f_xs)
        else:
            # Mini status des 3 héros en bas de la barre
            bx = 10
            for cid in self.eng.active_party:
                h = self.eng.heroes[cid]
                c = CLASSES[cid]
                lbl = f"{c['name']} Nv.{h['level']}  HP {h['hp']}/{h['max_hp']}"
                t = self.f_xs.render(lbl, True, c["color"])
                surf.blit(t, (bx, 105))
                bx += 195
            kills_t = self.f_xs.render(f"Tués: {self.eng.kills_total}", True, MUTED)
            surf.blit(kills_t, (WIN_W - kills_t.get_width() - 12, 105))

    def _draw_tab_bar(self, surf):
        bar = pygame.Rect(0, BAR_H, WIN_W, 34)
        pygame.draw.rect(surf, (22, 18, 34), bar)
        pygame.draw.line(surf, BORDER, (0, BAR_H + 33), (WIN_W, BAR_H + 33), 1)
        tabs = [
            ("party",  "Équipe & Compétences"),
            ("inv",    f"Inventaire ({len(self.eng.inventory)})"),
            ("cube",   "Cube Hero-dric"),
            ("runes",  f"Runes ({self.eng.rune_points})"),
            ("stages", "Stages & Difficulté"),
        ]
        x = 10
        for tid, label in tabs:
            w = 152 if tid in ("party", "stages") else 132
            self._btn(surf, pygame.Rect(x, BAR_H + 5, w, 24), label, "tab", tid, active=(self.tab == tid), font=self.f_xs)
            x += w + 8

        # Toggles rapides à droite
        self._btn(
            surf, pygame.Rect(WIN_W - 220, BAR_H + 5, 102, 24),
            f"Auto-Équip: {'ON' if self.eng.auto_equip else 'OFF'}",
            "toggle_autoeq", active=self.eng.auto_equip, font=self.f_xs,
        )
        self._btn(
            surf, pygame.Rect(WIN_W - 110, BAR_H + 5, 102, 24),
            f"Auto-Stage: {'ON' if self.eng.auto_advance else 'OFF'}",
            "toggle_autoadv", active=self.eng.auto_advance, font=self.f_xs,
        )

    def _draw_party_tab(self, surf, body):
        # Liste des 6 classes à gauche (toggle dans l'équipe de 3)
        surf.blit(self.f_md.render("Héroïnes (cliquez pour sélectionner, bouton pour déployer — max 3)", True, TEXT), (body.x + 14, body.y + 10))
        x = body.x + 14
        y = body.y + 38
        for i, cid in enumerate(CLASS_ORDER):
            c = CLASSES[cid]
            h = self.eng.heroes[cid]
            in_party = cid in self.eng.active_party
            selected = (self.eng.selected_hero == cid)
            r = pygame.Rect(x + (i % 3) * 195, y + (i // 3) * 136, 185, 126)
            pygame.draw.rect(surf, (44, 34, 62) if selected else CARD_BG, r, border_radius=6)
            pygame.draw.rect(surf, c["color"] if in_party else BORDER, r, 2 if selected or in_party else 1, border_radius=6)
            self.buttons.append((r, "select_hero", cid))

            sp = self.spr.get_hero(c["row"], "idle", self.eng.elapsed)
            surf.blit(sp, (r.x + 2, r.y + 12))
            surf.blit(self.f_md.render(c["name"], True, c["color"]), (r.x + 68, r.y + 10))
            surf.blit(self.f_xs.render(f"{c['role']}", True, MUTED), (r.x + 68, r.y + 30))
            surf.blit(self.f_xs.render(f"Nv.{h['level']}  ATK {h['atk']}  HP {h['max_hp']}", True, TEXT), (r.x + 68, r.y + 50))
            xp_need = self.eng.xp_needed(h["level"])
            xp_r = pygame.Rect(r.x + 68, r.y + 68, 104, 6)
            pygame.draw.rect(surf, (15, 12, 24), xp_r)
            pygame.draw.rect(surf, (110, 175, 255), (xp_r.x, xp_r.y, int(xp_r.w * min(1.0, h["xp"] / xp_need)), xp_r.h))

            btn_lbl = "Dans l'équipe ✓" if in_party else "Déployer"
            self._btn(
                surf, pygame.Rect(r.x + 12, r.y + 92, 161, 24),
                btn_lbl, "toggle_party", cid,
                bg=(58, 36, 68) if in_party else (36, 52, 46),
                border=c["color"] if in_party else BORDER, font=self.f_xs,
            )

        # Détail du héros sélectionné à droite (équipement + compétences + passives)
        det = pygame.Rect(body.x + 610, body.y + 10, 416, 326)
        pygame.draw.rect(surf, CARD_BG, det, border_radius=8)
        pygame.draw.rect(surf, BORDER, det, 1, border_radius=8)

        cid = self.eng.selected_hero
        c = CLASSES[cid]
        h = self.eng.heroes[cid]
        surf.blit(self.f_lg.render(f"{c['name']} — Nv.{h['level']}", True, c["color"]), (det.x + 14, det.y + 10))
        stats_s = f"ATK {h['atk']}  |  DEF {h['def']}  |  Crit {int(h['crit']*100)}%  |  Élém +{int(h['elem_pct']*100)}%  |  VdV {int(h['lifesteal']*100)}%"
        surf.blit(self.f_xs.render(stats_s, True, MUTED), (det.x + 14, det.y + 34))

        surf.blit(self.f_sm.render("Équipement", True, GOLD_COL), (det.x + 14, det.y + 58))
        for idx, (slot, sname) in enumerate(SLOTS):
            it = h["equip"][slot]
            iy = det.y + 80 + idx * 22
            if it:
                rc = RARITIES[it["rarity"]]["color"]
                line = f"{sname}: {it['name']} (Nv.{it['ilvl']} | {RARITIES[it['rarity']]['name']})"
                surf.blit(self.f_xs.render(line[:54], True, rc), (det.x + 16, iy))
            else:
                surf.blit(self.f_xs.render(f"{sname}: — vide —", True, MUTED), (det.x + 16, iy))

        surf.blit(self.f_sm.render("Compétences actives", True, ACCENT), (det.x + 14, det.y + 216))
        for idx, sk in enumerate(c["skills"]):
            sy = det.y + 236 + idx * 18
            cd = h["skill_cds"][idx]
            st = "Prêt" if cd <= 0 else f"{cd:.1f}s"
            surf.blit(self.f_xs.render(f"• {sk['name']} [{st}] — {sk['desc']}", True, TEXT), (det.x + 16, sy))

        surf.blit(self.f_xs.render("Passives: " + "  |  ".join(c["passives"]), True, HP_GREEN), (det.x + 14, det.y + 298))

    def _draw_inv_tab(self, surf, body):
        surf.blit(self.f_md.render(f"Inventaire ({len(self.eng.inventory)}/48) — Équiper sur : {CLASSES[self.eng.selected_hero]['name']}", True, TEXT), (body.x + 14, body.y + 10))
        self._btn(surf, pygame.Rect(body.x + 620, body.y + 8, 130, 24), "Recycler ≤ Rare", "salvage_rare", font=self.f_xs)
        self._btn(surf, pygame.Rect(body.x + 760, body.y + 8, 130, 24), "Tout Trier (Rareté)", "sort_inv", font=self.f_xs)
        self._btn(surf, pygame.Rect(body.x + 900, body.y + 8, 124, 24), "Changer Héros", "cycle_hero", font=self.f_xs)

        cols = 3
        cw, ch = 330, 44
        start_x, start_y = body.x + 14, body.y + 42
        items = self.eng.inventory[:18]
        if not items:
            surf.blit(self.f_sm.render("Inventaire vide — vos héros lootent automatiquement au combat !", True, MUTED), (start_x, start_y + 20))
            return

        for idx, it in enumerate(items):
            r = pygame.Rect(start_x + (idx % cols) * (cw + 10), start_y + (idx // cols) * (ch + 6), cw, ch)
            rc = RARITIES[it["rarity"]]["color"]
            pygame.draw.rect(surf, CARD_BG, r, border_radius=5)
            pygame.draw.rect(surf, rc, r, 1, border_radius=5)
            surf.blit(self.f_xs.render(f"{it['name']} [{SLOT_NAMES[it['slot']]}]", True, rc), (r.x + 8, r.y + 5))
            st_txt = "  ".join(f"{k.upper()}+{v}" for k, v in list(it["stats"].items())[:4])
            surf.blit(self.f_xs.render(f"Nv.{it['ilvl']}  {st_txt}"[:38], True, MUTED), (r.x + 8, r.y + 23))
            self._btn(surf, pygame.Rect(r.right - 92, r.y + 10, 46, 24), "Équip", "equip_item", it["uid"], font=self.f_xs)
            self._btn(surf, pygame.Rect(r.right - 42, r.y + 10, 36, 24), "×", "salvage_item", it["uid"], bg=(68, 30, 40), font=self.f_xs)

    def _draw_cube_tab(self, surf, body):
        left = pygame.Rect(body.x + 14, body.y + 12, 495, 320)
        right = pygame.Rect(body.x + 528, body.y + 12, 498, 320)
        pygame.draw.rect(surf, CARD_BG, left, border_radius=8)
        pygame.draw.rect(surf, BORDER, left, 1, border_radius=8)
        pygame.draw.rect(surf, CARD_BG, right, border_radius=8)
        pygame.draw.rect(surf, BORDER, right, 1, border_radius=8)

        # Forge ciblée
        surf.blit(self.f_lg.render("Hero-dric Cube — Forge Ciblée", True, GOLD_COL), (left.x + 16, left.y + 12))
        surf.blit(self.f_xs.render("Choisissez un emplacement et la rareté minimale :", True, MUTED), (left.x + 16, left.y + 38))
        for i, (sk, sname) in enumerate(SLOTS):
            self._btn(
                surf, pygame.Rect(left.x + 16 + (i % 3) * 154, left.y + 64 + (i // 3) * 34, 146, 26),
                sname, "cube_slot", sk, active=(self.cube_slot == sk), font=self.f_xs,
            )

        surf.blit(self.f_xs.render("Rareté minimale :", True, MUTED), (left.x + 16, left.y + 144))
        for i in range(5):
            rar = RARITIES[i]
            self._btn(
                surf, pygame.Rect(left.x + 16 + i * 92, left.y + 166, 86, 26),
                rar["name"], "cube_rar", i, active=(self.cube_min_rar == i), fg=rar["color"], font=self.f_xs,
            )

        gold_cost = int((45 + self.eng.stage * 12) * (1.8 ** self.cube_min_rar))
        cryst_cost = int(5 + self.cube_min_rar * 6)
        surf.blit(self.f_sm.render(f"Coût : {gold_cost} Or  +  {cryst_cost} Cristaux", True, CRYST_COL), (left.x + 16, left.y + 216))
        self._btn(
            surf, pygame.Rect(left.x + 16, left.y + 248, 220, 36),
            "FORGER L'OBJET", "do_cube_craft", bg=(76, 44, 88), border=GOLD_COL, font=self.f_md,
        )

        # Synthèse 3 -> 1
        surf.blit(self.f_lg.render("Synthèse (3 → 1 Rareté +)", True, ACCENT), (right.x + 16, right.y + 12))
        surf.blit(self.f_xs.render("Fusionnez 3 objets de même rareté de votre inventaire :", True, MUTED), (right.x + 16, right.y + 38))
        for i in range(8):
            rar = RARITIES[i]
            cnt = sum(1 for x in self.eng.inventory if x["rarity"] == i)
            ry = right.y + 66 + (i % 4) * 52
            rx = right.x + 16 + (i // 4) * 238
            self._btn(
                surf, pygame.Rect(rx, ry, 226, 42),
                f"3× {rar['name']} ({cnt}) → {RARITIES[i+1]['name']}",
                "do_cube_synth", i, fg=rar["color"], active=(cnt >= 3), font=self.f_xs,
            )

        if self.cube_msg:
            mt = self.f_sm.render(self.cube_msg, True, HP_GREEN)
            surf.blit(mt, (body.x + 18, body.y + 310))

    def _draw_runes_tab(self, surf, body):
        surf.blit(self.f_lg.render(f"Arbre de Runes — Points disponibles : {self.eng.rune_points}", True, GOLD_COL), (body.x + 14, body.y + 12))
        surf.blit(self.f_xs.render("Gagnez 1 point à chaque niveau gagné ou boss vaincu.", True, MUTED), (body.x + 14, body.y + 38))
        cols = 3
        cw, ch = 330, 78
        for i, rdef in enumerate(RUNES):
            lvl = self.eng.runes[rdef["id"]]
            r = pygame.Rect(body.x + 14 + (i % cols) * (cw + 10), body.y + 66 + (i // cols) * (ch + 12), cw, ch)
            pygame.draw.rect(surf, CARD_BG, r, border_radius=7)
            pygame.draw.rect(surf, rdef["color"] if lvl > 0 else BORDER, r, 1, border_radius=7)
            surf.blit(self.f_md.render(f"{rdef['name']} ({lvl}/{rdef['max']})", True, rdef["color"]), (r.x + 12, r.y + 12))
            surf.blit(self.f_xs.render(rdef["desc"], True, TEXT), (r.x + 12, r.y + 38))
            can = self.eng.rune_points > 0 and lvl < rdef["max"]
            self._btn(
                surf, pygame.Rect(r.right - 74, r.y + 24, 60, 28),
                "+1" if lvl < rdef["max"] else "MAX",
                "upgrade_rune", rdef["id"], active=can, font=self.f_sm,
            )

    def _draw_stages_tab(self, surf, body):
        surf.blit(self.f_lg.render("Sélection de Difficulté & Stage", True, TEXT), (body.x + 14, body.y + 12))
        for i, d in enumerate(DIFFICULTIES):
            self._btn(
                surf, pygame.Rect(body.x + 14 + i * 210, body.y + 48, 196, 36),
                f"{d['name']}  (Loot +{int(d['loot_bonus']*100)}%)",
                "set_diff", i, active=(self.eng.difficulty == i), fg=d["color"], font=self.f_sm,
            )

        surf.blit(self.f_md.render(f"Stage actuel : {self.eng.stage}   (Max débloqué : {self.eng.max_stage} / 120)", True, GOLD_COL), (body.x + 14, body.y + 104))
        jumps = [-10, -5, -1, 1, 5, 10]
        for i, dj in enumerate(jumps):
            lbl = f"{dj:+d}"
            self._btn(surf, pygame.Rect(body.x + 14 + i * 94, body.y + 136, 84, 32), lbl, "jump_stage", dj, font=self.f_md)
        self._btn(surf, pygame.Rect(body.x + 590, body.y + 136, 170, 32), "Aller au Stage Max", "go_max_stage", active=True, font=self.f_sm)

        act = self.eng.get_act()
        surf.blit(self.f_md.render(f"Acte actif : {act['name']}", True, ACCENT), (body.x + 14, body.y + 194))
        surf.blit(self.f_xs.render("• Acte I (1-30) : Forêt Émeraude   • Acte II (31-60) : Crypte des Ombres", True, MUTED), (body.x + 14, body.y + 224))
        surf.blit(self.f_xs.render("• Acte III (61-90) : Forge Infernale   • Acte IV (91-120) : Sanctuaire Céleste", True, MUTED), (body.x + 14, body.y + 244))
        surf.blit(self.f_xs.render("Astuce : désactivez Auto-Stage pour farmer le stage le plus rentable sans jamais bloquer.", True, HP_GREEN), (body.x + 14, body.y + 280))

    def handle_click(self, pos):
        for rect, bid, payload in reversed(self.buttons):
            if rect.collidepoint(pos):
                return self._dispatch(bid, payload)
        return None

    def _dispatch(self, bid, payload):
        if bid == "toggle_expand":
            self.expanded = not self.expanded
            return "resize"
        elif bid == "toggle_fps":
            self.fps_cap = 30 if self.fps_cap == 24 else (60 if self.fps_cap == 30 else 24)
        elif bid == "tab":
            self.tab = payload
        elif bid == "toggle_autoeq":
            self.eng.auto_equip = not self.eng.auto_equip
        elif bid == "toggle_autoadv":
            self.eng.auto_advance = not self.eng.auto_advance
        elif bid == "close_offline":
            self.eng.offline_report = None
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
        elif bid == "upgrade_rune":
            self.eng.upgrade_rune(payload)
        elif bid == "set_diff":
            self.eng.set_difficulty(payload)
        elif bid == "jump_stage":
            self.eng.set_stage(self.eng.stage + payload)
        elif bid == "go_max_stage":
            self.eng.set_stage(self.eng.max_stage)
        return None
