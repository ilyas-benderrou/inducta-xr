# -*- coding: utf-8 -*-
"""ROBOT ASSISTANT d'INDUCTA — design original, low-poly (budget ≤ 12 000 triangles).

Lancer depuis outils/ :
  "C:\\Program Files\\Blender Foundation\\Blender 5.1\\blender.exe" -b --factory-startup -P atelier_robot.py -- --rendu

Sorties :
  ../../05_assets_3d/atelier/glb/robot_assistant.glb
  ../../04_conception/captures_vr/2026-12-05_robot_{face,3-4,cote,dos,gros_plan}.png   (avec --rendu)

Repère Blender : Z en haut, le robot regarde vers -Y (devient +Z en glTF, donc vers la caméra A-Frame).
Origine du nœud « robot » = au sol, sous le robot (il flotte ~4 cm au-dessus). Hauteur totale ≈ 0,58 m.

Nœuds pour l'animation (noms exacts dans le GLB) :
  robot            racine
  corps            buste (enfant : cou, ceinture, embleme…)
  tete             PIVOT de la tête (au cou) → tourner / incliner la tête
    ecran          écran-visage (fond sombre)
    yeux_g, yeux_d yeux lumineux (cligner = scale Z Blender / Y glTF)
    bouche_ecran   bouche lumineuse, origine au centre (parler = scale Z / Y)
  bras_g, bras_d   PIVOTS des épaules → saluer, montrer
  levitation       anneau + propulseur sous le robot (flotter = position Y)
« g » / « d » = gauche / droite DU ROBOT (vu de face, son bras droit est à gauche de l'image).

Animations dans le GLB (une piste NLA = un clip glTF, 30 i/s) :
  flotter  3 s  en boucle  le robot monte/descend de 1,2 cm, la tête se balance, l'anneau respire
  cligner  4 s  en boucle  clignement des yeux à 3,4 s
  parler   1,2 s en boucle la bouche s'ouvre et se ferme
  saluer   2,5 s une fois  le bras droit se lève et fait coucou
  montrer  3 s  une fois   le bras gauche montre devant lui puis redescend
Chaque nœud n'est animé que par UN clip (flotter : robot, tete, anneau ; cligner : yeux ;
parler : bouche_ecran ; saluer : bras_d ; montrer : bras_g) → on peut les jouer tous en même temps
sans qu'ils se mélangent.
Vidéo de démonstration : option --video.

Couleurs : gris clair + bleu doux ; un seul accent : orange (antenne, emblème « 3 phases », gilet).
Textures (plastique, gilet de sécurité, « INDUCTA » dans le dos, usure) : lancer d'abord
  python atelier_robot_textures.py
Elles sont mises dans le GLB en JPEG. Dimensions et UV partagées : atelier_robot_params.py.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bmesh  # noqa: E402
from mathutils import Vector, Matrix  # noqa: E402
import atelier_commun as C  # noqa: E402
import atelier_robot_params as P  # noqa: E402
from atelier_robot_params import ECHELLE_Y, PROFIL_BAS, PROFIL_HAUT, rayon_buste  # noqa: E402

TEXTURES = C.RACINE / "05_assets_3d" / "atelier" / "textures" / "robot"
SEG = 64                  # segments des formes de révolution


# ---------------------------------------------------------------- formes propres au robot
def bm_rect_arrondi(larg, haut, rayon, ep, seg_coin=6):
    """Plaque à coins arrondis, dans le plan XZ, épaisseur ep selon Y (centrée)."""
    rayon = min(rayon, larg / 2, haut / 2)
    contour = []
    coins = [(larg / 2 - rayon, haut / 2 - rayon, 0), (-larg / 2 + rayon, haut / 2 - rayon, 90),
             (-larg / 2 + rayon, -haut / 2 + rayon, 180), (larg / 2 - rayon, -haut / 2 + rayon, 270)]
    for cx, cz, a0 in coins:
        for k in range(seg_coin + 1):
            a = math.radians(a0 + 90 * k / seg_coin)
            contour.append((cx + rayon * math.cos(a), cz + rayon * math.sin(a)))
    bm = bmesh.new()
    av = [bm.verts.new((x, -ep / 2, z)) for x, z in contour]
    ar = [bm.verts.new((x, ep / 2, z)) for x, z in contour]
    n = len(contour)
    bm.faces.new(list(reversed(av)))
    bm.faces.new(ar)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((av[i], av[j], ar[j], ar[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def bm_cadre_arrondi(larg, haut, rayon, r_tube, seg_coin=8, seg=8):
    """Cadre (tube fermé) qui suit un rectangle à coins arrondis, dans le plan XZ."""
    pts = []
    coins = [(larg / 2 - rayon, haut / 2 - rayon, 0), (-larg / 2 + rayon, haut / 2 - rayon, 90),
             (-larg / 2 + rayon, -haut / 2 + rayon, 180), (larg / 2 - rayon, -haut / 2 + rayon, 270)]
    for cx, cz, a0 in coins:
        for k in range(seg_coin + 1):
            a = math.radians(a0 + 90 * k / seg_coin)
            pts.append(Vector((cx + rayon * math.cos(a), 0, cz + rayon * math.sin(a))))
    bm = bmesh.new()
    n = len(pts)
    rings = []
    for i, p in enumerate(pts):
        t = (pts[(i + 1) % n] - pts[i - 1]).normalized()
        n1 = Vector((0, 1, 0))
        n2 = t.cross(n1).normalized()
        rings.append([bm.verts.new(p + r_tube * (math.cos(2 * math.pi * k / seg) * n1 +
                                                 math.sin(2 * math.pi * k / seg) * n2))
                      for k in range(seg)])
    for i in range(n):
        A, B = rings[i], rings[(i + 1) % n]
        for k in range(seg):
            l = (k + 1) % seg
            bm.faces.new((A[k], A[l], B[l], B[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def aplatir_y(bm, f=ECHELLE_Y):
    bmesh.ops.scale(bm, vec=Vector((1, f, 1)), verts=bm.verts)
    return bm


def bm_gilet(n_col=48, n_lig=6):
    """Gilet de sécurité : coque autour du buste, ouverte en V devant, emmanchures en U.
    Grille (colonne s, ligne t) → les bords du V sont nets ; UV : voir atelier_robot_params."""
    bm = bmesh.new()
    uvs = {}
    grille = []
    zb, zh = P.GILET_Z_BAS, P.GILET_Z_HAUT
    for li in range(n_lig + 1):
        t = li / n_lig
        z_lin = zb + t * (zh - zb)
        ta = -90 + P.demi_v(z_lin)
        tb = 270 - P.demi_v(z_lin)
        rang = []
        for ci in range(n_col + 1):
            th = ta + (tb - ta) * ci / n_col
            z = zb + t * (P.z_haut_gilet(th % 360) - zb)
            r = rayon_buste(z) + P.GILET_ECART
            a = math.radians(th)
            vert = bm.verts.new((r * math.cos(a), r * math.sin(a) * ECHELLE_Y, z))
            uvs[vert] = ((th + 90) / 360, (z - zb) / (zh - zb))
            rang.append(vert)
        grille.append(rang)
    for li in range(n_lig):
        for ci in range(n_col):
            bm.faces.new((grille[li][ci], grille[li][ci + 1], grille[li + 1][ci + 1], grille[li + 1][ci]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:                  # normales vers l'extérieur
        if f.normal.dot(f.calc_center_median().to_2d().to_3d()) < 0:
            f.normal_flip()
    C.uv_bm(bm, lambda f, v: uvs[v])
    return bm


def uv_tete(ob):
    """UV de la coque de tête : 6 cases (3 × 2) selon la normale dominante (voir params)."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.normal_update()
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        n = f.normal
        k = max(range(3), key=lambda i: abs(n[i]))
        axe = ("+" if n[k] > 0 else "-") + "XYZ"[k]
        ci, li = P.CASES_TETE[axe]
        for l in f.loops:
            a, b = P.uv_tete(axe, *l.vert.co)
            a = min(max(a, 0.002), 0.998)
            b = min(max(b, 0.002), 0.998)
            l[uv].uv = ((ci + a) / 3, (li + b) / 2)
    bm.to_mesh(ob.data)
    bm.free()


