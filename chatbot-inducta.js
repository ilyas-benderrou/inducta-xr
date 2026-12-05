// Chatbot INDUCTA — fenêtre de questions sur le moteur asynchrone
// Utilisation : copier ce fichier dans le dossier du site (inducta-xr)
// puis ajouter dans index.html, juste avant </body> :
//   <script src="chatbot-inducta.js"></script>

(function () {
  const URL_CHATBOT = "https://chatbot-moteur.ilyasrika002.workers.dev/";

  const style = document.createElement("style");
  style.textContent = `
    #ind-btn { position:fixed; right:16px; bottom:16px; z-index:9999;
      background:#1d4ed8; color:#fff; border:none; border-radius:24px;
      padding:12px 18px; font:600 15px sans-serif; cursor:pointer; }
    #ind-box { position:fixed; right:16px; bottom:70px; z-index:9999;
      width:min(340px, 92vw); height:420px; display:none; flex-direction:column;
      background:#fff; border-radius:12px; box-shadow:0 6px 24px rgba(0,0,0,.25);
      font:14px sans-serif; overflow:hidden; }
    #ind-head { background:#1d4ed8; color:#fff; padding:10px 12px; font-weight:600; }
    #ind-msgs { flex:1; overflow-y:auto; padding:10px; background:#f5f7fb; }
    .ind-m { margin:6px 0; padding:8px 10px; border-radius:10px; max-width:85%;
      line-height:1.4; white-space:pre-wrap; }
    .ind-u { background:#1d4ed8; color:#fff; margin-left:auto; }
    .ind-b { background:#fff; color:#111; border:1px solid #e2e6ef; }
    #ind-form { display:flex; border-top:1px solid #e2e6ef; }
    #ind-in { flex:1; border:none; padding:10px; font:14px sans-serif; outline:none; }
    #ind-send { border:none; background:#1d4ed8; color:#fff; padding:0 14px; cursor:pointer; }
  `;
  document.head.appendChild(style);

  const btn = document.createElement("button");
  btn.id = "ind-btn";
  btn.textContent = "Assistant moteur";

  const box = document.createElement("div");
  box.id = "ind-box";
  box.innerHTML = `
    <div id="ind-head">Assistant INDUCTA — moteur asynchrone</div>
    <div id="ind-msgs"></div>
    <form id="ind-form">
      <input id="ind-in" maxlength="500" placeholder="Pose ta question..." autocomplete="off">
      <button id="ind-send" type="submit">Envoyer</button>
    </form>`;

  document.body.appendChild(btn);
  document.body.appendChild(box);

  const msgs = box.querySelector("#ind-msgs");
  const input = box.querySelector("#ind-in");

  // Empêche les contrôles 3D (inducta.js) de capter Espace, Entrée, Retour arrière et flèches
  ["keydown", "keyup", "keypress"].forEach((t) =>
    input.addEventListener(t, (e) => e.stopPropagation())
  );

  function ajouter(texte, classe) {
    const d = document.createElement("div");
    d.className = "ind-m " + classe;
    d.textContent = texte;
    msgs.appendChild(d);
    msgs.scrollTop = msgs.scrollHeight;
    return d;
  }

  ajouter("Bonjour ! Pose-moi une question sur le moteur asynchrone.", "ind-b");

  btn.addEventListener("click", () => {
    box.style.display = box.style.display === "flex" ? "none" : "flex";
    if (box.style.display === "flex") input.focus();
  });

  // Utilisé par le bouton 3D « Assistant » du mode casque (inducta.js)
  window.INDUCTA_CHAT = {
    ouvrir() { box.style.display = "flex"; input.focus(); },
  };

  box.querySelector("#ind-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const question = input.value.trim();
    if (!question) return;
    input.value = "";
    ajouter(question, "ind-u");
    const attente = ajouter("...", "ind-b");
    try {
      const r = await fetch(URL_CHATBOT, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question }),
      });
      const data = await r.json();
      attente.textContent = data.reponse || data.erreur || "Pas de réponse.";
    } catch (err) {
      attente.textContent = "Connexion impossible. Réessaie plus tard.";
    }
  });
})();
