# -*- coding: utf-8 -*-
"""OUTILS de l'atelier INDUCTA : clé mixte, multimètre (avec cordons), tournevis isolé
(budget ≤ 6 000 triangles au total).

  python atelier_textures.py      (une fois : face du multimètre)
  "C:\\Program Files\\Blender Foundation\\Blender 5.1\\blender.exe" -b --factory-startup -P atelier_outils.py -- --rendu

Sorties : ../../05_assets_3d/atelier/glb/cle.glb, multimetre.glb, tournevis.glb (+ rendus 2026-12-06_<outil>_*)
Chaque outil est posé à plat : origine = sous l'outil (z = 0 = surface de l'établi), dimensions réelles.
Devant = −Y Blender (= +Z glTF) : le multimètre se lit depuis l'utilisateur.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Vector, Matrix  # noqa: E402
import atelier_commun as C  # noqa: E402

MM = 0.001
TEX = C.RACINE / "05_assets_3d" / "atelier" / "textures" / "outils"


def booleen(base, autre, op):
    m = base.modifiers.new("bool", 'BOOLEAN')
    m.operation = op
    m.object = autre
    m.solver = 'EXACT'
    C.appliquer_modifs(base)
    bpy.data.objects.remove(autre, do_unlink=True)


def cylindre(nom, r, h, seg, loc, mat=None, parent=None, axe='Z'):
    return C.objet_bm(nom, C.bm_cylindre(r, h, seg, axe=axe), mat, parent, loc=loc, lisse=False)


def catmull(points, n_par_seg=6):
    P = [Vector(p) for p in points]
    P = [P[0]] + P + [P[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n_par_seg):
            t = k / n_par_seg
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t +
                              (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2])
    return out


def tour_cannele(profil, seg=36, cannelures=0, z_cann=(0, 0), prof=0.06, axe_x=True):
    """Révolution autour de Z (profil [(r, z)]), cannelures optionnelles, puis couchée selon X."""
    bm = bmesh.new()
    anneaux = []
    for r, z in profil:
        ring = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            rr = r
            if cannelures and z_cann[0] <= z <= z_cann[1]:
                rr = r * (1 - prof * (0.5 + 0.5 * math.cos(cannelures * a)))
            if r < 1e-6:
                ring = [bm.verts.new((0, 0, z))]
                break
            ring.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), z)))
        anneaux.append(ring)
    for A, B in zip(anneaux, anneaux[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            if len(A) == 1:
                bm.faces.new((A[0], B[i], B[j]))
            elif len(B) == 1:
                bm.faces.new((A[i], A[j], B[0]))
            else:
                bm.faces.new((A[i], A[j], B[j], B[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if axe_x:
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'Y'))
    return bm


# ---------------------------------------------------------------- clé mixte 13 mm
def cle():
    chrome = C.materiau("cle_chrome", C.srgb("#D4D8DD"), rugosite=0.22, metal=1.0)
    racine = C.vide("cle")
    e = 5.0 * MM
    corps = C.objet_bm("cle_corps", C.bm_boite(130 * MM, 12 * MM, 4.2 * MM), chrome, racine,
                       loc=(0, 0, e / 2), lisse=False)
    # tête fourche (à droite) et tête polygonale (à gauche)
    tf = cylindre("t", 15 * MM, e, 32, (72 * MM, 0, e / 2))
    booleen(corps, tf, 'UNION')
    ta = cylindre("t", 12.5 * MM, e * 1.15, 32, (-72 * MM, 0, e * 1.15 / 2))
    booleen(corps, ta, 'UNION')
    # empreinte 12 pans (approchée par 12 faces) + ouverture 13 mm inclinée à 15°
    trou = cylindre("t", 7.6 * MM, 20 * MM, 12, (-72 * MM, 0, 0))
    booleen(corps, trou, 'DIFFERENCE')
    fente = C.objet_bm("t", C.bm_boite(40 * MM, 13 * MM, 20 * MM), None, None, loc=(92 * MM, 0, 0), lisse=False)
    fente.rotation_euler.z = math.radians(15)
    bpy.context.view_layer.update()
    booleen(corps, fente, 'DIFFERENCE')
    fond = cylindre("t", 6.5 * MM, 20 * MM, 16, (73.5 * MM, -0.4 * MM, 0))
    booleen(corps, fond, 'DIFFERENCE')
    C.biseau(corps, 0.6 * MM, 1, limite_angle=30)
    C.lissage(corps, 30)
    return racine


# ---------------------------------------------------------------- tournevis isolé 1000 V
def tournevis():
    rouge = C.materiau("tournevis_rouge", C.srgb("#C62E28"), rugosite=0.45)
    jaune = C.materiau("tournevis_jaune", C.srgb("#F2C230"), rugosite=0.45)
    acier = C.materiau("tournevis_acier", C.srgb("#B8BEC6"), rugosite=0.3, metal=1.0)
    racine = C.vide("tournevis")
    r0 = 15 * MM          # rayon max du manche : l'axe est à 15 mm au-dessus de l'établi
    cap = [(0, 0), (9, 0.4), (12.5, 2.5), (14, 6), (14.3, 10)]
    manche = [(14.3, 10), (14.8, 14), (15, 30), (14.4, 55), (13.2, 75), (12.3, 86), (12.6, 90),
              (11, 98), (7, 106), (4.6, 111), (4.6, 112)]
    mm = lambda prof: [(r * MM, z * MM) for r, z in prof]  # noqa: E731
    C.objet_bm("tournevis_embout", tour_cannele(mm(cap), 32), jaune, racine, loc=(0, 0, r0))
    o = C.objet_bm("tournevis_manche", tour_cannele(mm(manche), 36, 6, (12 * MM, 84 * MM), 0.07), rouge,
                   racine, loc=(0, 0, r0))
    C.lissage(o, 50)
    gaine = [(4.6, 111), (3.6, 114), (3.6, 200), (3.0, 202), (0, 202.5)]
    C.objet_bm("tournevis_gaine", tour_cannele(mm(gaine), 16), rouge, racine, loc=(0, 0, r0))
    # lame plate 5,5 mm (biseautée)
    bm = bmesh.new()
    pts = [(200, -1.6, -1.6), (200, 1.6, -1.6), (200, 1.6, 1.6), (200, -1.6, 1.6),
           (216, -2.8, -0.35), (216, 2.8, -0.35), (216, 2.8, 0.35), (216, -2.8, 0.35)]
    v = [bm.verts.new((x * MM, y * MM, z * MM)) for x, y, z in pts]
    for f in ((0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
        bm.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    C.objet_bm("tournevis_lame", bm, acier, racine, loc=(0, 0, r0), lisse=False)
    # le tournevis est posé : le manche touche l'établi, la gaine est un peu au-dessus (normal)
    return racine


# ---------------------------------------------------------------- multimètre + cordons
def multimetre():
    orange = C.materiau("multimetre_gaine", C.srgb("#F08A2C"), rugosite=0.75)
    gris = C.materiau("multimetre_boitier", C.srgb("#3B4048"), rugosite=0.55)
    face = C.materiau_texture("multimetre_face", TEX / "multimetre_face_couleur.png", rugosite=0.35)
    noir = C.materiau("multimetre_noir", C.srgb("#17181B"), rugosite=0.5)
    rouge = C.materiau("multimetre_rouge", C.srgb("#C8312B"), rugosite=0.45)
    blanc = C.materiau("multimetre_repere", C.srgb("#E9ECEF"), rugosite=0.5)
    metal = C.materiau("multimetre_pointe", C.srgb("#C9CED4"), rugosite=0.25, metal=1.0)

    racine = C.vide("multimetre")
    W, Lg, Hh = 86 * MM, 170 * MM, 40 * MM
    gaine = C.objet_bm("multimetre_gaine", C.bm_boite(W, Lg, Hh), orange, racine, loc=(0, 0, Hh / 2), lisse=False)
    C.biseau(gaine, 9 * MM, 3)
    C.lissage(gaine, 40)
    boit = C.objet_bm("multimetre_boitier", C.bm_boite(78 * MM, 158 * MM, 6 * MM), gris, racine,
                      loc=(0, 0, Hh + 1 * MM), lisse=False)
    C.biseau(boit, 2 * MM, 2)
    C.lissage(boit, 40)
    # face imprimée (UV 0 → 1 : haut de l'image vers +Y, loin de l'utilisateur)
    fw, fl, zf = 78 * MM, 156 * MM, Hh + 4.05 * MM
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, zf)) for x, y in ((-fw / 2, -fl / 2), (fw / 2, -fl / 2), (fw / 2, fl / 2), (-fw / 2, fl / 2))]
    bm.faces.new(vs)
    C.uv_bm(bm, lambda f, v: (v.co.x / fw + 0.5, v.co.y / fl + 0.5))
    C.objet_bm("multimetre_face", bm, face, racine, lisse=False)

    def sur_face(u, v):
        return ((u - 0.5) * fw, (v - 0.5) * fl)

    # sélecteur rotatif, tourné sur « V~ » (135°)
    kx, ky = sur_face(0.5, 1 - 600 / 1024)
    bouton = C.objet_bm("multimetre_selecteur", C.bm_cylindre(17 * MM, 7 * MM, 32), noir, racine,
                        loc=(kx, ky, zf + 3.5 * MM), lisse=False)
    C.biseau(bouton, 1.2 * MM, 2)
    C.lissage(bouton, 40)
    a = math.radians(135)
    rep = C.objet_bm("multimetre_repere", C.bm_boite(13 * MM, 3.5 * MM, 3 * MM), blanc, bouton,
                     loc=(math.cos(a) * 8 * MM, math.sin(a) * 8 * MM, 4.5 * MM), lisse=False)
    rep.rotation_euler.z = a
    # douilles
    douilles = {}
    for nom, u in (("10A", 110 / 512), ("COM", 0.5), ("VO", 402 / 512)):
        x, y = sur_face(u, 1 - 880 / 1024)
        cylindre(f"multimetre_douille_{nom}", 4.2 * MM, 2 * MM, 16, (x, y, zf + 0.6 * MM), noir, racine)
        douilles[nom] = Vector((x, y, zf))

    # cordons : fiche + câble + pointe de touche (rouge sur VΩ, noir sur COM)
    for nom, d, mat, fin in (("rouge", douilles["VO"], rouge, Vector((95, -235, 0))),
                             ("noir", douilles["COM"], noir, Vector((25, -250, 0)))):
        fin = fin * MM
        cylindre(f"cordon_{nom}_fiche", 4.5 * MM, 16 * MM, 12, (d.x, d.y, d.z + 8 * MM), mat, racine)
        r_c = 1.9 * MM
        ctrl = [d + Vector((0, 0, 16 * MM)), d + Vector((0, -12 * MM, 26 * MM)), d + Vector((0, -40 * MM, 22 * MM)),
                Vector((d.x + 8 * MM, -105 * MM, 8 * MM)), Vector((d.x + 30 * MM, -130 * MM, r_c)),
                Vector(((d.x + fin.x) / 2 + 25 * MM, (fin.y - 130 * MM) / 2 - 10 * MM, r_c)),
                Vector((fin.x, fin.y + 35 * MM, r_c)), Vector((fin.x, fin.y, r_c))]
        C.objet_bm(f"cordon_{nom}_cable", C.bm_tube_chemin(catmull(ctrl, 5), r_c, seg=8, bouts=False), mat, racine)
        # pointe de touche couchée vers −Y : poignée + garde + aiguille
        prof = [(1.9, 0), (4.5, 2), (5, 10), (5, 70), (7.5, 74), (7.5, 78), (4.2, 80), (3.4, 95), (1.0, 96)]
        bm = tour_cannele([(r * MM, z * MM) for r, z in prof], 16, axe_x=False)
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'X'))
        o = C.objet_bm(f"cordon_{nom}_pointe", bm, mat, racine, loc=(fin.x, fin.y, 7.5 * MM))
        C.lissage(o, 50)
        bm = tour_cannele([(1.0 * MM, 0), (1.0 * MM, 18 * MM), (0, 21 * MM)], 8, axe_x=False)
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'X'))
        C.objet_bm(f"cordon_{nom}_aiguille", bm, metal, racine, loc=(fin.x, fin.y - 95 * MM, 7.5 * MM))
    return racine


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    total_outils = 0
    cadrages = {   # cible, distance, focale, hauteur caméra, gros plan
        "cle": ((0, 0, 0.003), 0.30, 50, 0.15, ((-0.01, -0.09, 0.08), (-0.045, 0, 0.0))),
        "tournevis": ((0.11, 0, 0.01), 0.42, 50, 0.20, ((0.30, -0.12, 0.08), (0.19, 0, 0.01))),
        "multimetre": ((0.03, -0.08, 0.02), 0.62, 50, 0.36, ((0.0, -0.20, 0.28), (0.0, -0.01, 0.04))),
    }
    for nom, fab in (("cle", cle), ("tournevis", tournevis), ("multimetre", multimetre)):
        C.scene_vide()
        racine = fab()
        total, detail = C.triangles()
        print(nom.upper(), "TRIANGLES :", total, detail)
        if "--rendu" in args:
            cible, dist, foc, h, gp = cadrages[nom]
            C.studio(cible=cible, echelle=0.5)
            C.trois_vues(nom, cible, dist, foc, hauteur=h, gros_plan=gp)
        glb = C.exporter_glb(C.DOSSIER_GLB / f"{nom}.glb", racine)
        n = C.compter_glb(glb)[0]
        total_outils += n
        print(nom.upper(), "GLB :", glb, round(glb.stat().st_size / 1024), "Ko", n, "triangles")
    print("TOTAL outils :", total_outils)


main()
