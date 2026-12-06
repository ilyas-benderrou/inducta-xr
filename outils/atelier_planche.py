# -*- coding: utf-8 -*-
"""Planche : met côte à côte les rendus d'un objet de l'atelier (face, 3/4, côté).

  python atelier_planche.py robot "Robot assistant" 9064
→ ../../04_conception/captures_vr/2026-12-05_robot_planche.png
  python atelier_planche.py --ensemble        (après atelier_ensemble.py)
→ ../../04_conception/captures_vr/2026-12-06_atelier_planche_ensemble.png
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


# triangles comptés dans les GLB ré-importés (voir 05_assets_3d/atelier/2026-12-06_triangles.md)
TRIANGLES = [("Robot assistant", 11432, 12000), ("Établi", 1524, 4000), ("Tableau + écran", 1860, 2000),
             ("Tableau", 1250, None), ("Écran", 610, None), ("Outils (3)", 5078, 6000), ("Clé", 860, None),
             ("Tournevis", 1068, None), ("Multimètre", 3150, None), ("Mur courbe", 3584, 4000)]


def ensemble():
    W, marge = 2400, 30
    out = Image.new("RGB", (W, 1660), (245, 243, 238))
    d = ImageDraw.Draw(out)
    d.text((marge, 20), "ATELIER INDUCTA — PACK D'OBJETS 3D LOW-POLY", font=police(44), fill=(60, 50, 40))
    d.text((marge, 80), "Tous les GLB réunis + moteur de l'application (pour l'échelle). Rendu Blender EEVEE, "
           "proposition de mise en place.", font=police(24), fill=(110, 100, 90))
    grand = Image.open(CAPTURES / "2026-12-06_ensemble_vue_utilisateur.png").convert("RGB").resize((1600, 900))
    out.paste(grand, (marge, 130))
    d.text((marge + 14, 140), "Vue de l'utilisateur (œil à 1,6 m)", font=police(26), fill=(40, 40, 40))
    x2 = marge + 1600 + 30
    w2 = W - x2 - marge
    for i, (nom, lab) in enumerate((("3-4", "Vue d'ensemble"), ("etabli", "Établi : moteur + outils"))):
        im = Image.open(CAPTURES / f"2026-12-06_ensemble_{nom}.png").convert("RGB")
        im = im.resize((w2, int(im.height * w2 / im.width)))
        y = 130 + i * (im.height + 20)
        out.paste(im, (x2, y))
        d.text((x2 + 10, y + 8), lab, font=police(22), fill=(40, 40, 40))
    # tableau des triangles
    y0 = 130 + 900 + 40
    d.text((marge, y0), "TRIANGLES PAR OBJET", font=police(30), fill=(60, 50, 40))
    cols = (marge, marge + 380, marge + 560)
    y = y0 + 50
    for t, x in zip(("Objet", "Triangles", "Budget"), cols):
        d.text((x, y), t, font=police(24), fill=(110, 100, 90))
    for nom, n, budget in TRIANGLES:
        y += 36
        gras = budget is not None
        coul = (40, 40, 40) if gras else (120, 115, 110)
        d.text((cols[0] + (0 if gras else 24), y), nom, font=police(24), fill=coul)
        d.text((cols[1], y), f"{n:,}".replace(",", " "), font=police(24), fill=coul)
        if budget:
            d.text((cols[2], y), f"≤ {budget:,}".replace(",", " ") + "   OK", font=police(24), fill=(40, 120, 60))
    total = sum(n for _, n, b in TRIANGLES if b)
    y += 44
    d.text((cols[0], y), "Total du pack", font=police(26), fill=(60, 50, 40))
    d.text((cols[1], y), f"{total:,}".replace(",", " "), font=police(26), fill=(60, 50, 40))
    d.text((cols[2], y), "+ moteur ≈ 90 000", font=police(24), fill=(110, 100, 90))
    # notes
    xn = marge + 900
    notes = ["Origine = pieds de l'utilisateur ; devant = −Z (A-Frame).",
             "Dessus de l'établi à 0,90 m ; outils posés à y = 0,90 m.",
             "Mur : la photo est exacte vue depuis l'œil (0, 1,6 m, 0).",
             "Le mur couvre ±45° et le sol à partir de ~2,6 m :",
             "   il faut un sol gris + une couleur de fond dans l'application.",
             "Écran / tableau : surfaces UV 0→1 prêtes pour une image.",
             "Robot : 5 animations (flotter, cligner, parler, saluer, montrer).",
             "Non testé dans le casque : fps à mesurer avec ?fps=1."]
    d.text((xn, y0), "NOTES", font=police(30), fill=(60, 50, 40))
    for i, t in enumerate(notes):
        d.text((xn, y0 + 50 + i * 38), "• " + t if not t.startswith("   ") else t, font=police(24),
               fill=(70, 65, 60))
    chemin = CAPTURES / "2026-12-06_atelier_planche_ensemble.png"
    out.save(chemin)
    print(chemin, "total pack :", total)


if __name__ == "__main__":
    if sys.argv[1] == "--ensemble":
        ensemble()
    else:
        planche(sys.argv[1], sys.argv[2], sys.argv[3])
