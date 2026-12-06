/* Compteur d'images par seconde (fps) — désactivé par défaut.
 * Activer : ajouter ?fps=1 à l'adresse (ex. index.html?fps=1).
 * Affiche la moyenne sur 1 s et la pire image (en ms), en petit en haut à gauche,
 * et aussi devant les yeux en mode VR (texte attaché à la caméra #cam).
 * Couleur : vert ≥ 55 fps, orange ≥ 40, rouge en dessous.
 */
(function () {
  if (new URLSearchParams(location.search).get('fps') !== '1') return;

  AFRAME.registerComponent('compteur-fps', {
    init: function () {
      this.n = 0; this.debut = 0; this.pire = 0;
      var d = this.div = document.createElement('div');
      d.style.cssText = 'position:fixed;top:4px;left:4px;z-index:9999;padding:2px 6px;' +
        'font:12px/1.3 monospace;color:#fff;background:rgba(0,0,0,.55);border-radius:4px;pointer-events:none';
      d.textContent = '… fps';
      document.body.appendChild(d);
      var cam = document.getElementById('cam') || this.el.camera && this.el.camera.el;
      if (cam) {
        var t = this.texte = document.createElement('a-entity');
        t.setAttribute('position', '0 -0.32 -1');
        t.setAttribute('text', 'value: ... fps; align: center; width: 0.9; color: #FFFFFF');
        t.setAttribute('visible', false);
        cam.appendChild(t);
        var self = this;
        this.el.addEventListener('enter-vr', function () { self.texte.setAttribute('visible', true); });
        this.el.addEventListener('exit-vr', function () { self.texte.setAttribute('visible', false); });
      }
    },
    tick: function (t, dt) {
      if (!this.debut) { this.debut = t; return; }
      this.n++;
      if (dt > this.pire) this.pire = dt;
      var duree = t - this.debut;
      if (duree < 1000) return;
      var fps = Math.round(this.n * 1000 / duree);
      var msg = fps + ' fps · pire ' + Math.round(this.pire) + ' ms';
      var coul = fps >= 55 ? '#4ADE80' : fps >= 40 ? '#FBBF24' : '#F87171';
      this.div.textContent = msg;
      this.div.style.color = coul;
      if (this.texte) this.texte.setAttribute('text', { value: msg, color: coul });
      this.n = 0; this.debut = t; this.pire = 0;
    },
    remove: function () {
      this.div.remove();
      if (this.texte) this.texte.remove();
    }
  });

  document.addEventListener('DOMContentLoaded', function () {
    var scene = document.querySelector('a-scene');
    if (scene) scene.setAttribute('compteur-fps', '');
  });
})();
