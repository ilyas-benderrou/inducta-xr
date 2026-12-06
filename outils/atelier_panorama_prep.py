# -*- coding: utf-8 -*-
"""Préparation du PANORAMA 360° de l'atelier (version 2) : analyse, mesure de la pièce, textures.

  python atelier_panorama_prep.py
Entrée : ../../05_assets_3d/atelier/atelier_panorama_4096.jpg (4096 × 2048, agrandi par IA : le détail
         réel correspond à ≈ 2048 de large)
Sorties : ../../05_assets_3d/atelier/textures/panorama/atelier_panorama_v2_{2048,3072}.jpg
          ../../05_assets_3d/atelier/textures/panorama/mesures_v2.json (lu par atelier_panorama.py)
(La version 1 — image 1280 × 640, caméra à 0,95 m — reste dans mesures.json / atelier_panorama_2048.jpg.)

Mesures (faites sur l'image, voir le rapport) :
  - HORIZON à la rangée 1071 (et non 1024, le milieu) : le haut du bandeau bleu reste à la rangée
    1069-1073 sur tous les murs, qu'ils soient à 2 m ou à 5 m, alors que le bas du bandeau va de 1199 à
    1358 → le haut du bandeau est à la hauteur de la caméra et l'horizon passe là. L'image couvre donc
    +94° → −86° (4° manquent sous les pieds).
  - HAUTEUR DE LA CAMÉRA : chaque objet donne un rapport hauteur / hauteur caméra (voir OBJETS) ; avec
    une hauteur réelle supposée, on en déduit la caméra. Les objets ne sont pas d'accord entre eux
    (image d'IA) : porte 0,92 m, armoires 1,0 m, poignées 1,05 m, mais établis 1,2 m. On prend la
    médiane, 1,00 m : les établis du panorama font alors ≈ 0,75 m au lieu de 0,90 m.
  - MURS : la pièce est un rectangle (coins vus à −112°, −45°, +45°, +112°). On ajuste les 4 distances
    sur le pied du bandeau (d = h / tan(angle sous l'horizon)) mesuré colonne par colonne.
  - PLAFOND : en perspective il est plat (poutres et chemins de câbles droits) ; la « voûte » vient de
    la projection équirectangulaire. Hauteur : jonction mur / plafond mesurée sur 4 murs.
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

ATELIER = Path(__file__).resolve().parents[2] / "05_assets_3d" / "atelier"
SOURCE = ATELIER / "atelier_panorama_4096.jpg"
SORTIE = ATELIER / "textures" / "panorama"
HORIZON = 1071.0         # rangée de l'horizon (px, image 4096 × 2048)
LARGEURS = (2048, 3072)
QUALITE = 88
RACCORD = 48             # px de chaque côté de la couture pour la fondre

# objet : (rangée du haut, rangée du bas = sol, hauteur réelle supposée en m), mesurés sur des zooms
OBJETS = {
    "porte (vantail, 2,04 m)": (902, 1210, 2.04),
    "armoire bleue (1,95 m)": (924, 1228, 1.95),
    "armoire vitrée (1,95 m)": (918, 1232, 1.95),
    "armoire électrique (2,00 m)": (916, 1225, 2.00),
    "établi gauche (0,90 m)": (1158, 1385, 0.90),
    "établi droit (0,90 m)": (1172, 1440, 0.90),
}
POIGNEE = (1066, 1210, 1.05)       # poignée de porte : à ≈ l'horizon → caméra ≈ hauteur de la poignée
# jonction mur / plafond : (longitude °, rangée)
JONCTIONS = [(0, 735), (90, 748), (-90, 750), (180, 462)]


def deg_px(h):
    return 180.0 / h


def analyse(a):
    h, w, _ = a.shape
    print(f"Image : {w} x {h} (ratio {w / h:.3f}), {w / 360:.1f} px/degré "
          f"(détail réel ≈ 2048 de large → {2048 / 360:.1f} px/degré)")
    # détail réel : ce qu'on perd en réduisant puis ré-agrandissant
    im = Image.fromarray(a)
    for l in (1024, 2048, 3072):
        aller = im.resize((l, l // 2), Image.LANCZOS).resize((w, h), Image.LANCZOS)
        print(f"   réduite à {l} puis remise à {w} : écart moyen {np.abs(np.asarray(aller, np.float32) - a).mean():.2f}/255")
    print(f"Couture : {couture(a):.1f}/255 (entre 2 colonnes voisines : {np.abs(a[:, 1].astype(float) - a[:, 0]).mean():.1f})")


def couture(a):
    return float(np.abs(a[:, 0].astype(float) - a[:, -1].astype(float)).mean())


def raccorder(a):
    """Fond la couture : l'écart entre la 1re et la dernière colonne est réparti en dégradé sur RACCORD px."""
    a = a.astype(np.float32)
    d = a[:, 0] - a[:, -1]                                   # (h, 3)
    noyau = np.ones(7) / 7                                   # lissé verticalement (évite des stries)
    d = np.stack([np.convolve(np.pad(d[:, c], 3, mode="edge"), noyau, "valid") for c in range(3)], 1)
    w = np.linspace(1, 0, RACCORD, endpoint=False)[None, :, None]
    a[:, :RACCORD] -= 0.5 * d[:, None, :] * w
    a[:, -RACCORD:] += 0.5 * d[:, None, :] * w[:, ::-1]
    return np.clip(a + 0.5, 0, 255).astype(np.uint8)


