# -*- coding: utf-8 -*-
"""Dessins 2D pédagogiques INDUCTA (SVG). Coupes calculées sur le modèle 3D + schémas de cours."""
import json, math, html
S = json.load(open('sections.json'))
OUT = '../dessins/'
W, H = 1200, 800
INK = '#1d232b'; PAPER = '#fbf8f1'; BLUE = '#1f5d99'
PH = {'U': '#c0392b', 'V': '#2e8b57', 'W': '#2c5fb8'}
FONT = "DejaVu Sans, Arial, sans-serif"

def esc(t): return html.escape(t, quote=True)

def defs():
    d = ['<defs>']
    for i, (ang, gap, col) in enumerate([(45, 7, INK), (-45, 7, INK), (45, 4, INK), (-45, 11, INK), (0, 6, INK), (90, 6, INK)]):
        d.append(f'<pattern id="h{i}" patternUnits="userSpaceOnUse" width="{gap}" height="{gap}" patternTransform="rotate({ang})">'
                 f'<rect width="{gap}" height="{gap}" fill="{PAPER}"/><line x1="0" y1="0" x2="0" y2="{gap}" stroke="{col}" stroke-width="0.9"/></pattern>')
    d.append('</defs>')
    return ''.join(d)

def page(num, titre, sous_titre, corps, source, statut='PROVISOIRE — à valider par Pr. Najah'):
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">', defs(),
         f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
         f'<rect x="14" y="14" width="{W-28}" height="{H-28}" fill="none" stroke="{INK}" stroke-width="2.5"/>',
         f'<text x="40" y="66" font-size="34" font-weight="bold" fill="{INK}">{esc(num)} — {esc(titre)}</text>',
         f'<text x="40" y="100" font-size="22" fill="#55606b">{esc(sous_titre)}</text>',
         f'<line x1="14" y1="118" x2="{W-14}" y2="118" stroke="{INK}" stroke-width="1.5"/>',
         corps,
         # cartouche
         f'<rect x="14" y="{H-84}" width="{W-28}" height="70" fill="#f1ece0" stroke="{INK}" stroke-width="1.5"/>',
         f'<line x1="720" y1="{H-84}" x2="720" y2="{H-14}" stroke="{INK}" stroke-width="1"/>',
         f'<text x="30" y="{H-56}" font-size="16" fill="{INK}"><tspan font-weight="bold">INDUCTA</tspan> · Phase « Comprendre » · Moteur asynchrone triphasé à cage</text>',
         f'<text x="30" y="{H-30}" font-size="13.5" fill="#55606b">{esc(source)}</text>',
         f'<text x="736" y="{H-56}" font-size="16" fill="#b03a2e" font-weight="bold">{esc(statut)}</text>',
         f'<text x="736" y="{H-30}" font-size="13" fill="#55606b">Schéma pédagogique · non à l\'échelle · aucune cote inventée</text>',
         '</svg>']
    return '\n'.join(s)

def bounds(objs):
    xs, ys = [], []
    for o in objs:
        for L in o['loops']:
            for u, v in L: xs.append(u); ys.append(v)
    return min(xs), max(xs), min(ys), max(ys)

NCLIP = [0]
def vue_coupe(objs, box, legende, axe=None, remplir=True, styles=None, epais=1.4, zoom=1.0, fenetre=None):
    """box=(x,y,w,h). axe: 'h' (axe horizontal v=0), 'c' (centre croix)."""
    x0, y0, bw, bh = box
    u0, u1, v0, v1 = fenetre or bounds(objs)
    if axe == 'c':
        m = max(abs(u0), abs(u1), abs(v0), abs(v1)); u0, u1, v0, v1 = -m, m, -m, m
    if axe == 'h':
        m = max(abs(v0), abs(v1)); v0, v1 = -m, m
    sc = min((bw - 40) / max(u1 - u0, 1e-6), (bh - 70) / max(v1 - v0, 1e-6)) * zoom
    cx = x0 + bw / 2 - sc * (u0 + u1) / 2; cy = y0 + (bh - 40) / 2 + sc * (v0 + v1) / 2
    P = lambda u, v: (cx + sc * u, cy - sc * v)
    NCLIP[0] += 1; cid = 'cp%d' % NCLIP[0]
    out = [f'<clipPath id="{cid}"><rect x="{x0}" y="{y0}" width="{bw}" height="{bh - 34}"/></clipPath><g clip-path="url(#{cid})">']
    for i, o in enumerate(objs):
        st = (styles or {}).get(o['nom'], {})
        fill = st.get('fill', f'url(#h{i % 4})' if remplir else 'none')
        dpath, opath = [], []
        for L, cl in zip(o['loops'], o['closed']):
            pts = [P(u, v) for u, v in L]
            seg = 'M' + ' L'.join(f'{a:.1f},{b:.1f}' for a, b in pts)
            (dpath if cl else opath).append(seg + (' Z' if cl else ''))
        if dpath:
            out.append(f'<path d="{" ".join(dpath)}" fill="{fill}" fill-rule="evenodd" stroke="{st.get("stroke", INK)}" stroke-width="{st.get("w", epais)}" stroke-linejoin="round"/>')
        if opath:
            out.append(f'<path d="{" ".join(opath)}" fill="none" stroke="{st.get("stroke", INK)}" stroke-width="{st.get("w", epais)}"/>')
    if axe == 'h':
        a, b = P(u0, 0); c, _ = P(u1, 0)
        out.append(f'<line x1="{a-25:.1f}" y1="{b:.1f}" x2="{c+25:.1f}" y2="{b:.1f}" stroke="{BLUE}" stroke-width="1.2" stroke-dasharray="22 5 3 5"/>')
    if axe == 'c':
        a, b = P(0, 0); r = sc * max(u1, v1) + 22
        out.append(f'<line x1="{a-r:.1f}" y1="{b:.1f}" x2="{a+r:.1f}" y2="{b:.1f}" stroke="{BLUE}" stroke-width="1.2" stroke-dasharray="22 5 3 5"/>')
        out.append(f'<line x1="{a:.1f}" y1="{b-r:.1f}" x2="{a:.1f}" y2="{b+r:.1f}" stroke="{BLUE}" stroke-width="1.2" stroke-dasharray="22 5 3 5"/>')
    out.append('</g>')
    out.append(f'<text x="{x0 + bw/2:.0f}" y="{y0 + bh - 8:.0f}" font-size="20" text-anchor="middle" fill="{INK}" font-style="italic">{esc(legende)}</text>')
    return '\n'.join(out), P, sc

