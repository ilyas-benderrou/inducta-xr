# -*- coding: utf-8 -*-
"""Textures du robot assistant (dessinées par programme, rien de copié d'internet).

  python atelier_robot_textures.py
→ ../../05_assets_3d/atelier/textures/robot/
    buste_couleur.png  buste_normale.png   (1024 × 512)  plastique : grain, rainures, vis, poussière, rayures
    gilet_couleur.png  gilet_normale.png   (1024 × 256)  gilet de sécurité : tissu, bandes réfléchissantes,
                                                          bordures cousues, « INDUCTA » dans le dos, salissures
    tete_couleur.png   tete_normale.png    (1024 × 512)  plastique : grain, trappe arrière + « IND-01 », rayures
À lancer AVANT atelier_robot.py (qui les colle sur le modèle et les met dans le GLB en JPEG).
Les correspondances UV sont décrites dans atelier_robot_params.py.
"""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import atelier_robot_params as P

SORTIE = Path(__file__).resolve().parents[2] / "05_assets_3d" / "atelier" / "textures" / "robot"
GRAINE = 7


# ---------------------------------------------------------------- outils
def hexa(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=np.float32) / 255.0


def bruit(h, w, cellule, rng, octaves=3):
    """Bruit doux (valeurs ~[-1 ; 1]) : grilles aléatoires agrandies en bicubique."""
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        c = max(1, int(cellule / (2 ** o)))
        g = rng.random((h // c + 2, w // c + 2)).astype(np.float32)
        im = Image.fromarray((g * 255).astype(np.uint8)).resize(
            ((w // c + 2) * c, (h // c + 2) * c), Image.BICUBIC)
        out += amp * (np.asarray(im, np.float32)[:h, :w] / 127.5 - 1)
        tot += amp
        amp *= 0.5
    return out / tot


def melange(base, couleur, k):
    k = np.clip(k, 0, 1)[..., None]
    return base * (1 - k) + couleur * k


def rainure(d, largeur=0.55):
    """Profil de rainure (0 → −1) en fonction de la distance d (mm)."""
    return -np.exp(-(d / largeur) ** 2)


def normale(hauteur, force):
    gy, gx = np.gradient(hauteur.astype(np.float32))
    # image : ligne vers le bas ; glTF : vert = +v (vers le haut)
    nx, ny, nz = -gx * force, gy * force, np.ones_like(gx)
    n = np.sqrt(nx * nx + ny * ny + nz * nz)
    rgb = np.stack([nx / n, ny / n, nz / n], -1) * 0.5 + 0.5
    return Image.fromarray((rgb * 255 + 0.5).astype(np.uint8), "RGB")


def sauver(nom, couleur, hauteur, force):
    SORTIE.mkdir(parents=True, exist_ok=True)
    Image.fromarray((np.clip(couleur, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").save(
        SORTIE / f"{nom}_couleur.png")
    normale(hauteur, force).save(SORTIE / f"{nom}_normale.png")
    print("  ", nom, couleur.shape[1], "x", couleur.shape[0])


def police(taille):
    for nom in ("bahnschrift.ttf", "arialbd.ttf", "segoeuib.ttf"):
        try:
            f = ImageFont.truetype(nom, taille)
            if nom == "bahnschrift.ttf":
                try:
                    f.set_variation_by_name("Bold")
                except Exception:
                    pass
            return f
        except OSError:
            pass
    return ImageFont.load_default()


def masque_texte(texte, haut_px, larg_px):
    """Texte blanc sur noir, étiré pour remplir (larg_px × haut_px) : sert à compenser
    les texels non carrés (u et v n'ont pas la même échelle en mm)."""
    f = police(200)
    l, t, r, b = f.getbbox(texte)
    im = Image.new("L", (r - l + 20, b - t + 20), 0)
    ImageDraw.Draw(im).text((10 - l, 10 - t), texte, font=f, fill=255)
    return np.asarray(im.resize((max(1, larg_px), max(1, haut_px)), Image.LANCZOS), np.float32) / 255


def rayures(h, w, n, rng, zone=None, longueur=(4, 14), largeur=1):
    """Masque de petites rayures (lignes fines), en pixels."""
    im = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(im)
    for _ in range(n):
        if zone:
            x0 = rng.uniform(zone[0], zone[2])
            y0 = rng.uniform(zone[1], zone[3])
        else:
            x0, y0 = rng.uniform(0, w), rng.uniform(0, h)
        a = rng.uniform(-0.5, 0.5) + (math.pi if rng.random() < 0.5 else 0)
        L = rng.uniform(*longueur)
        pts = [(x0, y0)]
        for k in range(3):
            a += rng.uniform(-0.15, 0.15)
            x0 += math.cos(a) * L / 3
            y0 += math.sin(a) * L / 3
            pts.append((x0, y0))
        d.line(pts, fill=int(rng.uniform(120, 230)), width=largeur)
    return np.asarray(im, np.float32) / 255


def vis(dx, dy, R=2.2, angle=0.5):
    """Tête de vis cruciforme : (hauteur, masque) pour des distances en mm."""
    d = np.sqrt(dx * dx + dy * dy)
    dome = np.where(d < R, 0.9 * np.sqrt(np.clip(1 - (d / R) ** 2, 0, 1)), 0)
    ca, sa = math.cos(angle), math.sin(angle)
    a, b = dx * ca + dy * sa, -dx * sa + dy * ca
    croix = ((np.abs(a) < 0.32) | (np.abs(b) < 0.32)) & (d < R * 0.7)
    h = dome - croix * 1.1 - np.where((d >= R) & (d < R + 0.35), 0.5, 0)
    return h, (d < R).astype(np.float32)


# ---------------------------------------------------------------- buste
def buste():
    W, H = 1024, 512
    rng = np.random.default_rng(GRAINE)
    pyr = random.Random(GRAINE)
    col = (np.arange(W) + 0.5) / W
    row = (np.arange(H) + 0.5) / H
    u, v = np.meshgrid(col, 1 - row)
    theta = 360 * u
    zb, zc, zh = P.Z_BUSTE
    z = np.where(v < 0.5, zb + (v / 0.5) * (zc - zb), zc + ((v - 0.5) / 0.5) * (zh - zc))
    prof = P.PROFIL_BAS + P.PROFIL_HAUT[1:]
    r = np.interp(z, [p[1] for p in prof], [p[0] for p in prof])
    bas = v < 0.5

    coul = np.where(bas[..., None], hexa("#6E9FDC"), hexa("#E8EBF0"))
    grain = bruit(H, W, 2, rng, 2)
    taches = bruit(H, W, 48, rng, 3)
    haut_ = 0.07 * grain
    coul = coul * (1 + 0.018 * grain[..., None] + 0.02 * taches[..., None])

    # rainures verticales (4 panneaux) + rainure horizontale, sur le bas bleu
    for t0 in (45, 135, 225, 315):
        d = np.abs(theta - t0) * math.pi / 180 * r * 1000
        m = bas & (z > 0.103) & (z < 0.1855)
        haut_ += np.where(m, 1.6 * rainure(d), 0)
        coul = melange(coul, hexa("#4E7BB5"), np.where(m, 0.6 * np.exp(-(d / 0.5) ** 2), 0))
        for dt in (-9, 9):
            for zs in (0.110, 0.178):
                dx = (theta - (t0 + dt)) * math.pi / 180 * r * 1000
                dy = (z - zs) * 1000
                hv, mv = vis(dx, dy, angle=pyr.uniform(0, 3))
                m2 = bas & (np.abs(dx) < 4) & (np.abs(dy) < 4)
                haut_ += np.where(m2, hv, 0)
                coul = melange(coul, hexa("#A7AFB9"), np.where(m2, mv * 0.95, 0))
    d = np.abs(z - 0.1165) * 1000
    m = bas & (z > 0.103)
    haut_ += np.where(m, 1.4 * rainure(d), 0)

    # poussière en bas (près du propulseur) + rayures claires sur le ventre
    pous = np.clip((0.135 - z) / 0.04, 0, 1) * np.clip(0.55 + 0.6 * taches, 0, 1)
    coul = melange(coul, hexa("#8D877C"), 0.45 * pous * bas)
    zone = (0, H * (1 - P.v_buste(0.185)), W, H * (1 - P.v_buste(0.135)))
    ray = rayures(H, W, 40, pyr, zone, (5, 18))
    coul = melange(coul, hexa("#DCE8F7"), 0.55 * ray)
    haut_ -= 0.4 * ray
    # haut gris : quelques micro-rayures
    zone = (0, H * (1 - P.v_buste(0.33)), W, H * (1 - P.v_buste(0.20)))
    ray = rayures(H, W, 25, pyr, zone, (4, 10))
    coul = melange(coul, hexa("#B9BFC8"), 0.35 * ray)
    sauver("buste", coul, haut_, 1.6)


# ---------------------------------------------------------------- gilet de sécurité
def gilet():
    W, H = 1024, 256
    rng = np.random.default_rng(GRAINE + 1)
    pyr = random.Random(GRAINE + 1)
    ci = np.arange(W)
    ri = np.arange(H)
    C_, R_ = np.meshgrid(ci, ri)
    u = (C_ + 0.5) / W
    v = 1 - (R_ + 0.5) / H
    theta = -90 + 360 * u
    zr = v * (P.GILET_Z_HAUT - P.GILET_Z_BAS)              # hauteur au-dessus du bas du gilet
    z = P.GILET_Z_BAS + zr
    prof = P.PROFIL_BAS + P.PROFIL_HAUT[1:]
    r = np.interp(z, [p[1] for p in prof], [p[0] for p in prof]) + P.GILET_ECART
    mm_u = 2 * math.pi * r * 1000 / W                       # mm par pixel en u

    orange = hexa("#FF6A0D")
    coul = np.broadcast_to(orange, (H, W, 3)).copy()
    fibre = bruit(H, W, 1, rng, 2)
    trame = np.sin(2 * math.pi * C_ / 3.0) * np.sin(2 * math.pi * R_ / 3.0)
    haut_ = 0.35 * fibre + 0.3 * trame
    coul = coul * (1 + 0.04 * fibre[..., None] + 0.03 * trame[..., None])

    # distance (mm) aux bords : ouverture en V, bas, haut (avec emmanchures)
    dth = np.abs(((theta + 90) + 180) % 360 - 180)          # écart angulaire au milieu devant
    demi = np.vectorize(P.demi_v)(z)
    d_v = (dth - demi) * math.pi / 180 * r * 1000
    zh = np.vectorize(P.z_haut_gilet)(theta % 360)
    d_h = (zh - z) * 1000
    d_b = zr * 1000
    d_bord = np.minimum(np.minimum(d_v, d_h), d_b)
    bord = (d_bord < 4.2).astype(np.float32)
    coul = melange(coul, hexa("#D9520A"), bord)
    haut_ += 0.5 * bord
    pas = np.where(d_bord == d_v, R_, C_)                    # pointillés le long du bord
    couture = (np.abs(d_bord - 3.0) < 0.45) & (((pas // 3) % 2) == 0)
    haut_ -= 0.8 * couture
    coul = melange(coul, hexa("#8F3E08"), 0.8 * couture)

    # bandes réfléchissantes
    for (b0, b1) in P.BANDES:
        m = (zr * 1000 >= b0 * 1000) & (zr * 1000 <= b1 * 1000) & (d_bord > 4.2)
        micro = ((C_ % 2 == 0) & (R_ % 2 == 0)).astype(np.float32)
        argent = hexa("#D3D7DA") * (1 + 0.06 * micro[..., None] + 0.03 * fibre[..., None])
        coul = np.where(m[..., None], argent, coul)
        haut_ = np.where(m, 0.9 + 0.15 * micro, haut_)
        for e in (b0, b1):
            de = np.abs(zr - e) * 1000
            cb = m & (np.abs(de - 1.1) < 0.4) & (((C_ // 3) % 2) == 0)
            haut_ -= 0.7 * cb
            coul = melange(coul, hexa("#7D8388"), 0.7 * cb)

    # « INDUCTA » dans le dos (u = 0,5), imprimé bleu nuit
    z0, z1 = P.TEXTE_DOS_Z
    r_dos = P.rayon_buste((z0 + z1) / 2 + P.GILET_Z_BAS) + P.GILET_ECART
    haut_mm = (z1 - z0) * 1000
    larg_mm = haut_mm * 4.6
    larg_px = int(larg_mm / (2 * math.pi * r_dos * 1000 / W))
    haut_px = int((z1 - z0) / (P.GILET_Z_HAUT - P.GILET_Z_BAS) * H)
    mt = masque_texte(P.TEXTE_DOS, haut_px, larg_px)
    rr0 = int(H * (1 - z1 / (P.GILET_Z_HAUT - P.GILET_Z_BAS)))
    cc0 = W // 2 - larg_px // 2
    txt = np.zeros((H, W), np.float32)
    txt[rr0:rr0 + haut_px, cc0:cc0 + larg_px] = mt
    coul = melange(coul, hexa("#1D2742") * (1 + 0.05 * fibre[..., None]), 0.95 * txt)
    haut_ += 0.25 * txt

    # salissures : plus sale en bas, quelques taches, frottements sur les bandes
    sale = np.clip(0.45 + 0.8 * bruit(H, W, 40, rng, 3), 0, 1) * np.clip(1 - zr / 0.05, 0, 1)
    coul = melange(coul, hexa("#6E5C49"), 0.30 * sale)
    taches = np.clip(bruit(H, W, 14, rng, 2) - 0.45, 0, 1) * 1.6
    coul = melange(coul, hexa("#7A6450"), 0.25 * taches)
    ray = rayures(H, W, 30, pyr, None, (3, 10))
    coul = melange(coul, hexa("#9B9B96"), 0.25 * ray)
    sauver("gilet", coul, haut_, 1.2)


# ---------------------------------------------------------------- tête
def tete():
    W, H = 1024, 512
    rng = np.random.default_rng(GRAINE + 2)
    pyr = random.Random(GRAINE + 2)
    Wt, Dt, Ht = (d * 1000 for d in P.TETE_DIM)            # mm
    coul = np.broadcast_to(hexa("#E8EBF0"), (H, W, 3)).copy()
    grain = bruit(H, W, 2, rng, 2)
    taches = bruit(H, W, 40, rng, 3)
    haut_ = 0.07 * grain
    coul = coul * (1 + 0.018 * grain[..., None] + 0.02 * taches[..., None])
    cw, ch = W / 3, H / 2

    C_, R_ = np.meshgrid(np.arange(W), np.arange(H))
    for axe, (ci, li) in P.CASES_TETE.items():
        x0, x1 = int(round(ci * cw)), int(round((ci + 1) * cw))
        y1 = H - int(round(li * ch))
        y0 = H - int(round((li + 1) * ch))
        a = (C_[y0:y1, x0:x1] + 0.5 - ci * cw) / cw
        b = 1 - (R_[y0:y1, x0:x1] + 0.5 - y0) / ch
        hs = haut_[y0:y1, x0:x1]
        cs = coul[y0:y1, x0:x1]
        if axe == "+Y":   # dos : trappe arrondie, 4 vis, « IND-01 »
            px, pz = (a - 0.5) * Wt, (b - 0.5) * Ht
            hx, hz, rc = 52, 36, 10
            qx, qz = np.abs(px) - (hx - rc), np.abs(pz) - (hz - rc)
            dist = np.sqrt(np.clip(qx, 0, None) ** 2 + np.clip(qz, 0, None) ** 2) + \
                np.minimum(np.maximum(qx, qz), 0) - rc
            hs += 1.6 * rainure(np.abs(dist))
            cs[:] = melange(cs, hexa("#B9C0C9"), 0.6 * np.exp(-(dist / 0.5) ** 2))
            for sx in (-1, 1):
                for sz in (-1, 1):
                    hv, mv = vis(px - sx * (hx - 7), pz - sz * (hz - 7), angle=pyr.uniform(0, 3))
                    hs += hv
                    cs[:] = melange(cs, hexa("#A7AFB9"), 0.95 * mv)
            th_mm = 11
            lp = int(th_mm * 3.6 / Wt * cw)
            hp = int(th_mm / Ht * ch)
            mt = masque_texte(P.TEXTE_TETE, hp, lp)
            cy, cx = (y1 - y0) // 2 + int(6 / Ht * ch), (x1 - x0) // 2
            m = np.zeros(a.shape, np.float32)
            m[cy - hp // 2:cy - hp // 2 + hp, cx - lp // 2:cx - lp // 2 + lp] = mt
            cs[:] = melange(cs, hexa("#59626F"), 0.9 * m)
            hs += 0.2 * m
            ray = rayures(a.shape[0], a.shape[1], 10, pyr, None, (6, 18))
        elif axe in ("+X", "-X"):   # côtés : rainure autour de l'oreille
            py, pz = (a - 0.5) * Dt, (b - 0.5) * Ht
            sgn = 1 if axe == "+X" else -1
            d = np.abs(np.sqrt((py - sgn * 4) ** 2 + pz ** 2) - (P.OREILLE_R * 1000 + 6))
            hs += 1.4 * rainure(d)
            ray = rayures(a.shape[0], a.shape[1], 8, pyr, None, (5, 14))
        elif axe == "+Z":   # dessus : rainure autour de l'antenne
            px, py = (a - 0.5) * Wt, (b - 0.5) * Dt
            d = np.abs(np.sqrt((px - P.ANTENNE_XY[0] * 1000) ** 2 + (py - P.ANTENNE_XY[1] * 1000) ** 2) - 18)
            hs += 1.4 * rainure(d)
            ray = rayures(a.shape[0], a.shape[1], 8, pyr, None, (5, 14))
        else:
            continue
        cs[:] = melange(cs, hexa("#B4BAC3"), 0.4 * ray)
        hs -= 0.35 * ray
    sauver("tete", coul, haut_, 1.6)


if __name__ == "__main__":
    print("Textures ->", SORTIE)
    buste()
    gilet()
    tete()
