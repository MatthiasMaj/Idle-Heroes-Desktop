"""
Moteur de jeu idle/ARPG pour Taskbar Hero Lite — fidèle à TBH: Task Bar Hero :
- 6 classes (équipe jusqu'à 3 héros via Rune of Command)
- 120 stages / 4 actes / 4 difficultés (Normal, Nightmare, Hell, Torment)
- 10 raretés (Common -> Cosmic)
- 3 types de sockets : Decorations (jaune), Engravings (vert), Inscriptions (violet, MULTIPLICATIF)
- Matériaux de monstres, coffres (auto-ouverts via Rune of Mainspring), parchemins d'inscription
- Hero-dric Cube (forge, synthèse 3->1, sockets, alchimie)
- Arbre de runes complet réinitialisable
- Sauvegarde auto + gains offline (jusqu'à 8h)
"""
import json
import os
import random
import time
from data import (
    ACTS, CLASSES, CLASS_ORDER, DECO_POOL, DIFFICULTIES, ENGRAVING_POOL,
    INSCRIPTION_POOL, ITEM_PREFIXES, MATERIALS, MONSTER_MATERIAL,
    MONSTER_ROWS, RARITIES, RUNES, SLOTS, SLOT_NOUNS,
)

SAVE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "save.json")
MAX_INVENTORY = 48
TOTAL_STAGES = 120


def roll_rarity(stage, difficulty_id, luck_bonus=0.0, boss=False):
    diff = DIFFICULTIES[difficulty_id]
    boost = 1.0 + (stage / 40.0) + diff["loot_bonus"] + luck_bonus + (0.45 if boss else 0.0)
    weights = []
    for r in RARITIES:
        w = r["weight"]
        if r["id"] >= 2:
            w *= boost ** (0.45 + 0.14 * r["id"])
        weights.append(w)
    return random.choices(range(len(RARITIES)), weights=weights, k=1)[0]


def roll_socket(kind):
    if kind == "deco":
        key, label, (lo, hi) = random.choice(DECO_POOL)
        val = round(random.uniform(lo, hi), 1 if isinstance(lo, float) else 0)
        if isinstance(lo, int):
            val = int(val)
        return {"key": key, "label": label, "val": val}
    elif kind == "eng":
        key, label, (lo, hi) = random.choice(ENGRAVING_POOL)
        val = round(random.uniform(lo, hi), 1 if isinstance(lo, float) else 0)
        if isinstance(lo, int):
            val = int(val)
        return {"key": key, "label": label, "val": val}
    else:
        key, label, (lo, hi) = random.choice(INSCRIPTION_POOL)
        return {"key": key, "label": label, "val": round(random.uniform(lo, hi), 3)}


def make_item(stage, difficulty_id, slot=None, rarity_id=None, luck_bonus=0.0, boss=False):
    if slot is None:
        slot = random.choice([s[0] for s in SLOTS])
    if rarity_id is None:
        rarity_id = roll_rarity(stage, difficulty_id, luck_bonus, boss=boss)
    rarity_id = max(0, min(len(RARITIES) - 1, rarity_id))
    rar = RARITIES[rarity_id]

    ilvl = max(1, stage + difficulty_id * 18)
    base_scale = (1.0 + ilvl * 0.18) * rar["mult"] * (1.0 + difficulty_id * 0.35)

    stats = {}
    if slot == "weapon":
        stats["atk"] = max(2, int(random.uniform(5.0, 8.0) * base_scale))
        if random.random() < 0.55:
            stats["crit"] = round(random.uniform(1.0, 3.5) * (1 + rarity_id * 0.28), 1)
    elif slot == "armor":
        stats["hp"] = max(12, int(random.uniform(22.0, 36.0) * base_scale))
        stats["def"] = max(1, int(random.uniform(1.8, 3.2) * base_scale))
    elif slot == "helmet":
        stats["hp"] = max(8, int(random.uniform(14.0, 22.0) * base_scale))
        stats["def"] = max(1, int(random.uniform(1.2, 2.5) * base_scale))
    elif slot == "boots":
        stats["hp"] = max(6, int(random.uniform(10.0, 18.0) * base_scale))
        stats["spd"] = round(random.uniform(2.0, 4.5) * (1 + rarity_id * 0.22), 1)
    elif slot == "ring":
        stats["atk"] = max(1, int(random.uniform(2.5, 4.5) * base_scale))
        stats["crit"] = round(random.uniform(1.5, 4.0) * (1 + rarity_id * 0.30), 1)
    else:
        stats["atk"] = max(1, int(random.uniform(2.0, 4.0) * base_scale))
        stats["hp"] = max(8, int(random.uniform(12.0, 22.0) * base_scale))

    affix_pool = ["elem_pct", "gold_pct", "xp_pct", "lifesteal", "spd", "crit"]
    for aff in random.sample(affix_pool, min(max(0, rar["affixes"] - 1), len(affix_pool))):
        if aff == "elem_pct":
            stats["elem_pct"] = stats.get("elem_pct", 0) + round(random.uniform(3.0, 8.0) * (1 + rarity_id * 0.25), 1)
        elif aff == "gold_pct":
            stats["gold_pct"] = stats.get("gold_pct", 0) + round(random.uniform(4.0, 10.0) * (1 + rarity_id * 0.2), 1)
        elif aff == "xp_pct":
            stats["xp_pct"] = stats.get("xp_pct", 0) + round(random.uniform(4.0, 9.0) * (1 + rarity_id * 0.2), 1)
        elif aff == "lifesteal":
            stats["lifesteal"] = stats.get("lifesteal", 0) + round(random.uniform(1.0, 2.5) * (1 + rarity_id * 0.2), 1)
        elif aff == "spd":
            stats["spd"] = stats.get("spd", 0) + round(random.uniform(1.5, 4.0) * (1 + rarity_id * 0.18), 1)
        elif aff == "crit":
            stats["crit"] = stats.get("crit", 0) + round(random.uniform(1.0, 3.0) * (1 + rarity_id * 0.2), 1)

    # Sockets selon rareté (pré-remplis parfois sur haut niveau)
    sock_cap = rar["sockets"]
    sockets = {"deco": [], "eng": [], "ins": []}
    for k in ("deco", "eng", "ins"):
        for _ in range(sock_cap[k]):
            if k == "deco" and rarity_id >= 2 and random.random() < 0.45:
                sockets[k].append(roll_socket(k))
            elif k == "ins" and rarity_id >= 5 and random.random() < 0.55:
                sockets[k].append(roll_socket(k))

    name = f"{random.choice(ITEM_PREFIXES)} {random.choice(SLOT_NOUNS[slot])}"
    item = {
        "uid": f"{int(time.time() * 1000)}_{random.randint(100, 999)}",
        "name": name,
        "slot": slot,
        "rarity": rarity_id,
        "ilvl": ilvl,
        "stats": stats,
        "sockets": sockets,
        "power": 0.0,
    }
    item["power"] = calc_item_power(item)
    return item


