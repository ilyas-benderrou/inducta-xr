# -*- coding: utf-8 -*-
"""PANORAMA 360° de l'atelier (version 2), plaqué sur la forme de la pièce : sol, 4 murs, plafond plat.

  python atelier_panorama_prep.py
  "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe" -b --factory-startup -P atelier_panorama.py -- --rendu

Sortie : ../../05_assets_3d/atelier/glb/atelier_panorama_v2.glb (+ rendus 2026-12-06_panorama_v2_*.png)

Pourquoi pas une simple sphère (a-sky) : le panorama a été pris d'une caméra à ≈ 1,0 m du sol (mesuré, voir
atelier_panorama_prep.py), alors que l'œil de l'utilisateur est à 1,6 m. Sur une sphère centrée sur l'œil,
le sol paraîtrait 1,6 fois trop grand et l'établi 3D « flotterait ». Ici, chaque point de l'image est
reprojeté, depuis la position de la caméra du panorama (0 ; 1,0 m ; 0), sur la pièce elle-même :
  - un sol plan (0 m) ;
  - 4 murs plans (rectangle ajusté sur le pied du bandeau bleu) ;
  - un plafond PLAT à la hauteur mesurée : vu en perspective, le plafond de l'image est plat (poutres,
    néons et chemins de câbles sont droits) ; la « voûte » n'est que la courbure de la projection
    équirectangulaire. Une forme voûtée courberait les néons vus depuis 1,6 m ; un plan les garde droits.
C'est toujours une seule texture (l'image entière, couture fondue), plaquée sans retouche.

Orientation : porte double devant (−Z glTF / A-Frame), mur d'outils (établis, panneaux) derrière : la couture
de l'image (longitude ±180°, entre deux établis) est ainsi dans le dos de l'utilisateur.
Trois objets (même matériau « unlit ») : panorama_sol, panorama_mur, panorama_plafond.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402
import bmesh  # noqa: E402
import atelier_commun as C  # noqa: E402

DOSSIER = C.RACINE / "05_assets_3d" / "atelier" / "textures" / "panorama"
M = json.load(open(DOSSIER / "mesures_v2.json", encoding="utf-8"))
TEXTURE = 2048                              # 2048 (recommandé pour l'iPhone) ou 3072
H_CAM = M["hauteur_camera"]
HORIZON = M["horizon_px"]
HS = M["hauteur_source"]
DEG_PX = 180.0 / HS
LAT_MAX = HORIZON * DEG_PX                  # 94° : rangée du haut de l'image
LAT_MIN = -(HS - HORIZON - 0.5) * DEG_PX    # −86° : sous les pieds, l'image s'arrête (on garde la rangée du bas)
LON_DEVANT = 0.0                            # longitude de la porte double : devant (la couture, à ±180°, est derrière)
H_PLAFOND = M["hauteur_plafond"]
RECT = M["rectangle"]
OEIL = 1.6
NB_COL = 120                                # colonnes (3°) + une colonne exacte à chaque coin
NB_SOL, NB_MUR, NB_PLAF = 10, 8, 8
SUFFIXE = "_v2"
ECLAIRAGE = 0.4                             # facteur sur les lumières du studio (rendus seulement)


def distance_mur(lon):
    """Distance horizontale jusqu'au mur (rectangle) ; longitude 0 = porte, 90 = droite."""
    s, c = math.sin(math.radians(lon)), math.cos(math.radians(lon))
    ds = []
    if c > 1e-9:
        ds.append(RECT["porte"] / c)
    if c < -1e-9:
        ds.append(RECT["outils"] / -c)
    if s > 1e-9:
        ds.append(RECT["droite"] / s)
    if s < -1e-9:
        ds.append(RECT["gauche"] / -s)
    return min(ds)


def uv(lon_cont, lat):
    """Longitude (continue, peut dépasser 180 : texture répétée) et latitude (°) → UV de l'image."""
    u = (lon_cont + 180) / 360
    y = HORIZON - max(min(lat, LAT_MAX), LAT_MIN) / DEG_PX
    return u, 1 - y / HS


def colonne(cap):
    """Points (r, z) d'une colonne, du pied de l'utilisateur au zénith, et la zone (sol, mur, plafond)."""
    lon = cap + LON_DEVANT
    d = distance_mur(lon)
    pts = [(0.004, 0.0, "sol")]
    pts += [(d * j / NB_SOL, 0.0, "sol") for j in range(1, NB_SOL + 1)]
    pts += [(d, H_PLAFOND * j / NB_MUR, "mur") for j in range(1, NB_MUR + 1)]
    pts += [(d * (1 - j / NB_PLAF) + 0.004 * (j / NB_PLAF), H_PLAFOND, "plafond") for j in range(1, NB_PLAF + 1)]
    return lon, pts


