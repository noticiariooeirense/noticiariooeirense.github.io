/* Login de leitores do Noticiário Oeirense: criar conta (nome de usuário, e-mail e senha), entrar, trocar senha e excluir conta. */
import { CONFIG, ADMIN_HASH } from "./conta-config.js";

const $ = s => document.querySelector(s);
const telas = ["#vCarregando", "#vDesligado", "#vEntrar", "#vCriar", "#vEsqueci", "#vConta"];
export function mostrar(id) { telas.forEach(t => { const el = $(t); if (el) el.hidden = t !== id; }); aviso(""); const el = $(id); const h = el && el.querySelector("h1"); if (h) h.focus(); }
export function aviso(txt, tipo) { const a = $("#aviso"); a.textContent = txt || ""; a.className = txt ? "msg " + (tipo || "in") : ""; }

const ERROS = {
  "auth/invalid-email": "Esse e-mail não parece válido.",
  "auth/missing-password": "Digite a senha.",
  "auth/weak-password": "A senha precisa ter pelo menos 8 caracteres.",
  "auth/email-already-in-use": "Já existe uma conta com esse e-mail. Tente entrar ou recuperar a senha.",
  "auth/invalid-credential": "E-mail ou senha incorretos.",
  "auth/wrong-password": "E-mail ou senha incorretos.",
  "auth/user-not-found": "E-mail ou senha incorretos.",
  "auth/too-many-requests": "Muitas tentativas. Espere alguns minutos e tente de novo.",
  "auth/network-request-failed": "Sem internet. Confira a conexão e tente de novo.",
  "auth/requires-recent-login": "Por segurança, digite a sua senha de novo para continuar.",
  "auth/operation-not-allowed": "O cadastro ainda não foi liberado pela redação. Tente mais tarde.",
  "auth/admin-restricted-operation": "O cadastro ainda não foi liberado pela redação. Tente mais tarde.",
  "auth/configuration-not-found": "O cadastro ainda não foi liberado pela redação. Tente mais tarde.",
  "auth/unauthorized-domain": "Este endereço do site ainda não foi liberado no login. Tente mais tarde.",
  "auth/user-disabled": "Esta conta foi suspensa pela moderação por causa do nome de usuário. Fale com a redação pelo WhatsApp."
};
export const erro = e => ERROS[e && e.code] || ("Não deu certo agora. Tente de novo em instantes." + (e && e.code ? " (código: " + String(e.code).replace(/[^a-z0-9/_-]/gi, "") + ")" : ""));

export function validarCadastro(nome, email, senha, senha2, aceite) {
  if (!/^[A-Za-zÀ-ÿ0-9_.]{3,20}$/.test(nome)) return "O nome de usuário precisa ter de 3 a 20 letras, números, ponto ou _ (sem espaço).";
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)) return "Esse e-mail não parece válido.";
  if (senha.length < 8) return "A senha precisa ter pelo menos 8 caracteres.";
  if (senha !== senha2) return "As duas senhas não são iguais.";
  if (!aceite) return "Para criar a conta, marque que leu e aceita os termos e a política de privacidade.";
  return "";
}

