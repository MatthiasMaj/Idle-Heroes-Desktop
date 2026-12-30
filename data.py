"""
Données de jeu pour Taskbar Hero Lite — fidèles aux mécaniques de TBH: Task Bar Hero :
- 10 raretés exactes (Common -> Cosmic) avec nombre de sockets
- 3 types de sockets : Decorations (jaune), Engravings (vert), Inscriptions (violet, multiplicatif)
- 6 classes, compétences actives & passives
- Matériaux de monstres, coffres, parchemins d'inscription
- Arbre de runes complet (boussole) avec réinitialisation
"""

# 10 raretés exactes (Common -> Cosmic) et sockets débloqués
RARITIES = [
    {"id": 0, "name": "Common",    "color": (195, 200, 212), "mult": 1.0,  "affixes": 1, "weight": 430, "sockets": {"deco": 0, "eng": 0, "ins": 0}},
    {"id": 1, "name": "Uncommon",  "color": (110, 231, 130), "mult": 1.28, "affixes": 1, "weight": 260, "sockets": {"deco": 1, "eng": 0, "ins": 0}},
    {"id": 2, "name": "Rare",      "color": (90, 175, 255),  "mult": 1.65, "affixes": 2, "weight": 150, "sockets": {"deco": 1, "eng": 0, "ins": 0}},
    {"id": 3, "name": "Legendary", "color": (255, 175, 65),  "mult": 2.25, "affixes": 2, "weight": 82,  "sockets": {"deco": 2, "eng": 0, "ins": 0}},
    {"id": 4, "name": "Immortal",  "color": (255, 95, 95),   "mult": 3.1,  "affixes": 3, "weight": 42,  "sockets": {"deco": 2, "eng": 1, "ins": 0}},
    {"id": 5, "name": "Arcana",    "color": (196, 115, 255), "mult": 4.2,  "affixes": 3, "weight": 20,  "sockets": {"deco": 2, "eng": 1, "ins": 1}},
    {"id": 6, "name": "Mythic",    "color": (255, 90, 200),  "mult": 5.8,  "affixes": 4, "weight": 9.5, "sockets": {"deco": 2, "eng": 2, "ins": 1}},
    {"id": 7, "name": "Celestial", "color": (90, 245, 235),  "mult": 8.0,  "affixes": 4, "weight": 4.2, "sockets": {"deco": 2, "eng": 2, "ins": 2}},
    {"id": 8, "name": "Divine",    "color": (255, 235, 110), "mult": 11.2, "affixes": 5, "weight": 1.7, "sockets": {"deco": 2, "eng": 2, "ins": 2}},
    {"id": 9, "name": "Cosmic",    "color": (255, 255, 255), "mult": 16.0, "affixes": 5, "weight": 0.6, "sockets": {"deco": 3, "eng": 2, "ins": 2}},
]

SLOTS = [
    ("weapon", "Arme"),
    ("armor",  "Armure"),
    ("helmet", "Casque"),
    ("boots",  "Bottes"),
    ("ring",   "Anneau"),
    ("amulet", "Amulette"),
]

SLOT_NAMES = {k: v for k, v in SLOTS}

ITEM_PREFIXES = [
    "Lame", "Épée", "Bâton", "Arc", "Sceptre", "Arbalète", "Faux",
    "Cuirasse", "Robe", "Tunique", "Diadème", "Heaume", "Bottes",
    "Anneau", "Sceau", "Amulette", "Pendentif",
]

SLOT_NOUNS = {
    "weapon": ["de l'Aube", "Écarlate", "du Phénix", "du Givre", "d'Orage", "de la Lune"],
    "armor":  ["du Gardien", "Céleste", "d'Obsidienne", "de Velours", "Royale", "de Soie"],
    "helmet": ["du Héros", "de Sagesse", "de l'Étoile", "d'Argent", "de Minuit"],
    "boots":  ["du Vent", "de l'Ombre", "d'Agilité", "de Rubis", "de Mercure"],
    "ring":   ["de Puissance", "de Critique", "du Chasseur", "d'Opale", "de Flamme"],
    "amulet": ["du Destin", "de Vie", "d'Éternité", "de Fortune", "de Cristal"],
}