def construire():
    C.scene_vide()
    racine = C.vide("atelier_panorama")
    mat = C.materiau_unlit("atelier_panorama", DOSSIER / M["textures"][str(TEXTURE)])
    caps = {round(360 * i / NB_COL, 6) for i in range(NB_COL + 1)}
    caps |= {round((c - LON_DEVANT) % 360, 6) for c in M["coins"]}     # colonnes exactes aux coins
    caps = sorted(caps)
    cols = [colonne(cap) for cap in caps]
    zones = {"sol": (0, NB_SOL), "mur": (NB_SOL, NB_SOL + NB_MUR), "plafond": (NB_SOL + NB_MUR, NB_SOL + NB_MUR + NB_PLAF)}
    objets = []
    for zone, (j0, j1) in zones.items():
        bm = bmesh.new()
        couche = bm.loops.layers.uv.new("UVMap")
        grille = []
        for i, (lon, pts) in enumerate(cols):
            cap = math.radians(caps[i])
            rang = []
            for (r, z, _) in pts[j0:j1 + 1]:
                lat = math.degrees(math.atan2(z - H_CAM, r))
                v = bm.verts.new((r * math.sin(cap), r * math.cos(cap), z))
                rang.append((v, uv(lon, lat)))
            grille.append(rang)
        for i in range(len(cols) - 1):
            for j in range(j1 - j0):
                coins = [grille[i][j], grille[i + 1][j], grille[i + 1][j + 1], grille[i][j + 1]]
                f = bm.faces.new([c[0] for c in coins])
                for lp, c in zip(f.loops, coins):
                    lp[couche].uv = c[1]
        bm.normal_update()
        for f in bm.faces:                     # faces tournées vers l'intérieur (vers la caméra)
            c = f.calc_center_median()
            if f.normal.dot((-c.x, -c.y, H_CAM - c.z)) < 0:
                f.normal_flip()
        objets.append(C.objet_bm(f"panorama_{zone}", bm, mat, racine, lisse=False))
    return racine


def sans_eclairage(o):
    """Rendu seulement : comme dans A-Frame, le matériau unlit ne doit pas éclairer les meubles."""
    for attr in ("visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter", "visible_shadow"):
        if hasattr(o, attr):
            setattr(o, attr, False)


def sphere_naive():
    """Pour comparer seulement (pas exportée) : sphère simple centrée sur l'œil, comme a-sky."""
    mat = bpy.data.materials["atelier_panorama"]
    bm = bmesh.new()
    couche = bm.loops.layers.uv.new("UVMap")
    R, nu, nv = 30.0, 96, 48
    grille = []
    for i in range(nu + 1):
        cap = 360 * i / nu
        rang = []
        for j in range(nv + 1):
            lat = -90 + 180 * j / nv
            cl, sl = math.cos(math.radians(lat)), math.sin(math.radians(lat))
            v = bm.verts.new((R * cl * math.sin(math.radians(cap)), R * cl * math.cos(math.radians(cap)), OEIL + R * sl))
            rang.append((v, uv(cap + LON_DEVANT, lat)))
        grille.append(rang)
    for i in range(nu):
        for j in range(nv):
            coins = [grille[i][j], grille[i + 1][j], grille[i + 1][j + 1], grille[i][j + 1]]
            try:
                f = bm.faces.new([c[0] for c in coins])
            except ValueError:
                continue
            for lp, c in zip(f.loops, coins):
                lp[couche].uv = c[1]
    o = C.objet_bm("_sphere_naive", bm, mat, lisse=False)
    o.hide_render = True
    sans_eclairage(o)
    return o


def importer(nom, loc, rz):
    avant = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(C.DOSSIER_GLB / f"{nom}.glb"))
    nouveaux = [o for o in bpy.data.objects if o not in avant and o.parent is None]
    pivot = C.vide(f"_place_{nom}")
    for o in nouveaux:
        o.parent = pivot
    pivot.location = loc
    pivot.rotation_euler.z = math.radians(rz)
    return pivot


MEUBLES = {
    "etabli": ((0, 1.25, 0), 0),
    "robot_assistant": ((0.62, 1.90, 0.95), -18),     # cap +18° : mur vide entre porte et panneau liège
    "tableau": ((-2.27, 1.06, 1.45), 65),           # cap −65° : devant l'étagère (extincteur à −30° dégagé)
    "ecran": ((1.54, 1.97, 1.55), -38),             # cap +38° : devant le liège et la plante (armoire électrique à +60° dégagée)
    "cle": ((-0.52, 1.05, 0.90), 20),
    "tournevis": ((-0.38, 1.0, 0.90), -12),
    "multimetre": ((0.48, 1.1, 0.90), -15),
}