ZONE = (40, 132, 1120, 570)          # x, y, w, h utile
def deux(a, b, la, lb, axa=None, axb=None, ra=0.5, **kw):
    x, y, w, h = ZONE
    wa = w * ra
    s1, _, _ = vue_coupe(a, (x, y, wa, h), la, axa, **kw)
    s2, _, _ = vue_coupe(b, (x + wa, y, w - wa, h), lb, axb, **kw)
    return s1 + '\n' + s2 + f'\n<line x1="{x+wa:.0f}" y1="{y+10}" x2="{x+wa:.0f}" y2="{y+h-10}" stroke="#c9c1ae" stroke-width="1"/>'

SRC = 'Source : coupes calculées sur le modèle 3D INDUCTA'
def bornes_obj(objs, nom):
    return bounds([o for o in objs if o['nom'] == nom])
def grappe(objs, cote, larg):
    """fenêtre autour des points d'un bout (cote = 'g' gauche, 'd' droite, 'h' haut) sur une largeur larg (m)."""
    pts = [p for o in objs for L in o['loops'] for p in L]
    if cote == 'g': m = min(p[0] for p in pts); q = [p for p in pts if p[0] < m + larg]
    elif cote == 'd': m = max(p[0] for p in pts); q = [p for p in pts if p[0] > m - larg]
    else: q = [p for p in pts if p[1] > 0]
    u = [p[0] for p in q]; v = [p[1] for p in q]; e = 0.08 * max(max(u) - min(u), max(v) - min(v))
    return min(u) - e, max(u) + e, min(v) - e, max(v) + e
def T(x, y, t, s=20, a='middle', c=INK, b=False, it=False):
    return f'<text xml:space="preserve" x="{x}" y="{y}" font-size="{s}" text-anchor="{a}" fill="{c}"{" font-weight=\"bold\"" if b else ""}{" font-style=\"italic\"" if it else ""}>{esc(t)}</text>'
def etiq(x, y, tx, ty, txt, s=16, c='#b03a2e'):
    a = 'end' if tx < x else 'start'
    return (f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{tx:.1f}" y2="{ty:.1f}" stroke="{c}" stroke-width="1.6"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.2" fill="{c}"/>'
            f'<text x="{tx + (-6 if a == "end" else 6):.1f}" y="{ty + 5:.1f}" font-size="{s}" fill="{c}" font-weight="bold" text-anchor="{a}">{html.escape(txt)}</text>')
SRC_C = 'Source : schéma de cours (lycée technique / BTS) dessiné pour INDUCTA'
D = {}
def save(fid, svg): open(OUT + fid + '.svg', 'w', encoding='utf-8').write(svg); D[fid] = True

# --- pièces mécaniques : coupes calculées ------------------------------------
LONG, TR, DES = 'Coupe longitudinale A–A (plan de l\'axe)', 'Coupe transversale B–B', 'Vue de dessus en coupe C–C'
def p01():
    a, _, _ = vue_coupe(S['P01']['long'], (40, 132, 700, 285), 'Vue de côté (coupe A–A)')
    b, _, _ = vue_coupe(S['P01']['dessus'], (40, 417, 700, 285), 'Vue de dessus : bouts arrondis (forme A)')
    c, _, _ = vue_coupe(S['P01']['trans'], (740, 132, 420, 570), 'Section B–B')
    sep = '<line x1="740" y1="142" x2="740" y2="692" stroke="#c9c1ae"/><line x1="60" y1="417" x2="720" y2="417" stroke="#c9c1ae"/>'
    return page('01', 'Clavette', 'Clavette parallèle, bouts arrondis (forme A) — vues et section', a + b + c + sep, SRC)
