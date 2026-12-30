# Méthode de création des animations 2D des héros

Guide de référence pour produire des animations pixel art **fluides, homogènes et ultra-légères** pour *Taskbar Hero Lite* (testée et validée sur la **Chevalière**).

---

## 1. Principe général
* **Format cible de l'atlas** : `assets/heroes.png`
* **Grille** : `6 lignes` (une par classe) × `12 colonnes` par ligne :
  * Colonnes `0–3` : **`idle`** (4 frames — respiration, cheveux/cape au vent, clignement des yeux)
  * Colonnes `4–7` : **`walk`** (4 frames — cycle de course/foulée)
  * Colonnes `8–11` : **`attack`** (4 frames — anticipation, frappe avec arc, suivi, retour en garde)
* **Taille d'une frame** : `64×64 px` RGBA (affichée en `72×72 px` en *nearest-neighbor* dans l'overlay bureau).
* **Poids cible** : ~15–20 Ko par héroïne animée (~110 Ko pour les 6 classes complètes).

---

## 2. Génération des planches (3 prompts par héroïne)
Toujours demander **une planche horizontale de 4 frames exactement** sur fond **magenta néon uni `#FF00FF`** (qui facilite le détourage sans abîmer les ombres sombres ni les vêtements colorés).

### Règles impératives à inclure dans chaque prompt
1. *EXACTLY 4 animation frames in ONE single row, evenly spaced, no borders, no grid lines, no labels, no text.*
2. Même **orientation** pour tous les héros : *facing RIGHT* (les monstres font *facing LEFT*).
3. **Proportions, armure, couleurs, échelle et ligne des pieds strictement identiques** d'une frame à l'autre.
4. **Fond uni `#FF00FF`** (*no ground shadow, no glow bleeding onto background*).
5. *High-detail JRPG semi-chibi pixel art style, crisp dark pixel outlines.*

### Décomposition des 4 frames par action
* **Idle (4 frames)** :
  1. Pose neutre détendue
  2. Inspiration (buste légèrement relevé, cheveux/cape soulevés)
  3. Pic d'inspiration + **clignement des yeux** + cape flottante
  4. Expiration, retour vers la frame 1
* **Walk / Run (4 frames)** :
  1. Contact jambe droite avant, jambe gauche arrière
  2. Passage bas (jambes rapprochées, corps légèrement abaissé)
  3. Contact jambe gauche avant, jambe droite arrière
  4. Passage haut (impulsion)
* **Attack (4 frames)** :
  1. Anticipation / élan arrière (arme levée ou chargée)
  2. Frappe rapide avant avec **arc lumineux / smear**
  3. Suivi bas / extension complète
  4. Retour en garde vers l'idle

*(Bonus possible plus tard : ajouter une ligne ou des colonnes dédiées aux compétences signatures — ex. Coup de Bouclier, Égide Sacrée, Lame Radieuse.)*

---

## 3. Détourage & découpage automatisé
Script de référence : [`build_knight_anim.py`](file:///home/admin/Bureau/Gemini/taskbar-hero-lite/build_knight_anim.py)

Étapes exécutées automatiquement :
1. **Flood-fill chroma-key** depuis les 4 bords de l'image (préserve les roses/violets à l'intérieur des robes, cheveux et orbes magiques).
2. **Suppression des poches internes fermées** de magenta néon pur (`r > 205 and b > 200 and g < 90 and abs(r - b) < 75`) — indispensable pour nettoyer les boucles de cheveux entre la tête, les épaules et la cape.
3. **Despill léger** sur les pixels de bordure voisins de la transparence pour éliminer tout halo rose résiduel.
4. **Segmentation horizontale par projection alpha** (détecte automatiquement les 4 personnages séparés, avec fallback en découpe régulière `×4` si deux frames se touchent).
5. **Échelle commune (`scale`)** calculée à partir de la **plus grande** bounding box sur les 12 frames (`idle` + `walk` + `attack`) : garantit que le personnage **ne change jamais de taille** en plein combat.
6. **Alignement des pieds** sur la ligne basse (`py = FRAME_H - nh - 1`) et centrage horizontal (`px = (FRAME_W - nw) // 2`).
7. **Downscale net** (`LANCZOS` → seuil alpha binaire `< 140` → `0`, sinon `255`) pour garder des contours pixel art propres sans bavure JPEG.
8. **Export d'un GIF d'aperçu** (`assets/<classe>_anim_preview.gif`) pour vérifier la fluidité visuellement avant de jouer.

---

## 4. Paramètres de lecture (fluidité en jeu)
Dans [`sprites.py`](file:///home/admin/Bureau/Gemini/taskbar-hero-lite/sprites.py) et [`desktop_overlay.py`](file:///home/admin/Bureau/Gemini/taskbar-hero-lite/desktop_overlay.py) :
* **`idle`** : `5.0 fps` en boucle (`int(t * 5.0) % 4`) — respiration douce + clignement naturel.
* **`walk`** : `9.0 fps` en boucle (`int(t * 9.0) % 4`) — foulée dynamique.
* **`attack`** : `8.5 fps` **sans boucler** (`min(3, int(t * 8.5))`), couplé à une durée `h["anim_t"] <= 0.48` dans [`engine.py`](file:///home/admin/Bureau/Gemini/taskbar-hero-lite/engine.py) pour que la frappe soit bien lisible du début à la fin sans reboucler sur la frame 0.

---

## 5. Checklist de validation avant intégration
- [ ] Pas de halo rose ni de poche magenta piégée dans les cheveux/capes (vérifier `preview_*.png` sur fond sombre/blanc).
- [ ] Même taille apparente entre `idle`, `walk` et `attack`.
- [ ] Les pieds restent ancrés sur la même ligne de sol (pas de saut vertical involontaire).
- [ ] Aucune pointe d'épée ou de cape coupée au bord d'une frame `64×64`.
- [ ] Test rapide :
  ```bash
  cd /home/admin/Bureau/Gemini/taskbar-hero-lite
  python3 -m py_compile engine.py sprites.py desktop_overlay.py
  GDK_BACKEND=x11 TBH_HEADLESS_FRAMES=12 python3 desktop_overlay.py
  ```

---

## 6. Ordre des lignes dans `assets/heroes.png`
| Ligne (`row`) | Classe | État actuel |
| :---: | :--- | :--- |
| `0` | `knight` (Chevalière) | **12 vraies frames animées** (`idle` / `walk` / `attack`) |
| `1` | `priest` (Prêtresse) | 1 sprite HQ + animations procédurales |
| `2` | `ranger` (Archère) | 1 sprite HQ + animations procédurales |
| `3` | `sorcerer` (Sorcière) | 1 sprite HQ + animations procédurales |
| `4` | `hunter` (Chasseuse) | 1 sprite HQ + animations procédurales |
| `5` | `slayer` (Tueuse) | 1 sprite HQ + animations procédurales |
