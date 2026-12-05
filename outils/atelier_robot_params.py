# -*- coding: utf-8 -*-
"""Dimensions du robot assistant partagées entre :
  - atelier_robot_textures.py  (Python + Pillow + numpy : dessine les textures)
  - atelier_robot.py           (Blender : construit le modèle et ses UV)
Pas de bpy ici, pour pouvoir l'importer des deux côtés.

Conventions UV (u de gauche à droite, v de bas en haut, comme dans Blender) :
  buste  : u = θ / 360°, θ = angle autour de Z depuis +X (couture sous le bras droit du robot).
           v ∈ [0 ; 0,5] = bas bleu (z 0,092 → 0,190) ; v ∈ [0,5 ; 1] = haut gris (z 0,190 → 0,332).
  gilet  : u = (θ + 90°) / 360° → couture au milieu de l'ouverture en V (devant) ; dos à u = 0,5.
           v = (z − Z_BAS) / (Z_HAUT − Z_BAS).
  tête   : 6 cases (3 × 2) par projection selon la normale dominante (voir CASES_TETE).
θ est mesuré sur la forme « non aplatie » (y / ECHELLE_Y).
"""
import math

ECHELLE_Y = 0.88

PROFIL_BAS = [(0.0, 0.092), (0.035, 0.095), (0.068, 0.104), (0.094, 0.119), (0.113, 0.139),
              (0.125, 0.162), (0.131, 0.190)]
PROFIL_HAUT = [(0.131, 0.190), (0.132, 0.205), (0.130, 0.230), (0.125, 0.255), (0.116, 0.279),
               (0.103, 0.299), (0.085, 0.315), (0.060, 0.326), (0.030, 0.331), (0.0, 0.332)]
Z_BUSTE = (0.092, 0.190, 0.332)          # bas, ceinture, haut


def rayon_buste(z):
    prof = PROFIL_BAS + PROFIL_HAUT[1:]
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        if z0 <= z <= z1:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return 0.0


def v_buste(z):
    zb, zc, zh = Z_BUSTE
    if z <= zc:
        return 0.5 * (z - zb) / (zc - zb)
    return 0.5 + 0.5 * (z - zc) / (zh - zc)


# ---------------------------------------------------------------- gilet de sécurité
GILET_Z_BAS = 0.199
GILET_Z_HAUT = 0.305
GILET_ECART = 0.0062           # distance au buste (avant épaisseur)
GILET_EPAISSEUR = 0.0028
GILET_V_BAS = 22.0             # demi-ouverture du V devant (degrés) en bas…
GILET_V_HAUT = 40.0            # …et en haut
EMMANCHURE_Z = 0.243           # bas de l'emmanchure (derrière l'épaule)
EMMANCHURE_DEMI = 26.0         # demi-largeur de l'emmanchure (degrés)
BANDES = [(0.010, 0.0205), (0.029, 0.0395)]   # bandes réfléchissantes : (bas, haut) au-dessus de Z_BAS
TEXTE_DOS = "INDUCTA"
TEXTE_DOS_Z = (0.056, 0.077)


def demi_v(z):
    t = (z - GILET_Z_BAS) / (GILET_Z_HAUT - GILET_Z_BAS)
    return GILET_V_BAS + (GILET_V_HAUT - GILET_V_BAS) * min(max(t, 0), 1)


def z_haut_gilet(theta_deg):
    """Bord haut du gilet : creusé en U aux emmanchures (θ = 0° et 180°)."""
    zh = GILET_Z_HAUT
    for c in (0.0, 180.0, 360.0, -180.0):
        d = abs(theta_deg - c)
        if d < EMMANCHURE_DEMI:
            k = 0.5 * (1 + math.cos(math.pi * d / EMMANCHURE_DEMI))
            zh = min(zh, GILET_Z_HAUT - (GILET_Z_HAUT - EMMANCHURE_Z) * k)
    return zh


# ---------------------------------------------------------------- tête
TETE_DIM = (0.27, 0.205, 0.195)          # largeur X, profondeur Y, hauteur Z
TETE_BISEAU = 0.068
OREILLE_R = 0.046
ANTENNE_XY = (0.052, 0.01)
TEXTE_TETE = "IND-01"
# case (colonne, ligne) dans une grille 3 × 2 ; ligne 0 = bas de l'image (v ∈ [0 ; 0,5])
CASES_TETE = {"+X": (0, 1), "-X": (1, 1), "+Z": (2, 1), "-Y": (0, 0), "+Y": (1, 0), "-Z": (2, 0)}


def uv_tete(axe, x, y, z):
    """(x, y, z) local à la coque (centre = 0) → (a, b) ∈ [0 ; 1]² dans la case de l'axe.
    Orientations choisies pour que le texte soit lisible quand on regarde la face."""
    W, D, H = TETE_DIM
    if axe == "+Y":      # dos : vu de derrière, la droite = −X
        return (-x / W + 0.5, z / H + 0.5)
    if axe == "-Y":      # visage
        return (x / W + 0.5, z / H + 0.5)
    if axe == "+X":      # côté droit vu de +X : la droite = +Y
        return (y / D + 0.5, z / H + 0.5)
    if axe == "-X":
        return (-y / D + 0.5, z / H + 0.5)
    if axe == "+Z":
        return (x / W + 0.5, y / D + 0.5)
    return (x / W + 0.5, -y / D + 0.5)