save('P01', p01())
save('P02', page('02', 'Flasque avant', 'Flasque côté accouplement : logement du roulement, nervures', deux(S['P02']['long'], S['P02']['trans'], LONG, TR, 'h', 'c'), SRC))
save('P03', page('03', 'Roulement avant (6205-ZZ)', 'Roulement à une rangée de billes : bagues, billes, cage, flasques', deux(S['P03']['long'], S['P03']['trans'], LONG + ' (demi-coupe)', TR + ' (billes)', 'h', 'c'), SRC))
save('P04', page('04', 'Arbre moteur', 'Arbre épaulé, portées de roulements, rainure de clavette', deux(S['P04']['long'], S['P04']['trans'], 'Vue en coupe longitudinale', 'Section au droit de la clavette', 'h', 'c', ra=0.7), SRC))
NB = S['P06']['inclinaison']['n_barres']
save('P05', page('05', 'Circuit magnétique du rotor', 'Paquet de tôles : %d encoches FERMÉES (barres noyées, surface extérieure lisse)' % NB, deux(S['P05']['trans'], S['P05']['long'], TR + ' (%d encoches = %d barres)' % (NB, NB), LONG + ' (tôles + cage)', 'c', 'h'), SRC))
save('P08', page('08', 'Circuit magnétique du stator', 'Paquet de tôles : 36 encoches qui reçoivent le bobinage', deux(S['P08']['trans'], S['P08']['long'], TR + ' (36 encoches)', LONG, 'c', 'h'), SRC))
def p10():
    x, y, w, h = ZONE
    a, Pa, _ = vue_coupe(S['P10']['trans_pattes'], (x, y, w / 2, h), 'Coupe B–B au droit des pattes (ailettes, pattes)', 'c')
    b, Pb, _ = vue_coupe(S['P10']['long'], (x + w / 2, y, w / 2, h), LONG, 'h')
    L = S['P10']['long']; e = []
    u0, u1, v0, v1 = bornes_obj(L, 'Anneau de levage M10'); X, Y = Pb((u0 + u1) / 2, v1); e.append(etiq(X, Y, X - 60, Y + 30, 'anneau de levage'))
    u0, u1, v0, v1 = bornes_obj(L, 'Bouchons de purge (2)'); X, Y = Pb(u0, v0); e.append(etiq(X, Y, X + 70, Y + 40, 'bouchons de purge'))
    u0, u1, v0, v1 = bornes_obj(L, 'Carcasse'); X, Y = Pb((u0 + u1) / 2, v0); e.append(etiq(X, Y, X + 40, Y - 70, 'paroi (coupée)'))
    X, Y = Pb(u0 + 0.3 * (u1 - u0), v1 - 0.004); e.append(etiq(X, Y, X + 50, Y + 75, 'embase de la boîte à bornes'))
    u0, u1, v0, v1 = bounds(S['P10']['trans_pattes']); X, Y = Pa(u0 + 0.12 * (u1 - u0), v0); e.append(etiq(X, Y, X - 10, Y - 60, 'patte'))
    sep = f'<line x1="{x + w/2:.0f}" y1="{y+10}" x2="{x + w/2:.0f}" y2="{y+h-10}" stroke="#c9c1ae" stroke-width="1"/>'
    return page('10', 'Carcasse', 'Carcasse à ailettes de refroidissement, pattes de fixation (forme B3)', a + b + sep + ''.join(e), SRC)