def construire():
    C.scene_vide()

    # -- matériaux : couleurs simples + 3 matériaux texturés (buste, gilet, tête)
    T = TEXTURES
    buste_m = C.materiau_texture("robot_buste", T / "buste_couleur.png", T / "buste_normale.png",
                                 rugosite=0.42)
    gilet_m = C.materiau_texture("robot_gilet", T / "gilet_couleur.png", T / "gilet_normale.png",
                                 rugosite=0.85)
    tete_m = C.materiau_texture("robot_tete", T / "tete_couleur.png", T / "tete_normale.png",
                                rugosite=0.38)
    gris = C.materiau("robot_gris_clair", C.srgb("#E8EBF0"), rugosite=0.38)
    bleu = C.materiau("robot_bleu_doux", C.srgb("#6E9FDC"), rugosite=0.42)
    fonce = C.materiau("robot_gris_fonce", C.srgb("#5D6673"), rugosite=0.5, metal=0.3)
    ecran_m = C.materiau("robot_ecran", C.srgb("#151C29"), rugosite=0.12)
    # bleu clair lumineux, pas trop fort : sinon il devient blanc et la lueur des yeux disparaît
    lum = C.materiau("robot_lumiere", C.srgb("#8FDDF7"), rugosite=0.4,
                     emission=C.srgb("#5FCDF2"), force_emission=1.25)
    accent = C.materiau("robot_accent_orange", C.srgb("#F08A2C"), rugosite=0.35,
                        emission=C.srgb("#F08A2C"), force_emission=0.15)

    reflet = C.materiau("robot_reflet", (1, 1, 1), rugosite=0.3,
                        emission=(1, 1, 1), force_emission=4.0)

    robot = C.vide("robot")

    # -- buste : haut gris + bas bleu + ceinture sombre
    bm = aplatir_y(C.bm_tour(PROFIL_HAUT, SEG))
    C.uv_cylindre(bm, P.v_buste, 0.0, ECHELLE_Y)
    corps = C.objet_bm("corps", bm, buste_m, robot)
    bm = aplatir_y(C.bm_tour(PROFIL_BAS, SEG))
    C.uv_cylindre(bm, P.v_buste, 0.0, ECHELLE_Y)
    C.objet_bm("corps_bas", bm, buste_m, corps)

    # -- gilet de sécurité (tissu orange, bandes réfléchissantes, « INDUCTA » dans le dos)
    gilet = C.objet_bm("gilet", bm_gilet(), gilet_m, corps)
    so = gilet.modifiers.new("epaisseur", 'SOLIDIFY')
    so.thickness = P.GILET_EPAISSEUR
    so.offset = 1.0
    so.use_rim = True
    C.appliquer_modifs(gilet)
    C.lissage(gilet, 60)

    bm = C.bm_tore(0.1315, 0.0065, SEG, 5)
    bmesh.ops.translate(bm, vec=(0, 0, 0.190), verts=bm.verts)
    C.objet_bm("ceinture", aplatir_y(bm), fonce, corps)
    bm = C.bm_cylindre(0.034, 0.05, 28)
    bmesh.ops.translate(bm, vec=(0, 0, 0.338), verts=bm.verts)
    C.objet_bm("cou", bm, fonce, corps)
    bm = C.bm_tore(0.040, 0.0075, 32, 6)
    bmesh.ops.translate(bm, vec=(0, 0, 0.327), verts=bm.verts)
    C.objet_bm("col", bm, bleu, corps)

    # -- emblème « 3 phases » sur la poitrine (3 arcs décalés de 120°)
    z_e = 0.238
    y_surf = -rayon_buste(z_e) * ECHELLE_Y
    bm = C.bm_cylindre(0.034, 0.012, 32, axe='Y')
    embleme = C.objet_bm("embleme", bm, bleu, corps, loc=(0, y_surf + 0.004, z_e))
    for k, centre in enumerate((90, 210, 330)):
        pts = []
        for i in range(9):
            a = math.radians(centre - 38 + 76 * i / 8)
            pts.append((0.020 * math.cos(a), -0.0075, 0.020 * math.sin(a)))
        bmk = C.bm_tube_chemin(pts, 0.0042, seg=8)
        C.objet_bm(f"embleme_phase_{k + 1}", bmk, accent, embleme)

    # -- tête (pivot au cou)
    tete = C.vide("tete", robot, loc=(0, 0, 0.345))
    HZ = 0.108                                    # centre de la coque au-dessus du pivot
    coque = C.objet_bm("tete_coque", C.bm_boite(*P.TETE_DIM), tete_m, tete, loc=(0, 0, HZ))
    C.biseau(coque, P.TETE_BISEAU, 8)
    uv_tete(coque)
    C.lissage(coque, 50)

    y_face = -0.205 / 2
    ecran = C.objet_bm("ecran", bm_rect_arrondi(0.214, 0.142, 0.045, 0.024, 7), ecran_m, tete,
                       loc=(0, y_face + 0.004, HZ - 0.004))
    C.biseau(ecran, 0.004, 2, limite_angle=60)
    C.lissage(ecran, 50)
    y_av = y_face + 0.004 - 0.012                 # face avant de l'écran
    cadre = C.objet_bm("ecran_cadre", bm_cadre_arrondi(0.219, 0.147, 0.047, 0.0042, 8, 8), bleu,
                       tete, loc=(0, y_face - 0.003, HZ - 0.004))
    C.lissage(cadre, 80)
    for nom, x in (("yeux_g", 0.048), ("yeux_d", -0.048)):
        o = C.objet_bm(nom, bm_rect_arrondi(0.030, 0.044, 0.015, 0.004, 6), lum, tete,
                       loc=(x, y_av - 0.0015, HZ + 0.012))
        C.lissage(o, 60)
        # deux reflets blancs, posés DEVANT l'œil (0,6 mm d'écart, aucun chevauchement),
        # du même côté sur les deux yeux (lumière venant d'en haut à droite)
        C.objet_bm(f"{nom}_reflet", C.bm_cylindre(0.0058, 0.0012, 16, axe='Y'), reflet, o,
                   loc=(0.0062, -0.0032, 0.0105))
        C.objet_bm(f"{nom}_reflet_petit", C.bm_cylindre(0.0026, 0.0012, 12, axe='Y'), reflet, o,
                   loc=(-0.0055, -0.0032, -0.0115))
    # bouche : petit sourire, origine au centre de la bouche
    pts = []
    for i in range(11):
        t = -1 + 2 * i / 10
        pts.append((0.026 * t, 0.0, 0.010 * (t * t - 1) + 0.005))
    bm = C.bm_tube_chemin(pts, 0.0048, seg=8)
    bmesh.ops.scale(bm, vec=(1, 0.5, 1), verts=bm.verts)
    C.objet_bm("bouche_ecran", bm, lum, tete, loc=(0, y_av - 0.0015, HZ - 0.036))

    # oreilles (disques latéraux) + antenne
    for cote, s in (("g", 1), ("d", -1)):
        o = C.objet_bm(f"oreille_{cote}", C.bm_cylindre(P.OREILLE_R, 0.026, 32, axe='X'), bleu, tete,
                       loc=(s * 0.131, 0.004, HZ))
        C.objet_bm(f"oreille_{cote}_centre", C.bm_cylindre(0.024, 0.012, 24, axe='X'), gris, o,
                   loc=(s * 0.015, 0, 0))
    ant = C.vide("antenne", tete, loc=(0.052, 0.01, HZ + 0.090))
    C.objet_bm("antenne_socle", C.bm_sphere(0.012, 14, 7, echelle=(1, 1, 0.6)), fonce, ant)
    C.objet_bm("antenne_tige", C.bm_tube_chemin([(0, 0, 0), (0.006, 0, 0.022), (0.014, 0, 0.044)],
                                                0.0042, seg=8, bouts=False), fonce, ant)
    C.objet_bm("antenne_boule", C.bm_sphere(0.0135, 20, 10), accent, ant, loc=(0.0145, 0, 0.0505))

    # -- bras courts (pivot à l'épaule)
    z_ep = 0.262
    x_ep = rayon_buste(z_ep) - 0.004
    for cote, s in (("g", 1), ("d", -1)):
        b = C.vide(f"bras_{cote}", robot, loc=(s * x_ep, 0, z_ep))
        C.objet_bm(f"epaule_{cote}", C.bm_sphere(0.031, 24, 12), bleu, b)
        o = C.objet_bm(f"avant_bras_{cote}",
                       C.bm_tube_chemin([(s * 0.008, 0, -0.012), (s * 0.022, -0.006, -0.050),
                                         (s * 0.032, -0.020, -0.083)], 0.0215, seg=16), gris, b)
        C.lissage(o, 80)
        main = C.objet_bm(f"main_{cote}", C.bm_sphere(0.031, 20, 12, echelle=(0.85, 0.72, 1.0)),
                          bleu, b, loc=(s * 0.037, -0.030, -0.104))
        C.objet_bm(f"pouce_{cote}", C.bm_sphere(0.0115, 14, 7, echelle=(1, 1, 1.35)), bleu, main,
                   loc=(-s * 0.021, -0.010, 0.008))

    # -- lévitation (propulseur + anneau lumineux)
    lev = C.vide("levitation", robot)
    C.objet_bm("propulseur", C.bm_cylindre(0.046, 0.018, 32, rayon2=0.038), fonce, lev,
               loc=(0, 0, 0.090))
    C.objet_bm("propulseur_lumiere", C.bm_cylindre(0.030, 0.004, 24), lum, lev, loc=(0, 0, 0.0795))
    C.objet_bm("anneau_levitation", C.bm_tore(0.072, 0.0055, 32, 6), lum, lev, loc=(0, 0, 0.040))

    return robot