def hauteur_camera(h):
    k = math.radians(deg_px(h))
    res = {}
    for nom, (haut, bas, reel) in OBJETS.items():
        tb = math.tan((bas - HORIZON) * k)
        th = math.tan((HORIZON - haut) * k)                  # négatif si le haut est sous l'horizon
        res[nom] = reel / (1 + th / tb)
    haut, bas, reel = POIGNEE
    res["poignée de porte (1,05 m)"] = reel / (1 + math.tan((HORIZON - haut) * k) / math.tan((bas - HORIZON) * k))
    for nom, v in res.items():
        print(f"   {nom:32s} → caméra à {v:.2f} m")
    hc = round(float(np.median(list(res.values()))), 2)
    print(f"Hauteur de la caméra retenue (médiane) : {hc:.2f} m")
    return hc, res


def bandeau(a):
    """(longitude, angle sous l'horizon) du pied du bandeau bleu, là où il est visible."""
    r, g, b = (a[..., i].astype(int) for i in range(3))
    m = (b - r > 22) & (b - r < 55) & (b > 80) & (b < 135) & (g > 62) & (g < 105) & (r < 95)
    h, w = m.shape
    k = deg_px(h)
    pts = []
    for x in range(0, w, 8):
        ys = np.where(m[950:1420, x])[0] + 950
        if len(ys) < 40:
            continue
        runs = np.split(ys, np.where(np.diff(ys) > 3)[0] + 1)
        run = max(runs, key=len)
        if len(run) < 40 or abs(run[0] - HORIZON) > 10:     # haut du bandeau ≈ horizon, sinon : un meuble
            continue
        pts.append(((x + 0.5) / w * 360 - 180, (run[-1] + 1.0 - HORIZON) * k))
    return pts


def distance_rect(lon, R):
    """Distance horizontale jusqu'au mur, pièce rectangle R = (porte, devant, droite, gauche) en m.
    Longitude 0 = porte (+y), 90 = droite (+x) en regardant la porte, ±180 = mur d'outils."""
    s, c = math.sin(math.radians(lon)), math.cos(math.radians(lon))
    ds = []
    if c > 1e-9:
        ds.append(R[0] / c)
    if c < -1e-9:
        ds.append(R[1] / -c)
    if s > 1e-9:
        ds.append(R[2] / s)
    if s < -1e-9:
        ds.append(R[3] / -s)
    return min(ds)


