import { iniciar, msg } from "./painel.js";
const SDK = "https://www.gstatic.com/firebasejs/11.10.0/";
Promise.all([import(SDK + "firebase-app.js"), import(SDK + "firebase-auth.js")])
  .then(([app, auth]) => iniciar({ ...app, ...auth }))
  .catch(e => { document.querySelector("#tCarrega").hidden = false; msg("Não consegui abrir o painel (" + ((e && (e.code || e.name)) || "erro") + "). Recarregue a página.", "er"); });