save('P10', p10())
save('P11', page('11', 'Roulement arrière (6204-ZZ)', 'Roulement à une rangée de billes, côté ventilateur', deux(S['P11']['long'], S['P11']['trans'], LONG + ' (demi-coupe)', TR + ' (billes)', 'h', 'c'), SRC))
save('P12', page('12', 'Flasque arrière', 'Flasque côté ventilateur : logement du roulement arrière', deux(S['P12']['long'], S['P12']['trans'], LONG, TR, 'h', 'c'), SRC))
save('P13', page('13', 'Ventilateur', 'Ventilateur radial monté en bout d\'arbre, côté opposé à l\'accouplement', deux(S['P13']['trans'], S['P13']['long'], 'Vue de face en coupe (pales)', LONG, 'c', 'h'), SRC))
def p14():
    C = json.load(open('capot.json'))
    x0, x1, R, rd, t = C['x0'], C['x1'], C['R'], C['rd'], C['t']
    # coupe longitudinale : profil de la jupe (haut et bas), face arrière ajourée, vis du haut
    bx, by, bw, bh = 40, 132, 540, 570
    sc = min((bw - 120) / (x1 - x0), (bh - 110) / (2 * (R + 0.004)))
    cx = bx + 60 - sc * x0; cy = by + (bh - 40) / 2
    P = lambda u, v: (cx + sc * u, cy - sc * v)
    prof = C['profil_ext'] + C['profil_int']
    o = []
    for sg in (1, -1):
        o.append('<path d="M' + ' L'.join('%.1f,%.1f' % P(u, sg * r) for u, r in prof) + f' Z" fill="url(#h0)" stroke="{INK}" stroke-width="1.4"/>')
    xd = x1 - t / 2; ys = sorted(c[1] for c in C['trous'] if abs(c[0]) < C['trou_r'])
    o.append(f'<line x1="{P(xd, rd)[0]:.1f}" y1="{P(xd, rd)[1]:.1f}" x2="{P(xd, -rd)[0]:.1f}" y2="{P(xd, -rd)[1]:.1f}" stroke="{INK}" stroke-width="4"/>')
    for yy in ys:      # trous coupés par le plan (sur le diamètre vertical)
        a, b = P(xd, (yy + C['trou_r']) * rd); _, d = P(xd, (yy - C['trou_r']) * rd)
        o.append(f'<line x1="{a:.1f}" y1="{b:.1f}" x2="{a:.1f}" y2="{d:.1f}" stroke="{PAPER}" stroke-width="6"/>')
    for v in C['vis']:
        if abs(v['angle_deg'] - 90) < 5:
            a, b = P(v['x'] - 0.003, R + 0.004); c, d = P(v['x'] + 0.003, R - 0.008)
            o.append(f'<rect x="{a:.1f}" y="{b:.1f}" width="{c-a:.1f}" height="{d-b:.1f}" fill="#9aa3ab" stroke="{INK}" stroke-width="1.2"/>')
            o.append(etiq(c, b, c + 150, b - 4, 'vis de fixation (3 au total)'))
    a, b = P(x0 - 0.01, 0); c, _ = P(x1 + 0.01, 0)
    o.append(f'<line x1="{a:.1f}" y1="{b:.1f}" x2="{c:.1f}" y2="{b:.1f}" stroke="{BLUE}" stroke-width="1.2" stroke-dasharray="22 5 3 5"/>')
    X, Y = P(x0 + 0.0225, -R - 0.0016); o.append(etiq(X, Y, X + 40, Y + 40, 'bourrelet'))
    X, Y = P(x0 + 0.06, R); o.append(etiq(X, Y, X + 60, Y + 40, 'jupe en tôle'))
    X, Y = P(xd, -0.45 * rd); o.append(etiq(X, Y, X + 30, Y + 20, 'grille (tôle perforée)'))
    o.append(T(bx + bw / 2, by + bh - 8, 'Coupe longitudinale A–A (plan de l\'axe)', 20, it=True))
    # vue arrière : grille
    gx, gy, gw = 600, 132, 560
    k = (bh - 90) / (2 * (R + 0.006)); ox = gx + gw / 2; oy = gy + (bh - 40) / 2
    Q = lambda u, v: (ox + k * u, oy - k * v)
    g = [f'<circle cx="{ox}" cy="{oy}" r="{k*R:.1f}" fill="#e9e4d8" stroke="{INK}" stroke-width="2"/>',
         f'<circle cx="{ox}" cy="{oy}" r="{k*rd:.1f}" fill="none" stroke="{INK}" stroke-width="1"/>']
    for th in C['nervures_deg']:
        a = math.radians(th); ux, uy = math.cos(a), math.sin(a); hw = C['nervure_demi_largeur'] * rd * k
        r0, r1 = C['nervure_r'][0] * rd, C['nervure_r'][1] * rd
        (p0x, p0y), (p1x, p1y) = Q(ux * r0, uy * r0), Q(ux * r1, uy * r1)
        g.append(f'<line x1="{p0x:.1f}" y1="{p0y:.1f}" x2="{p1x:.1f}" y2="{p1y:.1f}" stroke="{INK}" stroke-width="{2*hw+2.4:.1f}" stroke-linecap="round"/>'
                 f'<line x1="{p0x:.1f}" y1="{p0y:.1f}" x2="{p1x:.1f}" y2="{p1y:.1f}" stroke="#cfd6dd" stroke-width="{2*hw:.1f}" stroke-linecap="round"/>')
    g.append(f'<circle cx="{ox}" cy="{oy}" r="{k*C["moyeu_r"]*rd:.1f}" fill="#e9e4d8" stroke="{INK}" stroke-width="1.4"/>')
    for (u, v) in C['trous']:
        X, Y = Q(u * rd, v * rd); g.append(f'<circle cx="{X:.1f}" cy="{Y:.1f}" r="{k*C["trou_r"]*rd:.1f}" fill="{PAPER}" stroke="{INK}" stroke-width="0.9"/>')
    for v in C['vis']:
        a = math.radians(v['angle_deg']); X, Y = Q(math.cos(a) * (R + 0.002), math.sin(a) * (R + 0.002))
        g.append(f'<rect x="{X-7:.1f}" y="{Y-7:.1f}" width="14" height="14" fill="#9aa3ab" stroke="{INK}" stroke-width="1.2" transform="rotate({-v["angle_deg"]:.0f} {X:.1f} {Y:.1f})"/>')
    X, Y = Q(0, C['moyeu_r'] * rd * 0.5); g.append(etiq(X, Y, X + 130, Y - 215, 'moyeu plein'))
    a = math.radians(C['nervures_deg'][1]); X, Y = Q(math.cos(a) * 0.6 * rd, math.sin(a) * 0.6 * rd); g.append(etiq(X, Y, X - 30, Y - 150, '6 nervures embouties'))
    g.append(T(gx + gw / 2, gy + bh - 8, 'Vue arrière : %d trous en anneaux concentriques' % len(C['trous']), 20, it=True))
    sep = f'<line x1="590" y1="142" x2="590" y2="692" stroke="#c9c1ae"/>'
    return page('14', 'Capot du ventilateur', 'Cloche en tôle d\'acier : jupe + grille perforée, 3 vis — protège les doigts, guide l\'air', ''.join(o) + ''.join(g) + sep,
                'Source : mêmes paramètres que le capot du modèle 3D INDUCTA (outils/capot.json)')
save('P14', p14())
def p15():
    st = {"Câble d'alimentation 4G2,5": {'fill': '#5d6670'}, 'Presse-étoupe M25': {'fill': 'url(#h2)'}}
    a, Pa, _ = vue_coupe(S['P15']['trans_pe'], (40, 132, 560, 570), 'Coupe au droit du presse-étoupe (boîte, couvercle, câble)', styles=st)
    b, Pb, _ = vue_coupe(S['P15']['cote'], (600, 132, 560, 300), 'Vue de côté : presse-étoupe + bouchon (M25)', zoom=0.78)
    c, _, _ = vue_coupe(S['P15']['dessus'], (600, 432, 560, 270), 'Vue de dessus en coupe')
    e = []
    for nom, txt, dx, dy in (('Presse-étoupe M25', 'presse-étoupe', -50, -70), ("Câble d'alimentation 4G2,5", 'câble 4G2,5', 30, 95), ('Couvercle de boîte à bornes', 'couvercle', 60, -30)):
        u0, u1, v0, v1 = bornes_obj(S['P15']['trans_pe'], nom); X, Y = Pa((u0 + u1) / 2, v1 if nom.startswith('Presse') else (v0 + v1) / 2); e.append(etiq(X, Y, X + dx, Y + dy, txt))
    for nom, txt in (('Presse-étoupe M25', 'presse-étoupe'), ('Bouchon obturateur M25', 'bouchon')):
        u0, u1, v0, v1 = bornes_obj(S['P15']['cote'], nom); X, Y = Pb((u0 + u1) / 2, v0); e.append(T(round(X), round(Y + 22), txt, 15, c='#b03a2e', b=True))
    sep = '<line x1="600" y1="142" x2="600" y2="692" stroke="#c9c1ae"/><line x1="610" y1="432" x2="1150" y2="432" stroke="#c9c1ae"/>'
    return page('15', 'Boîte à bornes', 'Boîte, joints, couvercle, presse-étoupe, bouchon et câble — protège les connexions', a + b + c + sep + ''.join(e), SRC)
