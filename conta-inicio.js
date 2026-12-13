import { iniciar, mostrar, aviso } from "./conta.js";

const SDK = "https://www.gstatic.com/firebasejs/11.10.0/";
Promise.all([import(SDK + "firebase-app.js"), import(SDK + "firebase-auth.js")])
  .then(([app, auth]) => iniciar({ ...app, ...auth }))
  .catch(e => {
    mostrar("#vEntrar");
    aviso("Não consegui carregar o login (" + ((e && (e.code || e.name)) || "erro") + "). Confira a internet e toque em Tentar de novo.", "er");
  });
