# -*- coding: utf-8 -*-
"""ÉTABLI de l'atelier INDUCTA (budget ≤ 4 000 triangles).

  python atelier_textures.py      (une fois : texture du plateau)
  "C:\\Program Files\\Blender Foundation\\Blender 5.1\\blender.exe" -b --factory-startup -P atelier_etabli.py -- --rendu

Sortie : ../../05_assets_3d/atelier/glb/etabli.glb (+ rendus 2026-12-06_etabli_*.png avec --rendu)

Dimensions : plateau 1,50 × 0,75 m, dessus à 0,90 m du sol (le moteur fait ~0,5 m de long).
Origine du nœud « etabli » = au sol, au centre. Devant = −Y Blender (= +Z glTF, côté utilisateur).
Nœuds : etabli (racine) › plateau (bois), structure (acier peint bleu : pieds, ceinture, traverses,
étagère, caisson à 3 tiroirs), poignees (alu), patins (caoutchouc). Un objet par matériau →
4 appels de dessin seulement.
Pour poser un objet sur l'établi : y_glTF = 0,90 m.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bmesh  # noqa: E402
import atelier_commun as C  # noqa: E402

L, P, H = 1.50, 0.75, 0.90          # plateau : longueur, profondeur, hauteur du dessus
EP = 0.04                           # épaisseur du plateau
TUBE = 0.05                         # pieds en tube carré 50 mm
TEX = C.RACINE / "05_assets_3d" / "atelier" / "textures" / "etabli"


def boite(nom, sx, sy, sz, loc, mat, parent, biseau=0.004):
    o = C.objet_bm(nom, C.bm_boite(sx, sy, sz), mat, parent, loc=loc, lisse=False)
    if biseau:
        C.biseau(o, biseau, 1)
    C.lissage(o, 35)
    return o


def uv_plateau(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.normal_update()
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        n = f.normal
        k = max(range(3), key=lambda i: abs(n[i]))
        for lp in f.loops:
            c = lp.vert.co
            if k == 2:
                lp[uv].uv = (c.x / L + 0.5, c.y / P + 0.5)
            elif k == 1:      # chants avant / arrière : le fil continue
                lp[uv].uv = (c.x / L + 0.5, 0.5 + c.z / P)
            else:             # bouts : bois de bout
                lp[uv].uv = (0.5 + c.z / L, c.y / P + 0.5)
    bm.to_mesh(ob.data)
    bm.free()


def construire():
    C.scene_vide()
    bois = C.materiau_texture("etabli_plateau_hetre", TEX / "plateau_couleur.png",
                              TEX / "plateau_normale.png", rugosite=0.55)
    bleu = C.materiau("etabli_acier_bleu", C.srgb("#2F62B3"), rugosite=0.42, metal=0.35)
    bleu_clair = C.materiau("etabli_tiroirs", C.srgb("#3D74C6"), rugosite=0.4, metal=0.3)
    alu = C.materiau("etabli_alu", C.srgb("#C9CDD2"), rugosite=0.3, metal=0.9)
    noir = C.materiau("etabli_caoutchouc", C.srgb("#1F2023"), rugosite=0.85)
    etiq = C.materiau("etabli_porte_etiquette", C.srgb("#E6E8EB"), rugosite=0.5)

    etabli = C.vide("etabli")
    # plateau
    pl = C.objet_bm("plateau", C.bm_boite(L, P, EP), bois, etabli, loc=(0, 0, H - EP / 2), lisse=False)
    C.biseau(pl, 0.004, 2)
    uv_plateau(pl)
    C.lissage(pl, 35)

    # structure en acier
    st = []
    xp, yp = L / 2 - 0.06, P / 2 - 0.06
    z_bas, z_haut = 0.035, H - EP
    for sx in (-1, 1):
        for sy in (-1, 1):
            st.append(boite("pied", TUBE, TUBE, z_haut - z_bas, (sx * xp, sy * yp, (z_bas + z_haut) / 2), bleu, etabli))
    # ceinture sous le plateau (avant, arrière, côtés)
    zc = z_haut - 0.035
    for sy in (-1, 1):
        st.append(boite("ceinture", 2 * xp - TUBE, 0.03, 0.06, (0, sy * yp, zc), bleu, etabli))
    for sx in (-1, 1):
        st.append(boite("ceinture", 0.03, 2 * yp - TUBE, 0.06, (sx * xp, 0, zc), bleu, etabli))
    # traverses basses + étagère
    zt = 0.15
    for sx in (-1, 1):
        st.append(boite("traverse", 0.04, 2 * yp - TUBE, 0.04, (sx * xp, 0, zt), bleu, etabli))
    st.append(boite("traverse", 2 * xp - TUBE, 0.04, 0.04, (0, yp, zt), bleu, etabli))
    st.append(boite("etagere", 2 * xp - TUBE, 2 * yp - 0.02, 0.018, (0, 0, zt + 0.029), bleu, etabli))
    # caisson à tiroirs (à droite quand on est devant)
    cx, cl, cp = xp - TUBE / 2 - 0.25, 0.48, 0.60
    zb, zh = zt + 0.04, zc - 0.03
    st.append(boite("caisson", cl, cp, zh - zb, (cx, 0.01, (zb + zh) / 2), bleu, etabli, 0.003))
    tiroirs, poignees, etiquettes = [], [], []
    n = 3
    ht = (zh - zb - 0.02) / n
    yf = 0.01 - cp / 2
    for i in range(n):
        z = zb + 0.01 + ht * (i + 0.5)
        tiroirs.append(boite("tiroir", cl - 0.03, 0.018, ht - 0.012, (cx, yf - 0.006, z), bleu_clair, etabli, 0.003))
        poignees.append(boite("poignee", 0.20, 0.022, 0.016, (cx, yf - 0.026, z + ht * 0.22), alu, etabli, 0.004))
        etiquettes.append(boite("etiquette", 0.07, 0.006, 0.03, (cx, yf - 0.017, z - ht * 0.12), etiq, etabli, 0.0015))
    # patins réglables
    patins = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            patins.append(C.objet_bm("patin", C.bm_cylindre(0.028, 0.018, 20), noir, etabli,
                                     loc=(sx * xp, sy * yp, 0.009)))
            patins.append(C.objet_bm("tige", C.bm_cylindre(0.008, 0.02, 10), alu, etabli,
                                     loc=(sx * xp, sy * yp, 0.026)))

    tiges = [p for p in patins if p.name.startswith("tige")]
    caoutchoucs = [p for p in patins if p.name.startswith("patin")]
    C.fusionner(st + tiroirs, "structure")
    C.fusionner(poignees + tiges + etiquettes, "poignees")
    C.fusionner(caoutchoucs, "patins")
    return etabli


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    racine = construire()
    total, detail = C.triangles()
    print("TRIANGLES (scène) :", total, detail)
    if "--rendu" in args:
        C.studio(cible=(0, 0, 0.6), echelle=2.6)
        C.trois_vues("etabli", (0, 0, 0.55), 3.4, 40, hauteur=1.6,
                     gros_plan=((0.9, -1.0, 1.25), (0.3, 0, 0.75)))
    glb = C.exporter_glb(C.DOSSIER_GLB / "etabli.glb", racine)
    total_glb, _ = C.compter_glb(glb)
    print("TRIANGLES (GLB ré-importé) :", total_glb)
    print("GLB :", glb, round(glb.stat().st_size / 1024), "Ko")


main()