save('P15', p15())

# --- schémas de cours ---------------------------------------------------------
INCL = math.radians(S['P06']['inclinaison']['deg_sur_longueur'])
def cage(cx, cy, L=360, R=95, n=14, ry=34, incl=0.0, ailettes=0):
    """Cage d'écureuil en perspective (axe horizontal). incl : rotation d'une barre entre ses deux bouts (rad)."""
    s = []
    xl, xr = cx - L / 2, cx + L / 2
    bars = []
    for k in range(n):
        a = 2 * math.pi * k / n
        bars.append(((cy - R * math.cos(a), math.sin(a)), (cy - R * math.cos(a + incl), math.sin(a + incl))))
    ligne = lambda b, st: f'<line x1="{xl+ry*b[0][1]:.1f}" y1="{b[0][0]:.1f}" x2="{xr+ry*b[1][1]:.1f}" y2="{b[1][0]:.1f}" {st}/>'
    for b in bars:   # barres arrière en pointillés
        if b[0][1] + b[1][1] < 0: s.append(ligne(b, 'stroke="#7a8590" stroke-width="5" stroke-dasharray="7 6"'))
    for sg, x in ((-1, xl), (1, xr)):
        for k in range(ailettes):   # ailettes de ventilation (côté extérieur de l'anneau)
            a = 2 * math.pi * (k + 0.5) / ailettes; yy = cy - (R + 2) * math.cos(a); zz = math.sin(a)
            if zz >= -0.2: s.append(f'<line x1="{x+ry*zz:.1f}" y1="{yy:.1f}" x2="{x+ry*zz+sg*20:.1f}" y2="{yy:.1f}" stroke="#8c7a3c" stroke-width="5"/>')
        s.append(f'<ellipse cx="{x}" cy="{cy}" rx="{ry}" ry="{R}" fill="none" stroke="#8c7a3c" stroke-width="16" opacity="0.9"/>')
        s.append(f'<ellipse cx="{x}" cy="{cy}" rx="{ry}" ry="{R}" fill="none" stroke="{INK}" stroke-width="1.4"/>')
    for b in bars:
        if b[0][1] + b[1][1] >= 0: s.append(ligne(b, 'stroke="#b9a35a" stroke-width="9"') + ligne(b, f'stroke="{INK}" stroke-width="1"'))
    return '\n'.join(s)

def p06():
    x, y, w, h = ZONE
    s, P, sc = vue_coupe(S['P06']['trans'], (x + 600, y, 520, h), 'Coupe transversale du rotor (28 barres)', 'c',
                         styles={'Barres rotoriques': {'fill': '#b9a35a'}})
    I = S['P06']['inclinaison']
    c = cage(330, 380, incl=INCL)
    c += T(330, 548, 'Barres (aluminium injecté), INCLINÉES', 20, b=True)
    c += T(330, 576, 'rotation ≈ %s° d\'un bout à l\'autre (≈ ¾ de pas d\'encoche)' % str(round(I['deg_sur_longueur'])).replace('.', ','), 17)
    c += T(330, 602, '→ moins de bruit et d\'à-coups au démarrage', 17, it=True)
    c += T(330, 628, 'reliées aux deux anneaux → « cage d\'écureuil »', 17)
    c += T(330, 205, 'Le rotor sans les tôles :', 20, it=True)
    return page('06', 'Barres rotoriques', 'Barres conductrices inclinées, logées dans les encoches du rotor', c + s, 'Source : coupe du modèle 3D INDUCTA (inclinaison mesurée) + schéma de cours')
save('P06', p06())

def p07():
    x, y, w, h = ZONE
    s, P, sc = vue_coupe(S['P07']['long'], (x + 560, y, 560, 300), 'Coupe longitudinale du rotor', 'h',
                         styles={'Anneaux de court-circuit': {'fill': '#b9a35a'}, 'Barres rotoriques': {'fill': '#d8c88f'}})
    s2, _, _ = vue_coupe(S['P07']['bout'], (x + 560, y + 300, 560, h - 300), 'Vue de bout en coupe : ailettes de l\'anneau', 'c',
                         styles={'Anneaux de court-circuit': {'fill': '#b9a35a'}}, epais=0.8)
    s += s2 + f'<line x1="{x+570}" y1="{y+300}" x2="{x+w-10}" y2="{y+300}" stroke="#c9c1ae"/>'
    c = cage(320, 360, L=330, incl=INCL, ailettes=12)
    for (mx_, my_) in ((128, 300), (512, 420)):     # masselottes d'équilibrage (repère)
        c += f'<rect x="{mx_-7}" y="{my_-7}" width="14" height="14" fill="#9aa3ab" stroke="{INK}" stroke-width="1.2"/>'
    c += etiq(512, 420, 560, 470, 'masselotte d\'équilibrage', 15) + etiq(150, 252, 215, 205, 'ailettes de ventilation', 15)
    c += f'<circle cx="155" cy="360" r="128" fill="none" stroke="#b03a2e" stroke-width="2.5" stroke-dasharray="8 5"/>'
    c += f'<circle cx="485" cy="360" r="128" fill="none" stroke="#b03a2e" stroke-width="2.5" stroke-dasharray="8 5"/>'
    c += T(320, 560, 'Anneaux de court-circuit (cerclés en rouge)', 20, b=True) + T(320, 588, 'ils ferment le circuit des barres aux deux bouts ;', 18)
    c += T(320, 614, 'leurs ailettes brassent l\'air dans le moteur', 18)
    return page('07', 'Anneaux de court-circuit', 'Ils relient toutes les barres → circuit électrique fermé', c + s, 'Source : coupe du modèle 3D INDUCTA + schéma de cours')