# ---------------------------------------------------------------- animations
FPS = 30
CLIPS = {}      # nom -> nombre d'images


def cle(ob, chemin, index, cles):
    """cles = [(image, valeur), …] sur ob.<chemin>[index]."""
    prop = getattr(ob, chemin)
    repos = prop[index]
    for f, val in cles:
        prop[index] = val
        ob.keyframe_insert(data_path=chemin, index=index, frame=f)
    prop[index] = repos


def clip(nom, duree, pistes):
    """pistes = {objet: [(chemin, index, cles), …]} → une piste NLA « nom » par objet."""
    CLIPS[nom] = duree
    for ob, liste in pistes.items():
        if ob.animation_data is None:
            ob.animation_data_create()
        ob.animation_data.action = None
        for chemin, index, cles in liste:
            cle(ob, chemin, index, cles)
        act = ob.animation_data.action
        act.name = f"{nom}__{ob.name}"
        for fc in C.fcourbes(act):
            for k in fc.keyframe_points:
                k.interpolation = 'BEZIER'
                k.easing = 'AUTO'
        piste = ob.animation_data.nla_tracks.new()
        piste.name = nom
        bande = piste.strips.new(nom, 0, act)
        bande.extrapolation = 'NOTHING'
        ob.animation_data.action = None


