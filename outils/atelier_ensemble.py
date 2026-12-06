# -*- coding: utf-8 -*-
"""Vue d'ensemble de l'atelier : tous les GLB du pack réunis (rendu seulement, rien n'est exporté).

  "C:\\Program Files\\Blender Foundation\\Blender 5.1\\blender.exe" -b --factory-startup -P atelier_ensemble.py
  python atelier_planche.py --ensemble

Les objets sont relus depuis les GLB (comme dans l'application), puis posés comme une proposition de
mise en place. Le moteur de l'application (inducta-xr/modeles/moteur_inducta.glb) est seulement LU,
pour l'échelle, et n'est pas modifié.
Repère : origine = pieds de l'utilisateur, il regarde vers +Y Blender (= −Z glTF / A-Frame).
Le sol gris sous l'utilisateur est un plan de rendu seulement (le mur ne couvre le sol qu'à partir
de ~2,6 m : il faudra un sol dans l'application).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Vector  # noqa: E402
import atelier_commun as C  # noqa: E402

MOTEUR = Path(__file__).resolve().parents[1] / "modeles" / "moteur_inducta.glb"
HAUT_ETABLI = 0.90

# nom du GLB : (position, rotation z en degrés)
PLACEMENT = {
    "mur_courbe": ((0, 0, 0), 0),
    "etabli": ((0, 1.25, 0), 0),
    "robot_assistant": ((1.0, 1.2, 0.95), -25),
    "tableau": ((-2.3, 2.7, 1.45), 40),
    "ecran": ((2.3, 2.7, 1.55), -40),
    "cle": ((-0.52, 1.05, HAUT_ETABLI), 20),
    "tournevis": ((-0.38, 1.0, HAUT_ETABLI), -12),
    "multimetre": ((0.48, 1.1, HAUT_ETABLI), -15),
}


def importer(chemin, nom):
    avant = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(chemin))
    nouveaux = [o for o in bpy.data.objects if o not in avant]
    pivot = C.vide(f"_place_{nom}")
    for o in nouveaux:
        if o.parent is None:
            o.parent = pivot
    return pivot, nouveaux


def boite_englobante(objs):
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == 'MESH' for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


def sol_plat():
    """Sol de rendu non éclairé, même gris que le sol de la photo (comme un matériau unlit)."""
    m = bpy.data.materials.new("_sol_rendu")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL':
            nt.nodes.remove(n)
    rgb = nt.nodes.new("ShaderNodeRGB")
    rgb.outputs[0].default_value = (*C.srgb("#8F9499"), 1)
    nt.links.new(rgb.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return m


def main():
    C.scene_vide()
    for nom, (loc, rz) in PLACEMENT.items():
        pivot, _ = importer(C.DOSSIER_GLB / f"{nom}.glb", nom)
        pivot.location = loc
        pivot.rotation_euler.z = math.radians(rz)
    # moteur de l'application, posé au centre de l'établi (lecture seule)
    if MOTEUR.exists():
        pivot, objs = importer(MOTEUR, "moteur")
        mn, mx = boite_englobante(objs)
        taille = mx - mn
        print("MOTEUR : taille GLB (m) =", tuple(round(v, 3) for v in taille))
        pivot.location = (-(mn.x + mx.x) / 2 + 0.02, 1.3 - (mn.y + mx.y) / 2, HAUT_ETABLI - mn.z)
    # sol de rendu (disque gris, couleur proche du sol de la photo)
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, radius=2.75, segments=64)
    C.objet_bm("_sol_rendu", bm, sol_plat(), loc=(0, 0, -0.003), lisse=False)

    sc = bpy.context.scene
    C.studio(cible=(0, 1.3, 0.9), sol=False, echelle=1.6)
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    # 1) ce que voit l'utilisateur, debout derrière l'établi
    cam = C.camera("cam_utilisateur", (0, 0, 1.6), (0, 2.5, 1.05), 30)
    cam.data.sensor_fit = 'HORIZONTAL'
    cam.data.angle = math.radians(90)
    C.rendre(cam, C.DOSSIER_CAPTURES / f"{C.DATE_OBJETS}_ensemble_vue_utilisateur.png")
    # 2) vue d'en haut, en 3/4, pour comprendre la disposition
    C.rendre(C.camera("cam_dessus", (-4.6, -3.4, 4.6), (0, 2.2, 0.7), 24),
             C.DOSSIER_CAPTURES / f"{C.DATE_OBJETS}_ensemble_3-4.png")
    # 3) gros plan sur l'établi
    C.rendre(C.camera("cam_etabli", (0.35, -0.35, 1.55), (0.1, 1.2, 0.95), 28),
             C.DOSSIER_CAPTURES / f"{C.DATE_OBJETS}_ensemble_etabli.png")


main()
