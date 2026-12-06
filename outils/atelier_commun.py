# -*- coding: utf-8 -*-
"""Fonctions communes aux objets de l'atelier INDUCTA (robot, établi, tableau, outils, mur).

Utilisé par les scripts outils/atelier_*.py, lancés avec Blender en arrière-plan :
  "C:\\Program Files\\Blender Foundation\\Blender 5.1\\blender.exe" -b --factory-startup -P atelier_robot.py -- [--rendu]

Rien ici ne touche au moteur ni à l'application.
"""
import math
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector, Matrix

# Desktop\inducta  (outils -> inducta-xr -> inducta)
RACINE = Path(__file__).resolve().parents[2]
DOSSIER_GLB = RACINE / "05_assets_3d" / "atelier" / "glb"
DOSSIER_CAPTURES = RACINE / "04_conception" / "captures_vr"
DATE = "2026-12-05"          # robot
DATE_OBJETS = "2026-12-06"   # établi, tableau, écran, outils, mur


# ---------------------------------------------------------------- scène
def scene_vide():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.curves,
                 bpy.data.cameras, bpy.data.lights, bpy.data.images):
        for d in list(coll):
            coll.remove(d)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    sc.unit_settings.scale_length = 1.0
    return sc


def vide(nom, parent=None, loc=(0, 0, 0)):
    """Nœud vide (Empty) : sert de pivot pour l'animation."""
    ob = bpy.data.objects.new(nom, None)
    ob.empty_display_size = 0.05
    ob.location = loc
    bpy.context.scene.collection.objects.link(ob)
    if parent:
        ob.parent = parent
    return ob


