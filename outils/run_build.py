import os
import sys, json
src = open('../../moteur_eclate/moteur_eclate.py', encoding='utf-8').read()

# ---------------------------------------------------------------------------
# Variante VR (décision d'Ilyas, 2026-12-05) : même plaque que la vidéo
# (moteur de référence 1,5 kW, Δ 230 V / Y 400 V) et barrettes en ÉTOILE.
# moteur_eclate.py n'est PAS modifié : on remplace le texte en mémoire.
# La forme de la carcasse reste celle du 132M (choix assumé, noté au journal).
# ---------------------------------------------------------------------------
def rep(old, new):
    global src
    n = src.count(old)
    assert n == 1, 'variante VR : %r trouvé %d fois' % (old[:60], n)
    src = src.replace(old, new)

for old, new in [
    ('L("Type  IA 132 M4"', 'L("Type  IA 90 L4"'),
    ('L("N° 2611-0132"', 'L("N° 2611-0090"'),
    ('L("45 kg"', 'L("23 kg"'),
    ('L("4 kW", -0.0450, 0.0067, 0.0036', 'L("1,5 kW", -0.0450, 0.0067, 0.0036'),
    ('L("Δ 400 V", -0.0450', 'L("Δ 230 V", -0.0450'),
    ('L("8,2 A"', 'L("5,81 A"'),
    ('L("Y 690 V", 0.0160', 'L("Y 400 V", 0.0160'),
    ('L("4,7 A"', 'L("3,34 A"'),
    ('L("1440 tr/min"', 'L("1450 tr/min"'),
    ('L("cos φ 0,82"', 'L("cos φ 0,76"'),
    ('L("T.amb 40 °C", -0.0450, -0.0162, s)', 'L("IE3   η 85,3 %", -0.0450, -0.0162, s)'),
    ('L("Alt. 1000 m", 0.0450, -0.0162, s, \'RIGHT\')', 'L("T.amb 40 °C", 0.0450, -0.0162, s, \'RIGHT\')'),
    ('"Elle donne les valeurs nominales : 4 kW, Δ 400 V / Y 690 V, 8,2 A, 1440 tr/min, cos φ 0,82. "\n'
     '         "Sur un réseau 400 V, on couple ce moteur en TRIANGLE."',
     '"Elle donne les valeurs nominales : 1,5 kW, Δ 230 V / Y 400 V, 5,81 / 3,34 A, 1450 tr/min, cos φ 0,76. "\n'
     '         "Sur un réseau 400 V, on couple ce moteur en ÉTOILE."'),
    ('il tourne à 1440 tr/min', 'il tourne à 1450 tr/min'),
    # barrettes : TRIANGLE (3 barrettes verticales U1-W2, V1-U2, W1-V2)
    #          -> ÉTOILE (2 barrettes sur la rangée W2 U2 V2, la 2e posée sur la 1re)
    ('''    for cx in COLS:
        bar = rect_arrondi(0.010, 0.034, 0.0045, 6, XB + cx, 0.0)
        G.add(prism(bar, [cercle(0.0033, 14, XB + cx, r) for r in ROWS], zl, zl + 0.002))
    res["barrettes"] = piece("Barrettes de couplage (triangle)", G, MAT["laiton"], cb, "Barrettes en TRIANGLE",
                             "Couplage TRIANGLE (U1-W2, V1-U2, W1-V2) : obligatoire ici car le réseau fait 400 V et "
                             "la plaque indique Δ 400 V / Y 690 V.", 40, 0.0003)''',
     '''    rb = ROWS[1]                       # rangée W2 U2 V2
    for k in range(2):
        xa, xb = COLS[k], COLS[k + 1]
        bar = rect_arrondi(0.034, 0.010, 0.0045, 6, XB + (xa + xb) / 2, rb)
        z0 = zl + 0.002 * k
        G.add(prism(bar, [cercle(0.0033, 14, XB + x, rb) for x in (xa, xb)], z0, z0 + 0.002))
    res["barrettes"] = piece("Barrettes de couplage (étoile)", G, MAT["laiton"], cb, "Barrettes en ÉTOILE",
                             "Couplage ÉTOILE (W2-U2-V2 reliées) : le réseau fait 400 V et "
                             "la plaque indique Δ 230 V / Y 400 V.", 40, 0.0003)'''),
    # roulements d'un vrai moteur 1,5 kW 4 pôles 90S/L (catalogue WEG W22 IE3, produit 12928520) :
    # AV 6205 ZZ, AR 6204 ZZ (flasques métalliques). Géométrie du modèle gardée (mise à l'échelle dans prep_export).
    ('L("Roul. AV 6308-2RS"', 'L("Roul. AV 6205-ZZ"'),
    ('L("AR 6208-2RS"', 'L("AR 6204-ZZ"'),
    ('texte_maillage(ref + "-2RS  C3"', 'texte_maillage(ref + "-ZZ"'),
    ('" – joint 2RS (côté droit)", joint(1), [MAT["caoutchouc"]]', '" – flasque ZZ (côté droit)", joint(1), [MAT["acier_brut"]]'),
    ('" – joint 2RS (déposé)", joint(-1), [MAT["caoutchouc"]]', '" – flasque ZZ (déposé)", joint(-1), [MAT["acier_brut"]]'),
    ('''txt = ("Roulement à billes %s-2RS (%d x %d x %d mm, %d billes). Il guide l'arbre en rotation avec peu de "
           "frottement ; ses joints gardent la graisse à vie." % (ref, d * 1000, D * 1000, B * 1000, nb))''',
     '''txt = ("Roulement à billes %s-ZZ (deux flasques métalliques). Il guide l'arbre en rotation avec peu de "
           "frottement ; ses flasques gardent la graisse à l'intérieur." % ref)'''),
    ('palier 6308)', 'palier 6205)'), ('porte le roulement 6308. ', 'porte le roulement 6205. '),
    ('palier 6208)', 'palier 6204)'), ('porte le roulement 6208 avec', 'porte le roulement 6204 avec'),
    ('construire_roulement("6308"', 'construire_roulement("6205"'),
    ('construire_roulement("6208"', 'construire_roulement("6204"'),
]:
    rep(old, new)

cut = src.index("# ---------------------------------------------------------------------------\n# 18. SOL")
part = src[:cut]
marker = 'print("  pièces construites en %.1f s" % (time.time() - T0))\n'
snap = marker + "\nmaj()\nASSEMBLE = {o.name: tuple(o.matrix_world.translation) for o in SCENE.objects if o.type=='MESH'}\n"
part = part.replace(marker, snap)
g = {'__name__': '__main__'}
exec(compile(part, 'moteur_eclate.py', 'exec'), g)
import bpy
SC = g['SCENE']; ASM = g['ASSEMBLE']
rows = []
for o in SC.objects:
    if o.type != 'MESH' or o.name.startswith('_'): continue
    a = ASM.get(o.name)
    e = tuple(o.matrix_world.translation)
    rows.append(dict(name=o.name, coll=o.users_collection[0].name, tris=sum(len(p.vertices)-2 for p in o.data.polygons),
        nom=o.get('nom',''), info=o.get('info',''), mats=[m.name for m in o.data.materials if m],
        asm=a, exp=e))
json.dump(rows, open('objets.json','w'), ensure_ascii=False, indent=1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('moteur_B_eclate.blend'))
print("N", len(rows), "tris", sum(r['tris'] for r in rows))
