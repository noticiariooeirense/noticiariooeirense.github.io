// Painel do administrador: entra com a conta do site e manda ordens para os robôs.
// As ordens vão para o Firestore (coleção "comandos"); só a conta do administrador pode criar ordens.
// O robô de notícias lê as ordens a cada 2 minutos e aplica no site.
import { CONFIG } from "./conta-config.js";
import { ehAdmin, erro } from "./conta.js";

const SDK = "https://www.gstatic.com/firebasejs/11.10.0/";
const $ = s => document.querySelector(s);
const esc = s => String(s == null ? "" : s).replace(/[&<>"']/g, m => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[m]));
const okU = u => /^https:\/\//i.test(String(u || ""));
const okP = p => /^n\/[0-9]+-[a-z0-9-]+\.html$/.test(String(p || ""));
const EDITORIAS = ["Cidade", "Política", "Polícia", "Saúde", "Educação", "Economia", "Cultura", "Esporte", "Região"];
let fb = null, auth = null, D = { noticias: [], pendentes: [] }, enviados = {};

export function msg(t, tipo) { const a = $("#msg"); a.textContent = t || ""; a.className = t ? "msg " + (tipo || "in") : "msg"; if (t && a.scrollIntoView) a.scrollIntoView({ block: "nearest" }); }
const tela = id => ["#tCarrega", "#tEntrar", "#tNao", "#tPainel"].forEach(t => { $(t).hidden = t !== id; });

function campos(o) {
  const f = {};
  for (const [k, v] of Object.entries(o)) {
    if (v === undefined || v === null || v === "") continue;
    f[k] = typeof v === "number" ? { integerValue: String(v) } : { stringValue: String(v) };
  }
  f.em = { timestampValue: new Date().toISOString() };
  return { fields: f };
}

export async function ordem(o, rotulo, botao) {
  const u = auth && auth.currentUser;
  if (!u) { msg("Entre de novo na sua conta.", "er"); return false; }
  if (botao) botao.disabled = true;
  try {
    const tok = await u.getIdToken();
    const url = `https://firestore.googleapis.com/v1/projects/${CONFIG.projectId}/databases/(default)/documents/comandos?key=${encodeURIComponent(CONFIG.apiKey)}`;
    const r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json", Authorization: "Bearer " + tok }, body: JSON.stringify(campos(o)) });
    if (r.status === 403 || r.status === 404) {
      msg("O banco do painel ainda não está ligado no Firebase. Faça o passo do Firestore e tente de novo.", "er");
      return false;
    }
    if (!r.ok) throw new Error("código " + r.status);
    msg("Feito: " + rotulo + ". O robô aplica em até 2 minutos e o site mostra em até 8.", "ok");
    return true;
  } catch (e) {
    msg("Não deu certo agora (" + (e && e.message || "erro") + "). Confira a internet e tente de novo.", "er");
    return false;
  } finally { if (botao) botao.disabled = false; }
}

function linhaNoticia(n, pend) {
  const id = esc(n.id), ap = enviados["ap" + n.id], ap2 = enviados["del" + n.id];
  const fonte = okU(n.u) ? ` · <a href="${esc(n.u)}" target="_blank" rel="noopener">matéria original</a>` : "";
  const ver = okP(n.p) && !pend ? ` · <a href="${esc(n.p)}" target="_blank" rel="noopener">ver no site</a>` : "";
  const mot = (n.motivo || []).length ? `<small class="mot">Motivo: ${(n.motivo || []).map(esc).join(" · ")}</small>` : "";
  const tags = (n.ex ? '<span class="tg">SUA</span> ' : "") + (n.dest ? '<span class="tg">DESTAQUE</span> ' : "");
  const status = ap2 ? '<b class="vm">Apagando…</b> ' : ap ? '<b class="vd">Aprovando…</b> ' : "";
  const bts = pend
    ? `<button class="ok" data-a="aprovar" data-id="${id}">Aprovar</button><button class="ng" data-a="apagar" data-id="${id}">Não publicar</button><button data-a="editar" data-id="${id}">Editar</button>`
    : `<button data-a="editar" data-id="${id}">Editar</button><button data-a="destacar" data-id="${id}">${n.dest ? "Tirar destaque" : "Destacar"}</button><button class="ng" data-a="apagar" data-id="${id}">Apagar</button>`;
  return `<li data-li="${id}"><div class="tx">${status}${tags}<b>${esc(n.t)}</b><small>${esc(n.c)} · ${esc(n.f)} · ${esc(n.d)}${fonte}${ver}</small>${mot}</div><div class="bts">${bts}</div></li>`;
}

function desenhar() {
  const q = ($("#busca").value || "").toLowerCase();
  const P = D.pendentes || [], N = (D.noticias || []).filter(n => !q || String(n.t).toLowerCase().includes(q));
  $("#nPend").textContent = P.length;
  $("#pend").innerHTML = P.map(n => linhaNoticia(n, true)).join("") || "<li>Nada esperando você.</li>";
  $("#noar").innerHTML = N.map(n => linhaNoticia(n, false)).join("") || "<li>Nenhuma notícia.</li>";
  const j = D.juridico;
  $("#resumo").textContent = j ? `No ar: ${j.no_ar} notícias · Esperando você: ${j.esperando} · Saíram porque a fonte apagou: ${j.removidas} · Páginas antigas tiradas do ar: ${j.retiradas || 0} · Última conferência: ${j.em}` : "";
  $("#feitos").innerHTML = (D.painel_feitos || []).map(f => `<li>${esc(f.em)} · ${esc(f.o)}</li>`).join("") || "<li>Nenhuma ordem ainda.</li>";
  $("#retir").innerHTML = (D.removidas || []).concat(D.retiradas || []).slice(0, 30).map(r => `<li><b>${esc(r.t)}</b><small>${esc(r.f)} · saiu em ${esc(r.em)} · ${esc([].concat(r.motivo || []).join(" · "))}</small></li>`).join("") || "<li>Nenhuma.</li>";
  $("#avisoAgora").textContent = D.aviso ? `Aviso no ar: "${D.aviso.texto}"` : "Nenhum aviso no ar.";
  const fontes = [...new Set((D.noticias || []).concat(D.pendentes || []).map(n => n.f).filter(Boolean))].sort();
  $("#fonte").innerHTML = fontes.map(f => `<option>${esc(f)}</option>`).join("");
}

function editor(n) {
  const li = document.querySelector(`[data-li="${CSS.escape(String(n.id))}"]`);
  if (!li || li.querySelector("form")) return;
  li.insertAdjacentHTML("beforeend", `<form class="ed"><label>Título<input name="t" maxlength="200" value="${esc(n.t)}"></label><label>Resumo<textarea name="s" maxlength="400" rows="3">${esc(n.s)}</textarea></label><div class="bts"><button class="ok">Salvar mudança</button><button type="button" data-fecha>Cancelar</button></div></form>`);
  const f = li.querySelector("form");
  f.querySelector("[data-fecha]").onclick = () => f.remove();
  f.onsubmit = async ev => { ev.preventDefault();
    if (await ordem({ tipo: "editar", id: String(n.id), t: f.elements.t.value.trim(), s: f.elements.s.value.trim() }, "notícia editada", f.querySelector("button"))) f.remove(); };
}

async function carregarDados() {
  const r = await fetch("dados.json?t=" + Date.now(), { cache: "no-store" });
  D = await r.json();
  desenhar();
}

function ligarBotoes() {
  document.addEventListener("click", async e => {
    const b = e.target.closest && e.target.closest("button[data-a]");
    if (!b) return;
    const a = b.dataset.a, id = b.dataset.id;
    const n = (D.noticias || []).concat(D.pendentes || []).find(x => String(x.id) === id) || { id };
    if (a === "editar") return editor(n);
    if (a === "apagar" && !confirm(`Tirar do site esta notícia?\n\n${n.t || ""}\n\nDá para restaurar depois.`)) return;
    if (a === "aprovar" && !confirm(`Publicar esta notícia?\n\n${n.t || ""}`)) return;
    const destaque = a === "destacar" ? (n.dest ? "" : id) : id;
    const ok = await ordem({ tipo: a, id: destaque }, { apagar: "notícia apagada", aprovar: "notícia aprovada", destacar: "destaque trocado" }[a] || a, b);
    if (ok) { enviados[(a === "apagar" ? "del" : "ap") + id] = 1; desenhar(); }
  });
  $("#busca").oninput = desenhar;
  $("#fEsc").onsubmit = async ev => { ev.preventDefault(); const f = ev.target;
    if (f.elements.t.value.trim().length < 8) return msg("O título precisa ter pelo menos 8 letras.", "er");
    if (!confirm("Publicar esta notícia no site?")) return;
    if (await ordem({ tipo: "escrever", t: f.elements.t.value.trim(), s: f.elements.s.value.trim(), texto: f.elements.texto.value, c: f.elements.c.value, a: f.elements.a.value.trim() }, "notícia publicada", f.querySelector("button"))) f.reset(); };
  $("#bPausar").onclick = e => { if (confirm("Pausar? As notícias novas vão esperar sua aprovação.")) ordem({ tipo: "pausar" }, "publicação automática pausada", e.target); };
  $("#bRetomar").onclick = e => ordem({ tipo: "retomar" }, "publicação automática ligada de novo", e.target);
  $("#fAviso").onsubmit = ev => { ev.preventDefault(); const f = ev.target; if (!f.elements.v.value.trim()) return;
    ordem({ tipo: "aviso", valor: f.elements.v.value.trim(), horas: parseInt(f.elements.h.value, 10) || 12 }, "aviso colocado no topo do site", f.querySelector("button")); };
  $("#bTiraAviso").onclick = e => ordem({ tipo: "aviso", valor: "" }, "aviso tirado do site", e.target);
  $("#bBloq").onclick = e => { const v = $("#fonte").value; if (v && confirm(`Bloquear a fonte ${v}? As notícias dela saem do site.`)) ordem({ tipo: "bloquear_fonte", valor: v }, "fonte bloqueada", e.target); };
  $("#bLib").onclick = e => { const v = $("#fonte").value; if (v) ordem({ tipo: "liberar_fonte", valor: v }, "fonte liberada", e.target); };
  $("#fPal").onsubmit = ev => { ev.preventDefault(); const v = ev.target.elements.p.value.trim(); if (v) ordem({ tipo: "revisar_palavra", valor: v }, `notícias com "${v}" vão esperar você`, ev.target.querySelector("button")); };
  $("#bPalLib").onclick = e => { const v = $("#fPal").elements.p.value.trim(); if (v) ordem({ tipo: "liberar_palavra", valor: v }, `palavra "${v}" liberada`, e.target); };
  $("#bAtual").onclick = () => carregarDados().then(() => msg("Lista atualizada.", "in"));
  $("#fEnt").onsubmit = async ev => { ev.preventDefault(); const f = ev.target;
    try { await fb.signInWithEmailAndPassword(auth, f.elements.e.value.trim(), f.elements.s.value); } catch (er) { msg(erro(er), "er"); } };
  $("#sair").onclick = () => fb.signOut(auth);
  $("#c").innerHTML = EDITORIAS.map(x => `<option>${x}</option>`).join("");
}

export async function iniciar(sdk) {
  fb = sdk;
  ligarBotoes();
  const app = fb.getApps && fb.getApps().length ? fb.getApp() : fb.initializeApp(CONFIG);
  auth = fb.getAuth(app);
  fb.onAuthStateChanged(auth, async u => {
    msg("");
    if (!u) return tela("#tEntrar");
    if (!(await ehAdmin(u))) return tela("#tNao");
    tela("#tPainel");
    $("#quem").textContent = u.displayName || u.email;
    try { await carregarDados(); } catch (e) { msg("Não consegui carregar as notícias. Toque em Atualizar.", "er"); }
  });
}