def objet_bm(nom, bm, mat=None, parent=None, loc=(0, 0, 0), lisse=True):
    me = bpy.data.meshes.new(nom)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(nom, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    if parent:
        ob.parent = parent
    if mat:
        me.materials.append(mat)
    if lisse:
        lissage(ob)
    return ob


def lissage(ob, angle_deg=40):
    """Ombrage lisse + arêtes vives au-delà de angle_deg (exporté proprement en glTF)."""
    me = ob.data
    for p in me.polygons:
        p.use_smooth = True
    try:
        me.set_sharp_from_angle(angle=math.radians(angle_deg))
    except AttributeError:
        pass


def fcourbes(action):
    """F-courbes d'une action (Blender ≥ 4.4 : actions « à slots » ; avant : action.fcurves)."""
    if hasattr(action, "layers") and len(action.layers):
        out = []
        for couche in action.layers:
            for bande in couche.strips:
                for sac in bande.channelbags:
                    out.extend(sac.fcurves)
        return out
    return list(action.fcurves)


def fusionner(objs, nom):
    """Fusionne plusieurs objets en un seul (moins d'appels de dessin dans le casque)."""
    objs = [o for o in objs if o.type == 'MESH']
    a = objs[0]
    with bpy.context.temp_override(active_object=a, object=a, selected_objects=objs,
                                   selected_editable_objects=objs):
        bpy.ops.object.join()
    a.name = nom
    a.data.name = nom
    return a


def appliquer_modifs(ob):
    """Remplace le maillage par le résultat des modificateurs (bevel, subsurf…)."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
    vieux = ob.data
    ob.modifiers.clear()
    ob.data = me
    bpy.data.meshes.remove(vieux)
    me.name = ob.name


def biseau(ob, largeur, segments=3, limite_angle=None):
    m = ob.modifiers.new("biseau", 'BEVEL')
    m.width = largeur
    m.segments = segments
    m.limit_method = 'ANGLE' if limite_angle else 'NONE'
    if limite_angle:
        m.angle_limit = math.radians(limite_angle)
    m.harden_normals = False
    appliquer_modifs(ob)


# ---------------------------------------------------------------- formes
def bm_tour(profil, segments=48, ferme_haut=False, ferme_bas=False):
    """Solide de révolution autour de Z. profil = [(rayon, z), …] de bas en haut."""
    bm = bmesh.new()
    anneaux = []
    for (r, z) in profil:
        ring = []
        for i in range(segments):
            a = 2 * math.pi * i / segments
            if r < 1e-6:
                ring = [bm.verts.new((0, 0, z))]
                break
            ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        anneaux.append(ring)
    for k in range(len(anneaux) - 1):
        A, B = anneaux[k], anneaux[k + 1]
        for i in range(segments):
            j = (i + 1) % segments
            if len(A) == 1 and len(B) == 1:
                continue
            if len(A) == 1:
                bm.faces.new((A[0], B[i], B[j]))
            elif len(B) == 1:
                bm.faces.new((A[i], A[j], B[0]))
            else:
                bm.faces.new((A[i], A[j], B[j], B[i]))
    if ferme_bas and len(anneaux[0]) > 1:
        bm.faces.new(list(reversed(anneaux[0])))
    if ferme_haut and len(anneaux[-1]) > 1:
        bm.faces.new(anneaux[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def bm_sphere(rayon, u=24, v=12, echelle=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=rayon)
    bmesh.ops.scale(bm, vec=Vector(echelle), verts=bm.verts)
    return bm


def bm_cylindre(rayon, hauteur, segments=24, rayon2=None, axe='Z'):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments,
                          radius1=rayon, radius2=rayon if rayon2 is None else rayon2,
                          depth=hauteur)
    if axe == 'X':
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'Y'))
    elif axe == 'Y':
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'X'))
    return bm


def bm_boite(sx, sy, sz):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector((sx, sy, sz)), verts=bm.verts)
    return bm


def bm_tore(R, r, seg_grand=48, seg_petit=10):
    bm = bmesh.new()
    rings = []
    for i in range(seg_grand):
        a = 2 * math.pi * i / seg_grand
        c = Vector((math.cos(a), math.sin(a), 0))
        ring = []
        for k in range(seg_petit):
            b = 2 * math.pi * k / seg_petit
            p = c * (R + r * math.cos(b)) + Vector((0, 0, r * math.sin(b)))
            ring.append(bm.verts.new(p))
        rings.append(ring)
    for i in range(seg_grand):
        A, B = rings[i], rings[(i + 1) % seg_grand]
        for k in range(seg_petit):
            l = (k + 1) % seg_petit
            bm.faces.new((A[k], B[k], B[l], A[l]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def bm_tube_chemin(points, rayon, seg=10, bouts=True):
    """Tube (capsule si bouts) le long d'une polyligne 3D."""
    bm = bmesh.new()
    pts = [Vector(p) for p in points]
    rings = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
        n1 = t.cross(ref).normalized()
        n2 = t.cross(n1).normalized()
        ring = []
        for k in range(seg):
            b = 2 * math.pi * k / seg
            ring.append(bm.verts.new(p + rayon * (math.cos(b) * n1 + math.sin(b) * n2)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        A, B = rings[i], rings[i + 1]
        for k in range(seg):
            l = (k + 1) % seg
            bm.faces.new((A[k], A[l], B[l], B[k]))
    if bouts:
        for ring, p, sgn in ((rings[0], pts[0], -1), (rings[-1], pts[-1], 1)):
            t = (pts[1] - pts[0]) if sgn < 0 else (pts[-1] - pts[-2])
            c = bm.verts.new(p + sgn * t.normalized() * rayon * 0.6)
            for k in range(seg):
                l = (k + 1) % seg
                bm.faces.new((ring[k], ring[l], c))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


# ---------------------------------------------------------------- matériaux
def materiau(nom, couleur, rugosite=0.5, metal=0.0, emission=None, force_emission=1.0):
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*couleur, 1.0)
    p.inputs["Roughness"].default_value = rugosite
    p.inputs["Metallic"].default_value = metal
    if emission:
        p.inputs["Emission Color"].default_value = (*emission, 1.0)
        p.inputs["Emission Strength"].default_value = force_emission
    m.diffuse_color = (*couleur, 1.0)
    return m


def materiau_texture(nom, image_couleur, image_normale=None, rugosite=0.5, metal=0.0,
                     force_normale=1.0):
    """Matériau avec texture de couleur (+ carte de normales) ; exporté tel quel en glTF."""
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes.get("Principled BSDF")
    p.inputs["Roughness"].default_value = rugosite
    p.inputs["Metallic"].default_value = metal
    img = bpy.data.images.load(str(image_couleur), check_existing=True)
    tc = nt.nodes.new("ShaderNodeTexImage")
    tc.image = img
    nt.links.new(tc.outputs["Color"], p.inputs["Base Color"])
    if image_normale:
        imn = bpy.data.images.load(str(image_normale), check_existing=True)
        imn.colorspace_settings.name = 'Non-Color'
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = imn
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = force_normale
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], p.inputs["Normal"])
    return m