# Matériaux de monstres (pour Engravings & Alchimie)
MATERIALS = {
    "slime_gel":      {"name": "Gel de Slime",      "color": (90, 240, 160)},
    "goblin_hide":    {"name": "Peau de Gobelin",   "color": (140, 215, 95)},
    "skeleton_bone":  {"name": "Os de Squelette",   "color": (225, 228, 238)},
    "demon_ash":      {"name": "Cendre de Démon",   "color": (255, 105, 115)},
    "celestial_dust": {"name": "Poussière Céleste", "color": (125, 225, 255)},
}

MONSTER_MATERIAL = {
    "slime": "slime_gel",
    "goblin": "goblin_hide",
    "skeleton": "skeleton_bone",
    "demon": "demon_ash",
    "celestial": "celestial_dust",
}

# Pools de sockets
DECO_POOL = [
    ("atk",  "ATK",   (4, 14)),
    ("hp",   "HP",    (22, 70)),
    ("def",  "DEF",   (2, 8)),
    ("spd",  "ASPD%", (2, 7)),
    ("crit", "CRIT%", (1.5, 4.5)),
]

ENGRAVING_POOL = [
    ("atk",       "ATK",   (12, 32)),
    ("hp",        "HP",    (55, 150)),
    ("lifesteal", "VdV%",  (1.5, 4.0)),
    ("gold_pct",  "Or%",   (6, 16)),
    ("xp_pct",    "XP%",   (6, 16)),
]

# Inscriptions violettes : UNIQUEMENT des multiplicateurs multiplicatifs !
INSCRIPTION_POOL = [
    ("mult_phys",  "DMG Phys ×",  (1.06, 1.18)),
    ("mult_elem",  "DMG Élém ×",  (1.07, 1.22)),
    ("mult_boss",  "DMG Boss ×",  (1.08, 1.25)),
    ("mult_all",   "DMG Total ×", (1.04, 1.14)),
    ("mult_crit",  "Crit DMG ×",  (1.08, 1.20)),
]