save('P07', p07())

def bobine(x, y, nom, col, a=0):
    s = [f'<g transform="rotate({a} {x} {y})">']
    for k in range(5):
        s.append(f'<ellipse cx="{x - 40 + 20*k}" cy="{y}" rx="12" ry="34" fill="none" stroke="{col}" stroke-width="4"/>')
    s.append(f'<line x1="{x-110}" y1="{y}" x2="{x-52}" y2="{y}" stroke="{col}" stroke-width="3"/><line x1="{x+52}" y1="{y}" x2="{x+110}" y2="{y}" stroke="{col}" stroke-width="3"/>')
    s.append('</g>')
    return ''.join(s)

def p09():
    x, y, w, h = ZONE
    st = {o['nom']: {'fill': '#e6e1d4'} for o in S['P09']['trans']}
    st['Conducteurs en encoche'] = {'fill': '#c87533', 'w': 0.6}
    st['Stator – paquet de tôles'] = {'fill': 'url(#h2)'}
    s, P, sc = vue_coupe(S['P09']['trans'], (x + 600, y, 520, h), 'Coupe : conducteurs en cuivre dans les encoches', 'c', styles=st, epais=0.8)
    c = []
    cx, cy, R = 320, 400, 150
    for i, (ph, col) in enumerate(PH.items()):
        a = -90 + 120 * i
        r = math.radians(a)
        bx, by = cx + R * math.cos(r), cy + R * math.sin(r)
        c.append(bobine(bx, by, ph, col, a + 90))
        lx, ly = cx + (R + 120) * math.cos(r), cy + (R + 120) * math.sin(r)
        c.append(T(lx, ly + 8, f'{ph}1 — {ph}2', 22, c=col, b=True))
    c.append(T(cx, cy - 6, 'Champ', 20, it=True) + T(cx, cy + 20, 'tournant', 20, it=True))
    c.append(f'<path d="M{cx+60},{cy-60} A85,85 0 0 1 {cx+60},{cy+60}" fill="none" stroke="{BLUE}" stroke-width="3" marker-end="url(#fl)"/>')
    c.append(T(cx, 668, '3 enroulements décalés de 120° alimentés en triphasé', 19, b=True))
    return page('09', 'Bobinage statorique', 'Trois enroulements (U, V, W) → champ magnétique tournant',
                '<defs><marker id="fl" markerWidth="10" markerHeight="10" refX="8" refY="5" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="' + BLUE + '"/></marker></defs>' + ''.join(c) + s,
                'Source : schéma de cours + coupe du modèle 3D INDUCTA')
save('P09', p09())

def borne(x, y, nom, r=30, fill='#e8d9a8'):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{INK}" stroke-width="2"/><circle cx="{x}" cy="{y}" r="9" fill="{INK}"/>' + T(x, y - r - 12, nom, 22, b=True)

def plaque_bornes(x0, y0, dx=150, dy=170):
    """x0,y0 = borne W2 (en haut à gauche). Ligne haute W2 U2 V2, ligne basse U1 V1 W1."""
    s = [f'<rect x="{x0-70}" y="{y0-95}" width="{2*dx+140}" height="{dy+170}" rx="14" fill="#2b2f35" opacity="0.08" stroke="{INK}" stroke-width="1.5"/>']
    haut = [('W2', 'W'), ('U2', 'U'), ('V2', 'V')]; bas = [('U1', 'U'), ('V1', 'V'), ('W1', 'W')]
    pos = {}
    for i, (n, p) in enumerate(haut): pos[n] = (x0 + i * dx, y0)
    for i, (n, p) in enumerate(bas): pos[n] = (x0 + i * dx, y0 + dy)
    return s, pos

def p16():
    x, y, w, h = ZONE
    s, P, sc = vue_coupe(S['P16']['dessus'], (x + 640, y, 480, h), 'Vue de dessus du modèle 3D : 6 goujons', None,
                         styles={'Goujons de bornes en laiton (6)': {'fill': '#c9a24a'}, 'Écrous de bornes (6)': {'fill': '#e3d39b'},
                                 'Plaque à bornes': {'fill': '#3a3f46'}, 'Vis de terre (PE)': {'fill': '#6aa84f'}})
    fond, pos = plaque_bornes(170, 260)
    c = fond
    # enroulements (sous la plaque) : U1→U2 etc. reliés en diagonale (repérage normalisé)
    for ph in 'UVW':
        (a, b), (cx2, cy2) = pos[ph + '1'], pos[ph + '2']
        c.append(f'<path d="M{a},{b} L{cx2},{cy2}" stroke="{PH[ph]}" stroke-width="5" stroke-dasharray="12 7" opacity="0.85"/>')
    for n, (a, b) in pos.items(): c.append(borne(a, b, n))
    c.append(T(320, 560, 'Pointillés : enroulement de chaque phase (U, V, W)', 18, it=True))
    c.append(T(320, 590, 'Rangée du haut décalée (W2 U2 V2) → couplage par barrettes', 18, it=True))
    return page('16', 'Plaque à bornes', 'Les 6 bornes : début (1) et fin (2) de chaque enroulement', ''.join(c) + s, 'Source : schéma de cours + coupe du modèle 3D INDUCTA')
save('P16', p16())

