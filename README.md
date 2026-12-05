# INDUCTA-XR — Phase 1 « Comprendre »

Prototype web (A-Frame 1.6) du PFE **INDUCTA** (Master IADAIG, ENS Fès — encadrant : Pr. Said Najah).
L'apprenant ouvre complètement un **moteur asynchrone triphasé à cage** (plaque : 1,5 kW, Δ 230 V / Y 400 V, barrettes en **étoile** — même moteur
de référence que la vidéo ; forme de carcasse : IEC 132M), choisit une pièce, la fait venir à côté du moteur, la tourne, zoome, et lit sa **fiche** (rôle, matériau, lien avec le cours)
avec son **dessin 2D** et, pour certaines pièces, une **animation** du phénomène physique.

> **Contenu pédagogique provisoire** — fiches, dessins et animations sont à valider par Pr. Najah.

## Lancer

- **En ligne (iPhone / Android)** : la page doit être servie en **HTTPS** (GitHub Pages) pour que le téléphone
  autorise les capteurs d'orientation. Adresse prévue : `https://ilyas-benderrou.github.io/inducta-xr/`
- **Sur le PC** : dans ce dossier, `python -m http.server 8000`, puis ouvrir `http://localhost:8000`.
  (Double-cliquer sur `index.html` ne marche pas : le navigateur bloque le chargement des fichiers.)

## Deux modes d'affichage

| Mode | Pour qui | Comment on choisit |
|---|---|---|
| **Mode 3D (écran)** | PC, téléphone sans casque | glisser pour regarder · clic / toucher sur une pièce ou un bouton |
| **Mode casque** | téléphone dans un casque (iPhone compris, **sans WebXR**) | point blanc au centre : regard ≈ 1 s sur un bouton, ≈ 2 s sur une pièce, ou bouton de la manette / du casque |
| WebXR (Android Chrome, Quest) | si le navigateur le permet | bouton « Mode WebXR » (non testé) |

**Manette / clavier** : bouton principal ou Entrée = choisir · flèches / joystick = tourner la pièce ·
`+` / `−` = zoom · Échap = retour · `R` = recentrer · `O` = ouvrir/fermer · `L` = liste · `V` = mode casque.

**iPhone** : Safari ne permet pas le plein écran. Pour enlever les barres : Partager → « Sur l'écran d'accueil »,
puis ouvrir INDUCTA depuis l'icône.

## Parcours