def rendus(avec_meubles):
    sc = bpy.context.scene
    C.studio(cible=(0, 1.3, 0.9), sol=False, echelle=1.25)
    for L in bpy.data.lights:        # lumière calée sur le panorama : un bois de #A88A6C doit sortir ≈ #B49A80,
        L.energy *= ECLAIRAGE        # comme les établis de l'image (sinon le dessus de l'établi sort blanc)
    for attr in ("use_raytracing", "use_gtao"):        # pas de lumière renvoyée par le panorama (comme A-Frame)
        if hasattr(sc.eevee, attr):
            setattr(sc.eevee, attr, False)
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
    d = C.DOSSIER_CAPTURES
    oeil = (0, 0, OEIL)
    suffixe = SUFFIXE + ("_ensemble" if avec_meubles else "")
    for nom, cible in (("devant", (0, 5, 1.3)), ("droite", (5, 0, 1.3)), ("derriere", (0, -5, 1.3)),
                       ("gauche", (-5, 0, 1.3))):
        cam = C.camera(f"cam_{nom}{suffixe}", oeil, cible, 30)
        cam.data.sensor_fit = 'HORIZONTAL'
        cam.data.angle = math.radians(100)
        C.rendre(cam, d / f"{C.DATE_OBJETS}_panorama{suffixe}_oeil_{nom}.png")
        if avec_meubles:
            break
    if not avec_meubles:
        # netteté : panneau d'outils vu à ≈ 13 px/degré (comme l'écran du casque), texture 2048 puis 3072
        cam = C.camera(f"cam_zoom{SUFFIXE}", oeil, (-0.95, -2.44, 1.45), 30)
        cam.data.sensor_fit = 'HORIZONTAL'
        cam.data.angle = math.radians(50)
        sc.render.resolution_x, sc.render.resolution_y = 650, 650
        noeud = [n for n in bpy.data.materials["atelier_panorama"].node_tree.nodes if n.type == 'TEX_IMAGE'][0]
        image_defaut = noeud.image
        for larg in (2048, 3072):
            noeud.image = bpy.data.images.load(str(DOSSIER / M["textures"][str(larg)]), check_existing=True)
            C.rendre(cam, d / f"{C.DATE_OBJETS}_panorama{SUFFIXE}_zoom_{larg}.png")
        noeud.image = image_defaut
        sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
    if avec_meubles:
        # comparaison avec une simple sphère centrée sur l'œil (a-sky)
        for o in bpy.data.objects:
            if o.name.startswith("panorama_"):
                o.hide_render = True
        bpy.data.objects["_sphere_naive"].hide_render = False
        C.rendre(bpy.data.objects[f"cam_devant{SUFFIXE}_ensemble"], d / f"{C.DATE_OBJETS}_panorama{SUFFIXE}_ensemble_sphere_simple.png")
        bpy.data.objects["_sphere_naive"].hide_render = True
        for o in bpy.data.objects:
            if o.name.startswith("panorama_"):
                o.hide_render = False
        # vue en coupe, de haut (plafond caché)
        bpy.data.objects["panorama_plafond"].hide_render = True
        C.rendre(C.camera("cam_dessus", (-8, -13, 14), (0, 1.2, 0.5), 22), d / f"{C.DATE_OBJETS}_panorama{SUFFIXE}_ensemble_maquette.png")
        C.rendre(C.camera("cam_etabli", (0.35, -0.35, 1.6), (0.1, 1.6, 0.9), 26),
                 d / f"{C.DATE_OBJETS}_panorama{SUFFIXE}_ensemble_etabli.png")
        bpy.data.objects["panorama_plafond"].hide_render = False


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    racine = construire()
    total, detail = C.triangles()
    print("TRIANGLES :", total, detail)
    glb = C.exporter_glb(C.DOSSIER_GLB / f"atelier_panorama{SUFFIXE}.glb", racine)
    print("TRIANGLES (GLB) :", C.compter_glb(glb)[0])
    print("GLB :", glb, round(glb.stat().st_size / 1024), "Ko")
    if "--rendu" in args:
        # compter_glb ré-importe le GLB : on repart d'une scène propre
        construire()
        for o in bpy.data.objects:
            if o.name.startswith("panorama_"):
                sans_eclairage(o)
        rendus(False)
        sphere_naive()
        for nom, (loc, rz) in MEUBLES.items():
            importer(nom, loc, rz)
        moteur = Path(__file__).resolve().parents[1] / "modeles" / "moteur_inducta.glb"   # lu seulement
        if moteur.exists():
            avant = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=str(moteur))
            objs = [o for o in bpy.data.objects if o not in avant]
            bpy.context.view_layer.update()
            from mathutils import Vector
            pts = [o.matrix_world @ Vector(c) for o in objs if o.type == 'MESH' for c in o.bound_box]
            mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
            mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
            pivot = C.vide("_place_moteur")
            for o in objs:
                if o.parent is None:
                    o.parent = pivot
            pivot.location = (-(mn.x + mx.x) / 2 + 0.02, 1.3 - (mn.y + mx.y) / 2, 0.90 - mn.z)
        rendus(True)


main()