/* robô moderador: nomes com palavrão, ofensa ou que imitam a redação/autoridades são barrados */
const LEET = { "0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "8": "b", "@": "a", "$": "s" };
const sem = s => String(s || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
const limpa = s => sem(s).replace(/[0134578@$]/g, c => LEET[c]);
const um = s => s.replace(/(.)\1+/g, "$1");
const dois = s => s.replace(/(.)\1{2,}/g, "$1$1");
function checa(n, L) {
  const tokens = n.split(/[^a-z]+/).filter(Boolean).map(um), cola = n.replace(/[^a-z]/g, ""), junto = um(cola);
  if ((L.raizes || []).some(r => dois(cola).includes(sem(r)))) return "ofensivo";
  if ((L.inteiras || []).some(w => { const x = um(sem(w)); return tokens.includes(x) || junto === x; })) return "ofensivo";
  if ((L.reservados || []).some(r => junto.includes(um(sem(r))))) return "reservado";
  return false;
}
export function nomeProibido(nome, L) {
  if (!L) return false;
  return checa(limpa(nome), L) || checa(sem(nome), L);
}
let LISTA = null;
// Lista de reserva, usada se o arquivo moderacao.json não carregar (sem internet, por exemplo).
const RESERVA = { raizes: ["porra", "caralh", "buceta", "viad", "puta", "merd", "cuzao", "arrombad", "nazi", "hitler"], inteiras: ["cu", "fdp", "pnc", "vsf", "tnc"],
  reservados: ["admin", "administrador", "moderador", "noticiario", "noticiariooeirense", "redacao", "suporte", "oficial", "prefeito", "prefeitura", "policia", "juiz", "claude"] };
const carregarLista = () => LISTA ? Promise.resolve(LISTA)
  : fetch("moderacao.json", { cache: "no-cache" }).then(r => r.json()).then(j => (LISTA = j)).catch(() => RESERVA);

export async function ehAdmin(user) {
  if (!user || !user.email || !ADMIN_HASH || !globalThis.crypto || !crypto.subtle) return false;
  const b = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(String(user.email).trim().toLowerCase()));
  return [...new Uint8Array(b)].map(x => x.toString(16).padStart(2, "0")).join("") === ADMIN_HASH;
}
const marcarAdmin = user => { $("#admin").hidden = true; ehAdmin(user).then(a => { $("#admin").hidden = !a; }).catch(() => {}); };

export async function iniciar(fb) {
  if (!CONFIG.apiKey || !CONFIG.authDomain) { mostrar("#vDesligado"); return null; }
  const app = fb.initializeApp(CONFIG);
  const auth = fb.getAuth(app);
  auth.languageCode = "pt-BR";
  const volta = { url: location.origin + location.pathname };
  const ocupado = async (botao, f) => { botao.disabled = true; try { await f(); } catch (e) { aviso(erro(e), "er"); } finally { botao.disabled = false; } };

  fb.onAuthStateChanged(auth, async user => {
    if (!user) { mostrar("#vEntrar"); return; }
    try { await user.reload(); } catch (e) {}
    $("#nomeConta").textContent = user.displayName || "leitor";
    $("#emailConta").textContent = user.email;
    marcarAdmin(user);
    mostrar("#vConta");
  });

  $("#fEntrar").onsubmit = ev => { ev.preventDefault(); const b = ev.submitter || $("#fEntrar button");
    ocupado(b, () => fb.signInWithEmailAndPassword(auth, $("#eEmail").value.trim(), $("#eSenha").value)); };

  $("#fCriar").onsubmit = ev => { ev.preventDefault(); const b = ev.submitter || $("#fCriar button");
    const nome = $("#cNome").value.trim(), email = $("#cEmail").value.trim(), s1 = $("#cSenha").value, s2 = $("#cSenha2").value;
    const p = validarCadastro(nome, email, s1, s2, $("#cAceite").checked);
    if (p) { aviso(p, "er"); return; }
    ocupado(b, async () => {
      const proib = nomeProibido(nome, await carregarLista());
      if (proib) { aviso(proib === "reservado" ? "Esse nome de usuário imita a redação ou uma autoridade. Escolha outro." : "Esse nome de usuário não é permitido. Escolha um nome sem palavrão ou ofensa.", "er"); return; }
      const r = await fb.createUserWithEmailAndPassword(auth, email, s1);
      await fb.updateProfile(r.user, { displayName: nome });
      $("#nomeConta").textContent = nome; $("#emailConta").textContent = email; marcarAdmin(r.user);
      mostrar("#vConta"); aviso("Conta criada! Bem-vindo, " + nome + ".", "ok"); }); };

  $("#fEsqueci").onsubmit = ev => { ev.preventDefault(); const b = ev.submitter || $("#fEsqueci button");
    ocupado(b, async () => {
      try { await fb.sendPasswordResetEmail(auth, $("#rEmail").value.trim(), volta); } catch (e) { if (e && e.code !== "auth/user-not-found") throw e; }
      aviso("Se existir uma conta com esse e-mail, mandamos um link para criar uma senha nova. Olhe também o spam.", "ok"); }); };

  document.querySelectorAll("[data-sair]").forEach(b => b.onclick = () => fb.signOut(auth));
  $("#fExcluir").onsubmit = ev => { ev.preventDefault(); const b = ev.submitter || $("#fExcluir button");
    if (!confirm("Excluir a sua conta para sempre? Isso não pode ser desfeito.")) return;
    ocupado(b, async () => { const u = auth.currentUser;
      await fb.reauthenticateWithCredential(u, fb.EmailAuthProvider.credential(u.email, $("#xSenha").value));
      await fb.deleteUser(u); aviso("Sua conta foi excluída, junto com o seu e-mail cadastrado.", "ok"); }); };
  document.querySelectorAll("[data-ir]").forEach(a => a.onclick = ev => { ev.preventDefault(); mostrar(a.dataset.ir); });
  return auth;
}
