/* Configuração do login do Noticiário Oeirense (Firebase, plano grátis Spark).
   Estes dados NÃO são secretos: o Firebase foi feito para que fiquem no site.
   A segurança vem dos "domínios autorizados" configurados no console do Firebase.
   Cole aqui o bloco firebaseConfig que o Firebase mostrar (passo 5 do guia). */
export const CONFIG = {
  apiKey: "AIzaSyBInygHzY2Vi3mOChBv03-QerzW8UpK0gk",
  authDomain: "noticiario-oeirense.firebaseapp.com",
  projectId: "noticiario-oeirense",
  appId: "1:215822199008:web:64cbede616ea9929b38885"
};
/* Impressão digital (SHA-256) do e-mail do administrador, em minúsculas. O e-mail em si não fica no site.
   Só serve para mostrar o atalho do painel; o painel continua pedindo a chave do GitHub. */
export const ADMIN_HASH = "968f03c1d6d3292198d07f36e01bd208ba998b821ce682da0001f866d92a22da";
