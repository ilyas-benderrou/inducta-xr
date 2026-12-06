# -*- coding: utf-8 -*-
"""Préparation du PANORAMA 360° de l'atelier : analyse, mesure de la pièce, texture.

  python atelier_panorama_prep.py
Entrée : ../../05_assets_3d/atelier/atelier_panorama_360.jpg (équirectangulaire 2:1)
Sorties : ../../05_assets_3d/atelier/textures/panorama/atelier_panorama_2048.jpg (Lanczos ×1,6)
          ../../05_assets_3d/atelier/textures/panorama/mesures.json (lu par atelier_panorama.py)

Mesures (faites sur l'image, voir le rapport) :
  - ligne d'horizon à la rangée 310 (et non 320) : le haut du bandeau bleu reste à la rangée ≈ 310 sur
    tous les murs, quelle que soit leur distance → l'horizon passe là, et la caméra est à la hauteur du
    haut du bandeau.
  - hauteur de la caméra du panorama ≈ 0,95 m : trouvée avec la porte double (≈ 2,05 m) et l'établi
    (dessus à 0,90 m), les deux donnent 0,90-1,00 m.
  - distance des murs : pied du bandeau (rangée du bas du bleu) → d = h / tan(angle sous l'horizon).
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ATELIER = Path(__file__).resolve().parents[2] / "05_assets_3d" / "atelier"
SOURCE = ATELIER / "atelier_panorama_360.jpg"
SORTIE = ATELIER / "textures" / "panorama"
HORIZON = 310.0          # rangée de l'horizon (px)
H_CAMERA = 0.95          # m
LARGEUR_SORTIE = 2048
QUALITE = 88


def analyse(a):
    h, w, _ = a.shape
    print(f"Image : {w} x {h} (ratio {w / h:.3f}), {w / 360:.2f} px/degré")
    couture = np.abs(a[:, 0] - a[:, -1]).mean() * 255
    voisin = np.abs(a[:, 1] - a[:, 0]).mean() * 255
    print(f"Couture gauche/droite : écart moyen {couture:.1f}/255 (entre 2 colonnes voisines : {voisin:.1f})")


def mesurer_murs(a):
    """Distance du pied de mur pour chaque colonne où le bandeau bleu est visible."""
    r, g, b = a[..., 0] * 255, a[..., 1] * 255, a[..., 2] * 255
    bandeau = (b - r > 30) & (b - r < 70) & (b < 135) & (b > 85) & (g > 65) & (g < 110)
    h, w, _ = a.shape
    k = np.radians(180 / h)
    pts = []
    for x in range(0, w, 4):
        ys = np.where(bandeau[280:420, x])[0] + 280
        if len(ys) < 12:
            continue
        runs = np.split(ys, np.where(np.diff(ys) > 2)[0] + 1)
        run = max(runs, key=len)
        if len(run) < 12 or abs(run[0] - HORIZON) > 12:      # haut du bandeau ≈ horizon, sinon : un meuble
            continue
        pied = run[-1] + 1.0
        d = H_CAMERA / np.tan((pied - HORIZON) * k)
        lon = (x + 0.5) / w * 360 - 180
        pts.append((lon, float(d)))
    # on enlève les mesures isolées (bord d'un meuble) : écart > 10 % avec la médiane des voisines
    ds = np.array([p[1] for p in pts])
    garde = [i for i in range(len(pts))
             if abs(ds[i] / np.median(ds[max(0, i - 3):i + 4]) - 1) < 0.10]
    return [pts[i] for i in garde]


def courbe_distance(pts, n=360):
    """d(longitude) tous les degrés : interpolation circulaire en 1/d (exacte le long d'un mur plan)."""
    lon = np.array([p[0] for p in pts])
    inv = 1 / np.array([p[1] for p in pts])
    ordre = np.argsort(lon)
    lon, inv = lon[ordre], inv[ordre]
    lon_e = np.concatenate([lon - 360, lon, lon + 360])
    inv_e = np.concatenate([inv, inv, inv])
    grille = np.arange(n) * 360 / n - 180
    inv_g = np.interp(grille, lon_e, inv_e)
    # lissage léger (5°)
    noyau = np.ones(5) / 5
    inv_g = np.convolve(np.concatenate([inv_g[-2:], inv_g, inv_g[:2]]), noyau, "valid")
    return grille.tolist(), (1 / inv_g).tolist()


def texture(im):
    SORTIE.mkdir(parents=True, exist_ok=True)
    w = LARGEUR_SORTIE
    grand = im.resize((w, w // 2), Image.LANCZOS)
    grand = grand.filter(ImageFilter.UnsharpMask(radius=1.6, percent=45, threshold=2))
    chemin = SORTIE / f"atelier_panorama_{w}.jpg"
    grand.save(chemin, quality=QUALITE, optimize=True, progressive=True)
    print(f"Texture : {chemin.name} {w} x {w // 2}, {chemin.stat().st_size // 1024} Ko (JPEG q{QUALITE})")
    return chemin


def main():
    im = Image.open(SOURCE).convert("RGB")
    a = np.asarray(im, np.float32) / 255
    analyse(a)
    pts = mesurer_murs(a)
    lon, d = courbe_distance(pts)
    print(f"Murs : {len(pts)} colonnes mesurées, distance {min(d):.2f} à {max(d):.2f} m")
    for l0 in (-180, -135, -90, -45, 0, 45, 90, 135):
        print(f"   longitude {l0:5d}° : {d[lon.index(l0)]:.2f} m")
    tex = texture(im)
    json.dump(dict(horizon_px=HORIZON, hauteur_camera=H_CAMERA, largeur_source=im.width, hauteur_source=im.height,
                   longitudes=lon, distances=d, points=pts, texture=tex.name),
              open(SORTIE / "mesures.json", "w"), indent=1)


if __name__ == "__main__":
    main()
