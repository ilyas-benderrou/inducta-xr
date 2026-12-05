# Capot de ventilateur (groupe P14) refait pour la VR, directement dans le GLB.
#
# Pourquoi : dans prep_export.py, le capot d'origine (tôle perforée, 26 700 triangles) est décimé à ~4 500
# triangles (DECIMATE « collapse ») : les trous s'effondrent en grandes faces inclinées (« feuille froissée »).
# Ici on remplace seulement la forme du nœud P14_00 par un capot construit proprement (pièces de révolution) :
#   coque légèrement évasée (tôle 1,5 mm), 2 nervures circulaires, bord arrière roulé,
#   grille arrière (anneaux + fentes + 8 rayons-nervures + moyeu), 3 points de fixation sous les 3 vis existantes.
# On garde : le nom P14_00, son origine, ses matériaux, les vis P14_01..03, tous les autres nœuds.
#
# Lancer (Blender en arrière-plan, rien à installer) :
#   "C:\Program Files\Blender Foundation\Blender 5.1\blender.exe" -b --factory-startup -P capot_p14.py -- ENTREE.glb SORTIE.glb
import bpy, bmesh, sys, math
from mathutils import Matrix, Vector

args = sys.argv[sys.argv.index('--') + 1:]
ENTREE, SORTIE = args[0], args[1]

# --- mesures prises sur le GLB actuel (repère glTF, mètres, axe du moteur = +X) -------------------------
YC, ZC = -0.0465, -0.0366          # axe du moteur (centre des 3 vis du capot)
X0, X1 = 0.138, 0.2405             # avant de la coque (recouvre la flasque arrière) → face arrière
R0, R1 = 0.129, 0.121              # rayon extérieur à l'avant (flasque : 127,4 mm) → à l'arrière (évasement)
EP = 0.0015                        # épaisseur de la tôle
NERVURES = (0.166, 0.206)          # nervures circulaires (bossages) sur la coque
VIS = (0.0, 120.0, 240.0)          # angles des 3 vis P14_01..03 (à x = 149,8 mm, r = 125,3 mm)
XVIS = 0.1498

def r_ext(x): return R0 + (R1 - R0) * (x - X0) / (X1 - X0)

def gltf_vers_blender(p):          # glTF (Y en haut) → Blender (Z en haut)
    return Vector((p[0], -p[2], p[1]))

bm = bmesh.new()

def revolution(profil, n, mat=0):
    """profil = polygone fermé [(x, r), ...] tourné autour de l'axe du moteur (n segments)."""
    anneaux = []
    for i in range(n):
        t = 2 * math.pi * i / n
        anneaux.append([bm.verts.new(gltf_vers_blender((x, YC + r * math.cos(t), ZC + r * math.sin(t)))) for x, r in profil])
    m = len(profil)
    for i in range(n):
        a, b = anneaux[i], anneaux[(i + 1) % n]
        for j in range(m):
            k = (j + 1) % m
            f = bm.faces.new((a[j], a[k], b[k], b[j])); f.material_index = mat; f.smooth = True

def boite(centre_x, r, t_deg, lx, lr, lt, mat=0):
    """petite boîte orientée (x = axe, r = radial, t = tangentiel) centrée en (centre_x, r, angle)."""
    t = math.radians(t_deg)
    er = Vector((0, math.cos(t), math.sin(t))); et = Vector((0, -math.sin(t), math.cos(t))); ex = Vector((1, 0, 0))
    c = Vector((centre_x, YC, ZC)) + er * r
    vs = []
    for sx in (-1, 1):
        for sr in (-1, 1):
            for st in (-1, 1):
                p = c + ex * (sx * lx / 2) + er * (sr * lr / 2) + et * (st * lt / 2)
                vs.append(bm.verts.new(gltf_vers_blender(p)))
    for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        f = bm.faces.new([vs[i] for i in q]); f.material_index = mat; f.smooth = False