def uv_bm(bm, fonction, nom="UVMap"):
    """Écrit des UV par coin de face : fonction(face, sommet) -> (u, v)."""
    uv = bm.loops.layers.uv.get(nom) or bm.loops.layers.uv.new(nom)
    for f in bm.faces:
        for l in f.loops:
            l[uv].uv = fonction(f, l.vert)
    return uv


def uv_cylindre(bm, v_de_z, theta0=0.0, echelle_y=1.0, nom="UVMap"):
    """UV cylindriques : u = (θ − θ0) / 360° ; v = v_de_z(z). Couture à θ0, gérée face par face."""
    uv = bm.loops.layers.uv.get(nom) or bm.loops.layers.uv.new(nom)
    for f in bm.faces:
        cx = sum(v.co.x for v in f.verts) / len(f.verts)
        cy = sum(v.co.y for v in f.verts) / len(f.verts) / echelle_y
        uc = ((math.degrees(math.atan2(cy, cx)) - theta0) % 360) / 360
        for l in f.loops:
            co = l.vert.co
            if abs(co.x) < 1e-7 and abs(co.y) < 1e-7:
                u = uc                       # pôle : on prend le centre de la face
            else:
                u = ((math.degrees(math.atan2(co.y / echelle_y, co.x)) - theta0) % 360) / 360
                if u - uc > 0.5:
                    u -= 1
                elif uc - u > 0.5:
                    u += 1
            l[uv].uv = (u, v_de_z(co.z))
    return uv


def materiau_unlit(nom, image):
    """Matériau sans éclairage (KHR_materials_unlit) : couleur de l'image telle quelle."""
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL':
            nt.nodes.remove(n)
    out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(image), check_existing=True)
    nt.links.new(tex.outputs["Color"], out.inputs["Surface"])
    return m


def uv_boite(bm, taille, nom="UVMap"):
    """UV « boîte » : chaque face projetée selon son axe dominant, 1 unité UV = taille mètres."""
    uv = bm.loops.layers.uv.get(nom) or bm.loops.layers.uv.new(nom)
    bm.normal_update()
    for f in bm.faces:
        n = f.normal
        k = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            c = l.vert.co
            if k == 2:
                a, b = c.x, c.y
            elif k == 1:
                a, b = c.x, c.z
            else:
                a, b = c.y, c.z
            l[uv].uv = (a / taille, b / taille)
    return uv