def animations():
    import bpy
    o = bpy.data.objects
    bpy.context.scene.render.fps = FPS
    # flotter (boucle 3 s)
    clip("flotter", 90, {
        o["robot"]: [("location", 2, [(0, 0.0), (45, 0.012), (90, 0.0)])],
        o["tete"]: [("rotation_euler", 1, [(0, 0.0), (22, 0.045), (68, -0.045), (90, 0.0)]),
                    ("rotation_euler", 0, [(0, 0.0), (45, -0.03), (90, 0.0)])],
        o["anneau_levitation"]: [("scale", i, [(0, 1.0), (45, 0.82), (90, 1.0)]) for i in (0, 1)],
    })
    # cligner (boucle 4 s)
    yeux = [("scale", 2, [(0, 1.0), (100, 1.0), (103, 0.08), (106, 1.0), (120, 1.0)])]
    clip("cligner", 120, {o["yeux_g"]: yeux, o["yeux_d"]: yeux})
    # parler (boucle 1,2 s)
    clip("parler", 36, {o["bouche_ecran"]: [
        ("scale", 2, [(0, 1.0), (5, 1.8), (10, 0.55), (16, 1.6), (22, 0.45), (29, 1.7), (36, 1.0)]),
        ("scale", 0, [(0, 1.0), (5, 0.88), (10, 1.06), (16, 0.9), (22, 1.08), (29, 0.88), (36, 1.0)]),
    ]})
    # saluer (une fois, 2,5 s) : bras droit (côté −X) levé, 3 « coucou »
    clip("saluer", 75, {o["bras_d"]: [
        ("rotation_euler", 1, [(0, 0.0), (14, 2.55), (23, 2.2), (32, 2.75), (41, 2.2), (50, 2.75),
                               (58, 2.5), (75, 0.0)]),
        ("rotation_euler", 0, [(0, 0.0), (14, -0.25), (58, -0.25), (75, 0.0)]),
    ]})
    # montrer (une fois, 3 s) : bras gauche (côté +X) tendu devant, un peu vers l'extérieur
    clip("montrer", 90, {o["bras_g"]: [
        ("rotation_euler", 0, [(0, 0.0), (14, -1.45), (22, -1.32), (68, -1.38), (90, 0.0)]),
        ("rotation_euler", 1, [(0, 0.0), (14, -0.35), (68, -0.35), (90, 0.0)]),
    ]})


