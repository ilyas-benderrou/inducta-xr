# -*- coding: utf-8 -*-
"""TABLEAU blanc et ÉCRAN de l'atelier INDUCTA (budget ≤ 2 000 triangles au total).

  "C:\\Program Files\\Blender Foundation\\Blender 5.1\\blender.exe" -b --factory-startup -P atelier_tableau_ecran.py -- --rendu

Sorties : ../../05_assets_3d/atelier/glb/tableau.glb et ecran.glb (+ rendus 2026-12-06_tableau_*, _ecran_*)

Les deux objets regardent vers −Y Blender (= +Z glTF, vers l'utilisateur). Origine = centre de la surface.
Surfaces prêtes à recevoir une image (UV 0 → 1, u de gauche à droite, v de bas en haut, vu de face) :
  tableau_surface   1,50 × 1,00 m (3:2)   → la fiche de cours
  ecran_surface     1,21 × 0,68 m (16:9)  → le dessin / la vidéo
Dans A-Frame : récupérer le nœud par son nom et remplacer material.map (pour l'écran, mettre aussi
emissiveMap = la même image, ou un MeshBasicMaterial, pour qu'il « éclaire »).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bmesh  # noqa: E402
import atelier_commun as C  # noqa: E402

TW, TH = 1.50, 1.00          # surface du tableau
EW, EH = 1.21, 0.68          # surface de l'écran (55 pouces, 16:9)


def surface(nom, w, h, mat, parent, y=0.0):
    """Rectangle face à −Y, UV 0 → 1."""
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, z)) for x, z in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
    f = bm.faces.new(vs)
    f.normal_update()
    if f.normal.y > 0:
        f.normal_flip()
    C.uv_bm(bm, lambda f_, v: (v.co.x / w + 0.5, v.co.z / h + 0.5))
    return C.objet_bm(nom, bm, mat, parent, lisse=False)


def boite(nom, sx, sy, sz, loc, mat, parent, b=0.003, seg=1):
    o = C.objet_bm(nom, C.bm_boite(sx, sy, sz), mat, parent, loc=loc, lisse=False)
    if b:
        C.biseau(o, b, seg)
    C.lissage(o, 35)
    return o


def tableau():
    blanc = C.materiau("tableau_surface", C.srgb("#EDE8DD"), rugosite=0.35)   # blanc cassé (moins éblouissant)
    alu = C.materiau("tableau_alu", C.srgb("#B9BEC4"), rugosite=0.35, metal=0.85)
    gris = C.materiau("tableau_coins", C.srgb("#5E6470"), rugosite=0.6)
    dos = C.materiau("tableau_dos", C.srgb("#D9DCDF"), rugosite=0.7)
    bleu = C.materiau("tableau_feutre_bleu", C.srgb("#2F62B3"), rugosite=0.4)
    rouge = C.materiau("tableau_feutre_rouge", C.srgb("#C8312B"), rugosite=0.4)
    feutre = C.materiau("tableau_brosse", C.srgb("#3A3D42"), rugosite=0.8)

    t = C.vide("tableau")
    surface("tableau_surface", TW, TH, blanc, t, y=-0.001)
    boite("tableau_dos", TW, 0.012, TH, (0, 0.006, 0), dos, t, 0)
    cadre = []
    c = 0.025
    cadre.append(boite("cadre", TW + 2 * c, 0.022, c, (0, -0.004, TH / 2 + c / 2), alu, t, 0.004, 2))
    cadre.append(boite("cadre", TW + 2 * c, 0.022, c, (0, -0.004, -TH / 2 - c / 2), alu, t, 0.004, 2))
    for s in (-1, 1):
        cadre.append(boite("cadre", c, 0.022, TH, (s * (TW / 2 + c / 2), -0.004, 0), alu, t, 0.004, 2))
    coins = [boite("coin", 0.04, 0.03, 0.04, (sx * (TW / 2 + c / 2), -0.006, sz * (TH / 2 + c / 2)), gris, t, 0.008, 2)
             for sx in (-1, 1) for sz in (-1, 1)]
    # auget (porte-feutres) + 2 feutres + brosse
    z_a = -TH / 2 - c - 0.02
    cadre.append(boite("auget", 0.60, 0.07, 0.012, (0, -0.035, z_a), alu, t, 0.003))
    cadre.append(boite("auget_rebord", 0.60, 0.008, 0.02, (0, -0.068, z_a + 0.01), alu, t, 0.002))
    accessoires = []
    for i, (m, x) in enumerate(((bleu, -0.18), (rouge, -0.08))):
        corps = C.objet_bm(f"feutre_{i}", C.bm_cylindre(0.009, 0.12, 12, axe='X'), C.materiau(
            f"feutre_corps_{i}", C.srgb("#ECEDEF"), rugosite=0.4), t, loc=(x, -0.04, z_a + 0.015))
        bouchon = C.objet_bm(f"bouchon_{i}", C.bm_cylindre(0.0095, 0.035, 12, axe='X'), m, t,
                             loc=(x + 0.07, -0.04, z_a + 0.015))
        accessoires += [corps, bouchon]
    accessoires.append(boite("brosse", 0.13, 0.05, 0.03, (0.14, -0.038, z_a + 0.02), feutre, t, 0.006, 2))
    C.fusionner(cadre + coins + accessoires, "tableau_cadre")
    return t


def ecran():
    off = C.materiau("ecran_surface", C.srgb("#0D1015"), rugosite=0.08)
    noir = C.materiau("ecran_boitier", C.srgb("#1B1D21"), rugosite=0.45, metal=0.2)
    acier = C.materiau("ecran_support", C.srgb("#4A4F57"), rugosite=0.4, metal=0.7)
    led = C.materiau("ecran_led", C.srgb("#3FD27A"), emission=C.srgb("#3FD27A"), force_emission=2.0)

    e = C.vide("ecran")
    surface("ecran_surface", EW, EH, off, e, y=-0.0045)
    parts = []
    b = 0.012
    parts.append(boite("bord", EW + 2 * b, 0.012, EH + 2 * b, (0, 0.0025, 0), noir, e, 0.004, 2))  # face à −3,5 mm
    parts.append(boite("dos", EW * 0.7, 0.04, EH * 0.6, (0, 0.025, -0.02), noir, e, 0.02, 3))
    parts.append(boite("bandeau", 0.16, 0.012, 0.018, (0, 0.0015, -EH / 2 - b - 0.004), noir, e, 0.004, 2))
    # support mural
    parts.append(boite("platine", 0.40, 0.01, 0.30, (0, 0.05, -0.02), acier, e, 0.003))
    for s in (-1, 1):
        parts.append(boite("bras", 0.03, 0.06, 0.34, (s * 0.12, 0.075, -0.02), acier, e, 0.003))
    parts.append(boite("fixation_mur", 0.30, 0.012, 0.36, (0, 0.11, -0.02), acier, e, 0.003))
    lampe = C.objet_bm("ecran_led", C.bm_cylindre(0.003, 0.003, 8, axe='Y'), led, e,
                       loc=(0.06, -0.0055, -EH / 2 - b - 0.004))
    C.fusionner(parts, "ecran_cadre")
    return e


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    res = {}
    for nom, fab, cam in (("tableau", tableau, ((0, 0, 0), 3.4, (-0.45, -0.9, 0.0), (-0.1, 0, -0.5))),
                          ("ecran", ecran, ((0, 0, 0), 2.8, (0.5, -0.7, -0.1), (0.1, 0, -0.32)))):
        C.scene_vide()
        racine = fab()
        racine.location.z = 1.4
        total, detail = C.triangles()
        print(nom.upper(), "TRIANGLES :", total, detail)
        if "--rendu" in args:
            C.studio(cible=(0, 0, 1.4), echelle=2.4, sol=True)
            cible, dist, gp_loc, gp_cib = cam
            C.trois_vues(nom, (0, 0, 1.4), dist, 40, hauteur=1.55,
                         gros_plan=((gp_loc[0], gp_loc[1], 1.4 + gp_loc[2]), (gp_cib[0], gp_cib[1], 1.4 + gp_cib[2])))
        racine.location.z = 0.0
        glb = C.exporter_glb(C.DOSSIER_GLB / f"{nom}.glb", racine)
        if "--rendu" in args:
            # vérification du sens des UV : on plaque une image de test (rendu seulement, pas dans le GLB)
            import bpy
            img = C.RACINE / "05_assets_3d" / "atelier" / "2026-12-05_atelier_concept_art.png"
            racine.location.z = 1.4
            surf = bpy.data.objects[f"{nom}_surface"]
            surf.data.materials[0] = C.materiau_unlit(f"test_{nom}", img)
            C.rendre(bpy.data.objects[f"cam_{nom}_face"], C.DOSSIER_CAPTURES / f"{C.DATE_OBJETS}_{nom}_test_image.png")
        res[nom] = C.compter_glb(glb)[0]
        print(nom.upper(), "GLB :", glb, round(glb.stat().st_size / 1024), "Ko", res[nom], "triangles")
    print("TOTAL tableau + écran :", sum(res.values()))


main()
