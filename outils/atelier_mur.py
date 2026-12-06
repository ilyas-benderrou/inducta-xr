# -*- coding: utf-8 -*-
"""MUR COURBE de l'atelier INDUCTA, qui porte l'image de fond (budget ≤ 4 000 triangles).

  "C:\\Program Files\\Blender Foundation\\Blender 5.1\\blender.exe" -b --factory-startup -P atelier_mur.py -- --rendu

Entrée  : ../../05_assets_3d/atelier/2026-12-05_atelier_fond_vide.png (1914 × 822)
Sortie  : ../../05_assets_3d/atelier/glb/mur_courbe.glb (image incluse en JPEG, matériau « unlit »)

Principe : la photo est une vue en perspective. Chaque sommet du mur est placé SUR LE RAYON de vue
du pixel qu'il porte (vu depuis l'œil de l'utilisateur) : depuis la position prévue, l'image se voit
sans déformation, et le bas de la photo (le sol) est posé sur le sol, raccordé au mur par un congé.
Profil (vu de côté) : sol → quart de cercle de rayon CONGE → mur vertical à la distance R.

Repère : origine = pieds de l'utilisateur. Le mur est devant lui vers +Y Blender (= −Z glTF,
la direction où regarde la caméra A-Frame). Œil prévu à OEIL m du sol.
Valeurs estimées (à ajuster si besoin) : CHAMP_H (champ horizontal de la photo)
et LIGNE_HORIZON (ligne d'horizon de la photo, en pixels depuis le haut, trouvée avec les lignes jaunes du sol).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402
import bmesh  # noqa: E402
import atelier_commun as C  # noqa: E402

IMAGE = C.RACINE / "05_assets_3d" / "atelier" / "2026-12-05_atelier_fond_vide.png"
LARG, HAUT = 1914, 822          # pixels
LIGNE_HORIZON = 222             # px depuis le haut : point de fuite des 2 lignes jaunes du sol
CHAMP_H = 90.0                  # degrés, champ horizontal de la photo (estimé, impossible à mesurer exactement)
OEIL = 1.6                      # m, œil de l'utilisateur debout
R = 5.6                         # m : dans la photo, le pied du mur du fond est à ~5,6 m (vu d'un œil à 1,6 m)
CONGE = 0.4                     # m, rayon du raccord sol / mur
COLS, LIGNES = 56, 32           # 56 × 32 × 2 = 3 584 triangles


def intersection(phi):
    """Rayon partant de l'œil (r = 0, z = OEIL) avec l'angle d'élévation phi → (r, z) sur le profil."""
    c, s = math.cos(phi), math.sin(phi)
    # mur vertical
    t = R / c
    z = OEIL + t * s
    if z >= CONGE:
        return R, z
    # sol
    if s < 0:
        t = OEIL / -s
        r = t * c
        if r <= R - CONGE:
            return r, 0.0
    # congé : cercle centre (R − CONGE, CONGE), rayon CONGE
    cx, cz = R - CONGE, CONGE
    ox, oz = -cx, OEIL - cz
    b = 2 * (ox * c + oz * s)
    cc = ox * ox + oz * oz - CONGE * CONGE
    disc = max(b * b - 4 * cc, 0.0)
    for t in sorted(((-b - math.sqrt(disc)) / 2, (-b + math.sqrt(disc)) / 2), reverse=True):
        r, z = t * c, OEIL + t * s
        if r >= cx - 1e-6 and z <= cz + 1e-6:
            return r, z
    return R, max(z, 0.0)


def construire():
    C.scene_vide()
    mat = C.materiau_unlit("mur_fond_atelier", IMAGE)
    racine = C.vide("mur_courbe")
    f = (LARG / 2) / math.tan(math.radians(CHAMP_H / 2))        # focale en pixels
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    grille, uvs = [], {}
    for j in range(LIGNES + 1):
        py = HAUT * (1 - j / LIGNES)                     # pixel depuis le haut (ligne 0 = bas de l'image)
        y = LIGNE_HORIZON - py                           # hauteur au-dessus de l'horizon (px)
        rang = []
        for i in range(COLS + 1):
            px = LARG * i / COLS
            x = px - LARG / 2
            az = math.atan2(x, f)                        # angle horizontal du rayon
            el = math.atan2(y, math.hypot(x, f))         # angle d'élévation du rayon
            r_h, z = intersection(el)                    # où le rayon touche sol / congé / mur
            vert = bm.verts.new((r_h * math.sin(az), r_h * math.cos(az), z))
            uvs[vert] = (px / LARG, 1 - py / HAUT)
            rang.append(vert)
        grille.append(rang)
    for j in range(LIGNES):
        for i in range(COLS):
            fa = bm.faces.new((grille[j][i], grille[j][i + 1], grille[j + 1][i + 1], grille[j + 1][i]))
            for l in fa.loops:
                l[uv].uv = uvs[l.vert]
    bm.normal_update()
    for fa in bm.faces:                      # faces tournées vers l'utilisateur
        c = fa.calc_center_median()
        if fa.normal.dot((0 - c.x, 0 - c.y, OEIL - c.z)) < 0:
            fa.normal_flip()
    C.objet_bm("mur_courbe_surface", bm, mat, racine, lisse=False)
    return racine


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    racine = construire()
    total, _ = C.triangles()
    print("TRIANGLES :", total)
    if "--rendu" in args:
        sc = bpy.context.scene
        C.studio(cible=(0, 3, 1.2), sol=False, echelle=3.0)
        d = C.DOSSIER_CAPTURES
        # 1) depuis l'œil : doit ressembler à la photo d'origine (preuve que la projection est juste)
        sc.render.resolution_x, sc.render.resolution_y = LARG, HAUT
        cam = C.camera("cam_oeil", (0, 0, OEIL), (0, 5, OEIL), 30)
        cam.data.sensor_fit = 'HORIZONTAL'
        cam.data.angle = math.radians(CHAMP_H)
        cam.data.shift_y = -(HAUT / 2 - LIGNE_HORIZON) / LARG    # horizon placé comme dans la photo
        C.rendre(cam, d / f"{C.DATE_OBJETS}_mur_vue_utilisateur.png")
        # 2) vues de l'extérieur : forme du mur
        sc.render.resolution_x = sc.render.resolution_y = 1200
        C.rendre(C.camera("c1", (-5.5, -2.8, 4.4), (0, 3.4, 0.9), 34), d / f"{C.DATE_OBJETS}_mur_3-4.png")
        C.rendre(C.camera("c2", (0, -3.2, 2.2), (0, 3.5, 1.1), 36), d / f"{C.DATE_OBJETS}_mur_face.png")
        C.rendre(C.camera("c3", (7.5, 1.2, 2.4), (0, 3.6, 0.9), 40), d / f"{C.DATE_OBJETS}_mur_cote.png")
    glb = C.exporter_glb(C.DOSSIER_GLB / "mur_courbe.glb", racine)
    print("TRIANGLES (GLB) :", C.compter_glb(glb)[0])
    print("GLB :", glb, round(glb.stat().st_size / 1024), "Ko")


main()
