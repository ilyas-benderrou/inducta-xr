import os
import bpy, bmesh, json
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=os.path.abspath('moteur_B_monte_hd.blend'))
G = json.load(open('groupes.json'))['G']

def bbox(names):
    mn = Vector((1e9,)*3); mx = Vector((-1e9,)*3)
    for n in names:
        o = bpy.data.objects[n]
        for v in o.data.vertices:
            w = o.matrix_world @ v.co
            for i in range(3): mn[i] = min(mn[i], w[i]); mx[i] = max(mx[i], w[i])
    return mn, mx

def section(name, co, no):
    o = bpy.data.objects[name]
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    res = bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-7, plane_co=co, plane_no=no)
    cut = [e for e in res['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
    adj = {}
    for e in cut:
        a, b = e.verts
        adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
    used = set(); loops = []
    def key(a, b): return (min(a.index, b.index), max(a.index, b.index))
    bm.verts.index_update()
    for e in cut:
        a, b = e.verts
        if key(a, b) in used: continue
        used.add(key(a, b)); chain = [a, b]
        # avancer
        while True:
            last = chain[-1]; nxt = None
            for c in adj.get(last, []):
                if key(last, c) not in used: nxt = c; break
            if nxt is None: break
            used.add(key(last, nxt)); chain.append(nxt)
            if nxt is chain[0]: break
        closed = chain[-1] is chain[0]
        if not closed:   # reculer
            while True:
                first = chain[0]; nxt = None
                for c in adj.get(first, []):
                    if key(first, c) not in used: nxt = c; break
                if nxt is None: break
                used.add(key(first, nxt)); chain.insert(0, nxt)
        loops.append(([tuple(v.co) for v in chain], chain[-1] is chain[0]))
    bm.free()
    return loops

PROJ = {'long': (lambda p: (p[0], p[2])), 'trans': (lambda p: (p[1], p[2])), 'dessus': (lambda p: (p[0], -p[1]))}
NORM = {'long': (0, 1, 0), 'trans': (1, 0, 0), 'dessus': (0, 0, 1)}

def vue(names, kind, at=None):
    mn, mx = bbox(names)
    c = (mn + mx) / 2
    if kind == 'long': co = Vector((c.x, 0.0, 0.0)) if at is None else Vector((0, at, 0))
    elif kind == 'trans': co = Vector((c.x if at is None else at, 0, 0))
    else: co = Vector((0, 0, c.z if at is None else at))
    out = []
    for n in names:
        L = section(n, co, Vector(NORM[kind]))
        if not L: continue
        out.append({'nom': n, 'loops': [[[round(x, 6) for x in PROJ[kind](p)] for p in pts] for pts, cl in L],
                    'closed': [cl for pts, cl in L]})
    return out

S = {}
def add(gid, views): S[gid] = views
g = G
add('P01', {'long': vue(g['P01'], 'long'), 'trans': vue(g['P01'], 'trans')})
add('P02', {'long': vue(g['P02'], 'long'), 'trans': vue(g['P02'], 'trans')})
add('P03', {'long': vue(g['P03'], 'long'), 'trans': vue(g['P03'], 'trans')})
cmn, cmx = bbox(g['P01'])
add('P04', {'long': vue(g['P04'], 'long'), 'trans': vue(g['P04'] + g['P01'], 'trans', at=(cmn.x + cmx.x) / 2)})
add('P05', {'trans': vue(g['P05'] + g['P06'], 'trans', at=0.0), 'long': vue(g['P05'] + g['P06'] + g['P07'], 'long')})
add('P06', {'trans': vue(g['P05'] + g['P06'], 'trans', at=0.0)})
add('P07', {'long': vue(g['P05'] + g['P06'] + g['P07'], 'long')})
smn, smx = bbox(g['P08'])
add('P08', {'trans': vue(g['P08'], 'trans'), 'long': vue(g['P08'], 'long')})
add('P09', {'trans': vue(g['P08'] + g['P09'][:5], 'trans', at=(smn.x + smx.x) / 2)})
add('P10', {'trans': vue(g['P10'], 'trans'), 'long': vue(g['P10'], 'long')})
add('P11', {'long': vue(g['P11'], 'long'), 'trans': vue(g['P11'], 'trans')})
add('P12', {'long': vue(g['P12'], 'long'), 'trans': vue(g['P12'], 'trans')})
vmn, vmx = bbox(['Ventilateur'])
add('P13', {'trans': vue(['Ventilateur'], 'trans', at=vmn.x + 0.35 * (vmx.x - vmn.x)), 'long': vue(['Ventilateur'], 'long')})
kmn, kmx = bbox(['Capot de ventilateur'])
add('P14', {'long': vue(['Capot de ventilateur'], 'long'), 'trans': vue(['Capot de ventilateur'], 'trans', at=kmx.x - 0.0012)})
bmn, bmx = bbox(['Boîte à bornes'])
add('P15', {'trans': vue(['Boîte à bornes', 'Couvercle de boîte à bornes', "Joint d'embase", 'Joint de couvercle'], 'trans'),
            'dessus': vue(['Boîte à bornes'], 'dessus', at=bmn.z + 0.5 * (bmx.z - bmn.z))})
pmn, pmx = bbox(['Plaque à bornes'])
add('P16', {'dessus': vue(['Plaque à bornes', 'Goujons de bornes en laiton (6)'], 'dessus', at=pmn.z + 0.5 * (pmx.z - pmn.z))})
# --- compléments (2026-12-05) : dessins alignés sur le modèle 3D -------------------
import math
def centres(objs):
    out = []
    for o in objs:
        for L in o['loops']:
            n = len(L); out.append((sum(p[0] for p in L) / n, sum(p[1] for p in L) / n))
    return out
# P01 : vue de dessus de la clavette (bouts arrondis, forme A)
S['P01']['dessus'] = vue(g['P01'], 'dessus')
# P06 : inclinaison des barres (angle des centres de barres à 2 abscisses)
bmn2, bmx2 = bbox(g['P06'])
xa, xb = bmn2.x + 0.25 * (bmx2.x - bmn2.x), bmn2.x + 0.75 * (bmx2.x - bmn2.x)
ca = [math.atan2(v, u) for u, v in centres(vue(g['P06'], 'trans', at=xa))]
cb = [math.atan2(v, u) for u, v in centres(vue(g['P06'], 'trans', at=xb))]
dif = []
for a1 in ca:
    d = min(((b1 - a1 + math.pi) % (2 * math.pi) - math.pi for b1 in cb), key=abs); dif.append(d)
dpm = sum(dif) / len(dif) / (xb - xa)              # rad / m
Lb = bmx2.x - bmn2.x
S['P06']['inclinaison'] = {'n_barres': len(ca), 'deg_sur_longueur': round(math.degrees(dpm * Lb), 2),
                            'pas_encoche_deg': round(360 / len(ca), 2), 'longueur_m': round(Lb, 4)}
S['P06']['long'] = vue(g['P05'] + g['P06'], 'long')
# P07 : vue de bout (ailettes + masselottes) : coupe au travers des ailettes de l'anneau côté +x
amn, amx = bbox(g['P07'])
best = None
for d in (0.002, 0.003, 0.004, 0.005, 0.006, 0.008, 0.010, 0.012):
    v_ = vue(g['P07'], 'trans', at=amx.x - d)
    n = sum(len(o['loops']) for o in v_)
    if best is None or n > best[0]: best = (n, d, v_)
S['P07']['bout'] = best[2]; S['P07']['bout_d'] = best[1]
# P10 : coupe B-B au droit des pattes
co = bpy.data.objects['Carcasse']; ws = [co.matrix_world @ v.co for v in co.data.vertices]
zmin = min(w.z for w in ws); xs = sorted(w.x for w in ws if w.z < zmin + 0.004)
xp = (xs[0] + xs[len(xs) // 4]) / 2 if xs else None
S['P10']['trans_pattes'] = vue(g['P10'], 'trans', at=xs[0] + 0.02) if xs else S['P10']['trans']
S['P10']['pattes_x'] = [round(xs[0], 4), round(xs[-1], 4)] if xs else None
# P15 : presse-étoupe, bouchon, câble
pe = [n for n in g['P15'] if n.startswith('Presse')][0]; bo = [n for n in g['P15'] if n.startswith('Bouchon')][0]
pmn2, pmx2 = bbox([pe]); omn, omx = bbox([bo])
boite = ['Boîte à bornes', 'Couvercle de boîte à bornes', "Joint d'embase", 'Joint de couvercle']
cab = [n for n in g['P15'] if n.startswith(('Presse', 'Garniture', 'Câble'))]
S['P15']['trans_pe'] = vue(boite + cab, 'trans', at=(pmn2.x + pmx2.x) / 2)
bxm, bxM = bbox(['Boîte à bornes'])
# face latérale où sortent presse-étoupe et bouchon : plan perpendiculaire à leur axe, juste devant la paroi
ext = {'x': (pmx2.x - pmn2.x), 'y': (pmx2.y - pmn2.y), 'z': (pmx2.z - pmn2.z)}
S['P15']['cote'] = vue(boite, 'long', at=bxm.y + 0.005) + vue([pe, bo] + [n for n in g['P15'] if n.startswith('Garniture')], 'long', at=bxm.y - 0.004)
S['P15']['pe_bbox'] = [list(pmn2), list(pmx2)]; S['P15']['bouchon_bbox'] = [list(omn), list(omx)]; S['P15']['boite_bbox'] = [list(bxm), list(bxM)]
# P16 : plaque (mi-épaisseur) + goujons / écrous coupés au-dessus de la plaque
S['P16']['dessus'] = vue(['Plaque à bornes'], 'dessus', at=pmn.z + 0.5 * (pmx.z - pmn.z)) + \
    vue(['Goujons de bornes en laiton (6)', 'Écrous de bornes (6)', 'Vis de terre (PE)'], 'dessus', at=pmx.z + 0.004)
# PV : fixations (tige + rondelle + écrou ; boulon de pied ; circlip ; V-ring + rondelle ondulée)
tmn, tmx = bbox(['Tige de montage 1'])
S['PV'] = {'tige': vue(['Tige de montage 1', 'Rondelle de tige 1', 'Écrou de tige 1'], 'long', at=(tmn.y + tmx.y) / 2),
           'tige_axe_z': (tmn.z + tmx.z) / 2}
fmn, fmx = bbox(['Boulons de pied (4)'])
bp = bpy.data.objects['Boulons de pied (4)']; wb = [bp.matrix_world @ v.co for v in bp.data.vertices]
xb0 = min(w.x for w in wb); xsb = [w.x for w in wb if w.x < xb0 + 0.03]
S['PV']['pied'] = vue(['Boulons de pied (4)', 'Rondelles de pied (4)', 'Écrous de pied (4)'], 'trans', at=sum(xsb) / len(xsb))
cmn2, cmx2 = bbox(['Circlip côté accouplement'])
S['PV']['circlip'] = vue(['Circlip côté accouplement'], 'trans', at=(cmn2.x + cmx2.x) / 2)
S['PV']['vring'] = vue(['Joint V-ring', 'Rondelle ondulée', 'Circlip côté ventilateur'], 'long')
add('E', {'trans': vue(g['P05'] + g['P08'], 'trans', at=(smn.x + smx.x) / 2)})
json.dump(S, open('sections.json', 'w'))
for k, v in S.items():
    print(k, {vk: (len(vv), sum(len(o['loops']) for o in vv)) for vk, vv in v.items() if isinstance(vv, list) and vv and isinstance(vv[0], dict)})