def srgb(hexa):
    """'#AABBCC' -> couleur linéaire (Blender travaille en linéaire)."""
    hexa = hexa.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(hexa[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


# ---------------------------------------------------------------- comptage, export
def triangles(objs=None):
    objs = objs or [o for o in bpy.context.scene.objects if o.type == 'MESH']
    total, detail = 0, {}
    for o in objs:
        me = o.data
        me.calc_loop_triangles()
        n = len(me.loop_triangles)
        detail[o.name] = n
        total += n
    return total, detail


def exporter_glb(chemin, racine, jpeg=True, animations=False):
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    for o in bpy.context.scene.objects:
        o.select_set(False)
    a_exporter = [racine] + list(racine.children_recursive)
    for o in a_exporter:
        o.select_set(True)
    bpy.context.view_layer.objects.active = racine
    bpy.ops.export_scene.gltf(
        filepath=str(chemin), export_format='GLB', use_selection=True,
        export_apply=True, export_yup=True, export_materials='EXPORT',
        export_texcoords=True, export_normals=True, export_cameras=False,
        export_lights=False, export_extras=False,
        export_image_format='JPEG' if jpeg else 'AUTO', export_jpeg_quality=88,
        export_image_quality=88,
        export_animations=animations, export_animation_mode='NLA_TRACKS',
        export_nla_strips_merged_animation_name='', export_optimize_animation_size=True)
    return chemin


def compter_glb(chemin):
    """Ré-importe le GLB dans une scène vide et compte les triangles (vérification)."""
    scene_vide()
    bpy.ops.import_scene.gltf(filepath=str(chemin))
    return triangles()


# ---------------------------------------------------------------- rendu
def studio(cible=(0, 0, 0.3), sol=True, fond=(0.50, 0.47, 0.42), echelle=1.0):
    """Studio photo neutre. echelle > 1 pour les gros objets (lumières plus loin, plus fortes)."""
    sc = bpy.context.scene
    moteurs = [e.identifier for e in sc.render.bl_rna.properties['engine'].enum_items]
    sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in moteurs else 'BLENDER_EEVEE_NEXT'
    sc.render.resolution_x = 1200
    sc.render.resolution_y = 1200
    sc.render.film_transparent = False
    # 'Standard' = comme A-Frame / three.js par défaut (pas de tone mapping) : couleurs fidèles
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    try:
        sc.eevee.taa_render_samples = 64
        sc.eevee.use_shadows = True
    except AttributeError:
        pass
    w = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (*fond, 1)
    bg.inputs[1].default_value = 0.45

    def lumiere(nom, typ, loc, energie, taille, couleur=(1, 1, 1)):
        L = bpy.data.lights.new(nom, typ)
        L.energy = energie
        L.color = couleur
        if typ == 'AREA':
            L.size = taille
        ob = bpy.data.objects.new(nom, L)
        sc.collection.objects.link(ob)
        ob.location = loc
        d = Vector(cible) - Vector(loc)
        ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        return ob

    k = echelle
    lumiere("cle", 'AREA', (1.6 * k, -1.8 * k, 1.9 * k), 150 * k * k, 1.6 * k, (1.0, 0.96, 0.9))
    lumiere("douce", 'AREA', (-2.0 * k, -1.0 * k, 1.2 * k), 60 * k * k, 2.5 * k, (0.9, 0.95, 1.0))
    lumiere("contre", 'AREA', (0.2 * k, 2.0 * k, 1.6 * k), 110 * k * k, 1.2 * k)
    if sol:
        bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=6 * k)
        m = materiau("sol_studio", tuple(c * 0.45 for c in fond), rugosite=0.8)
        objet_bm("_sol_studio", bm, m, lisse=False)


def camera(nom, loc, cible, focale=60):
    cam = bpy.data.cameras.new(nom)
    cam.lens = focale
    ob = bpy.data.objects.new(nom, cam)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    d = Vector(cible) - Vector(loc)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return ob


def rendre(cam, chemin):
    sc = bpy.context.scene
    sc.camera = cam
    sc.render.filepath = str(chemin)
    sc.render.image_settings.file_format = 'PNG'
    Path(chemin).parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.render.render(write_still=True)
    return chemin


def trois_vues(prefixe, cible, distance, focale=50, hauteur=None, gros_plan=None):
    """Rendus face / 3-4 / côté (+ gros plan optionnel : (loc, cible)) → captures_vr/DATE_OBJETS_prefixe_*.png"""
    cx, cy, cz = cible
    h = cz + distance * 0.35 if hauteur is None else hauteur
    vues = {
        "face": camera(f"cam_{prefixe}_face", (cx, cy - distance, h), cible, focale),
        "3-4": camera(f"cam_{prefixe}_34", (cx - distance * 0.68, cy - distance * 0.72, h + distance * 0.12),
                      cible, focale),
        "cote": camera(f"cam_{prefixe}_cote", (cx + distance, cy, h), cible, focale),
    }
    if gros_plan:
        vues["gros_plan"] = camera(f"cam_{prefixe}_gp", gros_plan[0], gros_plan[1], focale)
    return [rendre(c, DOSSIER_CAPTURES / f"{DATE_OBJETS}_{prefixe}_{n}.png") for n, c in vues.items()]