# 1. coque : surface extérieure (avec 2 nervures) → bord arrière roulé → couronne arrière → retour par l'intérieur
ext = [(X0, R0 + 0.0008)]                                    # petit rebord à l'avant
xs = [X0 + 0.004]
for xb in NERVURES: xs += [xb - 0.006, xb - 0.0025, xb + 0.0025, xb + 0.006]
xs += [X1 - 0.006]
for x in xs:
    bosse = any(abs(x - xb) < 0.003 for xb in NERVURES)
    ext.append((x, r_ext(x) + (0.0022 if bosse else 0)))
ext += [(X1 - 0.0025, R1 - 0.001), (X1, R1 - 0.005), (X1 + 0.001, R1 - 0.010), (X1 + 0.001, 0.108)]   # bord roulé
inte = [(X1 + 0.001 - EP, 0.108), (X1 + 0.001 - EP, R1 - 0.010), (X1 - EP, R1 - 0.006), (X1 - 0.003, R1 - EP - 0.001)]
for x, r in reversed(ext[1:len(xs) + 1]):
    inte.append((x, r_ext(x) - EP))
inte.append((X0, R0 - EP))
revolution(ext + inte, 64, mat=0)

# 2. grille arrière : anneaux pleins séparés par des fentes (l'air passe entre les anneaux)
XG = X1 + 0.001                                              # plan de la grille (affleure la couronne)
for r_out, r_in in ((0.101, 0.095), (0.088, 0.082), (0.075, 0.069), (0.062, 0.056), (0.049, 0.043)):
    revolution([(XG - EP, r_in), (XG - EP, r_out), (XG, r_out), (XG, r_in)], 56, mat=0)

# 3. moyeu central plein, avec une nervure circulaire
revolution([(XG - EP, 0.0), (XG - EP, 0.036), (XG, 0.036), (XG + 0.0006, 0.031), (XG + 0.0022, 0.029),
            (XG + 0.0022, 0.025), (XG + 0.0006, 0.023), (XG + 0.0009, 0.0)], 48, mat=0)

# 4. 8 rayons (nervures de la grille) : tiennent les anneaux, un peu en relief
for k in range(8):
    boite(XG - EP / 2 + 0.0008, (0.036 + 0.108) / 2, 22.5 + 45 * k, EP + 0.0016, 0.108 - 0.036, 0.005, mat=1)

# 5. 3 points de fixation : pattes embouties sous les 3 vis du capot (P14_01..03)
for a in VIS:
    boite(XVIS, r_ext(XVIS) + 0.0006, a, 0.024, 0.0026, 0.022, mat=1)

bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

# --- remplacement dans le GLB ---------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=ENTREE)
obj = bpy.data.objects['P14_00']
avant = sum(len(p.vertices) - 2 for p in obj.data.polygons)
me = bpy.data.meshes.new('P14_00')
bm.transform(obj.matrix_world.inverted())                    # repère monde → repère local du nœud (origine gardée)
bm.to_mesh(me); bm.free()
for m in obj.data.materials: me.materials.append(m)          # mêmes matériaux (RAL 5010 + arêtes usées)
me.set_sharp_from_angle(angle=math.radians(35))
ancien = obj.data; obj.data = me
if ancien.users == 0: bpy.data.meshes.remove(ancien)
me.name = 'P14_00'                                           # même nom de maillage qu'avant (sinon « P14_00.001 »)
apres = sum(len(p.vertices) - 2 for p in me.polygons)
print('P14_00 : %d -> %d triangles' % (avant, apres))

bpy.ops.export_scene.gltf(filepath=SORTIE, export_format='GLB', export_yup=True, export_apply=True,
    export_cameras=False, export_lights=False, export_extras=False, export_normals=True, export_texcoords=False,
    export_materials='EXPORT', export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=7,
    export_draco_position_quantization=14, export_draco_normal_quantization=10)
print('écrit :', SORTIE)
