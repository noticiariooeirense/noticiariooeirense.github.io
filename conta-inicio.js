import * as app from "https://www.gstatic.com/firebasejs/11.10.0/firebase-app.js";
import * as auth from "https://www.gstatic.com/firebasejs/11.10.0/firebase-auth.js";
import { iniciar, mostrar, aviso } from "./conta.js";
iniciar({ ...app, ...auth }).catch(() => { mostrar("#vEntrar"); aviso("Não consegui carregar o login. Confira a internet e recarregue a página.", "er"); });