def calc_item_power(it):
    st = it["stats"]
    p = (
        st.get("atk", 0) * 4.0
        + st.get("hp", 0) * 0.45
        + st.get("def", 0) * 3.0
        + st.get("crit", 0) * 5.0
        + st.get("elem_pct", 0) * 3.5
        + st.get("spd", 0) * 3.0
        + st.get("lifesteal", 0) * 4.0
        + st.get("gold_pct", 0) * 0.8
        + st.get("xp_pct", 0) * 0.8
    )
    socks = it.get("sockets", {})
    for s in socks.get("deco", []):
        p += s["val"] * 2.5
    for s in socks.get("eng", []):
        p += s["val"] * 3.5
    for s in socks.get("ins", []):
        p += (s["val"] - 1.0) * 650.0
    return round(p, 1)


class GameEngine:
    def __init__(self):
        self.gold = 180
        self.crystals = 24
        self.scrolls = 2
        self.chests = 2
        self.materials = {k: 2 for k in MATERIALS}
        self.rune_points = 3
        self.stage = 1
        self.max_stage = 1
        self.difficulty = 0
        self.auto_advance = True
        self.auto_equip = True
        self.kills_total = 0

        self.runes = {r["id"]: 0 for r in RUNES}
        # On démarre avec 2 slots de héros déjà débloqués (Chevalière + Sorcière)
        self.runes["command"] = 1
        self.active_party = ["knight", "sorcerer"]
        self.heroes = {}
        for cid in CLASS_ORDER:
            self.heroes[cid] = {
                "level": 1, "xp": 0,
                "hp": CLASSES[cid]["base_hp"], "max_hp": CLASSES[cid]["base_hp"],
                "atk": CLASSES[cid]["base_atk"], "def": CLASSES[cid]["base_def"],
                "spd": CLASSES[cid]["base_spd"], "crit": CLASSES[cid]["base_crit"],
                "elem_pct": 0.0, "lifesteal": 0.0,
                "mult_phys": 1.0, "mult_elem": 1.0, "mult_boss": 1.0, "mult_all": 1.0, "mult_crit": 1.0,
                "equip": {s[0]: None for s in SLOTS},
                "x": 110.0, "anim": "idle", "anim_t": 0.0, "atk_cd": 0.0,
                "skill_cds": [0.0, 0.0, 0.0],
                "buff_atk": 0.0, "buff_def": 0.0, "buff_spd": 0.0, "buff_ls": 0.0,
                "hurt_t": 0.0,
            }

        self.inventory = []
        self.monsters = []
        self.projectiles = []
        self.floating = []
        self.loot_beams = []
        self.particles = []
        self.wave = 1
        self.waves_per_stage = 4
        self.spawn_delay = 0.0
        self.boss_alive = False
        self.party_wiped_t = 0.0
        self.banner_text = ""
        self.banner_t = 0.0
        self.offline_report = None
        self.save_timer = 0.0
        self.elapsed = 0.0
        self.bg_scroll = 0.0
        self.selected_hero = "knight"

        self.load()
        self.recalc_all_heroes()
        self._reset_party_positions(full_heal=True)
        self.spawn_wave()

    # ---------- STATS & SYNERGIES ----------
    def get_act(self):
        return ACTS[min(len(ACTS) - 1, (self.stage - 1) // 30)]

    def max_party_size(self):
        return min(3, 1 + self.runes.get("command", 0))

    def party_has(self, cid):
        return cid in self.active_party

    def get_gold_mult(self):
        m = 1.0 + self.runes.get("wealth", 0) * 0.15
        if self.party_has("priest"):
            m += 0.10
        for cid in self.active_party:
            for it in self.heroes[cid]["equip"].values():
                if not it:
                    continue
                m += it["stats"].get("gold_pct", 0) / 100.0
                for s in it.get("sockets", {}).get("eng", []):
                    if s["key"] == "gold_pct":
                        m += s["val"] / 100.0
        return m

    def get_xp_mult(self):
        m = 1.0 + self.runes.get("growth", 0) * 0.15
        if self.party_has("priest"):
            m += 0.15
        for cid in self.active_party:
            for it in self.heroes[cid]["equip"].values():
                if not it:
                    continue
                m += it["stats"].get("xp_pct", 0) / 100.0
                for s in it.get("sockets", {}).get("eng", []):
                    if s["key"] == "xp_pct":
                        m += s["val"] / 100.0
        return m

    def get_luck_bonus(self):
        return self.runes.get("chests", 0) * 0.08 + (0.15 if self.party_has("hunter") else 0.0)

    def xp_needed(self, level):
        return int(45 * (level ** 1.38))

    def recalc_hero(self, cid):
        c = CLASSES[cid]
        h = self.heroes[cid]
        lv = h["level"]
        eq_hp = eq_atk = eq_def = 0
        eq_crit = eq_spd = eq_elem = eq_ls = 0.0
        mult_phys = mult_elem = mult_boss = mult_all = mult_crit = 1.0

        for it in h["equip"].values():
            if not it:
                continue
            st = it["stats"]
            eq_hp += st.get("hp", 0)
            eq_atk += st.get("atk", 0)
            eq_def += st.get("def", 0)
            eq_crit += st.get("crit", 0) / 100.0
            eq_spd += st.get("spd", 0) / 100.0
            eq_elem += st.get("elem_pct", 0) / 100.0
            eq_ls += st.get("lifesteal", 0) / 100.0

            socks = it.get("sockets", {})
            for s in socks.get("deco", []):
                if s["key"] == "atk": eq_atk += s["val"]
                elif s["key"] == "hp": eq_hp += s["val"]
                elif s["key"] == "def": eq_def += s["val"]
                elif s["key"] == "spd": eq_spd += s["val"] / 100.0
                elif s["key"] == "crit": eq_crit += s["val"] / 100.0
            for s in socks.get("eng", []):
                if s["key"] == "atk": eq_atk += s["val"]
                elif s["key"] == "hp": eq_hp += s["val"]
                elif s["key"] == "lifesteal": eq_ls += s["val"] / 100.0
            # Inscriptions : MULTIPLICATIF !
            for s in socks.get("ins", []):
                if s["key"] == "mult_phys": mult_phys *= s["val"]
                elif s["key"] == "mult_elem": mult_elem *= s["val"]
                elif s["key"] == "mult_boss": mult_boss *= s["val"]
                elif s["key"] == "mult_all": mult_all *= s["val"]
                elif s["key"] == "mult_crit": mult_crit *= s["val"]

        hp_mult = (1.0 + self.runes.get("resilience", 0) * 0.10) * (1.20 if cid == "knight" else 1.0)
        atk_mult = (1.0 + self.runes.get("might", 0) * 0.08) * (1.15 if cid == "slayer" else 1.0)
        if h["buff_atk"] > 0:
            atk_mult *= 1.32
        def_mult = 1.25 if h["buff_def"] > 0 else 1.0
        spd_mult = (1.0 + self.runes.get("frenzy", 0) * 0.04) * (1.15 if cid == "ranger" else 1.0)
        if h["buff_spd"] > 0:
            spd_mult *= 1.25

        new_max_hp = int((c["base_hp"] + (lv - 1) * 26 + eq_hp) * hp_mult)
        ratio = (h["hp"] / h["max_hp"]) if h["max_hp"] > 0 else 1.0
        h["max_hp"] = max(20, new_max_hp)
        h["hp"] = min(h["max_hp"], max(1, int(h["max_hp"] * ratio))) if h["hp"] > 0 else 0
        h["atk"] = max(5, int((c["base_atk"] + (lv - 1) * 4.5 + eq_atk) * atk_mult))
        h["def"] = max(1, int((c["base_def"] + (lv - 1) * 1.4 + eq_def) * def_mult))
        h["spd"] = max(0.5, (c["base_spd"] + eq_spd) * spd_mult)
        h["crit"] = min(0.95, c["base_crit"] + eq_crit + self.runes.get("crit", 0) * 0.02 + (0.12 if cid == "ranger" else 0.0))
        h["elem_pct"] = eq_elem + self.runes.get("elem", 0) * 0.10 + (0.22 if cid == "sorcerer" else 0.0)
        h["lifesteal"] = min(0.45, eq_ls + (0.10 if cid == "slayer" else 0.0) + (0.12 if h["buff_ls"] > 0 else 0.0))
        h["mult_phys"] = mult_phys
        h["mult_elem"] = mult_elem
        h["mult_boss"] = mult_boss
        h["mult_all"] = mult_all
        h["mult_crit"] = mult_crit

    def recalc_all_heroes(self):
        for cid in CLASS_ORDER:
            self.recalc_hero(cid)

    def _reset_party_positions(self, full_heal=False):
        xs = [225.0, 150.0, 78.0]
        ordered = sorted(self.active_party, key=lambda cid: CLASSES[cid]["range"])
        for i, cid in enumerate(ordered):
            h = self.heroes[cid]
            h["x"] = xs[i] if i < len(xs) else 76.0
            h["anim"] = "idle"
            if full_heal or h["hp"] <= 0:
                h["hp"] = h["max_hp"]

    # ---------- COFFRES ----------
    def open_chests(self, count=1):
        opened = 0
        last_msg = ""
        for _ in range(min(count, self.chests)):
            self.chests -= 1
            opened += 1
            item = make_item(self.stage, self.difficulty, luck_bonus=self.get_luck_bonus() + 0.35, boss=True)
            self.gain_item(item)
            self.gold += int((20 + self.stage * 5) * self.get_gold_mult())
            if random.random() < 0.32:
                self.scrolls += 1
            last_msg = f"Coffre : {item['name']} ({RARITIES[item['rarity']]['name']})"
        if opened:
            self.show_banner(last_msg if opened == 1 else f"{opened} coffres ouverts !", 1.8)
        return opened, last_msg

    # ---------- COMBAT ----------
    def spawn_wave(self):
        self.monsters.clear()
        act = self.get_act()
        diff = DIFFICULTIES[self.difficulty]
        is_boss = (self.wave >= self.waves_per_stage)
        self.boss_alive = is_boss

        stage_scale = 1.0 + (self.stage - 1) * 0.28 + ((self.stage - 1) ** 1.25) * 0.09
        if is_boss:
            kind = act["boss"]
            hp = int(170 * stage_scale * diff["hp_mult"])
            atk = int(15 * (1.0 + (self.stage - 1) * 0.19) * diff["atk_mult"])
            self.monsters.append({
                "kind": kind, "row": MONSTER_ROWS[kind], "boss": True,
                "name": f"BOSS {kind.capitalize()}",
                "x": 860.0, "hp": hp, "max_hp": hp, "atk": atk,
                "atk_cd": 0.9, "slow_t": 0.0, "hurt_t": 0.0, "anim_t": 0.0,
            })
            self.show_banner(f"Stage {self.stage} — BOSS !", 2.0)
        else:
            count = min(5, 2 + (self.wave // 2) + (1 if self.stage >= 5 else 0))
            for i in range(count):
                kind = random.choice(act["monsters"])
                hp = int(42 * stage_scale * diff["hp_mult"] * random.uniform(0.9, 1.15))
                atk = int(8 * (1.0 + (self.stage - 1) * 0.16) * diff["atk_mult"])
                self.monsters.append({
                    "kind": kind, "row": MONSTER_ROWS[kind], "boss": False,
                    "name": kind.capitalize(),
                    "x": 760.0 + i * 56.0, "hp": hp, "max_hp": hp, "atk": atk,
                    "atk_cd": random.uniform(0.6, 1.4), "slow_t": 0.0, "hurt_t": 0.0, "anim_t": random.uniform(0, 1),
                })

    def show_banner(self, text, duration=1.8):
        self.banner_text = text
        self.banner_t = duration

    def add_float(self, x, y, text, color, life=0.85):
        if len(self.floating) < 40:
            self.floating.append([x, y, text, color, life, life])

    def add_particles(self, x, y, color, count=6):
        if len(self.particles) > 70:
            return
        for _ in range(count):
            self.particles.append([
                x, y, random.uniform(-65, 65), random.uniform(-90, -15),
                color, random.uniform(0.28, 0.55), random.choice([2, 3]),
            ])

    def _deal_damage(self, hero_cid, target, mult=1.0, label=None):
        h = self.heroes[hero_cid]
        c = CLASSES[hero_cid]
        is_crit = random.random() < h["crit"]
        dmg = h["atk"] * mult * h["mult_all"]
        if c["element"] == "phys":
            dmg *= h["mult_phys"]
        else:
            dmg *= (1.0 + h["elem_pct"]) * h["mult_elem"]
        if target["boss"]:
            dmg *= h["mult_boss"]
            if self.party_has("hunter"):
                dmg *= 1.18
        if is_crit:
            crit_mult = (1.9 + (0.10 if hero_cid == "sorcerer" else 0.0)) * h["mult_crit"]
            dmg *= crit_mult
        dmg = max(1, int(dmg * random.uniform(0.92, 1.08)))
        target["hp"] -= dmg
        target["hurt_t"] = 0.14

        if h["lifesteal"] > 0:
            h["hp"] = min(h["max_hp"], h["hp"] + max(1, int(dmg * h["lifesteal"])))

        col = (255, 225, 70) if is_crit else (255, 255, 255)
        txt = f"{dmg}!" if is_crit else str(dmg)
        if label:
            txt = f"{label} {txt}"
        self.add_float(target["x"] + random.uniform(-10, 10), 46, txt, col, 0.78)
        self.add_particles(target["x"], 68, c["color"] if is_crit else (255, 230, 180), 5 if is_crit else 3)

        if target["hp"] <= 0:
            self._on_monster_killed(target)

    def _on_monster_killed(self, m):
        if m not in self.monsters:
            return
        self.monsters.remove(m)
        self.kills_total += 1
        diff = DIFFICULTIES[self.difficulty]
        gold_gain = int((9 + self.stage * 3.8) * (4.0 if m["boss"] else 1.0) * (1 + diff["loot_bonus"]) * self.get_gold_mult())
        xp_gain = int((12 + self.stage * 4.5) * (4.2 if m["boss"] else 1.0) * (1 + diff["loot_bonus"]) * self.get_xp_mult())
        self.gold += gold_gain
        if m["boss"] or random.random() < 0.25:
            self.crystals += (2 + self.stage // 12 + self.difficulty) if m["boss"] else 1

        # Matériau de monstre
        mat_key = MONSTER_MATERIAL.get(m["kind"], "slime_gel")
        if m["boss"] or random.random() < 0.35:
            self.materials[mat_key] = self.materials.get(mat_key, 0) + (2 if m["boss"] else 1)

        # Coffres (auto-ouverts si Rune of Mainspring active)
        chest_chance = 0.65 if m["boss"] else (0.09 + self.runes.get("chests", 0) * 0.012)
        if random.random() < chest_chance:
            self.chests += 1
            if self.runes.get("mainspring", 0) >= 1:
                self.open_chests(1)
            else:
                self.add_float(m["x"], 18, "+COFFRE", (255, 195, 85), 1.1)

        # Parchemin d'Inscription (rare sur boss)
        if m["boss"] and random.random() < (0.30 + self.difficulty * 0.12):
            self.scrolls += 1
            self.add_float(m["x"], 10, "+PARCHEMIN", (215, 130, 255), 1.2)

        # XP équipe
        for cid in self.active_party:
            h = self.heroes[cid]
            h["xp"] += xp_gain
            while h["xp"] >= self.xp_needed(h["level"]):
                h["xp"] -= self.xp_needed(h["level"])
                h["level"] += 1
                self.recalc_hero(cid)
                h["hp"] = h["max_hp"]
                self.rune_points += 1
                self.add_float(h["x"], 32, f"LVL {h['level']}!", (115, 255, 165), 1.3)

        # Loot direct
        drop_chance = 0.85 if m["boss"] else (0.28 + self.runes.get("chests", 0) * 0.01)
        if random.random() < drop_chance:
            item = make_item(self.stage, self.difficulty, luck_bonus=self.get_luck_bonus(), boss=m["boss"])
            rar = RARITIES[item["rarity"]]
            self.loot_beams.append([m["x"], item["rarity"], 2.4, item["name"]])
            self.add_float(m["x"], 26, f"+{rar['name']}", rar["color"], 1.3)
            self.gain_item(item)

        if m["boss"]:
            self.boss_alive = False
            self.rune_points += 1
            self.show_banner(f"Boss vaincu ! +{gold_gain} Or", 1.8)

    def gain_item(self, item):
        if self.auto_equip:
            best_cid = None
            best_delta = 0.0
            for cid in self.active_party:
                cur = self.heroes[cid]["equip"][item["slot"]]
                cur_pow = cur["power"] if cur else -1.0
                delta = item["power"] - cur_pow
                if delta > best_delta:
                    best_delta = delta
                    best_cid = cid
            if best_cid is not None:
                old = self.heroes[best_cid]["equip"][item["slot"]]
                self.heroes[best_cid]["equip"][item["slot"]] = item
                self.recalc_hero(best_cid)
                if old:
                    self._store_or_salvage(old)
                return
        self._store_or_salvage(item)

    def _store_or_salvage(self, item):
        if len(self.inventory) < MAX_INVENTORY:
            self.inventory.append(item)
        else:
            self.gold += int(8 * RARITIES[item["rarity"]]["mult"])
            self.crystals += 1

    def equip_item(self, item_uid, hero_cid):
        it = next((x for x in self.inventory if x["uid"] == item_uid), None)
        if not it:
            return False
        self.inventory.remove(it)
        old = self.heroes[hero_cid]["equip"][it["slot"]]
        self.heroes[hero_cid]["equip"][it["slot"]] = it
        if old:
            self.inventory.append(old)
        self.recalc_hero(hero_cid)
        return True

    def salvage_item(self, item_uid):
        it = next((x for x in self.inventory if x["uid"] == item_uid), None)
        if not it:
            return False
        self.inventory.remove(it)
        self.gold += int(12 * RARITIES[it["rarity"]]["mult"])
        self.crystals += max(1, it["rarity"] + 1)
        return True

    def salvage_below_rarity(self, max_rarity_id):
        kept = []
        count = 0
        for it in self.inventory:
            if it["rarity"] <= max_rarity_id:
                self.gold += int(12 * RARITIES[it["rarity"]]["mult"])
                self.crystals += max(1, it["rarity"] + 1)
                count += 1
            else:
                kept.append(it)
        self.inventory = kept
        return count

    # ---------- HERO-DRIC CUBE & SOCKETS ----------
    def cube_craft(self, slot, min_rarity=1):
        alch_disc = max(0.5, 1.0 - self.runes.get("alchemy", 0) * 0.05)
        gold_cost = int((45 + self.stage * 12) * (1.8 ** min_rarity) * alch_disc)
        cryst_cost = max(2, int((5 + min_rarity * 6) * alch_disc))
        if self.gold < gold_cost or self.crystals < cryst_cost:
            return None, "Ressources insuffisantes"
        self.gold -= gold_cost
        self.crystals -= cryst_cost
        rar = max(min_rarity, roll_rarity(self.stage, self.difficulty, self.get_luck_bonus() + 0.25))
        item = make_item(self.stage, self.difficulty, slot=slot, rarity_id=rar)
        self._store_or_salvage(item)
        return item, f"Forgé : {item['name']} ({RARITIES[item['rarity']]['name']})"

    def cube_synthesize(self, rarity_id):
        if rarity_id >= len(RARITIES) - 1:
            return None, "Rareté déjà maximale"
        cands = [x for x in self.inventory if x["rarity"] == rarity_id]
        if len(cands) < 3:
            return None, f"Il faut 3 objets {RARITIES[rarity_id]['name']}"
        for it in cands[:3]:
            self.inventory.remove(it)
        new_item = make_item(self.stage, self.difficulty, rarity_id=rarity_id + 1)
        self._store_or_salvage(new_item)
        return new_item, f"Synthèse : {new_item['name']} ({RARITIES[new_item['rarity']]['name']})"

    def cube_socket_item(self, hero_cid, slot, kind):
        it = self.heroes[hero_cid]["equip"].get(slot)
        if not it:
            return "Aucun objet équipé sur ce slot"
        cap = RARITIES[it["rarity"]]["sockets"][kind]
        if cap <= 0:
            req = {"deco": "Uncommon+", "eng": "Immortal+", "ins": "Arcana+"}[kind]
            return f"Requiert rareté {req}"
        socks = it.setdefault("sockets", {"deco": [], "eng": [], "ins": []})
        if kind == "deco":
            if self.gold < 60:
                return "Il faut 60 Or"
            self.gold -= 60
        elif kind == "eng":
            mat = next((k for k, v in self.materials.items() if v >= 1), None)
            if not mat:
                return "Il faut 1 matériau de monstre"
            self.materials[mat] -= 1
        else:
            if self.scrolls < 1:
                return "Il faut 1 Parchemin d'Inscription"
            self.scrolls -= 1

        new_s = roll_socket(kind)
        if len(socks[kind]) < cap:
            socks[kind].append(new_s)
        else:
            socks[kind][-1] = new_s
        it["power"] = calc_item_power(it)
        self.recalc_hero(hero_cid)
        return f"Socket {kind.upper()} : {new_s['label']}{new_s['val']}"

    def cube_alchemy_scroll(self):
        if self.gold < 250 or self.crystals < 15:
            return "Il faut 250 Or + 15 Cristaux"
        self.gold -= 250
        self.crystals -= 15
        self.scrolls += 1
        return "+1 Parchemin d'Inscription !"

    # ---------- RUNES ----------
    def upgrade_rune(self, rune_id):
        rdef = next((r for r in RUNES if r["id"] == rune_id), None)
        if not rdef:
            return False
        if self.rune_points <= 0 or self.runes[rune_id] >= rdef["max"]:
            return False
        self.rune_points -= 1
        self.runes[rune_id] += 1
        self.recalc_all_heroes()
        return True

    def reset_runes(self):
        refund = sum(self.runes.values())
        if refund <= 0:
            return 0
        self.runes = {r["id"]: 0 for r in RUNES}
        self.rune_points += refund
        # Garde au moins 1 héros actif
        if len(self.active_party) > 1:
            self.active_party = [self.active_party[0]]
        self.recalc_all_heroes()
        self._reset_party_positions(full_heal=True)
        return refund

    # ---------- PARTY ----------
    def toggle_party_member(self, cid):
        if cid in self.active_party:
            if len(self.active_party) > 1:
                self.active_party.remove(cid)
                self._reset_party_positions(full_heal=False)
                return True
            return False
        if len(self.active_party) >= self.max_party_size():
            if self.max_party_size() < 3:
                self.show_banner("Débloquez Rune of Command !", 1.5)
            self.active_party.pop(0)
        self.active_party.append(cid)
        self._reset_party_positions(full_heal=True)
        return True

    def set_stage(self, new_stage):
        new_stage = max(1, min(self.max_stage, new_stage))
        if new_stage != self.stage:
            self.stage = new_stage
            self.wave = 1
            self.spawn_wave()
            self._reset_party_positions(full_heal=True)

    def set_difficulty(self, diff_id):
        diff_id = max(0, min(len(DIFFICULTIES) - 1, diff_id))
        if diff_id != self.difficulty:
            self.difficulty = diff_id
            self.wave = 1
            self.spawn_wave()
            self._reset_party_positions(full_heal=True)

    # ---------- UPDATE ----------
    def update(self, dt):
        self.elapsed += dt
        if self.banner_t > 0:
            self.banner_t = max(0.0, self.banner_t - dt)
        self.save_timer += dt
        if self.save_timer >= 15.0:
            self.save_timer = 0.0
            self.save()

        if self.party_wiped_t > 0:
            self.party_wiped_t -= dt
            if self.party_wiped_t <= 0:
                self._reset_party_positions(full_heal=True)
                self.wave = 1
                self.spawn_wave()
            return

        if not self.monsters:
            self.bg_scroll += dt * 42.0
            for cid in self.active_party:
                h = self.heroes[cid]
                h["anim"] = "walk"
                h["anim_t"] += dt
            self.spawn_delay -= dt
            if self.spawn_delay <= 0:
                if self.wave < self.waves_per_stage:
                    self.wave += 1
                else:
                    self.wave = 1
                    if self.stage + 1 > self.max_stage and self.stage < TOTAL_STAGES:
                        self.max_stage = self.stage + 1
                    if self.auto_advance and self.stage < TOTAL_STAGES:
                        self.stage += 1
                        self.show_banner(f"Stage {self.stage} — {self.get_act()['name'].split(':')[1].strip()}", 1.6)
                self.spawn_wave()
                self.spawn_delay = 0.65
            self._update_fx(dt)
            return

        alive_heroes = [cid for cid in self.active_party if self.heroes[cid]["hp"] > 0]
        if not alive_heroes:
            self.party_wiped_t = 1.6
            self.show_banner("Équipe K.O. — Repli...", 1.5)
            return

        target = min(self.monsters, key=lambda m: m["x"])
        for cid in alive_heroes:
            h = self.heroes[cid]
            c = CLASSES[cid]
            h["anim_t"] += dt
            if h["hurt_t"] > 0:
                h["hurt_t"] = max(0.0, h["hurt_t"] - dt)

            changed = False
            for bk in ("buff_atk", "buff_def", "buff_spd", "buff_ls"):
                if h[bk] > 0:
                    h[bk] = max(0.0, h[bk] - dt)
                    if h[bk] == 0:
                        changed = True
            if changed:
                self.recalc_hero(cid)

            h["atk_cd"] = max(0.0, h["atk_cd"] - dt)
            for i in range(3):
                h["skill_cds"][i] = max(0.0, h["skill_cds"][i] - dt)

            dist = target["x"] - h["x"]
            if dist > c["range"] + 16:
                h["x"] += 88.0 * dt
                h["anim"] = "walk"
                self.bg_scroll += dt * 10.0
            else:
                casted = False
                for i, sk in enumerate(c["skills"]):
                    if h["skill_cds"][i] <= 0:
                        self._cast_skill(cid, sk, target)
                        h["skill_cds"][i] = sk["cd"] / max(0.6, h["spd"] * 0.85)
                        h["atk_cd"] = 0.45
                        h["anim"] = "attack"
                        h["anim_t"] = 0.0
                        casted = True
                        break
                if not casted and h["atk_cd"] <= 0:
                    self._basic_attack(cid, target)
                    h["atk_cd"] = 1.0 / max(0.4, h["spd"])
                    h["anim"] = "attack"
                    h["anim_t"] = 0.0
                elif h["anim"] == "attack" and h["anim_t"] > 0.48:
                    h["anim"] = "idle"

        front_hero_cid = max(alive_heroes, key=lambda cid: self.heroes[cid]["x"])
        front_h = self.heroes[front_hero_cid]
        for m in list(self.monsters):
            m["anim_t"] += dt
            if m["hurt_t"] > 0:
                m["hurt_t"] = max(0.0, m["hurt_t"] - dt)
            spd = 26.0 if m["slow_t"] > 0 else 56.0
            if m["slow_t"] > 0:
                m["slow_t"] = max(0.0, m["slow_t"] - dt)
            if m["x"] - front_h["x"] > (50 if m["boss"] else 40):
                m["x"] -= spd * dt
            else:
                m["atk_cd"] -= dt
                if m["atk_cd"] <= 0:
                    m["atk_cd"] = 1.35 if m["slow_t"] > 0 else 1.05
                    dmg = max(1, int(m["atk"] - front_h["def"] * 0.65))
                    if self.party_has("knight"):
                        dmg = max(1, int(dmg * 0.88))
                    front_h["hp"] -= dmg
                    front_h["hurt_t"] = 0.16
                    self.add_float(front_h["x"], 42, f"-{dmg}", (255, 110, 120), 0.7)
                    if front_h["hp"] <= 0:
                        front_h["hp"] = 0

        self._update_fx(dt)

    def _basic_attack(self, cid, target):
        c = CLASSES[cid]
        h = self.heroes[cid]
        if c["range"] > 80:
            self.projectiles.append({
                "x": h["x"] + 16, "y": 66, "target": target,
                "speed": 430.0, "color": c["color"], "cid": cid, "mult": 1.0,
                "radius": 4 if cid != "sorcerer" else 6,
            })
        else:
            self._deal_damage(cid, target, 1.0)

    def _cast_skill(self, cid, sk, target):
        h = self.heroes[cid]
        sid = sk["id"]
        if sid == "heal":
            for ac in self.active_party:
                ah = self.heroes[ac]
                if ah["hp"] > 0:
                    heal = int(ah["max_hp"] * 0.28)
                    ah["hp"] = min(ah["max_hp"], ah["hp"] + heal)
                    self.add_float(ah["x"], 36, f"+{heal}", (120, 255, 165), 0.9)
                    self.add_particles(ah["x"], 68, (140, 255, 200), 6)
        elif sid == "blessing":
            for ac in self.active_party:
                self.heroes[ac]["buff_atk"] = 5.0
                self.recalc_hero(ac)
            self.add_float(h["x"], 28, "MIGHT!", (255, 215, 80), 1.1)
        elif sid == "aegis":
            for ac in self.active_party:
                self.heroes[ac]["buff_def"] = 4.0
                self.recalc_hero(ac)
            self.add_float(h["x"], 28, "ÉGIDE!", (140, 215, 255), 1.1)
        elif sid == "focus":
            h["buff_spd"] = 4.0
            self.recalc_hero(cid)
            self.add_float(h["x"], 28, "TRAQUE!", (255, 195, 70), 1.0)
        elif sid == "bloodlust":
            h["buff_atk"] = 5.0
            h["buff_ls"] = 5.0
            self.recalc_hero(cid)
            self.add_float(h["x"], 28, "BLOODLUST!", (255, 70, 100), 1.0)
        elif sid in ("volley", "hydra", "meteor", "trap", "radiant"):
            for m in list(self.monsters):
                self._deal_damage(cid, m, sk["mult"], label=sk["name"].split()[0])
            col = (255, 110, 60) if sid == "meteor" else CLASSES[cid]["color"]
            self.add_particles(target["x"], 62, col, 14)
        elif sid == "orb":
            for m in list(self.monsters):
                m["slow_t"] = 3.2
                self._deal_damage(cid, m, sk["mult"])
            self.add_particles(target["x"], 64, (110, 235, 255), 12)
        else:
            self._deal_damage(cid, target, sk["mult"], label="★")

    def _update_fx(self, dt):
        for p in list(self.projectiles):
            t = p["target"]
            if t not in self.monsters:
                self.projectiles.remove(p)
                continue
            dx = t["x"] - p["x"]
            step = p["speed"] * dt
            if abs(dx) <= step + 8:
                self._deal_damage(p["cid"], t, p["mult"])
                self.projectiles.remove(p)
            else:
                p["x"] += step if dx > 0 else -step

        for f in list(self.floating):
            f[1] -= 28.0 * dt
            f[4] -= dt
            if f[4] <= 0:
                self.floating.remove(f)

        for pt in list(self.particles):
            pt[0] += pt[2] * dt
            pt[1] += pt[3] * dt
            pt[3] += 180.0 * dt
            pt[5] -= dt
            if pt[5] <= 0:
                self.particles.remove(pt)

        for lb in list(self.loot_beams):
            lb[2] -= dt
            if lb[2] <= 0:
                self.loot_beams.remove(lb)

    # ---------- SAVE / LOAD ----------
    def save(self):
        data = {
            "ts": time.time(),
            "gold": self.gold,
            "crystals": self.crystals,
            "scrolls": self.scrolls,
            "chests": self.chests,
            "materials": self.materials,
            "rune_points": self.rune_points,
            "stage": self.stage,
            "max_stage": self.max_stage,
            "difficulty": self.difficulty,
            "auto_advance": self.auto_advance,
            "auto_equip": self.auto_equip,
            "kills_total": self.kills_total,
            "runes": self.runes,
            "active_party": self.active_party,
            "inventory": self.inventory,
            "heroes": {
                cid: {
                    "level": self.heroes[cid]["level"],
                    "xp": self.heroes[cid]["xp"],
                    "equip": self.heroes[cid]["equip"],
                }
                for cid in CLASS_ORDER
            },
        }
        try:
            with open(SAVE_PATH, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except OSError:
            pass

    def load(self):
        if not os.path.exists(SAVE_PATH):
            return
        try:
            with open(SAVE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            return
        self.gold = data.get("gold", self.gold)
        self.crystals = data.get("crystals", self.crystals)
        self.scrolls = data.get("scrolls", self.scrolls)
        self.chests = data.get("chests", self.chests)
        for k, v in data.get("materials", {}).items():
            if k in self.materials:
                self.materials[k] = v
        self.rune_points = data.get("rune_points", self.rune_points)
        self.stage = max(1, min(TOTAL_STAGES, data.get("stage", 1)))
        self.max_stage = max(self.stage, data.get("max_stage", self.stage))
        self.difficulty = max(0, min(len(DIFFICULTIES) - 1, data.get("difficulty", 0)))
        self.auto_advance = data.get("auto_advance", True)
        self.auto_equip = data.get("auto_equip", True)
        self.kills_total = data.get("kills_total", 0)
        for k, v in data.get("runes", {}).items():
            if k in self.runes:
                self.runes[k] = v
        ap = [c for c in data.get("active_party", self.active_party) if c in CLASS_ORDER]
        if ap:
            self.active_party = ap[:self.max_party_size()]
        self.inventory = data.get("inventory", [])[:MAX_INVENTORY]
        for cid, hd in data.get("heroes", {}).items():
            if cid in self.heroes:
                self.heroes[cid]["level"] = hd.get("level", 1)
                self.heroes[cid]["xp"] = hd.get("xp", 0)
                eq = hd.get("equip", {})
                for slot, _ in SLOTS:
                    self.heroes[cid]["equip"][slot] = eq.get(slot)

        elapsed = time.time() - data.get("ts", time.time())
        if elapsed >= 60:
            capped = min(elapsed, 8 * 3600)
            off_mult = 1.0 + self.runes.get("offline", 0) * 0.10
            diff = DIFFICULTIES[self.difficulty]
            gold_off = int(capped * (0.45 + self.stage * 0.25) * (1 + diff["loot_bonus"]) * off_mult)
            xp_off = int(capped * (0.5 + self.stage * 0.3) * off_mult)
            self.gold += gold_off
            for cid in self.active_party:
                self.heroes[cid]["xp"] += xp_off
            mins = int(capped // 60)
            self.offline_report = f"Absence {mins} min : +{gold_off} Or, +{xp_off} XP"
