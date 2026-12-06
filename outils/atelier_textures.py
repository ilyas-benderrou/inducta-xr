# -*- coding: utf-8 -*-
"""Textures de l'atelier (dessinées par programme, rien de copié d'internet).

  python atelier_textures.py
→ ../../05_assets_3d/atelier/textures/
    etabli/plateau_couleur.png, plateau_normale.png   (2048 × 1024)  plateau en lamellé-collé de hêtre :
                                                                     lames, fil du bois, joints, rayures,
                                                                     taches d'huile, chocs
    outils/multimetre_face.png                        (512 × 1024)   face du multimètre : écran « 230.4 V~ »,
                                                                     graduations du sélecteur, douilles
À lancer AVANT atelier_etabli.py et atelier_outils.py.
"""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from atelier_robot_textures import bruit, hexa, melange, normale, rayures

SORTIE = Path(__file__).resolve().parents[2] / "05_assets_3d" / "atelier" / "textures"


def sauver(dossier, nom, couleur, hauteur=None, force=1.0):
    d = SORTIE / dossier
    d.mkdir(parents=True, exist_ok=True)
    Image.fromarray((np.clip(couleur, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB").save(d / f"{nom}_couleur.png")
    if hauteur is not None:
        normale(hauteur, force).save(d / f"{nom}_normale.png")
    print("  ", dossier, nom, couleur.shape[1], "x", couleur.shape[0])


def bruit_etire(h, w, cx, cy, rng):
    """Bruit allongé (fil du bois) : cellules cx × cy pixels."""
    g = rng.random((h // cy + 3, w // cx + 3)).astype(np.float32)
    im = Image.fromarray((g * 255).astype(np.uint8)).resize(((w // cx + 3) * cx, (h // cy + 3) * cy),
                                                            Image.BICUBIC)
    return np.asarray(im, np.float32)[:h, :w] / 127.5 - 1


# ---------------------------------------------------------------- plateau d'établi
TEINTE_PLATEAU = hexa("#A88A6C")     # bois moyen des établis du panorama (mesuré : #B9977A au jour, #9B8A77 à l'ombre)


def plateau(L_mm=1500, P_mm=750):
    W, H = 2048, 1024
    rng = np.random.default_rng(11)
    pyr = random.Random(11)
    mm_x, mm_y = L_mm / W, P_mm / H
    tons = [hexa(t) for t in ("#C9965F", "#D2A36E", "#BE8957", "#CC9C66", "#C38F5B", "#D6AA78")]
    coul = np.zeros((H, W, 3), np.float32)
    haut_ = np.zeros((H, W), np.float32)
    fil = 0.6 * bruit_etire(H, W, 96, 2, rng) + 0.4 * bruit_etire(H, W, 24, 1, rng)
    veines = np.sin((np.arange(H)[:, None] * 0.9 + 6 * bruit_etire(H, W, 160, 6, rng)) * 1.7)
    y = 0
    while y < H:
        larg = int(rng.uniform(36, 50) / mm_y)
        y1 = min(H, y + larg)
        ton = tons[pyr.randrange(len(tons))] * rng.uniform(0.95, 1.04)
        coul[y:y1] = ton
        # aboutages : joints transversaux dans la lame
        for _ in range(pyr.choice((0, 1, 1, 2))):
            x = pyr.randrange(80, W - 80)
            coul[y:y1, x:x + 2] *= 0.7
            haut_[y:y1, x:x + 2] -= 1.0
            coul[y:y1, x + 2:] = coul[y:y1, x + 2:] * 0 + tons[pyr.randrange(len(tons))] * rng.uniform(0.95, 1.04)
        # joint de collage entre lames
        coul[y1 - 1:y1 + 1] *= 0.72
        haut_[y1 - 1:y1 + 1] -= 0.8
        y = y1
    coul *= (1 + 0.10 * fil[..., None] + 0.05 * veines[..., None])
    haut_ += 0.35 * fil + 0.15 * veines

    # usure : rayures claires et sombres, surtout au centre (là où on pose le moteur)
    zone = (W * 0.2, H * 0.15, W * 0.8, H * 0.85)
    ray = rayures(H, W, 120, pyr, zone, (15, 70), largeur=1)
    coul = melange(coul, hexa("#E3C49C"), 0.45 * ray)
    haut_ -= 0.6 * ray
    ray2 = rayures(H, W, 60, pyr, None, (10, 50), largeur=1)
    coul = melange(coul, hexa("#6E4A2C"), 0.35 * ray2)
    haut_ -= 0.4 * ray2
    # taches d'huile / de graisse
    tache = np.clip(bruit(H, W, 90, rng, 3) - 0.52, 0, 1) * 2.5
    coul = melange(coul, hexa("#5A3D22"), 0.30 * np.clip(tache, 0, 1))
    # chocs (petits creux sombres)
    yy, xx = np.mgrid[0:H, 0:W]
    for _ in range(25):
        cx, cy, r = pyr.uniform(0, W), pyr.uniform(0, H), pyr.uniform(2, 6)
        m = np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (r * r)))
        haut_ -= 1.2 * m
        coul = melange(coul, hexa("#7A5434"), 0.5 * m)
    # bords plus foncés (vernis usé, saleté)
    bord = np.minimum(np.minimum(xx, W - 1 - xx), np.minimum(yy, H - 1 - yy)).astype(np.float32)
    coul = melange(coul, hexa("#7B5838"), 0.25 * np.exp(-bord / 18))
    # teinte moyenne ramenée à celle des établis du panorama : le hêtre clair (#C7976A) paraissait blanc
    coul *= TEINTE_PLATEAU / coul.reshape(-1, 3).mean(0)
    sauver("etabli", "plateau", coul, haut_, 1.4)
    # carte de normales à demi-résolution : moitié moins de mémoire dans le casque
    fn = SORTIE / "etabli" / "plateau_normale.png"
    Image.open(fn).resize((W // 2, H // 2), Image.LANCZOS).save(fn)


# ---------------------------------------------------------------- face du multimètre
def police(taille, gras=True):
    noms = ("bahnschrift.ttf", "arialbd.ttf") if gras else ("bahnschrift.ttf", "arial.ttf")
    for nom in noms:
        try:
            f = ImageFont.truetype(nom, taille)
            if nom == "bahnschrift.ttf":
                try:
                    f.set_variation_by_name("Bold" if gras else "Regular")
                except Exception:
                    pass
            return f
        except OSError:
            pass
    return ImageFont.load_default()


def multimetre():
    W, H = 512, 1024           # face 80 × 160 mm
    im = Image.new("RGB", (W, H), "#4E5560")
    d = ImageDraw.Draw(im)
    # cadre de la face
    d.rounded_rectangle((10, 10, W - 10, H - 10), 40, outline="#3A4048", width=6)
    # marque (fictive) + modèle
    d.text((W / 2, 52), "INDUCTA  MX-1", font=police(34), fill="#F08A2C", anchor="mm")
    # écran LCD
    d.rounded_rectangle((44, 90, W - 44, 330), 18, fill="#2C3138")
    d.rounded_rectangle((60, 106, W - 60, 314), 10, fill="#A8B79F")
    d.text((W - 80, 215), "230.4", font=police(112), fill="#1F2620", anchor="rm")
    d.text((W - 92, 290), "V~", font=police(44), fill="#1F2620", anchor="rm")
    d.text((80, 128), "AC", font=police(30), fill="#1F2620", anchor="lm")
    d.text((132, 128), "AUTO", font=police(24, False), fill="#2F3A30", anchor="lm")
    # sélecteur rotatif : graduations autour du bouton (le bouton est en 3D)
    cx, cy, R = W / 2, 600, 150
    reperes = [("OFF", 90), ("V~", 135), ("V=", 180), ("mV", 225), ("Ω", 270), ("•)))", 315),
               ("mA", 0), ("A", 45)]
    d.ellipse((cx - R - 28, cy - R - 28, cx + R + 28, cy + R + 28), fill="#434952")
    for txt, a in reperes:
        ar = math.radians(a)
        x, y = cx + (R + 52) * math.cos(ar), cy - (R + 52) * math.sin(ar)
        x2, y2 = cx + (R + 6) * math.cos(ar), cy - (R + 6) * math.sin(ar)
        x3, y3 = cx + (R + 24) * math.cos(ar), cy - (R + 24) * math.sin(ar)
        d.line((x2, y2, x3, y3), fill="#E9ECEF", width=5)
        coul = "#F08A2C" if txt == "OFF" else "#E9ECEF"
        try:
            d.text((x, y), txt, font=police(32), fill=coul, anchor="mm")
        except Exception:
            d.text((x, y), "V-", font=police(32), fill=coul, anchor="mm")
    # douilles (les trous sont en 3D, ici les étiquettes + anneaux de couleur)
    for x, lab, c in ((110, "10A", "#C8312B"), (256, "COM", "#1C1C1C"), (402, "VΩ", "#C8312B")):
        d.ellipse((x - 46, 880 - 46, x + 46, 880 + 46), fill=c)
        d.text((x, 958), lab, font=police(30), fill="#E9ECEF", anchor="mm")
    d.text((W / 2, 990), "CAT III 600 V", font=police(22, False), fill="#C9CED4", anchor="mm")
    # salissures légères
    a = np.asarray(im, np.float32) / 255
    rng = np.random.default_rng(5)
    a = a * (1 + 0.04 * bruit(H, W, 30, rng, 3)[..., None])
    ray = rayures(H, W, 25, random.Random(5), None, (8, 30))
    a = melange(a, hexa("#8A9099"), 0.3 * ray)
    sauver("outils", "multimetre_face", a)


if __name__ == "__main__":
    print("Textures ->", SORTIE)
    plateau()
    multimetre()