# 6 Classes de héros fidèles à TBH: Task Bar Hero
CLASSES = {
    "knight": {
        "row": 0, "name": "Chevalière", "role": "Tank Physique", "element": "phys",
        "range": 48, "base_hp": 195, "base_atk": 16, "base_def": 10, "base_spd": 1.0, "base_crit": 0.08,
        "color": (232, 74, 112),
        "skills": [
            {"id": "shield_bash", "name": "Coup de Bouclier", "cd": 4.0, "mult": 1.9, "desc": "Étourdit légèrement et frappe fort"},
            {"id": "aegis",       "name": "Égide Sacrée",     "cd": 8.0, "mult": 0.0, "desc": "Bouclier d'équipe (+25% DEF 4s)"},
            {"id": "radiant",     "name": "Lame Radieuse",    "cd": 6.5, "mult": 2.6, "desc": "Frappe de zone devant elle"},
        ],
        "passives": ["Bastion (+20% HP max)", "Garde Royale (-12% dégâts équipe)"],
    },
    "priest": {
        "row": 1, "name": "Prêtresse", "role": "Tank / Support", "element": "elem",
        "range": 175, "base_hp": 145, "base_atk": 13, "base_def": 6, "base_spd": 1.05, "base_crit": 0.10,
        "color": (255, 203, 87),
        "skills": [
            {"id": "heal",     "name": "Heal",                 "cd": 4.5, "mult": 0.0, "desc": "Soigne l'équipe (28% HP max)"},
            {"id": "blessing", "name": "Blessing of Might",    "cd": 9.0, "mult": 0.0, "desc": "Buff équipe (+32% ATK 5s)"},
            {"id": "smite",    "name": "Wrath of Heaven",      "cd": 5.5, "mult": 2.2, "desc": "Rayon sacré sur l'ennemi"},
        ],
        "passives": ["Sanctuary (+15% XP équipe)", "Grâce (+10% Or trouvé)"],
    },
    "ranger": {
        "row": 2, "name": "Archère", "role": "DPS Monocible", "element": "phys",
        "range": 215, "base_hp": 115, "base_atk": 20, "base_def": 4, "base_spd": 1.45, "base_crit": 0.20,
        "color": (63, 191, 127),
        "skills": [
            {"id": "triple",  "name": "Rapid Fire",      "cd": 4.0, "mult": 2.4, "desc": "Salve rapide de 3 flèches"},
            {"id": "snipe",   "name": "Skewer Shot",     "cd": 6.0, "mult": 3.4, "desc": "Tir perforant critique"},
            {"id": "volley",  "name": "Pluie de Flèches","cd": 8.0, "mult": 2.1, "desc": "Touche tous les ennemis"},
        ],
        "passives": ["Œil de Faucon (+12% Crit)", "Vitesse d'Elfe (+15% ASPD)"],
    },
    "sorcerer": {
        "row": 3, "name": "Sorcière", "role": "DPS Magie AoE", "element": "elem",
        "range": 205, "base_hp": 105, "base_atk": 22, "base_def": 3, "base_spd": 1.15, "base_crit": 0.16,
        "color": (255, 89, 199),
        "skills": [
            {"id": "hydra",   "name": "Flame Hydra",    "cd": 5.0, "mult": 2.6, "desc": "Souffle brûlant multicible"},
            {"id": "orb",     "name": "Frozen Orb",     "cd": 6.5, "mult": 2.3, "desc": "Gèle/ralentit les monstres"},
            {"id": "meteor",  "name": "Fireball",       "cd": 8.0, "mult": 4.2, "desc": "Explosion massive de zone"},
        ],
        "passives": ["Maîtrise Élém. (+22% DMG)", "Surcharge (+10% Crit DMG)"],
    },
    "hunter": {
        "row": 4, "name": "Chasseuse", "role": "Projectiles / Pièges", "element": "phys",
        "range": 195, "base_hp": 130, "base_atk": 18, "base_def": 5, "base_spd": 1.25, "base_crit": 0.15,
        "color": (245, 158, 11),
        "skills": [
            {"id": "trap",    "name": "Charge Trap",     "cd": 5.5, "mult": 2.4, "desc": "Piège électrique de zone"},
            {"id": "bolt",    "name": "Crossbow Turret", "cd": 4.2, "mult": 2.7, "desc": "Rafale sur la cible"},
            {"id": "focus",   "name": "Traque Mortelle", "cd": 9.0, "mult": 0.0, "desc": "+25% Vitesse d'attaque (4s)"},
        ],
        "passives": ["Instinct de Chasse (+15% Loot)", "Traque (+18% DMG Boss)"],
    },
    "slayer": {
        "row": 5, "name": "Tueuse", "role": "Burst / Saignement", "element": "phys",
        "range": 50, "base_hp": 145, "base_atk": 24, "base_def": 4, "base_spd": 1.35, "base_crit": 0.22,
        "color": (255, 59, 92),
        "skills": [
            {"id": "cleave",    "name": "Ground Slam", "cd": 3.5, "mult": 2.3, "desc": "Onde + vol de vie"},
            {"id": "bloodlust", "name": "Bloodlust",   "cd": 8.0, "mult": 0.0, "desc": "+35% ATK & +12% Vol de vie"},
            {"id": "execute",   "name": "Exécution",   "cd": 6.5, "mult": 3.8, "desc": "Dégâts massifs en mêlée"},
        ],
        "passives": ["Vampirisme (10% VdV)", "Fureur (+15% ATK)"],
    },
}

CLASS_ORDER = ["knight", "priest", "ranger", "sorcerer", "hunter", "slayer"]

