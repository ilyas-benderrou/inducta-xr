/* Page de test de l'atelier (atelier-test.html) — n'est pas chargé par l'application.
 * Réutilise tels quels le système « stereo » et le composant « env-light » de js/inducta.js.
 */
(function () {
  'use strict';

  /* Panorama : matériau « unlit », couleurs de l'image sans tone mapping (sinon ACES l'assombrit). */
  AFRAME.registerComponent('panorama-brut', {
    init() {
      this.el.addEventListener('model-loaded', () => {
        this.el.getObject3D('mesh').traverse(o => {
          if (o.material) { o.material.toneMapped = false; o.material.needsUpdate = true; o.frustumCulled = false; }
        });
      });
    }
  });

  /* Pose un modèle : centré en x / z, le dessous à la hauteur y (le moteur sur le plateau de l'établi). */
  AFRAME.registerComponent('poser-sur', {
    schema: { x: { default: 0 }, y: { default: 0.9 }, z: { default: 0 } },
    init() {
      this.el.addEventListener('model-loaded', () => {
        const o = this.el.object3D, b = new THREE.Box3(), c = new THREE.Vector3();
        o.position.set(0, 0, 0); o.updateMatrixWorld(true);
        b.setFromObject(o); b.getCenter(c);
        o.position.set(this.data.x - c.x, this.data.y - b.min.y, this.data.z - c.z);
      });
    }
  });

  /* Joue des animations du GLB en boucle (le robot : « flotter », « cligner »). */
  AFRAME.registerComponent('jouer-clips', {
    schema: { noms: { type: 'array', default: [] } },
    init() {
      this.el.addEventListener('model-loaded', () => {
        const m = this.el.getObject3D('mesh'), clips = m.animations || [];
        this.mixer = new THREE.AnimationMixer(m);
        this.data.noms.forEach(n => {
          const c = THREE.AnimationClip.findByName(clips, n);
          if (c) this.mixer.clipAction(c).play();
        });
      });
    },
    tick(t, dt) { if (this.mixer) this.mixer.update(Math.min(dt, 100) / 1000); }
  });

  /* Accueil, mode 3D / mode casque, recentrer (même logique que l'application). */
  AFRAME.registerComponent('atelier-test', {
    init() {
      const $ = id => document.getElementById(id);
      const items = Array.from(document.querySelectorAll('a-asset-item'));
      let n = 0;
      const pret = () => {
        $('chargement').textContent = 'Atelier chargé.';
        ['b-3d', 'b-casque'].forEach(id => ($(id).disabled = false));
      };
      items.forEach(it => it.addEventListener('loaded', () => {
        n++; $('pc').textContent = Math.round(100 * n / items.length) + ' %';
      }));
      if (this.el.hasLoaded) pret(); else this.el.addEventListener('loaded', pret);
      this.el.object3D.environmentIntensity = 0.5;      // reflets d'env-light à 50 % (sinon le bois sort trop clair)
      $('b-3d').onclick = () => this.lancer(false);
      $('b-casque').onclick = () => this.lancer(true);
      $('h-casque').onclick = () => this.setStereo(true);
      $('h-centre').onclick = () => this.recentrer();
      $('sortie').onclick = () => this.setStereo(false);
      window.addEventListener('keydown', e => {
        if (e.key === 'r' || e.key === 'R') this.recentrer();
        else if (e.key === 'v' || e.key === 'V') this.setStereo(!this.el.systems.stereo.actif);
      });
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
      if ('ontouchstart' in window && !casque) this.permissionCapteurs();
      if (casque) this.setStereo(true); else setTimeout(() => this.recentrer(), 300);
    },
    setStereo(on) {
      const st = this.el.systems.stereo;
      if (on) this.permissionCapteurs();
      st.actif = on; document.body.classList.toggle('stereo', on);
      const fps = document.querySelector('#cam [text]');           // compteur ?fps=1 devant les yeux
      if (fps) fps.setAttribute('visible', on);
      if (on) {
        try { if (navigator.wakeLock) navigator.wakeLock.request('screen').then(l => (this.wakeLock = l)).catch(() => {}); } catch (e) {}
        try { const d = document.documentElement; if (d.requestFullscreen) d.requestFullscreen().then(() => screen.orientation && screen.orientation.lock && screen.orientation.lock('landscape').catch(() => {})).catch(() => {}); } catch (e) {}
        setTimeout(() => this.recentrer(), 800);
      } else {
        if (this.wakeLock) { this.wakeLock.release().catch(() => {}); this.wakeLock = null; }
        if (document.fullscreenElement && document.exitFullscreen) document.exitFullscreen().catch(() => {});
      }
    },
    recentrer() {
      const cam = document.querySelector('#cam').object3D, rig = document.querySelector('#rig').object3D;
      rig.rotation.y = -cam.rotation.y;
    }
  });
})();
