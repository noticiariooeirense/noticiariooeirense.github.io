// Liga e desliga as notificações de notícia nova neste aparelho.
// O aparelho ganha um código do Firebase (token) que fica guardado no Firestore, na coleção "inscritos".
// O robô do GitHub manda a notificação para esses códigos. Nenhum nome, e-mail ou localização é guardado.
import { CONFIG as firebaseConfig } from "./conta-config.js";
import { VAPID } from "./notif-config.js";

const SDK = "https://www.gstatic.com/firebasejs/11.10.0/";
const CHAVE = "no-notif";

export const pronto = () => !!(VAPID && firebaseConfig && firebaseConfig.apiKey);
export const suportado = () => "serviceWorker" in navigator && "PushManager" in window && "Notification" in window;
export const iphone = () => /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
export const instalado = () => (window.matchMedia && matchMedia("(display-mode: standalone)").matches) || navigator.standalone === true;
export const ligado = () => { try { return localStorage.getItem(CHAVE) === "1" && Notification.permission === "granted"; } catch (e) { return false; } };

async function hash(t) {
  const b = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(t));
  return [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, "0")).join("");
}
const doc = id => `https://firestore.googleapis.com/v1/projects/${firebaseConfig.projectId}/databases/(default)/documents/inscritos/${id}?key=${encodeURIComponent(firebaseConfig.apiKey)}`;

async function mensageria() {
  const reg = await navigator.serviceWorker.register("sw.js");
  await navigator.serviceWorker.ready;
  const app = await import(SDK + "firebase-app.js");
  const msg = await import(SDK + "firebase-messaging.js");
  const a = app.getApps().length ? app.getApp() : app.initializeApp(firebaseConfig);
  return { m: msg.getMessaging(a), msg, reg };
}

export async function ligar() {
  if (!pronto()) throw new Error("as notificações ainda não foram ativadas pelo Noticiário");
  if (!suportado()) throw new Error(iphone() && !instalado() ? "no iPhone, primeiro adicione o Noticiário à Tela de Início" : "este aparelho não aceita notificações");
  const p = await Notification.requestPermission();
  if (p !== "granted") throw new Error("você não deu permissão de notificação. Libere nas configurações do aparelho");
  const { m, msg, reg } = await mensageria();
  const token = await msg.getToken(m, { vapidKey: VAPID, serviceWorkerRegistration: reg });
  if (!token) throw new Error("o aparelho não gerou o código de notificação");
  const r = await fetch(doc(await hash(token)), { method: "PATCH", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ fields: { t: { stringValue: token }, em: { timestampValue: new Date().toISOString() } } }) });
  if (!r.ok) throw new Error("não consegui registrar o aparelho (código " + r.status + ")");
  localStorage.setItem(CHAVE, "1");
}

export async function desligar() {
  try {
    const { m, msg, reg } = await mensageria();
    const token = await msg.getToken(m, { vapidKey: VAPID, serviceWorkerRegistration: reg }).catch(() => "");
    if (token) { await fetch(doc(await hash(token)), { method: "DELETE" }).catch(() => {}); await msg.deleteToken(m).catch(() => {}); }
  } finally { localStorage.removeItem(CHAVE); }
}