def ajuster_rectangle(pts, hc):
    """Moindres carrés sur 1/d (exact pour un mur plan), en réassignant chaque point à son mur."""
    lon = np.radians([p[0] for p in pts])
    inv = np.tan(np.radians([p[1] for p in pts])) / hc        # 1/d mesuré
    R = [5.0, 2.0, 5.0, 5.0]
    for _ in range(20):
        mur = []
        for l in lon:
            dd = [(R[0] / math.cos(l)) if math.cos(l) > 0 else 1e9, (R[1] / -math.cos(l)) if math.cos(l) < 0 else 1e9,
                  (R[2] / math.sin(l)) if math.sin(l) > 0 else 1e9, (R[3] / -math.sin(l)) if math.sin(l) < 0 else 1e9]
            mur.append(int(np.argmin(dd)))
        mur = np.array(mur)
        proj = [np.cos(lon), -np.cos(lon), np.sin(lon), -np.sin(lon)]
        for i in range(4):
            sel = mur == i
            if sel.sum() >= 5:
                # 1/d = proj / R  →  1/R = Σ(proj·inv) / Σ proj²
                R[i] = float(np.sum(proj[i][sel] ** 2) / np.sum(proj[i][sel] * inv[sel]))
        # on écarte les points à plus de 12 % du modèle (bords de meubles)
        model = np.array([1 / distance_rect(math.degrees(l), R) for l in lon])
        bon = np.abs(inv / model - 1) < 0.12
        lon, inv = lon[bon], inv[bon]
    ecart = np.abs(inv / np.array([1 / distance_rect(math.degrees(l), R) for l in lon]) - 1)
    print(f"Murs : rectangle porte {R[0]:.2f} m, outils {R[1]:.2f} m, droite {R[2]:.2f} m, gauche {R[3]:.2f} m "
          f"({len(lon)} colonnes, écart médian {np.median(ecart) * 100:.1f} %)")
    coins = [math.degrees(math.atan2(R[2], R[0])), math.degrees(math.atan2(R[2], -R[1])),
             math.degrees(math.atan2(-R[3], -R[1])), math.degrees(math.atan2(-R[3], R[0]))]
    print("   coins prévus aux longitudes", [round(c) for c in coins], "(vus dans l'image : 45, 112, -112, -45)")
    return R, coins


def hauteur_plafond(R, hc, h):
    k = math.radians(deg_px(h))
    zs = [hc + distance_rect(lon, R) * math.tan((HORIZON - row) * k) for lon, row in JONCTIONS]
    print("Plafond : jonctions mur/plafond à", [round(z, 2) for z in zs], "m")
    return round(float(np.median(zs)), 2), zs


def textures(a):
    SORTIE.mkdir(parents=True, exist_ok=True)
    im = Image.fromarray(a)
    noms = {}
    for w in LARGEURS:
        chemin = SORTIE / f"atelier_panorama_v2_{w}.jpg"
        p = im.resize((w, w // 2), Image.LANCZOS)
        p.save(chemin, quality=QUALITE, optimize=True, progressive=True)
        gpu = w * (w // 2) * 4 / 2 ** 20
        print(f"Texture : {chemin.name} {w} x {w // 2}, {chemin.stat().st_size // 1024} Ko (JPEG q{QUALITE}), "
              f"GPU {gpu:.0f} Mo ({gpu * 4 / 3:.0f} Mo avec mipmaps), couture {couture(np.asarray(p)):.1f}/255")
        noms[w] = chemin.name
    return noms


def main():
    a = np.asarray(Image.open(SOURCE).convert("RGB"))
    analyse(a)
    h = a.shape[0]
    hc, detail = hauteur_camera(h)
    R, coins = ajuster_rectangle(bandeau(a), hc)
    hp, zs = hauteur_plafond(R, hc, h)
    print(f"Hauteur du plafond retenue : {hp:.2f} m")
    a2 = raccorder(a)
    print(f"Couture après raccord : {couture(a2):.1f}/255")
    noms = textures(a2)
    json.dump(dict(horizon_px=HORIZON, hauteur_camera=hc, hauteurs_par_objet=detail, largeur_source=a.shape[1],
                   hauteur_source=h, rectangle=dict(porte=R[0], outils=R[1], droite=R[2], gauche=R[3]),
                   coins=coins, hauteur_plafond=hp, jonctions_plafond=zs, textures=noms, texture=noms[2048]),
              open(SORTIE / "mesures_v2.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