def p17():
    c = []
    for k, (titre, typ) in enumerate([('Couplage ÉTOILE (Y)', 'Y'), ('Couplage TRIANGLE (Δ)', 'D')]):
        ox = 110 + k * 560
        fond, pos = plaque_bornes(ox + 70, 300, dx=140, dy=160)
        c += fond
        for ph in 'UVW':
            (a, b), (cx2, cy2) = pos[ph + '1'], pos[ph + '2']
            c.append(f'<path d="M{a},{b} L{cx2},{cy2}" stroke="{PH[ph]}" stroke-width="4" stroke-dasharray="10 7" opacity="0.6"/>')
        if typ == 'Y':
            (a, b), (e, f) = pos['W2'], pos['V2']
            c.append(f'<rect x="{a-12}" y="{b-14}" width="{e-a+24}" height="28" rx="10" fill="#c9a24a" stroke="{INK}" stroke-width="2"/>')
        else:
            for t, d in (('W2', 'U1'), ('U2', 'V1'), ('V2', 'W1')):
                (a, b), (e, f) = pos[t], pos[d]
                c.append(f'<rect x="{a-13}" y="{b-10}" width="26" height="{f-b+20}" rx="10" fill="#c9a24a" stroke="{INK}" stroke-width="2"/>')
        for n, (a, b) in pos.items(): c.append(borne(a, b, n, r=26))
        for i, L in enumerate(('L1', 'L2', 'L3')):
            a, b = pos[('U1', 'V1', 'W1')[i]]
            c.append(f'<line x1="{a}" y1="{b+26}" x2="{a}" y2="{b+110}" stroke="{INK}" stroke-width="3"/>' + T(a, b + 135, L, 22, b=True))
        c.append(T(ox + 210, 200, titre, 26, b=True))
    c.append(T(600, 655, 'Barrettes en laiton (jaune). Le couplage dépend de la tension du réseau et de la plaque signalétique.', 18, it=True))
    c.append(T(600, 682, 'Exemple du modèle 3D : plaque Δ 230 V / Y 400 V → sur un réseau 400 V, couplage ÉTOILE.', 18, it=True))
    return page('17', 'Barrettes de couplage', 'Positions des barrettes pour les couplages étoile et triangle', ''.join(c), SRC_C)
save('P17', p17())

def p18():
    # mêmes textes et positions que construire_plaque() de moteur_eclate.py, variante VR (outils/run_build.py)
    k = 7000.0; cx, cy = 455, 400
    P = lambda x, y: (cx + k * x, cy - k * y)
    w, h = 0.100, 0.058
    c = [f'<rect x="{cx - k*w/2:.0f}" y="{cy - k*h/2:.0f}" width="{k*w:.0f}" height="{k*h:.0f}" rx="{k*0.003:.0f}" fill="#dfe3e6" stroke="{INK}" stroke-width="2.5"/>']
    for sx in (1, -1):
        for sy in (1, -1):
            a, b = P(sx * 0.045, sy * 0.0235); c.append(f'<circle cx="{a:.0f}" cy="{b:.0f}" r="{k*0.0016:.0f}" fill="#9aa3ab" stroke="{INK}"/>')
    X0, X1 = -0.0465, 0.0465
    tr = lambda x0, y0, x1, y1: '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.6"/>' % (*P(x0, y0), *P(x1, y1), INK)
    for yy in (0.0170, 0.0112, 0.0054, -0.0004, -0.0062, -0.0120, -0.0178): c.append(tr(X0, yy, X1, yy))
    c += [tr(X0, -0.0178, X0, 0.0170), tr(X1, -0.0178, X1, 0.0170)] + [tr(xx, -0.0004, xx, 0.0112) for xx in (-0.0190, 0.0130)]
    s_ = 0.0031
    L = [("INDUCTA", -0.040, 0.0200, 0.0062, 'L', True), ("MOTEUR ASYNCHRONE TRIPHASÉ", 0.040, 0.0225, 0.0024, 'R', True),
         ("IEC 60034-1   •   Mot. 3~", 0.040, 0.0192, 0.0024, 'R', False),
         ("Type  IA 90 L4", -0.0450, 0.0128, s_, 'L', False), ("N° 2611-0090", 0.0020, 0.0128, s_, 'L', False), ("23 kg", 0.0450, 0.0128, s_, 'R', False),
         ("1,5 kW", -0.0450, 0.0067, 0.0036, 'L', True), ("S1", -0.0165, 0.0070, s_, 'L', False), ("IP55", -0.0060, 0.0070, s_, 'L', False),
         ("Cl. F", 0.0160, 0.0070, s_, 'L', False), ("IC 411", 0.0450, 0.0070, s_, 'R', False),
         ("Δ 230 V", -0.0450, 0.0012, 0.0034, 'L', True), ("5,81 A", -0.0060, 0.0012, 0.0034, 'C', True),
         ("Y 400 V", 0.0160, 0.0012, 0.0034, 'L', True), ("3,34 A", 0.0450, 0.0012, 0.0034, 'R', True),
         ("50 Hz", -0.0450, -0.0046, s_, 'L', False), ("1450 tr/min", -0.0040, -0.0046, s_, 'C', False), ("cos φ 0,76", 0.0450, -0.0046, s_, 'R', False),
         ("Roul. AV 6205-ZZ", -0.0450, -0.0104, s_, 'L', False), ("AR 6204-ZZ", 0.0450, -0.0104, s_, 'R', False),
         ("IE3   η 85,3 %", -0.0450, -0.0162, s_, 'L', False), ("T.amb 40 °C", 0.0450, -0.0162, s_, 'R', False),
         ("Fabriqué pour INDUCTA — ENS Fès", 0.0, -0.0222, 0.0022, 'C', False)]
    for (t, x, y, sz, al, gras) in L:
        a, b = P(x, y); c.append(T(round(a, 1), round(b, 1), t, round(k * sz * (0.78 if t == 'INDUCTA' else 0.92), 1), a={'L': 'start', 'R': 'end', 'C': 'middle'}[al], b=gras))
    for yy, t in ((0.0080, '← puissance UTILE (mécanique)'), (0.0025, '← tension / courant selon le couplage'),
                  (-0.0033, '← vitesse < 1500 tr/min (glissement)'), (-0.0091, '← roulements (catalogue WEG W22 90S/L)')):
        a, b = P(0.0505, yy); c.append(T(round(a + 12), round(b), t, 15, a='start', c='#b03a2e', b=True))
    c.append(T(600, 655, 'Reproduction de la plaque gravée sur le modèle 3D INDUCTA (valeurs du catalogue WEG W22 IE3 1,5 kW 4P 90S/L ; marque fictive).', 16, it=True))
    return page('18', 'Plaque signalétique', 'Lecture des caractéristiques nominales', ''.join(c), 'Source : plaque du modèle 3D INDUCTA (pas une plaque constructeur réelle)')