def video_demo():
    """Démo ~10 s : flotter + cligner en continu, parler, saluer, montrer → MP4 (rendu par Blender)."""
    import bpy
    sc = bpy.context.scene
    planning = {"flotter": (0, 4), "cligner": (0, 3), "parler": (20, 3), "saluer": (135, 1),
                "montrer": (215, 1)}
    for ob in sc.objects:
        ad = ob.animation_data
        if not ad:
            continue
        for piste in ad.nla_tracks:
            debut, rep = planning[piste.name]
            for b in piste.strips:
                b.repeat = rep
                b.frame_start_ui = debut
                b.extrapolation = 'NOTHING'
    sc.frame_start, sc.frame_end = 0, 305
    if not any(o.type == 'LIGHT' for o in sc.objects):
        C.studio(cible=(0, 0, 0.29))
    cam = C.camera("cam_video", (-0.42, -1.45, 0.50), (0, 0, 0.32), 60)
    sc.camera = cam
    r = sc.render
    r.resolution_x = r.resolution_y = 720
    try:
        sc.eevee.taa_render_samples = 16
    except AttributeError:
        pass
    try:
        r.image_settings.media_type = 'VIDEO'
    except (AttributeError, TypeError):
        pass
    r.image_settings.file_format = 'FFMPEG'
    r.ffmpeg.format = 'MPEG4'
    r.ffmpeg.codec = 'H264'
    r.ffmpeg.constant_rate_factor = 'HIGH'
    sortie = C.DOSSIER_CAPTURES / f"{C.DATE}_robot_animations.mp4"
    r.filepath = str(sortie)
    bpy.ops.render.render(animation=True)
    print("VIDEO :", sortie)


