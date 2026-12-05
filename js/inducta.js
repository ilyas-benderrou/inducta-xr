/* =====================================================================
   INDUCTA — Phase 1 « Comprendre » (prototype)
   Moteur asynchrone triphasé à cage : vue éclatée, sélection d'une pièce,
   inspection (rotation / zoom), fiche pédagogique + dessin 2D + animation.
   Deux affichages : mode 3D (écran) et mode casque (stéréo côte à côte,
   sans WebXR, pour iPhone / Android dans un casque à téléphone).
   ===================================================================== */
(function () {
  'use strict';
  const V3 = THREE.Vector3;
  const BLEU = '#1f5d99', ENCRE = '#1d232b';

  // Familles de pièces : couleur des pastilles de numéros et de la liste (pas des pièces 3D).
  // Couleurs douces, claires sur fond sombre, texte foncé dessus (contraste ≥ 8:1) ; jaune et orange réservés au survol.
  // Écarts de couleur (ΔE2000) : violet/rose 25, bleu/violet 23, entre familles ≥ 23, avec le gris « Autres » ≥ 17.
  const FAMILLES = [
    { nom: 'Stator', couleur: '#7fc0ee', pieces: ['P08', 'P09', 'P10'] },
    { nom: 'Rotor', couleur: '#93d49f', pieces: ['P01', 'P04', 'P05', 'P06', 'P07'] },
    { nom: 'Paliers', couleur: '#bf9cf4', pieces: ['P02', 'P03', 'P11', 'P12'] },
    { nom: 'Branchement et refroidissement', couleur: '#f3929e', pieces: ['P13', 'P14', 'P15', 'P16', 'P17', 'P18'] }
  ];
  const AUTRES = { nom: 'Autres (fixations, entrefer)', couleur: '#d0d6dc' };
  const famille = id => FAMILLES.find(f => f.pieces.includes(id)) || AUTRES;
  const TEXTE_PASTILLE = '#11161d';

  /* ------------------------------------------------------------------ */
  /* Réglages                                                            */
  /* ------------------------------------------------------------------ */
  const R = {
    fuseBouton: 1.1,          // s de regard pour activer un bouton
    fusePiece: 1.8,           // s de regard pour choisir une pièce
    repeatDelai: 0.35,        // s avant qu'un bouton « continu » (rotation, zoom) agisse
    dureeEclate: 3.2,         // s pour ouvrir / fermer le moteur
    tailleInspect: 0.34,      // m : taille de la pièce dans la zone d'inspection
    posInspect: new V3(0, 1.5, -0.78),
    vitRot: 1.6,              // rad/s
    autoRot: 0.35,            // rad/s quand on ne touche à rien
    barre: { bw: 0.185, pas: 0.198 },   // m : boutons du bas (largeur, écart centre à centre)
    // bandeau du haut : à 1,6 m, bord haut à 28° (entier dans chaque œil en regardant droit devant),
    // bas à ≈ 21,5° (au-dessus du numéro le plus haut, 15, à 17,6°, et du haut de la liste, 20,6°)
    bandeau: { dist: 1.6, haut: 28, largeur: 0.965, pxm: 1200, taille: { etape: 1.23, titre: 1.45, consigne: 1.3 } },   // tailles en degrés
    // pièce ouverte : az = angle (°) vu de l'œil, + à gauche ; d = distance horizontale (m) ; y = hauteur du centre (m)
    inspect: {
      fiche: { az: 28, d: 1.05, y: 1.5 },                   // bord intérieur juste à côté de la pièce (sans la cacher)
      dessin: { az: -30, d: 1.05, y: 1.53 },
      boutons: { y: 1.235, d: 0.74 },                       // ◀ ▲ ▼ ▶ − + Retour (sous la pièce)
      grand: { y: 1.55, d: 0.86, echelle: 1.35, yBoutons: 1.19 } // dessin agrandi (au centre) : ≈ 1,65 × la taille normale, coins dans l'œil
    },
    // vue éclatée : une rangée dans l'ordre de montage, posée sur un arc face à l'élève
    eclate: {
      rayon: 1.7,             // m : distance horizontale œil → milieu des pièces
      angle: 40,              // ° de chaque côté (de la flasque avant 02 au capot 14)
      ecarts: 0.45,           // vides entre les pièces réduits à 45 % (≈ +15 % de taille au centre)
      tourne: 0.5,            // part de l'arc suivie par l'orientation des pièces (1 = vues de profil, 0 = comme en ligne droite)
      hauteur: 0.15,          // m : la rangée flotte au-dessus de l'établi (place des numéros du bas)
      badge: 0.085,           // m : diamètre d'une pastille de numéro
      pas: 0.1,               // m : écart minimal entre deux pastilles (centre à centre)
      marge: 0.035,           // m : espace entre la pièce et sa pastille
      accroche: { PV: 'PV_16' } // groupes éparpillés : le numéro va sur ce nœud (PV_16 = boulons de pied)
    }
  };

  /* ------------------------------------------------------------------ */
  /* Outils canvas                                                       */
  /* ------------------------------------------------------------------ */
  function wrap(g, text, maxW) {
    const out = [];
    String(text).split('\n').forEach(par => {
      let line = '';
      par.split(' ').forEach(w => {
        const t = line ? line + ' ' + w : w;
        if (g.measureText(t).width > maxW && line) { out.push(line); line = w; } else line = t;
      });
      out.push(line);
    });
    return out;
  }
  function rr(g, x, y, w, h, r) {
    g.beginPath();
    g.moveTo(x + r, y); g.lineTo(x + w - r, y); g.quadraticCurveTo(x + w, y, x + w, y + r);
    g.lineTo(x + w, y + h - r); g.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
    g.lineTo(x + r, y + h); g.quadraticCurveTo(x, y + h, x, y + h - r);
    g.lineTo(x, y + r); g.quadraticCurveTo(x, y, x + r, y); g.closePath();
  }
  // petites icônes dessinées au trait (même rendu sur tous les téléphones, pas d'emoji)
  function icone(g, nom, cx, cy, s, coul) {
    const u = s / 2;
    g.save(); g.translate(cx, cy);
    g.strokeStyle = coul; g.fillStyle = coul; g.lineWidth = Math.max(3, s * 0.11); g.lineCap = 'round'; g.lineJoin = 'round';
    const fleche = (x0, x1) => {                                  // trait horizontal + pointe en x1
      const d = Math.sign(x1 - x0), p = u * 0.38;
      g.beginPath(); g.moveTo(x0, 0); g.lineTo(x1, 0); g.moveTo(x1 - d * p, -p); g.lineTo(x1, 0); g.lineTo(x1 - d * p, p); g.stroke();
    };
    if (nom === 'ouvrir') { g.fillRect(-u * 0.16, -u * 0.5, u * 0.32, u); fleche(-u * 0.34, -u); fleche(u * 0.34, u); }
    else if (nom === 'fermer') { g.fillRect(-u * 0.16, -u * 0.5, u * 0.32, u); fleche(-u, -u * 0.36); fleche(u, u * 0.36); }
    else if (nom === 'liste') {
      [-0.62, 0, 0.62].forEach(k => {
        g.beginPath(); g.arc(-u * 0.78, k * u, u * 0.13, 0, 2 * Math.PI); g.fill();
        g.beginPath(); g.moveTo(-u * 0.4, k * u); g.lineTo(u, k * u); g.stroke();
      });
    }
    else if (nom === 'entrefer') {
      g.beginPath(); g.arc(0, 0, u * 0.92, 0, 2 * Math.PI); g.stroke();
      g.beginPath(); g.arc(0, 0, u * 0.5, 0, 2 * Math.PI); g.fill();
    }
    else if (nom === 'centre') {
      const a = -0.3 * Math.PI, rc = u * 0.78, x = Math.cos(a) * rc, y = Math.sin(a) * rc, p = u * 0.42;
      g.beginPath(); g.arc(0, 0, rc, a, a + 1.6 * Math.PI); g.stroke();
      const tx = Math.sin(a), ty = -Math.cos(a), nx = Math.cos(a), ny = Math.sin(a);   // pointe dans le sens de la flèche
      g.beginPath(); g.moveTo(x + tx * p, y + ty * p); g.lineTo(x + nx * p * 0.7, y + ny * p * 0.7); g.lineTo(x - nx * p * 0.7, y - ny * p * 0.7); g.closePath(); g.fill();
    }
    else if (nom === 'assistant') {
      rr(g, -u, -u * 0.8, 2 * u, u * 1.3, u * 0.35); g.stroke();
      g.beginPath(); g.moveTo(-u * 0.45, u * 0.5); g.lineTo(-u * 0.6, u * 0.98); g.lineTo(-u * 0.05, u * 0.5); g.stroke();
      [-0.45, 0, 0.45].forEach(k => { g.beginPath(); g.arc(k * u, -u * 0.15, u * 0.12, 0, 2 * Math.PI); g.fill(); });
    }
    else if (nom === 'quitter') {
      g.beginPath(); g.moveTo(-u * 0.72, -u * 0.72); g.lineTo(u * 0.72, u * 0.72); g.moveTo(u * 0.72, -u * 0.72); g.lineTo(-u * 0.72, u * 0.72); g.stroke();
    }
    g.restore();
  }
  function panneau(w, h, px, dessin) {
    const c = document.createElement('canvas');
    c.width = px; c.height = Math.round(px * h / w);
    const g = c.getContext('2d');
    const tex = new THREE.CanvasTexture(c);
    tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: tex, transparent: true, toneMapped: false }));
    m.userData.redraw = function () {
      g.clearRect(0, 0, c.width, c.height);
      dessin.apply(null, [g, c.width, c.height].concat(Array.from(arguments)));
      tex.needsUpdate = true;
    };
    m.userData.canvas = c; m.userData.tex = tex;
    return m;
  }
  function bouton(texte, w, h, action, o) {
    o = o || {};
    const etat = { survol: false, progres: 0, desact: false, texte: texte, icone: o.icone || null, actif: false };
    const m = panneau(w, h, Math.round(560 * w / 0.26), function (g, W, H) {
      const r = H * 0.28;
      rr(g, 4, 4, W - 8, H - 8, r);
      g.fillStyle = etat.desact ? 'rgba(60,66,74,0.85)' : (etat.survol ? (o.couleurSurvol || '#2f7fd0') :
        (etat.actif ? 'rgba(31,93,153,0.95)' : (o.couleur || 'rgba(16,38,66,0.92)')));
      g.fill();
      g.lineWidth = etat.survol ? 8 : 5; g.strokeStyle = etat.survol || etat.actif ? '#ffffff' : '#4da3ff'; g.stroke();
      if (etat.progres > 0) {
        g.save(); rr(g, 4, 4, W - 8, H - 8, r); g.clip();
        g.fillStyle = 'rgba(255,255,255,0.28)'; g.fillRect(4, 4, (W - 8) * etat.progres, H - 8); g.restore();
      }
      const fs = o.fs || Math.round(H * 0.42);
      g.font = '600 ' + fs + 'px Arial, sans-serif';
      g.fillStyle = etat.desact ? '#9aa3ab' : '#ffffff'; g.textAlign = 'center'; g.textBaseline = 'middle';
      let x0 = 0;
      if (etat.icone) {                              // icône + texte court, centrés ensemble sur une ligne
        const s = fs, esp = fs * 0.3, tw = g.measureText(etat.texte).width, xa = (W - s - esp - tw) / 2;
        icone(g, etat.icone, xa + s / 2, H / 2, s, g.fillStyle);
        g.textAlign = 'left'; g.fillText(etat.texte, xa + s + esp, H / 2 + 2);
        return;
      }
      if (o.puce) {                                  // pastille de couleur (famille) avec le numéro, à gauche
        const rp = H * 0.32, cx = 14 + rp + H * 0.06;
        g.beginPath(); g.arc(cx, H / 2, rp, 0, 2 * Math.PI); g.fillStyle = o.puce; g.fill();
        g.font = 'bold ' + fs + 'px Arial, sans-serif'; g.fillStyle = TEXTE_PASTILLE; g.fillText(o.num, cx, H / 2 + 2);
        g.font = '600 ' + fs + 'px Arial, sans-serif'; g.fillStyle = etat.desact ? '#9aa3ab' : '#ffffff';
        x0 = cx + rp;
      }
      const L = wrap(g, etat.texte, W - 30 - x0), lh = fs * 1.15;
      L.forEach((l, i) => g.fillText(l, (W + x0) / 2, H / 2 + (i - (L.length - 1) / 2) * lh + 2));
    });
    m.userData.bouton = true; m.userData.action = action; m.userData.etat = etat;
    m.userData.continu = !!o.continu;
    m.userData.set = function (k, v) { if (etat[k] !== v) { etat[k] = v; m.userData.redraw(); } };
    m.userData.redraw();
    return m;
  }
  function visible(o) { while (o) { if (!o.visible) return false; o = o.parent; } return true; }
  const ease = l => (l < 0.5 ? 4 * l * l * l : 1 - Math.pow(-2 * l + 2, 3) / 2);
  const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
  const AXE_Y = new THREE.Vector3(0, 1, 0), QY = new THREE.Quaternion(), BOITE = new THREE.Box3();

  /* ------------------------------------------------------------------ */
  /* Reflets doux pour les métaux (environnement « atelier »)             */
  /* ------------------------------------------------------------------ */
  AFRAME.registerComponent('env-light', {
    init() {
      const make = () => {
        const r = this.el.renderer, s = new THREE.Scene(), b = new THREE.BoxGeometry(1, 1, 1);
        const room = new THREE.Mesh(b, new THREE.MeshBasicMaterial({ color: 0x7d838c, side: THREE.BackSide }));
        room.scale.set(10, 6, 10); s.add(room);
        [[0, 2.9, 0, 6, 0.1, 6, 5], [4.9, 1.2, 0, 0.1, 2, 4, 3], [-4.9, 1.5, 0, 0.1, 2, 3, 2], [0, 1.5, -4.9, 4, 2, 0.1, 1.5]].forEach(a => {
          const m = new THREE.Mesh(b, new THREE.MeshBasicMaterial({ color: new THREE.Color(a[6], a[6], a[6]) }));
          m.position.set(a[0], a[1], a[2]); m.scale.set(a[3], a[4], a[5]); s.add(m);
        });
        this.el.object3D.environment = new THREE.PMREMGenerator(r).fromScene(s, 0.04).texture;
      };
      if (this.el.renderer) make(); else this.el.addEventListener('renderstart', make);
    }
  });

  /* ------------------------------------------------------------------ */
  /* Mode casque : rendu stéréo côte à côte (sans WebXR)                  */
  /* ------------------------------------------------------------------ */
  AFRAME.registerSystem('stereo', {
    init() {
      this.actif = false;
      this.cam = new THREE.StereoCamera(); this.cam.aspect = 0.5; this.cam.eyeSep = 0.064;
      const sc = this.el;
      const hook = () => {
        const r = sc.renderer, orig = r.render.bind(r), self = this, taille = new THREE.Vector2();
        r.render = function (scene, camera) {
          if (!self.actif || r.xr.isPresenting || scene !== sc.object3D || r.getRenderTarget() !== null) return orig(scene, camera);
          scene.updateMatrixWorld();
          if (camera.parent === null) camera.updateMatrixWorld();
          self.cam.update(camera);
          r.getSize(taille);
          const w = taille.x / 2, h = taille.y;
          r.setScissorTest(true);
          r.setScissor(0, 0, w, h); r.setViewport(0, 0, w, h); orig(scene, self.cam.cameraL);
          r.setScissor(w, 0, w, h); r.setViewport(w, 0, w, h); orig(scene, self.cam.cameraR);
          r.setScissorTest(false); r.setViewport(0, 0, taille.x, taille.y);
        };
      };
      if (sc.renderer) hook(); else sc.addEventListener('renderstart', hook);
    }
  });

  /* ------------------------------------------------------------------ */
  /* Composant principal                                                 */
  /* ------------------------------------------------------------------ */
  AFRAME.registerComponent('inducta', {
    init() {
      window.INDUCTA = this; this.reglages = R;
      this.mode = 'souris';            // 'souris' (3D écran) ou 'regard' (casque, WebXR)
      this.etat = 'chargement';        // chargement | monte | eclate | inspect
      this.t = 0; this.cible = 0;      // 0 = monté, 1 = éclaté
      this.listeOuverte = false;
      this.survol = null; this.tSurvol = 0; this.verrou = null; this.frame = 0;
      this.pointeur = null; this.raycaster = new THREE.Raycaster();
      this.textures = {}; this.anim = null; this.grand = false;
      this.manette = { prec: [] };
      this.horloge = 0;
      const dataP = fetch('data/pieces.json').then(r => r.json());
      const modeleP = new Promise((ok, ko) => {
        const m = document.querySelector('#moteur');
        m.addEventListener('model-loaded', () => ok(m));
        m.addEventListener('model-error', () => ko(new Error('modèle introuvable')));
      });
      const item = document.querySelector('#glb-moteur');
      if (item) item.addEventListener('progress', e => {
        const d = e.detail || {}; if (d.totalBytes) document.getElementById('pc').textContent = Math.round(100 * d.loadedBytes / d.totalBytes) + ' %';
      });
      Promise.all([dataP, modeleP]).then(([data, ent]) => this.demarrer(data, ent)).catch(err => {
        console.error(err);
        document.getElementById('chargement').textContent = 'Erreur de chargement : ' + err.message + ' (ouvrir la page via un serveur web, pas en double-cliquant le fichier).';
      });
      this.brancherHTML();
      this.brancherEntrees();
    },

    /* ---------------- construction ---------------- */
    demarrer(data, ent) {
      this.data = data; this.ent = ent;
      this.pieces = {}; data.pieces.forEach(p => (this.pieces[p.id] = p));
      this.racine = ent.getObject3D('mesh');            // scène glTF
      this.racineBase = this.racine.position.clone();
      this.decalage = new V3().fromArray(data.decalageEclate); this.decalage.y = 0;   // on garde le moteur posé sur l'établi
      this.groupes = {}; this.pickables = [];
      const ordre = [];
      data.pieces.forEach(p => {
        if (!p.nodes || !p.nodes.length) return;
        const obj = this.racine.getObjectByName(p.id);
        if (!obj) { console.warn('groupe absent du modèle :', p.id); return; }
        const gr = { id: p.id, obj, meshes: [], noeuds: [], max: 0 };
        p.nodes.forEach(n => {
          const o = this.racine.getObjectByName(n); if (!o) return;
          const d = new V3().fromArray(p.explode[n]);
          gr.noeuds.push({ o, base: o.position.clone(), q0: o.quaternion.clone(), d }); gr.max = Math.max(gr.max, d.length());
        });
        obj.traverse(m => {
          if (!m.isMesh) return;
          m.material = m.material.clone(); m.userData.gid = p.id;
          gr.meshes.push(m); this.pickables.push(m);
        });
        this.groupes[p.id] = gr; ordre.push(gr);
      });
      ordre.sort((a, b) => b.max - a.max).forEach((gr, i) => (gr.pas = i));
      this.nPas = ordre.length;
      this.construireUI();
      this.construireBadges();
      this.construireEntrefer();
      this.etat = 'monte'; this.majUI();
      document.getElementById('chargement').textContent = 'Moteur chargé : ' + ordre.length + ' groupes de pièces (' + data.pieces.length + ' fiches).';
      ['b-3d', 'b-casque', 'b-xr'].forEach(id => (document.getElementById(id).disabled = false));
      if (navigator.xr && navigator.xr.isSessionSupported) {
        navigator.xr.isSessionSupported('immersive-vr').then(ok => { if (ok) document.getElementById('b-xr').hidden = false; }).catch(() => {});
      }
      if (/[?&]auto=1/.test(location.search)) this.lancer(/[?&]stereo=1/.test(location.search));
    },

    construireUI() {
      const sc = this.el.object3D, cam = document.querySelector('#cam').object3D;
      this.boutons = [];
      const ajout = (m, parent) => { (parent || sc).add(m); if (m.userData.bouton) this.boutons.push(m); return m; };

      // réticule (point de visée) + anneau de progression
      this.reticule = new THREE.Group(); this.reticule.position.set(0, 0, -0.8); cam.add(this.reticule);
      const matR = new THREE.MeshBasicMaterial({ color: 0xffffff, depthTest: false, transparent: true });
      const pt = new THREE.Mesh(new THREE.RingGeometry(0.0045, 0.0085, 24), matR); pt.renderOrder = 999;
      this.reticule.add(pt);
      this.anneau = new THREE.Mesh(new THREE.RingGeometry(0.011, 0.015, 32, 1, 0, 0.01),
        new THREE.MeshBasicMaterial({ color: 0x4da3ff, depthTest: false, transparent: true }));
      this.anneau.renderOrder = 999; this.anneau.rotation.z = Math.PI / 2; this.anneau.scale.x = -1; this.reticule.add(this.anneau);
      this.reticule.visible = false;

      // panneau d'information (en haut)
      // Bandeau du haut : étape · titre · consigne sur une ligne. Tailles données en degrés (ce que voit l'œil),
      // puis converties en pixels : le bandeau fait face à l'œil, à B.dist mètres.
      const B = R.bandeau, PXD = B.dist * Math.PI / 180 * B.pxm;            // pixels par degré
      const fE = Math.round(B.taille.etape * PXD), fT = Math.round(B.taille.titre * PXD), fC = Math.round(B.taille.consigne * PXD);
      const pad = Math.round(0.5 * PXD), hE = Math.round(fE * 1.4), gap = Math.round(0.25 * PXD);
      const Hpx = pad + hE + gap + Math.round(fT * 1.2) + gap + Math.round(fC * 1.2) + pad;
      const BW = B.largeur, BH = Hpx / B.pxm;
      this.info = ajout(panneau(BW, BH, Math.round(BW * B.pxm), (g, W, H, texte) => {
        rr(g, 4, 4, W - 8, H - 8, 30); g.fillStyle = '#0c1628'; g.fill();
        g.lineWidth = 5; g.strokeStyle = '#4da3ff'; g.stroke();
        g.textAlign = 'center'; g.textBaseline = 'middle';
        // étiquette d'étape
        g.font = 'bold ' + fE + 'px Arial, sans-serif';
        const etape = 'Étape 1 / 2 · Comprendre', we = g.measureText(etape).width + fE * 1.2;
        rr(g, (W - we) / 2, pad, we, hE, hE / 2); g.fillStyle = '#1f5d99'; g.fill();
        g.fillStyle = '#ffffff'; g.fillText(etape, W / 2, pad + hE / 2 + 2);
        // titre
        let y = pad + hE + gap + fT * 0.6;
        g.font = 'bold ' + fT + 'px Arial, sans-serif'; g.fillStyle = '#4da3ff';
        g.fillText('INDUCTA · Comprendre le moteur asynchrone', W / 2, y);
        // consigne : une seule ligne (si elle déborde, on le signale au lieu de réduire le texte)
        y += fT * 0.6 + gap + fC * 0.6;
        g.font = fC + 'px Arial, sans-serif'; g.fillStyle = '#ffffff';
        if (g.measureText(texte).width > W - 2 * pad) console.warn('Consigne trop longue pour une ligne :', texte);
        g.fillText(texte, W / 2, y);
      }));
      // position : bord haut à B.haut degrés au-dessus de l'horizon, face à l'œil
      const ec = (B.haut * Math.PI / 180) - (BH / 2) / B.dist;               // élévation du centre
      this.info.position.set(0, 1.6 + B.dist * Math.sin(ec), -B.dist * Math.cos(ec));
      this.info.rotation.x = ec;
      this.basBandeau = ec - (BH / 2) / B.dist;                              // élévation du bas du bandeau (rad)

      // rangée principale (sous le moteur)
      this.rangee = new THREE.Group(); this.rangee.position.set(0, 0.95, -1.0); this.rangee.rotation.x = -0.42; sc.add(this.rangee);
      // une petite icône + un texte court ; « Assistant » et « Quitter » seulement en mode casque (placés dans majUI)
      const defs = [['ouvrir', 'Ouvrir'], ['liste', 'Liste'], ['entrefer', 'Entrefer'], ['centre', 'Recentrer'], ['assistant', 'Assistant'], ['quitter', 'Quitter']];
      this.bPrincipaux = {};
      defs.forEach(d => { this.bPrincipaux[d[0]] = ajout(bouton(d[1], R.barre.bw, 0.085, d[0], { fs: 58, icone: d[0] }), this.rangee); });

      // étiquette de survol
      this.etiquette = panneau(0.62, 0.085, 1100, (g, W, H, txt) => {
        rr(g, 3, 3, W - 6, H - 6, H * 0.3); g.fillStyle = 'rgba(12,22,40,0.92)'; g.fill();
        g.lineWidth = 5; g.strokeStyle = '#f2b632'; g.stroke();
        g.fillStyle = '#fff'; g.font = '600 54px Arial, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
        g.fillText(txt, W / 2, H / 2 + 2);
      });
      this.etiquette.visible = false; this.etiquette.renderOrder = 10; this.etiquette.material.depthTest = false; sc.add(this.etiquette);

      // liste des pièces, rangée par famille : un bloc par famille, le nom de la famille au début du bloc
      // (lignes un peu plus serrées qu'avant : le bas de la liste ne touche plus la barre du bas)
      const L = { col: 0.27, px: 0.318, bw: 0.305, bh: 0.085, py: 0.093, gb: 0.012, tete: 0.1, marge: 0.015 };
      const blocs = FAMILLES.concat([AUTRES]).map(f => ({ f, items: this.data.pieces.filter(p => famille(p.id) === f) })).filter(b => b.items.length);
      const nLig = blocs.reduce((s, b) => s + Math.ceil(b.items.length / 3), 0);
      const LW = 2 * L.marge + L.col + 3 * L.px, LH = L.tete + nLig * L.py + (blocs.length - 1) * L.gb + 2 * L.marge;
      let yb = LH / 2 - L.marge - L.tete;                       // haut du premier bloc (repère du panneau, centre = 0)
      blocs.forEach(b => { b.n = Math.ceil(b.items.length / 3); b.haut = yb; b.bas = yb - b.n * L.py; yb = b.bas - L.gb; });
      this.liste = new THREE.Group(); this.liste.position.set(0, 1.975 - LH / 2, -1.0); this.liste.visible = false; sc.add(this.liste);
      const PXM = 1100;                                         // pixels par mètre du fond
      const fond = panneau(LW, LH, Math.round(LW * PXM), (g, W, H) => {
        const Y = y => H / 2 - y * PXM, X = x => W / 2 + x * PXM;
        rr(g, 4, 4, W - 8, H - 8, 34); g.fillStyle = '#0a121e'; g.fill(); g.lineWidth = 5; g.strokeStyle = '#4da3ff'; g.stroke();   // fond opaque : le moteur ne se voit plus à travers la liste
        g.fillStyle = '#4da3ff'; g.font = 'bold 58px Arial, sans-serif'; g.textAlign = 'left'; g.textBaseline = 'alphabetic';
        g.fillText('Liste des pièces', X(-LW / 2 + L.marge + 0.01), 70);
        // légende des couleurs (même taille de texte que les boutons de la liste)
        const fl = 24, rp = 10, esp = 30;
        g.font = '600 ' + fl + 'px Arial, sans-serif'; g.textBaseline = 'middle';
        let x = X(-LW / 2 + L.marge + 0.01);
        blocs.forEach(b => {
          g.beginPath(); g.arc(x + rp, 104, rp, 0, 2 * Math.PI); g.fillStyle = b.f.couleur; g.fill();
          g.fillStyle = '#dfe6ee'; g.textAlign = 'left'; g.fillText(b.f.nom, x + 2 * rp + 8, 105);
          x += 2 * rp + 8 + g.measureText(b.f.nom).width + esp;
        });
        // un bloc par famille : barre de couleur + nom de la famille
        blocs.forEach(b => {
          const y0 = Y(b.haut) + 4, y1 = Y(b.bas) - 4, x0 = X(-LW / 2 + L.marge);
          rr(g, x0, y0, 10, y1 - y0, 5); g.fillStyle = b.f.couleur; g.fill();
          g.font = 'bold ' + fl + 'px Arial, sans-serif'; g.fillStyle = b.f.couleur; g.textAlign = 'left'; g.textBaseline = 'middle';
          const nom = b.f === AUTRES ? 'Autres' : b.f.nom;
          const l = wrap(g, nom, L.col * PXM - 34), lh = fl * 1.2, yc = (y0 + y1) / 2;
          l.forEach((t, i) => g.fillText(t, x0 + 24, yc + (i - (l.length - 1) / 2) * lh));
        });
      });
      fond.userData.redraw();                        // (manquait avant : le fond et le titre n'étaient jamais dessinés)
      fond.position.z = -0.01; this.liste.add(fond);
      blocs.forEach(b => b.items.forEach((p, i) => {
        const col = i % 3, lig = Math.floor(i / 3);
        const bt = ajout(bouton(p.name, L.bw, L.bh, 'piece:' + p.id, { fs: 46, puce: b.f.couleur, num: p.num === '+' ? '+' : p.num }), this.liste);
        bt.position.set(-LW / 2 + L.marge + L.col + (col + 0.5) * L.px, b.haut - (lig + 0.5) * L.py, 0);
      }));
      // « Fermer la liste » : dans la case libre de la dernière ligne (bloc « Autres »)
      const der = blocs[blocs.length - 1], libre = der.items.length % 3 ? der.items.length : null;
      const fermer = ajout(bouton('Fermer la liste', L.bw, L.bh, 'liste', { couleur: 'rgba(90,30,30,0.92)', fs: 46 }), this.liste);
      if (libre !== null) fermer.position.set(-LW / 2 + L.marge + L.col + (libre % 3 + 0.5) * L.px, der.haut - (Math.floor(libre / 3) + 0.5) * L.py, 0);
      else fermer.position.set(LW / 2 - L.marge - L.bw / 2, LH / 2 - L.marge - 0.045, 0);

      // ---- interface d'inspection ----
      this.ui = new THREE.Group(); this.ui.visible = false; sc.add(this.ui);
      this.pivot = new THREE.Group(); sc.add(this.pivot);
      this.fiche = panneau(0.52, 0.62, 1024, (g, W, H, p) => this.dessinerFiche(g, W, H, p));
      this.ui.add(this.fiche);
      this.cadreDessin = new THREE.Mesh(new THREE.PlaneGeometry(0.645, 0.43), new THREE.MeshBasicMaterial({ color: 0xffffff, toneMapped: false }));
      this.ui.add(this.cadreDessin);
      this.animCanvas = document.createElement('canvas'); this.animCanvas.width = 1200; this.animCanvas.height = 800;
      this.animTex = new THREE.CanvasTexture(this.animCanvas); this.animTex.colorSpace = THREE.SRGBColorSpace;
      const texteTex = msg => {
        const c = document.createElement('canvas'); c.width = 600; c.height = 400; const g = c.getContext('2d');
        g.fillStyle = '#fbf8f1'; g.fillRect(0, 0, 600, 400); g.fillStyle = '#55606b'; g.font = '30px Arial'; g.textAlign = 'center';
        g.fillText(msg, 300, 200); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
      };
      this.videTex = texteTex('Pas de dessin pour ce groupe');      // seulement si la pièce n'a vraiment pas de dessin (PV)
      this.chargeTex = texteTex('Chargement du dessin…');            // pendant le téléchargement de l'image

      this.rangeeI = new THREE.Group(); this.rangeeI.rotation.x = -0.5; this.ui.add(this.rangeeI);
      [['◀', 'rg'], ['▲', 'rh'], ['▼', 'rb'], ['▶', 'rd'], ['−', 'zm'], ['+', 'zp']].forEach((d, i) => {
        const b = ajout(bouton(d[0], 0.088, 0.072, d[1], { continu: true, fs: 50 }), this.rangeeI);
        b.position.set((i - 3.5) * 0.1, 0, 0);
      });
      this.bRetour = ajout(bouton('Retour', 0.2, 0.072, 'retour', { couleur: 'rgba(90,30,30,0.92)' }), this.rangeeI);
      this.bRetour.position.set(0.31, 0, 0);
      this.rangeeD = new THREE.Group(); this.ui.add(this.rangeeD);
      this.bGrand = ajout(bouton('Agrandir le dessin', 0.29, 0.07, 'grand'), this.rangeeD); this.bGrand.position.set(-0.155, 0, 0);
      this.bAnim = ajout(bouton('Animation', 0.29, 0.07, 'anim'), this.rangeeD); this.bAnim.position.set(0.155, 0, 0);
      this.placerInspection();
    },

    // Pièce ouverte : la pièce au centre ; fiche à gauche, dessin (+ ses boutons) à droite, tournés vers l'élève.
    // Regard droit devant = la pièce ; tête ≈ 20° à gauche = fiche entière ; ≈ 20° à droite = dessin entier.
    placerInspection() {
      const P = R.inspect, rad = Math.PI / 180;
      const poser = (o, az, d, y) => { o.position.set(-d * Math.sin(az * rad), y, -d * Math.cos(az * rad)); o.rotation.set(0, az * rad, 0); };
      poser(this.fiche, P.fiche.az, P.fiche.d, P.fiche.y);
      poser(this.cadreDessin, P.dessin.az, P.dessin.d, P.dessin.y);
      this.posDessin = { p: this.cadreDessin.position.clone(), r: P.dessin.az * rad };
      const a = P.dessin.az * rad, d = P.dessin.d - 0.04;
      this.posRangeeD = { p: new V3(-d * Math.sin(a), P.dessin.y - 0.29, -d * Math.cos(a)), r: a };
      this.rangeeI.position.set(0, P.boutons.y, -P.boutons.d);
      this.placerDessin(this.grand);
    },

    construireBadges() {
      // moteur monté : posé sur l'établi (position et taille de départ)
      const e3 = this.ent.object3D, bb = new THREE.Box3();
      this.appliquerEclate(0); this.el.object3D.updateMatrixWorld(true);
      bb.setFromObject(this.racine); e3.position.y += 0.765 - bb.min.y;
      this.pose0 = { p: e3.position.clone(), s: e3.scale.x };
      this.preparerArc();
      // numéros : on place tout à t = 1, on mesure, on revient à t = 0
      this.appliquerEclate(1); this.el.object3D.updateMatrixWorld(true);
      this.placerBadges();
      this.appliquerEclate(0);
    },

    // Vue éclatée sur UNE rangée dans l'ordre de montage, posée sur un arc de cercle centré sur l'élève.
    // Chaque pièce garde sa place le long de l'axe ; elle est tournée pour faire face à l'élève.
    preparerArc() {
      const E = R.eclate, s0 = this.pose0.s, P0 = this.pose0.p, e3 = this.ent.object3D, g = E.ecarts;
      this.pose1 = null;
      Object.values(this.groupes).forEach(gr => gr.noeuds.forEach(n => { n.off = null; n.yaw = 0; }));
      e3.position.copy(P0); e3.scale.setScalar(s0);
      this.appliquerEclate(1); this.el.object3D.updateMatrixWorld(true);
      const bx = new THREE.Box3(), versM = v => v.clone().sub(P0).divideScalar(s0);
      const boiteM = o => { bx.setFromObject(o); return bx.isEmpty() ? null : new THREE.Box3(versM(bx.min), versM(bx.max)); };
      // boîtes dans le repère du moteur (vue éclatée en ligne droite)
      const tout = new THREE.Box3(), iv = [];
      for (const gr of Object.values(this.groupes)) {
        gr.mb = boiteM(gr.obj); if (gr.mb) tout.union(gr.mb);
        if (gr.id === 'PV') gr.noeuds.forEach(n => (n.mb = boiteM(n.o)));
        else if (gr.mb) iv.push([gr.mb.min.x, gr.mb.max.x]);
      }
      iv.sort((a, b) => a[0] - b[0]);
      const U = [];                                   // segments occupés par des pièces le long de l'axe
      iv.forEach(([a, b]) => { const d = U[U.length - 1]; if (d && a <= d[1]) d[1] = Math.max(d[1], b); else U.push([a, b]); });
      const xmin = U[0][0], xmax = U[U.length - 1][1];
      const F = x => {                                // position le long de l'axe, vides entre pièces réduits (× g)
        let s = 0, p = xmin;
        for (const [a, b] of U) {
          if (x <= a) return s + (x - p) * g;
          s += (a - p) * g;
          if (x <= b) return s + (x - a);
          s += b - a; p = b;
        }
        return s + (x - p) * g;
      };
      const Lc = F(xmax), um = Lc / 2, zL = (tout.min.z + tout.max.z) / 2;
      const Rr = E.rayon, s1 = (2 * E.angle * Math.PI / 180) * Rr / Lc;   // taille finale : ±angle pour toute la rangée
      const P1 = new V3(-s1 * (xmin + xmax) / 2, 0.765 + E.hauteur - s1 * tout.min.y, -Rr - s1 * zL);
      e3.position.copy(P1); e3.scale.setScalar(s1); this.el.object3D.updateMatrixWorld(true);
      const Y = new V3(0, 1, 0), o = new V3(), v = new V3();
      const placer = (n, m, yw) => {               // m : centre (repère moteur) du bloc qui tourne d'un seul tenant
        const u = F(m.x) - um, th = s1 * u / Rr, r = Rr - s1 * (m.z - zL);
        const cw = new V3().copy(m).multiplyScalar(s1).add(P1);
        const T = new V3(r * Math.sin(th), cw.y, -r * Math.cos(th));
        n.o.getWorldPosition(o);
        v.copy(o).sub(cw).applyAxisAngle(Y, -th * E.tourne).add(T);
        n.o.parent.worldToLocal(v);
        n.off = v.clone().sub(n.o.position); n.yaw = -th * E.tourne;
      };
      for (const gr of Object.values(this.groupes)) {
        if (!gr.mb) continue;
        if (gr.id === 'PV') gr.noeuds.forEach(n => n.mb && placer(n, n.mb.getCenter(new V3())));
        else { const m = gr.mb.getCenter(new V3()); gr.noeuds.forEach(n => placer(n, m)); }
      }
      e3.position.copy(P0); e3.scale.setScalar(s0);
      this.pose1 = { p: P1, s: s1 };
      this.infoArc = { rayon: Rr, k: s1 / s0, longueur: Lc * s1 };
    },

    // Pastilles de numéros : en alternance au-dessus / en dessous de leur pièce (dans l'ordre de montage),
    // reliées par un trait court. On choisit, pour chaque pièce, le point d'accroche et le côté dont le trait
    // ne passe devant aucune autre pièce.
    placerBadges() {
      const E = R.eclate, sc = this.el.object3D, oeil = new V3(0, 1.6, 0), ray = new THREE.Raycaster();
      this.badges = new THREE.Group(); this.badges.visible = false; sc.add(this.badges);
      const az = p => Math.atan2(p.x, -p.z), rh = p => Math.hypot(p.x, p.z);
      const surArc = (phi, r, y) => new V3(r * Math.sin(phi), y, -r * Math.cos(phi));
      const autres = gid => this.pickables.filter(m => m.userData.gid && m.userData.gid !== gid);
      // un point est « gênant » si, vu depuis l'œil, il est devant ou derrière une autre pièce
      const gene = (p, gid, cibles) => {
        const d = p.clone().sub(oeil); ray.set(oeil, d.normalize());
        return ray.intersectObjects(cibles, false).length > 0;
      };
      const infos = [];
      for (const gr of Object.values(this.groupes)) {
        const pts = [], seul = E.accroche[gr.id] && this.racine.getObjectByName(E.accroche[gr.id]);
        const mailles = seul ? gr.meshes.filter(m => { for (let o = m; o; o = o.parent) if (o === seul) return true; return false; }) : gr.meshes;
        mailles.forEach(m => {
          const pos = m.geometry.attributes.position, pas = Math.max(1, Math.floor(pos.count / 500));
          for (let i = 0; i < pos.count; i += pas) pts.push(new V3().fromBufferAttribute(pos, i).applyMatrix4(m.matrixWorld));
        });
        if (!pts.length) continue;
        let ymin = 1e9, ymax = -1e9, rmin = 1e9, fmin = 1e9, fmax = -1e9;
        pts.forEach(p => { ymin = Math.min(ymin, p.y); ymax = Math.max(ymax, p.y); rmin = Math.min(rmin, rh(p)); const f = az(p); fmin = Math.min(fmin, f); fmax = Math.max(fmax, f); });
        infos.push({ gr, pts, ymin, ymax, rmin, fmin, fmax, phi: (fmin + fmax) / 2 });
      }
      infos.sort((a, b) => a.phi - b.phi);                 // ordre de montage (de gauche à droite)
      const rayB = E.badge / 2, places = [];
      infos.forEach((it, i) => {
        const cibles = autres(it.gr.id), nb = 9, lf = it.fmax - it.fmin + 1e-6;
        const prefere = i % 2 === 0 ? 'haut' : 'bas';
        let meilleur = null;
        for (const cote of ['haut', 'bas']) {
          const cases = new Array(nb).fill(null);
          it.pts.forEach(p => {
            const k = clamp(Math.floor((az(p) - it.fmin) / lf * nb), 0, nb - 1);
            if (!cases[k] || (cote === 'haut' ? p.y > cases[k].y : p.y < cases[k].y)) cases[k] = p;
          });
          for (const a of cases) {
            if (!a) continue;
            // le point d'accroche doit être visible depuis l'œil
            const d = a.clone().sub(oeil), dist = d.length(); ray.set(oeil, d.normalize());
            const h = ray.intersectObjects(this.pickables.filter(m => m.userData.gid), false)[0];
            if (h && h.object.userData.gid !== it.gr.id && h.distance < dist - 0.005) continue;
            const yb = cote === 'haut' ? it.ymax + E.marge + rayB : it.ymin - E.marge - rayB;
            const rb = it.rmin - 0.03, phi = az(a);
            const bout = surArc(phi, rb, cote === 'haut' ? yb - rayB : yb + rayB);
            let mal = 0;
            for (let s = 1; s <= 8; s++) if (gene(bout.clone().lerp(a, s / 9), it.gr.id, cibles)) mal++;
            for (const [dx, dy] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]]) if (gene(surArc(phi + dx * rayB / rb, rb, yb + dy * rayB), it.gr.id, cibles)) mal++;
            // pénalités : trait qui gêne, mauvais côté, trait long, pastille trop près d'une pastille déjà posée
            let score = mal * 100 + (cote === prefere ? 0 : 30) + Math.abs(phi - it.phi) * 10 + bout.distanceTo(a) * 150;
            const ici = surArc(phi, rb, yb);
            for (const Q of places) { const dq = ici.distanceTo(surArc(Q.phi, Q.rb, Q.yb)); if (dq < E.pas) score += (E.pas - dq) * 2000; }
            if (!meilleur || score < meilleur.score) meilleur = { score, mal, cote, a, phi, rb, yb };
          }
        }
        if (meilleur) places.push(Object.assign({ it }, meilleur));
      });
      // écart minimal entre pastilles (E.pas, mesuré en 3D) : on les écarte le long de l'arc
      for (let k = 0; k < 300; k++) {
        let bouge = false;
        for (let i = 0; i < places.length; i++) for (let j = i + 1; j < places.length; j++) {
          const A = places[i], B = places[j];
          const d = surArc(A.phi, A.rb, A.yb).distanceTo(surArc(B.phi, B.rb, B.yb));
          if (d >= E.pas - 1e-4) continue;
          const dy = A.yb - B.yb, dh2 = E.pas * E.pas - dy * dy;
          if (dh2 <= 0) continue;
          const r = (A.rb + B.rb) / 2, manque = (Math.sqrt(dh2) - Math.abs(A.phi - B.phi) * r) / r / 2 + 1e-4;
          const sgn = A.phi <= B.phi ? 1 : -1;
          A.phi -= sgn * manque; B.phi += sgn * manque; bouge = true;
        }
        if (!bouge) break;
      }
      const matTrait = new THREE.LineBasicMaterial({ color: 0xc9d4df, transparent: true, opacity: 0.8 });
      places.forEach(P => {
        const gr = P.it.gr, p = this.pieces[gr.id], pos = surArc(P.phi, P.rb, P.yb);
        const b = panneau(E.badge, E.badge, 160, (g, W, H, survol) => {
          g.beginPath(); g.arc(W / 2, H / 2, W / 2 - 6, 0, 2 * Math.PI);
          g.fillStyle = survol ? '#f2b632' : famille(gr.id).couleur; g.fill();      // couleur de la famille, jaune au regard
          g.lineWidth = survol ? 14 : 7; g.strokeStyle = survol ? '#ffffff' : 'rgba(17,22,29,0.85)'; g.stroke();
          g.fillStyle = TEXTE_PASTILLE; g.font = 'bold 70px Arial'; g.textAlign = 'center'; g.textBaseline = 'middle';
          g.fillText(p.num === '+' ? '+' : p.num, W / 2, H / 2 + 4);
        });
        b.userData.redraw(false);
        b.position.copy(pos); b.userData.badge = gr.id; b.renderOrder = 5;
        this.badges.add(b); gr.badge = b; gr.coteBadge = P.cote; this.pickables.push(b);
        const bout = surArc(P.phi, P.rb, P.cote === 'haut' ? P.yb - rayB : P.yb + rayB);
        const trait = new THREE.Line(new THREE.BufferGeometry().setFromPoints([bout, P.a]), matTrait.clone()); trait.renderOrder = 4;
        this.badges.add(trait); gr.trait = trait;
        const point = new THREE.Mesh(new THREE.CircleGeometry(0.006, 12), new THREE.MeshBasicMaterial({ color: 0xc9d4df }));
        point.position.copy(P.a); point.userData.face = true; this.badges.add(point);
        P.bout = bout;
      });
      this.placesBadges = places;   // gardé pour les vérifications (croisements, écarts)
    },

    construireEntrefer() {
      // modèle simplifié pour la zone « entrefer » (épaisseur exagérée)
      const g = new THREE.Group(), L = 0.14, phi = 1.5 * Math.PI;
      const anneau = (r0, r1, mat) => {
        const pts = [new THREE.Vector2(r0, -L / 2), new THREE.Vector2(r1, -L / 2), new THREE.Vector2(r1, L / 2), new THREE.Vector2(r0, L / 2), new THREE.Vector2(r0, -L / 2)];
        const m = new THREE.Mesh(new THREE.LatheGeometry(pts, 64, 0, phi), mat); m.rotation.z = Math.PI / 2; return m;
      };
      g.add(anneau(0.072, 0.105, new THREE.MeshStandardMaterial({ color: 0x8d949c, metalness: 0.6, roughness: 0.45, side: THREE.DoubleSide })));
      g.add(anneau(0.02, 0.058, new THREE.MeshStandardMaterial({ color: 0xb8bcc2, metalness: 0.6, roughness: 0.4, side: THREE.DoubleSide })));
      g.add(anneau(0.058, 0.072, new THREE.MeshBasicMaterial({ color: 0x3fb7ff, transparent: true, opacity: 0.45, side: THREE.DoubleSide, depthWrite: false })));
      const lab = panneau(0.3, 0.06, 900, (c, W, H) => {
        rr(c, 3, 3, W - 6, H - 6, 30); c.fillStyle = 'rgba(12,22,40,0.92)'; c.fill();
        c.fillStyle = '#3fb7ff'; c.font = 'bold 58px Arial'; c.textAlign = 'center'; c.textBaseline = 'middle';
        c.fillText('entrefer (épaisseur exagérée)', W / 2, H / 2 + 3);
      });
      lab.userData.redraw(); lab.position.set(0, 0.15, 0); g.add(lab);
      g.visible = false; this.el.object3D.add(g); this.entrefer = g;
    },

    /* ---------------- dessin de la fiche ---------------- */
    dessinerFiche(g, W, H, p) {
      // fond opaque : avant (0,98) on voyait en transparence les pièces derrière la fiche (image pâle sous le texte)
      rr(g, 4, 4, W - 8, H - 8, 34); g.fillStyle = '#faf8f2'; g.fill(); g.lineWidth = 6; g.strokeStyle = BLEU; g.stroke();
      g.save(); rr(g, 4, 4, W - 8, 150, 34); g.clip(); g.fillStyle = BLEU; g.fillRect(0, 0, W, 154); g.restore();
      // pastille du numéro à la couleur de la famille (comme sur le moteur et dans la liste)
      const fam = famille(p.id);
      g.fillStyle = fam.couleur; g.beginPath(); g.arc(92, 80, 52, 0, 2 * Math.PI); g.fill();
      g.lineWidth = 5; g.strokeStyle = '#ffffff'; g.stroke();
      g.fillStyle = TEXTE_PASTILLE; g.font = 'bold 50px Arial'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(p.num, 92, 82);
      g.fillStyle = '#fff'; g.textAlign = 'left'; g.font = 'bold 50px Arial';
      const tl = wrap(g, p.name, W - 200).slice(0, 2), deux = tl.length > 1;
      tl.forEach((l, i) => g.fillText(l, 168, deux ? 38 + i * 50 : 64));
      // nom de la famille, en petit, sous le titre
      g.fillStyle = '#d6e4f3'; g.font = 'bold 30px Arial';
      g.fillText('Famille : ' + (fam === AUTRES ? 'Autres' : fam.nom), 168, deux ? 128 : 114);
      let y = 205;
      const bloc = (titre, txt, max) => {
        g.textBaseline = 'alphabetic'; g.fillStyle = BLEU; g.font = 'bold 40px Arial'; g.fillText(titre, 40, y); y += 50;
        g.fillStyle = ENCRE; g.font = '41px Arial';
        wrap(g, txt, W - 80).slice(0, max).forEach(l => { g.fillText(l, 40, y); y += 49; });
        y += 24;
      };
      bloc('Rôle', p.role, 5);
      bloc('Matériau', p.material, 2);
      bloc('Lien avec le cours', p.courseLink, 3);
      if (p.model) bloc('Dans le modèle 3D', p.model, 2);
      g.fillStyle = '#b03a2e'; g.font = 'bold 30px Arial'; g.textAlign = 'center';
      g.fillText('PROVISOIRE — à valider par Pr. Najah', W / 2, H - 34);
    },

    /* ---------------- HTML : accueil, mode casque ---------------- */
    brancherHTML() {
      const $ = id => document.getElementById(id);
      $('b-3d').onclick = () => this.lancer(false);
      $('b-casque').onclick = () => this.lancer(true);
      $('b-xr').onclick = () => { this.lancer(false); this.el.enterVR(); };
      $('h-casque').onclick = () => this.setStereo(true);
      $('h-centre').onclick = () => this.recentrer();
      $('sortie').onclick = () => this.setStereo(false);
      this.el.addEventListener('enter-vr', () => { if (this.el.is('vr-mode') && this.el.renderer.xr.isPresenting) { this.mode = 'regard'; this.majUI();
        const s = this.el.renderer.xr.getSession(); if (s) s.addEventListener('select', () => this.activer()); } });
      this.el.addEventListener('exit-vr', () => { if (!this.el.systems.stereo.actif) { this.mode = 'souris'; this.majUI(); } });
    },
    permissionCapteurs() {
      const D = window.DeviceOrientationEvent;
      if (D && typeof D.requestPermission === 'function') {
        return D.requestPermission().then(r => { if (r === 'granted') this.el.emit('deviceorientationpermissiongranted'); return r; }).catch(() => 'erreur');
      }
      return Promise.resolve('inutile');
    },
    lancer(casque) {
      document.getElementById('accueil').style.display = 'none';
      document.body.classList.add('lance');
      const tactile = 'ontouchstart' in window;
      if (tactile && !casque) this.permissionCapteurs();
      if (casque) this.setStereo(true);
      else setTimeout(() => this.recentrer(), 300);
      this.majUI();
    },
    setStereo(on) {
      const st = this.el.systems.stereo;
      if (on) this.permissionCapteurs();
      st.actif = on; document.body.classList.toggle('stereo', on);
      this.mode = on ? 'regard' : 'souris';
      if (on) {
        try { if (navigator.wakeLock) navigator.wakeLock.request('screen').then(l => (this.wakeLock = l)).catch(() => {}); } catch (e) {}
        try { const d = document.documentElement; if (d.requestFullscreen) d.requestFullscreen().then(() => screen.orientation && screen.orientation.lock && screen.orientation.lock('landscape').catch(() => {})).catch(() => {}); } catch (e) {}
        setTimeout(() => this.recentrer(), 800);
      } else {
        if (this.wakeLock) { this.wakeLock.release().catch(() => {}); this.wakeLock = null; }
        if (document.fullscreenElement && document.exitFullscreen) document.exitFullscreen().catch(() => {});
      }
      this.majUI();
    },
    recentrer() {
      const cam = document.querySelector('#cam').object3D, rig = document.querySelector('#rig').object3D;
      rig.rotation.y = -cam.rotation.y;
    },

    /* ---------------- entrées : souris, toucher, clavier, manette ---------------- */
    brancherEntrees() {
      const sc = this.el;
      const pret = () => {
        const cv = sc.canvas; let down = null;
        cv.addEventListener('pointerdown', e => { down = { x: e.clientX, y: e.clientY }; this.sourisEnfoncee = true; if (e.pointerType === 'mouse') { this.pointeur = this.ndc(e); this.majSurvol(); } });
        window.addEventListener('pointerup', () => { this.sourisEnfoncee = false; });
        cv.addEventListener('pointermove', e => { if (e.pointerType === 'mouse') this.pointeur = this.ndc(e); });
        cv.addEventListener('pointerleave', () => { this.pointeur = null; });
        cv.addEventListener('pointerup', e => {
          if (!down) return; const bouge = Math.hypot(e.clientX - down.x, e.clientY - down.y); down = null;
          if (bouge > 10) return;
          if (this.mode === 'regard') { this.activer(); return; }       // bouton du casque = toucher l'écran
          this.pointeur = this.ndc(e); this.majSurvol(true); this.activer();
          if (e.pointerType !== 'mouse') this.pointeur = null;
        });
      };
      if (sc.canvas) pret(); else sc.addEventListener('renderstart', pret);
      window.addEventListener('keydown', e => {
        if (this.etat === 'chargement') return;
        const k = e.key;
        if (k === 'Enter' || k === ' ' || k === 'NumpadEnter') { this.activer(); e.preventDefault(); }
        else if (k === 'Escape' || k === 'Backspace') { this.retourOuFermer(); e.preventDefault(); }
        else if (k === 'r' || k === 'R') this.recentrer();
        else if (k === 'o' || k === 'O') this.action('ouvrir');
        else if (k === 'l' || k === 'L') this.action('liste');
        else if (k === 'v' || k === 'V') this.setStereo(!this.el.systems.stereo.actif);
        else if (k === '+' || k === '=') this.zoomPas(1.2);
        else if (k === '-' || k === '_') this.zoomPas(1 / 1.2);
        else if (k.startsWith('Arrow')) { this.touches = this.touches || {}; this.touches[k] = true; e.preventDefault(); }
      });
      window.addEventListener('keyup', e => { if (this.touches) this.touches[e.key] = false; });
    },
    ndc(e) {
      const r = this.el.canvas.getBoundingClientRect();
      return new THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
    },
    lireManette(dt) {
      const pads = navigator.getGamepads ? navigator.getGamepads() : [];
      let ax = 0, ay = 0;
      for (const p of pads) {
        if (!p || !p.connected) continue;
        const prec = this.manette.prec[p.index] || [];
        const b = i => p.buttons[i] && p.buttons[i].pressed, front = i => b(i) && !prec[i];
        if (front(0) || front(7) || front(5)) this.activer();
        if (front(1) || front(8)) this.retourOuFermer();
        if (front(3)) this.zoomPas(1.2);
        if (front(2)) this.zoomPas(1 / 1.2);
        if (front(9)) this.recentrer();
        const a0 = p.axes[0] || 0, a1 = p.axes[1] || 0;
        if (Math.abs(a0) > 0.3) ax += a0; if (Math.abs(a1) > 0.3) ay += a1;
        if (b(14)) ax -= 1; if (b(15)) ax += 1; if (b(12)) ay -= 1; if (b(13)) ay += 1;
        this.manette.prec[p.index] = p.buttons.map(x => x.pressed);
      }
      const T = this.touches || {};
      if (T.ArrowLeft) ax -= 1; if (T.ArrowRight) ax += 1; if (T.ArrowUp) ay -= 1; if (T.ArrowDown) ay += 1;
      if ((ax || ay) && this.insp) { this.insp.ry += ax * R.vitRot * dt; this.insp.rx += ay * R.vitRot * dt; this.insp.auto = 0; }
    },

    /* ---------------- survol / regard ---------------- */
    cibles() {
      const out = [];
      for (const b of this.boutons) if (!b.userData.etat.desact && visible(b)) out.push(b);
      if (this.etat === 'eclate' || this.etat === 'monte') {
        if (!this.listeOuverte && this.t === this.cible) {
          for (const m of this.pickables) if (visible(m)) out.push(m);
        }
      }
      return out;
    },
    majSurvol(force) {
      const sc = this.el, cam = sc.renderer.xr.isPresenting ? sc.renderer.xr.getCamera() : sc.camera;
      if (!cam) return;
      let hit = null;
      if (this.mode === 'regard') this.raycaster.setFromCamera({ x: 0, y: 0 }, cam);
      else if (this.pointeur) this.raycaster.setFromCamera(this.pointeur, cam);
      else { this.setSurvol(null); return; }
      if (this.mode === 'regard' && sc.renderer.xr.isPresenting) {
        const m = cam.matrixWorld; this.raycaster.ray.origin.setFromMatrixPosition(m);
        this.raycaster.ray.direction.set(0, 0, -1).transformDirection(m);
      }
      const it = this.raycaster.intersectObjects(this.cibles(), false);
      if (it.length) {
        const o = it[0].object;
        hit = o.userData.bouton ? o : (o.userData.badge ? 'g:' + o.userData.badge : 'g:' + o.userData.gid);
      }
      this.setSurvol(hit);
    },
    setSurvol(h) {
      if (h === this.survol) return;
      const ancien = this.survol;
      if (ancien && typeof ancien === 'object') { ancien.userData.set('survol', false); ancien.userData.set('progres', 0); ancien.scale.setScalar(1); }
      if (typeof ancien === 'string') this.surligner(ancien.slice(2), false);
      this.survol = h; this.tSurvol = 0; this.verrou = null;
      if (h && typeof h === 'object') { h.userData.set('survol', true); h.scale.setScalar(1.06); }
      if (typeof h === 'string') this.surligner(h.slice(2), true);
      if (!h || typeof h !== 'string') this.etiquette.visible = false;
    },
    surligner(gid, on) {
      const gr = this.groupes[gid]; if (!gr) return;
      gr.meshes.forEach(m => m.material.emissive && m.material.emissive.setHex(on ? 0x2a4f88 : 0x000000));
      if (gr.badge) gr.badge.userData.redraw(on);
      if (gr.trait) { gr.trait.material.color.setHex(on ? 0xf2b632 : 0xc9d4df); gr.trait.material.opacity = on ? 1 : 0.75; }
      if (on) {
        const p = this.pieces[gid], box = new THREE.Box3().setFromObject(gr.obj), c = box.getCenter(new V3());
        this.etiquette.userData.redraw(p.num + ' · ' + p.name);
        // au-dessus de la pièce (et au-dessus de son numéro quand celui-ci est en haut), un peu vers l'élève
        let y = box.max.y + 0.07;
        if (gr.badge && gr.coteBadge === 'haut' && this.badges.visible) y = gr.badge.position.y + R.eclate.badge / 2 + 0.065;
        const r = Math.hypot(c.x, c.z), k = Math.max(0.2, r - 0.25) / r, d = r * k;
        // le nom ne doit pas toucher le bandeau : sinon on le met sous la pièce
        const limite = this.basBandeau - 0.03;
        if (Math.atan2(y + 0.0425 - 1.6, d) > limite) y = box.min.y - 0.07;
        this.etiquette.position.set(c.x * k, y, c.z * k);
        this.etiquette.visible = true;
      }
    },

    /* ---------------- actions ---------------- */
    activer() {
      const h = this.survol;
      if (!h) return;
      if (typeof h === 'object') this.action(h.userData.action);
      else this.inspecter(h.slice(2));
      this.verrou = h;
    },
    action(a) {
      if (!a) return;
      if (a === 'ouvrir') { if (this.etat === 'inspect') return; this.cible = this.cible ? 0 : 1; this.listeOuverte = false; }
      else if (a === 'liste') { if (this.etat === 'inspect') this.fermerInspection(); this.listeOuverte = !this.listeOuverte; }
      else if (a === 'entrefer') { this.listeOuverte = false; this.inspecter('E'); }
      else if (a === 'centre') this.recentrer();
      else if (a === 'quitter') this.setStereo(false);
      else if (a === 'assistant') { this.setStereo(false); if (window.INDUCTA_CHAT) window.INDUCTA_CHAT.ouvrir(); }   // il faut un clavier pour écrire
      else if (a.startsWith('piece:')) { this.listeOuverte = false; this.inspecter(a.slice(6)); }
      else if (a === 'retour') { if (this.grand) this.basculerGrand(); else this.fermerInspection(); }
      else if (a === 'grand') this.basculerGrand();
      else if (a === 'anim') this.basculerAnim();
      else if (a === 'rg' || a === 'rd' || a === 'rh' || a === 'rb') this.rotPas(a);
      else if (a === 'zp') this.zoomPas(1.2);
      else if (a === 'zm') this.zoomPas(1 / 1.2);
      this.majUI();
    },
    retourOuFermer() {
      if (this.etat === 'inspect') this.action('retour');
      else if (this.listeOuverte) this.action('liste');
    },
    rotPas(a) { if (!this.insp) return; const s = 0.45; this.insp.auto = 0;
      if (a === 'rg') this.insp.ry -= s; if (a === 'rd') this.insp.ry += s; if (a === 'rh') this.insp.rx -= s; if (a === 'rb') this.insp.rx += s; },
    zoomPas(f) { if (this.insp) this.insp.zoom = clamp(this.insp.zoom * f, 0.45, 3.2); },
    continu(a, dt) {
      if (!this.insp) return;
      const v = R.vitRot * dt; this.insp.auto = 0;
      if (a === 'rg') this.insp.ry -= v; if (a === 'rd') this.insp.ry += v; if (a === 'rh') this.insp.rx -= v; if (a === 'rb') this.insp.rx += v;
      if (a === 'zp') this.insp.zoom = clamp(this.insp.zoom * (1 + 0.8 * dt), 0.45, 3.2);
      if (a === 'zm') this.insp.zoom = clamp(this.insp.zoom / (1 + 0.8 * dt), 0.45, 3.2);
    },

    inspecter(id) {
      const p = this.pieces[id]; if (!p) return;
      if (this.etat === 'inspect') { if (this.insp && this.insp.id === id) return; this.fermerInspection(true); }
      if (!p.zone && (this.cible !== 1 || this.t !== 1)) { this.cible = 1; this.attente = id; this.majUI(); return; }
      this.setSurvol(null);
      const sc = this.el.object3D, box = new THREE.Box3(), c = new V3(), s = new V3();
      let obj;
      if (p.zone) {
        obj = this.entrefer; obj.visible = true; obj.position.set(0, 0, 0); obj.rotation.set(0, 0, 0); obj.scale.setScalar(1);
        c.set(0, 1.47, -1.2); box.setFromObject(obj); box.getSize(s); this.pivot.position.copy(c); this.pivot.add(obj);
      } else {
        obj = this.groupes[id].obj;
        sc.updateMatrixWorld(true);
        box.setFromObject(obj); box.getCenter(c); box.getSize(s);
        this.pivot.position.copy(c); this.pivot.quaternion.identity(); this.pivot.scale.setScalar(1); this.pivot.updateMatrixWorld(true);
        this.sauve = { obj, parent: obj.parent, pos: obj.position.clone(), quat: obj.quaternion.clone(), sca: obj.scale.clone() };
        this.pivot.attach(obj);
        this.surligner(id, false);
      }
      const dim = Math.max(s.x, s.y, s.z) || 0.1;
      this.insp = { id, obj, de: c.clone(), k: 0, sens: 1, s1: R.tailleInspect / dim, rx: 0.25, ry: -0.5, zoom: 1, auto: 1, zone: !!p.zone };
      this.pivot.quaternion.identity();
      this.etat = 'inspect';
      this.fiche.userData.redraw(p);
      this.grand = false; this.anim = null; this.placerDessin(false);
      this.montrerDessin(p);
      this.majUI();
    },
    fermerInspection(immediat) {
      if (!this.insp) return;
      this.anim = null; this.grand = false; this.placerDessin(false);
      if (immediat) { this.insp.k = 0; this.finInspection(); return; }
      this.insp.sens = -1;
    },
    finInspection() {
      const I = this.insp; if (!I) return;
      if (I.zone) { this.entrefer.visible = false; this.el.object3D.add(this.entrefer); }
      else {
        const S = this.sauve; S.parent.add(S.obj);
        S.obj.position.copy(S.pos); S.obj.quaternion.copy(S.quat); S.obj.scale.copy(S.sca);
      }
      this.insp = null; this.etat = this.cible ? 'eclate' : 'monte';
      this.majUI();
    },
    montrerDessin(p) {
      const mat = this.cadreDessin.material;
      if (!p.drawing) { mat.map = this.videTex; mat.needsUpdate = true; return; }
      if (this.textures[p.id]) { mat.map = this.textures[p.id]; mat.needsUpdate = true; return; }
      mat.map = this.chargeTex; mat.needsUpdate = true;
      new THREE.TextureLoader().load(p.drawing, t => {
        t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; this.textures[p.id] = t;
        if (this.insp && this.insp.id === p.id && !this.anim) { mat.map = t; mat.needsUpdate = true; }
      }, undefined, () => {                                          // image introuvable : on le dit au lieu de rester sur « Chargement »
        if (this.insp && this.insp.id === p.id && !this.anim) { mat.map = this.videTex; mat.needsUpdate = true; }
      });
    },
    basculerAnim() {
      if (!this.insp) return;
      const nom = window.INDUCTA_ANIM.pourPiece[this.insp.id]; if (!nom) return;
      if (this.anim) { this.anim = null; this.montrerDessin(this.pieces[this.insp.id]); }
      else { this.anim = nom; this.tAnim = 0; this.cadreDessin.material.map = this.animTex; this.cadreDessin.material.needsUpdate = true; }
    },
    basculerGrand() { this.grand = !this.grand; this.placerDessin(this.grand); },
    placerDessin(grand) {
      const d = this.cadreDessin;
      const G = R.inspect.grand;
      if (grand) { d.position.set(0, G.y, -G.d); d.rotation.set(0, 0, 0); d.scale.setScalar(G.echelle);
        this.rangeeD.position.set(0, G.yBoutons, -G.d + 0.06); this.rangeeD.rotation.set(-0.45, 0, 0, 'YXZ'); }
      else { d.position.copy(this.posDessin.p); d.rotation.set(0, this.posDessin.r, 0); d.scale.setScalar(1);
        this.rangeeD.position.copy(this.posRangeeD.p); this.rangeeD.rotation.set(-0.3, this.posRangeeD.r, 0, 'YXZ'); }
    },

    /* ---------------- interface : textes et visibilités ---------------- */
    majUI() {
      if (!this.info) return;
      const st = this.el.systems.stereo.actif, regard = this.mode === 'regard';
      const ouvert = this.cible === 1;
      const B = this.bPrincipaux;
      B.ouvrir.userData.set('texte', ouvert ? 'Fermer' : 'Ouvrir'); B.ouvrir.userData.set('icone', ouvert ? 'fermer' : 'ouvrir');
      B.liste.userData.set('actif', this.listeOuverte);           // liste ouverte : bouton allumé (on referme avec le même bouton)
      B.assistant.visible = st; B.quitter.visible = st;           // en mode 3D, l'assistant reste le bouton HTML
      const vis = Object.values(B).filter(b => b.visible);
      vis.forEach((b, i) => b.position.set((i - (vis.length - 1) / 2) * R.barre.pas, 0, 0));
      this.rangee.visible = this.etat !== 'inspect';
      this.liste.visible = this.listeOuverte && this.etat !== 'inspect';
      this.ui.visible = this.etat === 'inspect';
      this.badges && (this.badges.visible = this.etat === 'eclate' && this.t === 1 && !this.listeOuverte);
      this.reticule.visible = regard;
      if (this.ui.visible && this.insp) {
        const a = window.INDUCTA_ANIM.pourPiece[this.insp.id];
        this.bAnim.visible = !!a;
        this.bAnim.userData.set('texte', this.anim ? 'Voir le dessin 2D' : 'Animation : ' + (a ? window.INDUCTA_ANIM.titres[a] : ''));
        this.bGrand.userData.set('texte', this.grand ? 'Réduire le dessin' : 'Agrandir le dessin');
        this.bGrand.userData.set('desact', false);
        this.fiche.visible = !this.grand; this.pivot.visible = !this.grand; this.rangeeI.visible = !this.grand;
      }
      // consigne courte, sur une ligne ; « Vise » en casque (regard), « Clique » à l'écran
      const v = regard ? 'Vise' : 'Clique';
      let txt;
      if (this.etat === 'chargement') txt = 'Chargement du moteur…';
      else if (this.etat === 'inspect' && this.insp) txt = this.grand ? 'Dessin agrandi · « Réduire le dessin » pour revenir' : '◀ ▲ ▼ ▶ tourner · − + zoom · « Retour » pour finir';
      else if (this.listeOuverte) txt = v + ' une pièce de la liste pour l\'ouvrir';
      else if (this.t !== this.cible) txt = ouvert ? 'Ouverture du moteur…' : 'Fermeture du moteur…';
      else if (!ouvert) txt = v + ' « Ouvrir » pour voir toutes les pièces du moteur';
      else txt = v + ' une pièce ou un numéro · petites pièces : « Liste »';
      this.info.userData.redraw(txt);
    },

    /* ---------------- vue éclatée ---------------- */
    appliquerEclate(t) {
      const U = this.nPas - 1 + 4, e = ease(t);
      for (const gr of Object.values(this.groupes)) {
        const l = ease(clamp((t * U - gr.pas) / 4, 0, 1));
        for (const n of gr.noeuds) {
          n.o.position.set(n.base.x + n.d.x * l, n.base.y + n.d.y * l, n.base.z + n.d.z * l);
          const w = Math.max(e, l);                                    // passage sur l'arc
          if (n.off) n.o.position.addScaledVector(n.off, w);
          if (n.yaw) n.o.quaternion.copy(n.q0).premultiply(QY.setFromAxisAngle(AXE_Y, n.yaw * w));
        }
      }
      this.racine.position.set(this.racineBase.x + this.decalage.x * e, this.racineBase.y + this.decalage.y * e, this.racineBase.z + this.decalage.z * e);
      if (this.pose1) {                                              // le moteur grandit en s'ouvrant
        const o = this.ent.object3D;
        o.position.lerpVectors(this.pose0.p, this.pose1.p, e);
        o.scale.setScalar(this.pose0.s + (this.pose1.s - this.pose0.s) * e);
        // aucune pièce ne doit entrer dans l'établi pendant l'ouverture (ex. boulons de pied PV)
        o.updateMatrixWorld(true);
        const bas = BOITE.setFromObject(this.racine).min.y;
        if (bas < 0.765) o.position.y += 0.765 - bas;
      }
    },

    /* ---------------- boucle ---------------- */
    tick(time, dtm) {
      if (this.etat === 'chargement' || !this.info) return;
      const dt = Math.min(dtm || 16, 60) / 1000; this.horloge += dt; this.frame++;
      // ouverture / fermeture
      if (this.t !== this.cible) {
        this.t = clamp(this.t + (this.cible > this.t ? 1 : -1) * dt / R.dureeEclate, 0, 1);
        this.appliquerEclate(this.t);
        if (this.t === this.cible) {
          if (this.etat !== 'inspect') this.etat = this.cible ? 'eclate' : 'monte';
          this.majUI();
          if (this.attente && this.t === 1) { const id = this.attente; this.attente = null; this.inspecter(id); }
        } else if (this.frame % 15 === 0) this.majUI();
        if (this.etat !== 'inspect') this.etat = this.cible ? 'eclate' : 'monte';
      }
      // badges et étiquette face à la caméra
      const cam = this.el.camera, pc = new V3();
      if (cam) {
        cam.getWorldPosition(pc);
        if (this.badges.visible) this.badges.children.forEach(b => { if (b.userData.badge || b.userData.face) b.lookAt(pc); });
        if (this.etiquette.visible) this.etiquette.lookAt(pc);
      }
      // manette / clavier
      this.lireManette(dt);
      // survol (20 fois par seconde suffit)
      if (this.frame % 3 === 0) this.majSurvol();
      const h = this.survol;
      if (h) {
        this.tSurvol += dt;
        const estBouton = typeof h === 'object';
        if (estBouton && h.userData.continu && this.tSurvol > R.repeatDelai && (this.mode === 'regard' || this.sourisEnfoncee)) this.continu(h.userData.action, dt);
        if (this.mode === 'regard' && this.verrou !== h && !(estBouton && h.userData.continu)) {
          const f = estBouton ? R.fuseBouton : R.fusePiece, k = clamp(this.tSurvol / f, 0, 1);
          this.majAnneau(k);
          if (estBouton) h.userData.set('progres', Math.round(k * 20) / 20);
          if (k >= 1) { this.activer(); this.majAnneau(0); if (estBouton) h.userData.set('progres', 0); }
        } else this.majAnneau(0);
      } else this.majAnneau(0);
      // inspection
      const I = this.insp;
      if (I) {
        I.k = clamp(I.k + I.sens * dt / 0.7, 0, 1);
        const e = ease(I.k);
        this.pivot.position.lerpVectors(I.de, R.posInspect, e);
        if (I.auto && I.sens > 0) I.ry += R.autoRot * dt * Math.min(1, I.auto += dt * 0.2);
        const sc = 1 + (I.s1 * I.zoom - 1) * e;
        this.pivot.scale.setScalar(sc);
        this.pivot.rotation.set(I.rx * e, I.ry * e, 0, 'YXZ');
        if (I.sens < 0 && I.k === 0) this.finInspection();
      }
      // animation pédagogique
      if (this.anim && this.ui.visible) {
        this.tAnim += dt;
        if (this.frame % 2 === 0) {
          window.INDUCTA_ANIM.fonctions[this.anim](this.animCanvas.getContext('2d'), 1200, 800, this.tAnim);
          this.animTex.needsUpdate = true;
        }
      }
    },
    majAnneau(k) {
      const q = Math.round(k * 30) / 30;
      if (q === this.kAnneau) return; this.kAnneau = q;
      this.anneau.visible = q > 0;
      if (q > 0) { this.anneau.geometry.dispose(); this.anneau.geometry = new THREE.RingGeometry(0.011, 0.015, 32, 1, 0, q * 2 * Math.PI); }
    }
  });
})();