# 4 Actes x 30 stages = 120 stages
ACTS = [
    {"id": 0, "name": "Acte I : Forêt Émeraude",      "bg_top": (24, 48, 46),  "bg_bot": (44, 78, 54),  "ground": (35, 62, 42),  "monsters": ["slime", "goblin"],       "boss": "goblin"},
    {"id": 1, "name": "Acte II : Crypte des Ombres",  "bg_top": (26, 20, 44),  "bg_bot": (52, 34, 72),  "ground": (42, 32, 56),  "monsters": ["skeleton", "slime"],     "boss": "skeleton"},
    {"id": 2, "name": "Acte III : Forge Infernale",   "bg_top": (48, 18, 24),  "bg_bot": (92, 32, 28),  "ground": (58, 24, 24),  "monsters": ["demon", "goblin"],       "boss": "demon"},
    {"id": 3, "name": "Acte IV : Sanctuaire Céleste", "bg_top": (22, 28, 62),  "bg_bot": (62, 46, 108), "ground": (48, 44, 86),  "monsters": ["celestial", "skeleton"], "boss": "celestial"},
]

MONSTER_ROWS = {"slime": 0, "goblin": 1, "skeleton": 2, "demon": 3, "celestial": 4}

DIFFICULTIES = [
    {"id": 0, "name": "Normal",    "hp_mult": 1.0,  "atk_mult": 1.0,  "loot_bonus": 0.0,  "color": (190, 210, 230)},
    {"id": 1, "name": "Nightmare", "hp_mult": 3.5,  "atk_mult": 2.2,  "loot_bonus": 0.35, "color": (255, 195, 95)},
    {"id": 2, "name": "Hell",      "hp_mult": 12.0, "atk_mult": 4.8,  "loot_bonus": 0.80, "color": (255, 105, 105)},
    {"id": 3, "name": "Torment",   "hp_mult": 40.0, "atk_mult": 10.5, "loot_bonus": 1.40, "color": (255, 95, 220)},
]

# Arbre de Runes (boussole fidèle à TBH: Task Bar Hero)
RUNES = [
    {"id": "command",    "name": "Rune of Command",    "branch": "Sud",  "max": 2,  "desc": "+1 slot héros (max 3)",   "color": (255, 120, 185)},
    {"id": "growth",     "name": "Rune of Growth",     "branch": "Sud",  "max": 20, "desc": "+15% XP / niv.",          "color": (125, 175, 255)},
    {"id": "mainspring", "name": "Rune of Mainspring", "branch": "Nord", "max": 1,  "desc": "Auto-ouvre les coffres",  "color": (95, 240, 225)},
    {"id": "wealth",     "name": "Rune of Wealth",     "branch": "N-O",  "max": 20, "desc": "+15% Or / niv.",          "color": (255, 200, 75)},
    {"id": "chests",     "name": "Rune of Chests",     "branch": "N-E",  "max": 15, "desc": "+8% Drop coffre / niv.",  "color": (255, 165, 90)},
    {"id": "might",      "name": "Rune of Might",      "branch": "S-E",  "max": 25, "desc": "+8% ATK / niv.",          "color": (255, 95, 120)},
    {"id": "resilience", "name": "Rune of Resilience", "branch": "S-E",  "max": 25, "desc": "+10% HP max / niv.",      "color": (90, 235, 145)},
    {"id": "frenzy",     "name": "Rune of Frenzy",     "branch": "S-E",  "max": 15, "desc": "+4% Vitesse / niv.",      "color": (95, 220, 255)},
    {"id": "crit",       "name": "Rune of Precision",  "branch": "S-E",  "max": 15, "desc": "+2% Crit / niv.",         "color": (255, 215, 90)},
    {"id": "elem",       "name": "Rune Élémentaire",   "branch": "S-E",  "max": 20, "desc": "+10% DMG élém. / niv.",   "color": (225, 110, 255)},
    {"id": "alchemy",    "name": "Rune d'Alchimie",    "branch": "N-O",  "max": 10, "desc": "+10% rendement Cube",     "color": (195, 160, 255)},
    {"id": "offline",    "name": "Rune Offline",       "branch": "Sud",  "max": 15, "desc": "+10% gains hors-ligne",   "color": (175, 240, 185)},
]