def rendus(robot):
    C.studio(cible=(0, 0, 0.29))
    ciblez = (0, 0, 0.30)
    vues = {
        "face": C.camera("cam_face", (0, -1.55, 0.36), ciblez, 60),
        "3-4": C.camera("cam_34", (-1.05, -1.12, 0.50), ciblez, 60),
        "cote": C.camera("cam_cote", (1.55, 0, 0.36), ciblez, 60),
        "dos": C.camera("cam_dos", (0.95, 1.20, 0.50), ciblez, 60),
        "yeux": C.camera("cam_yeux", (-0.15, -0.50, 0.50), (0, 0, 0.455), 60),
        "gros_plan": C.camera("cam_gros", (-0.22, -0.62, 0.52), (0, 0, 0.44), 60),
    }
    sorties = []
    for nom, cam in vues.items():
        sorties.append(C.rendre(cam, C.DOSSIER_CAPTURES / f"{C.DATE}_robot_{nom}.png"))
    return sorties


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    robot = construire()
    animations()
    total, detail = C.triangles()
    print("TRIANGLES (scène) :", total)
    for k, v in sorted(detail.items(), key=lambda kv: -kv[1]):
        print(f"   {k:24s} {v}")
    if "--rendu" in args:
        rendus(robot)
    glb = C.exporter_glb(C.DOSSIER_GLB / "robot_assistant.glb", robot, animations=True)
    print("CLIPS :", CLIPS)
    if "--video" in args:
        # l'export glTF (mode NLA) laisse la scène dans un état modifié (un œil mal rendu) :
        # on reconstruit tout avant la vidéo.
        construire()
        animations()
        video_demo()
    total_glb, _ = C.compter_glb(glb)
    print("TRIANGLES (GLB ré-importé) :", total_glb)
    print("GLB :", glb, round(glb.stat().st_size / 1024), "Ko")


main()