1. Moteur monté → **Ouvrir le moteur** (vue éclatée animée, dans l'ordre de démontage).
2. Numéros au-dessus des pièces ; **Liste des pièces** pour les petites pièces (clavette, barrettes…).
3. Choisir une pièce → elle vient à gauche du moteur, sur un disque sombre (≈ 18 cm, zoom ×2 maxi, rotation automatique lente).
4. ◀ ▲ ▼ ▶ tourner · − + zoom · fiche à gauche · dessin 2D à droite (**Agrandir le dessin**) ·
   **Animation** : champ tournant, courants induits + glissement, étoile / triangle, refroidissement.
5. **Retour** remet la pièce à sa place · **Fermer le moteur** le remonte.
6. **Entrefer** : zone pédagogique (modèle simplifié, épaisseur exagérée).

## Contenu

| Élément | Fichier |
|---|---|
| Page | `index.html`, `css/inducta.css`, `js/inducta.js` (scène, stéréo, interactions), `js/dessin-anim.js` (4 animations) |
| Modèle 3D | `modeles/moteur_inducta.glb` — 18 pièces + fixations, ≈ 95 000 triangles (plaque signalétique non allégée), Draco, 0,50 Mo |
| Fiches | `data/pieces.json` — `id, name, role, material, courseLink, drawing, source, validationStatus` + nœuds 3D et déplacements de la vue éclatée |
| Dessins 2D | `dessins/*.svg` (source) et `*.png` (texture) — 18 pièces + entrefer |
| Bibliothèques (hors ligne) | `lib/aframe-v1.6.0.min.js`, `lib/draco/` (décodeur Draco de three.js r164) |
| Régénération | `outils/` — voir `outils/LISEZMOI.md` |
| Ancien prototype | `v0_prototype/` (version du 25 nov. 2026, conservée telle quelle) |

## Les 18 pièces

01 Clavette · 02 Flasque avant · 03 Roulement avant · 04 Arbre moteur · 05 Circuit magnétique du rotor ·
06 Barres rotoriques · 07 Anneaux de court-circuit · 08 Circuit magnétique du stator · 09 Bobinage statorique ·
10 Carcasse · 11 Roulement arrière · 12 Flasque arrière · 13 Ventilateur · 14 Capot du ventilateur ·
15 Boîte à bornes · 16 Plaque à bornes · 17 Barrettes de couplage · 18 Plaque signalétique
\+ « Fixations et étanchéité » (vis, circlips, joint V-ring…) + zone **Entrefer**.

## Disposition (étape A, 5 déc. 2026)

Les panneaux sont placés **en arc** autour de la tête (`disposition()` dans `js/inducta.js`) : la fonction calcule le
champ visible (écran entier en mode 3D, une moitié d'écran par œil en mode casque) et rapproche les panneaux du centre
pour qu'aucun ne soit coupé. Elle est relancée à chaque rotation du téléphone et en entrant / sortant du mode casque.
Téléphone **en portrait** (mode 3D) : le champ est trop étroit ; pour garder le texte lisible, on ne réduit pas en dessous
de 28° et on glisse pour regarder sur les côtés (le paysage est conseillé).

## Tests (5 déc. 2026, étape A)

| Fonction | Statut |
|---|---|
| Mode casque 844 × 390 (paysage) : fiche, dessin, boutons « Agrandir » et « Animation » entièrement visibles dans chaque œil | ✅ Chrome PC |
| Pièce inspectée 0,18 m à gauche du moteur, zoom ×2 maxi, disque de fond | ✅ Chrome PC |
| « Chargement du dessin… » puis dessin ; « Dessin introuvable » si le fichier manque ; préchargement des 19 PNG | ✅ Chrome PC |
| 19 groupes : inspection + dessin + retour ; entrefer ; liste ; ouvrir / fermer | ✅ Chrome PC |
| Sélection par le regard (5 boutons principaux, boutons d'inspection, numéros des pièces) | ✅ Chrome PC (caméra orientée par script) |
| Chatbot : Espace, flèches, Retour arrière, Entrée dans le champ → aucune action 3D | ✅ Chrome PC (vraies touches) |
| Plaque 3D lisible (1,5 kW, Δ 230 / Y 400, 1450 tr/min) et barrettes en étoile | ✅ rendu Blender du modèle exporté |

## Tests (30 nov. 2026)

| Fonction | Statut |
|---|---|
| Chargement, ouverture / fermeture, numéros, étiquette au survol | ✅ testé (Chrome PC, rendu logiciel) |
| Sélection à la souris, inspection, fiche, dessin, agrandir, animations, liste, entrefer, Échap | ✅ testé (Chrome PC) |
| Mode casque : rendu stéréo côte à côte, sélection par le regard (anneau de progression) | ✅ testé (Chrome PC, caméra orientée par script) |
| iPhone réel : autorisation des capteurs, suivi de la tête, paysage, confort, lisibilité | ⏳ **à tester par Ilyas** |
| Casque à téléphone + manette Bluetooth (mode clavier / souris / gamepad ?) | ⏳ **à tester par Ilyas** |
| Fluidité (images / seconde) sur téléphone | ⏳ **à tester par Ilyas** |
| WebXR (Android Chrome, Meta Quest) | ❌ non testé |

## Limites connues

- Pas de correction de la déformation des lentilles du casque (à ajouter si l'image est gênante).
- La manette d'un casque à téléphone peut envoyer des touches, des clics ou des événements « gamepad » :
  les trois sont gérés, mais le bon réglage dépend du modèle (à vérifier).
- L'entrefer réel (≈ 0,4 mm dans le modèle) est invisible à l'échelle : il est montré sur un modèle simplifié, agrandi.
- Plaque signalétique : valeurs du catalogue WEG W22 IE3 1,5 kW 4P (moteur de référence de la vidéo), marque fictive « INDUCTA ».
  La **forme** de la carcasse reste celle du modèle 132M (choix assumé) ; les roulements gravés (6308 / 6208) sont ceux du modèle 3D.
- Les numéros 04 (arbre) et 16 (plaque à bornes) peuvent être cachés par d'autres pièces depuis la position de départ :
  on les choisit alors dans la « Liste des pièces ».
