# -*- coding: utf-8 -*-
"""Planche : met côte à côte les rendus d'un objet de l'atelier (face, 3/4, côté).

  python atelier_planche.py robot "Robot assistant" 9064
→ ../../04_conception/captures_vr/2026-12-05_robot_planche.png
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

CAPTURES = Path(__file__).resolve().parents[2] / "04_conception" / "captures_vr"
DATE = "2026-12-05"


def police(taille):
    for nom in ("segoeui.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(nom, taille)
        except OSError:
            pass
    return ImageFont.load_default()


def planche(objet, titre, triangles, vues=(("face", "Face"), ("3-4", "3/4"), ("cote", "Côté")), date=None):
    date = date or (DATE if objet == "robot" else "2026-12-06")
    imgs = [Image.open(CAPTURES / f"{date}_{objet}_{v}.png").convert("RGB") for v, _ in vues]
    w = 600
    imgs = [im.resize((w, int(im.height * w / im.width))) for im in imgs]
    h = imgs[0].height
    haut = 90
    out = Image.new("RGB", (w * len(imgs), h + haut), (245, 243, 238))
    d = ImageDraw.Draw(out)
    d.text((24, 18), titre.upper(), font=police(34), fill=(60, 50, 40))
    d.text((24, 58), f"{triangles} triangles", font=police(22), fill=(110, 100, 90))
    for i, (im, (_, nom)) in enumerate(zip(imgs, vues)):
        out.paste(im, (i * w, haut))
        d.text((i * w + 16, haut + 12), nom, font=police(24), fill=(80, 80, 80))
    chemin = CAPTURES / f"{date}_{objet}_planche.png"
    out.save(chemin)
    print(chemin)


if __name__ == "__main__":
    planche(sys.argv[1], sys.argv[2], sys.argv[3])