save('P18', p18())

def pv():
    V = S['PV']; o = []
    a, _, _ = vue_coupe(V['tige'], (40, 132, 560, 285), 'Tige de montage + rondelle + écrou (coupe)', fenetre=grappe(V['tige'], 'd', 0.045),
                        styles={'Écrou de tige 1': {'fill': 'url(#h1)'}, 'Rondelle de tige 1': {'fill': 'url(#h2)'}})
    b, _, _ = vue_coupe(V['pied'], (600, 132, 560, 285), 'Boulon de pied + rondelle + écrou (coupe)', fenetre=grappe(V['pied'], 'g', 0.04),
                        styles={'Écrous de pied (4)': {'fill': 'url(#h1)'}, 'Rondelles de pied (4)': {'fill': 'url(#h2)'}})
    c, _, _ = vue_coupe(V['circlip'], (40, 417, 560, 285), 'Circlip d\'arbre (vue de face)', 'c', styles={'Circlip côté accouplement': {'fill': '#9aa3ab'}})
    vr = [o for o in V['vring'] if o['nom'] == 'Joint V-ring']
    d, _, _ = vue_coupe(vr, (600, 417, 560, 285), 'Joint V-ring en caoutchouc (demi-coupe)', fenetre=grappe(vr, 'h', 0),
                        styles={'Joint V-ring': {'fill': '#3a3f46'}})
    sep = '<line x1="600" y1="142" x2="600" y2="692" stroke="#c9c1ae"/><line x1="60" y1="417" x2="1140" y2="417" stroke="#c9c1ae"/>'
    return page('+', 'Fixations et étanchéité', 'Vis, écrous, rondelles, circlips, joint V-ring : ils tiennent et protègent les pièces', a + b + c + d + sep, SRC)
save('PV', pv())

def entrefer():
    x, y, w, h = ZONE
    st = {'Stator – paquet de tôles': {'fill': 'url(#h0)'}, 'Rotor – paquet de tôles': {'fill': 'url(#h1)'}, 'Barres rotoriques': {'fill': '#b9a35a'}}
    s, P, sc = vue_coupe(S['E']['trans'], (x, y, 560, h), 'Coupe transversale stator + rotor', 'c', styles=st, epais=1.0)
    cx, cy = P(0, 0); rr = 0.0676 * sc
    s += f'<circle cx="{cx:.1f}" cy="{cy - rr:.1f}" r="34" fill="none" stroke="#b03a2e" stroke-width="3"/>'
    s += f'<line x1="{cx+30:.1f}" y1="{cy-rr-18:.1f}" x2="700" y2="250" stroke="#b03a2e" stroke-width="2"/>'
    z = ['<g>', f'<circle cx="860" cy="390" r="230" fill="{PAPER}" stroke="#b03a2e" stroke-width="3"/>',
         '<clipPath id="zc"><circle cx="860" cy="390" r="228"/></clipPath><g clip-path="url(#zc)">',
         f'<rect x="600" y="140" width="520" height="210" fill="url(#h0)" stroke="{INK}" stroke-width="2"/>',
         f'<rect x="600" y="390" width="520" height="260" fill="url(#h1)" stroke="{INK}" stroke-width="2"/>',
         f'<rect x="600" y="350" width="520" height="40" fill="#dff1fb"/>', '</g>',
         T(860, 260, 'STATOR (fixe)', 24, b=True), T(860, 470, 'ROTOR (tourne)', 24, b=True),
         T(860, 378, 'ENTREFER (air)', 22, c=BLUE, b=True),
         T(860, 650, 'Modèle 3D (taille 90L) : rayon rotor 46,0 mm, alésage 46,2 mm', 17),
         T(860, 676, '→ entrefer ≈ 0,3 mm (agrandi ici pour être visible)', 17, it=True), '</g>']
    return page('E', 'Entrefer', 'Le petit espace d\'air entre le stator et le rotor', s + ''.join(z), 'Source : rayons mesurés sur le modèle 3D INDUCTA + schéma explicatif')
save('E', entrefer())
print(sorted(D))

# conversion PNG (textures pour la VR) — nécessite rsvg-convert (librsvg)
import subprocess, shutil
import os, pathlib
EDGE = [p for p in (r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
                    r'C:\Program Files\Google\Chrome\Application\chrome.exe') if os.path.exists(p)]
if shutil.which('rsvg-convert'):
    for fid in D:
        subprocess.run(['rsvg-convert', '-w', '1200', '-h', '800', OUT + fid + '.svg', '-o', OUT + fid + '.png'], check=True)
elif EDGE:   # Windows : navigateur sans fenêtre (Edge ou Chrome)
    for fid in D:
        svg = pathlib.Path(OUT + fid + '.svg').resolve().as_uri()
        subprocess.run([EDGE[0], '--headless=new', '--disable-gpu', '--hide-scrollbars', '--window-size=1200,800',
                        '--screenshot=' + os.path.abspath(OUT + fid + '.png'), svg], check=True, capture_output=True)
else:
    print('rsvg-convert absent : convertir les SVG en PNG 1200 × 800 avec un autre outil (Inkscape…)')
