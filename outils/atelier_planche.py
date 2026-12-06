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


def panorama():
    """Planche du panorama 360° : 4 vues depuis l'œil, l'ensemble avec les meubles, comparaisons, chiffres."""
    W, m = 2400, 30
    out = Image.new("RGB", (W, 2050), (245, 243, 238))
    d = ImageDraw.Draw(out)
    d.text((m, 18), "ATELIER INDUCTA — PANORAMA 360°", font=police(44), fill=(60, 50, 40))
    d.text((m, 76), "Panorama 1280 × 640 reprojeté sur le sol, les murs et le plafond (caméra du panorama à 0,95 m) ; "
           "vues depuis l'œil (1,6 m), champ 100°.", font=police(24), fill=(110, 100, 90))
    w4, h4 = 580, 362
    for i, (nom, lab) in enumerate((("devant", "Devant : mur d'outils"), ("droite", "Droite"),
                                    ("derriere", "Derrière : porte double"), ("gauche", "Gauche"))):
        im = Image.open(CAPTURES / f"2026-12-06_panorama_oeil_{nom}.png").convert("RGB").resize((w4, h4))
        x = m + i * (w4 + 10)
        out.paste(im, (x, 125))
        d.text((x + 10, 132), lab, font=police(22), fill=(255, 255, 255))
    y2 = 125 + h4 + 30
    wb, hb = 1180, 737
    im = Image.open(CAPTURES / "2026-12-06_panorama_ensemble_oeil_devant.png").convert("RGB").resize((wb, hb))
    out.paste(im, (m, y2))
    d.text((m + 12, y2 + 8), "Avec l'établi, le moteur, le robot, le tableau et l'écran", font=police(24), fill=(255, 255, 255))
    x3 = m + wb + 20
    w3 = W - x3 - m
    h3 = int(w3 * 1000 / 1600)
    im = Image.open(CAPTURES / "2026-12-06_panorama_ensemble_sphere_simple.png").convert("RGB").resize((w3, h3))
    out.paste(im, (x3, y2))
    d.text((x3 + 10, y2 + 8), "Comparaison : simple sphère (a-sky) → sol 1,7× trop grand", font=police(22), fill=(255, 255, 255))
    im = Image.open(CAPTURES / "2026-12-06_panorama_ensemble_maquette.png").convert("RGB")
    im = im.crop((300, 100, 1300, 900)).resize((int(w3 * 0.45), int(w3 * 0.45 * 0.8)))
    out.paste(im, (x3, y2 + h3 + 12))
    d.text((x3 + 8, y2 + h3 + 18), "Forme (plafond caché)", font=police(20), fill=(40, 40, 40))
    ag = Image.open(CAPTURES / "2026-12-06_panorama_agrandissement.png").convert("RGB").crop((0, 28, 972, 250))
    ag = ag.resize((int(w3 * 0.53), int(w3 * 0.53 * 222 / 972)))
    xa = x3 + int(w3 * 0.47)
    out.paste(ag, (xa, y2 + h3 + 40))
    d.text((xa, y2 + h3 + 14), "Agrandissement : original | Lanczos 2048", font=police(20), fill=(40, 40, 40))
    # chiffres
    y4 = y2 + hb + 40
    d.text((m, y4), "CHIFFRES", font=police(30), fill=(60, 50, 40))
    lignes = [("Panorama (sol + murs + plafond)", "6 240 triangles", "3 objets, 1 matériau unlit"),
              ("Texture", "2048 × 1024 JPEG q88", "307 Ko (fichier), ≈ 8 Mo en mémoire GPU"),
              ("GLB atelier_panorama.glb", "491 Ko", "texture incluse"),
              ("Image d'origine", "1280 × 640", "3,6 px/degré (casque ≈ 13 px/degré)")]
    for i, (a, b, c) in enumerate(lignes):
        y = y4 + 50 + i * 38
        d.text((m, y), a, font=police(24), fill=(40, 40, 40))
        d.text((m + 420, y), b, font=police(24), fill=(40, 40, 40))
        d.text((m + 720, y), c, font=police(22), fill=(110, 100, 90))
    xn, y4 = m, y4 + 230
    d.text((xn, y4), "MOINS BIEN", font=police(30), fill=(60, 50, 40))
    notes = ["Flou : 3,6 px/degré, 3 à 4 fois moins net que l'écran du casque.",
             "Reflets du sol : figés, ils ne bougent pas avec la tête.",
             "Meubles de la photo : légèrement déformés vus de 1,6 m.",
             "Sous les pieds : image étirée (bas du panorama).",
             "Couture : visible de près seulement (écart 5,7/255)."]
    for i, t in enumerate(notes):
        d.text((xn, y4 + 50 + i * 36), "• " + t, font=police(22), fill=(70, 65, 60))
    chemin = CAPTURES / "2026-12-06_panorama_planche.png"
    out.save(chemin)
    print(chemin)


if __name__ == "__main__":
    if sys.argv[1] == "--panorama":
        panorama()
    elif sys.argv[1] == "--ensemble":
        ensemble()
    else:
        planche(sys.argv[1], sys.argv[2], sys.argv[3])
