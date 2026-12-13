/* Noticiário Oeirense: recursos do app (salvar notícia para ler sem internet e tamanho da letra).
   Escrito em JavaScript simples para funcionar também em aparelhos mais antigos. */
(function () {
  var d = document, CACHE = "no-salvos", MAX = 40;
  function get(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function set(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
  var app = !!((window.matchMedia && matchMedia("(display-mode: standalone)").matches) || navigator.standalone === true ||
    (d.referrer || "").indexOf("android-app://") === 0);
  function tamanho(p) {
    if (p) set("no-fs", String(p));
    var f = parseInt(get("no-fs") || "100", 10);
    if (!(f >= 80 && f <= 160)) f = 100;
    d.documentElement.style.fontSize = f === 100 ? "" : f + "%";
    return f;
  }
  function lista() { try { var l = JSON.parse(get("no-salvos") || "[]"); return Array.isArray(l) ? l : []; } catch (e) { return []; } }
  function seguro(p) { return /^n\/[0-9]+-[a-z0-9-]+\.html$/.test(p || ""); }
  function salvo(p) { return lista().some(function (x) { return x.p === p; }); }
  function salvar(n) {
    if (!n || !seguro(n.p)) return Promise.resolve(false);
    var l = lista().filter(function (x) { return x.p !== n.p; });
    var sv = /^n\/[0-9]+\.svg$/.test(n.sv || "") ? n.sv : "";
    l.unshift({ p: n.p, sv: sv, t: String(n.t || "").slice(0, 200), c: String(n.c || "").slice(0, 30), em: Date.now() });
    var fora = l.slice(MAX); l = l.slice(0, MAX); set("no-salvos", JSON.stringify(l));
    if (!window.caches) return Promise.resolve(true);
    return caches.open(CACHE).then(function (c) {
      fora.forEach(function (x) { c["delete"]("/" + x.p); if (x.sv) c["delete"]("/" + x.sv); });
      var extras = sv ? ["/" + sv] : [];
      return c.add("/" + n.p).then(function () { return Promise.all(extras.map(function (u) { return c.add(u)["catch"](function () {}); })); });
    }).then(function () { return true; }, function () { return true; });
  }
  function remover(p) {
    var item = lista().filter(function (x) { return x.p === p; })[0] || {};
    set("no-salvos", JSON.stringify(lista().filter(function (x) { return x.p !== p; })));
    if (window.caches) caches.open(CACHE).then(function (c) { c["delete"]("/" + p); if (item.sv) c["delete"]("/" + item.sv); });
  }
  tamanho();
  /* quando o site é atualizado, a página recarrega sozinha uma vez (evita ficar com versão velha, principalmente no iPhone) */
  try {
    if (navigator.serviceWorker && navigator.serviceWorker.controller) {
      navigator.serviceWorker.addEventListener("controllerchange", function () {
        try { if (sessionStorage.getItem("no-recarregou")) return; sessionStorage.setItem("no-recarregou", "1"); } catch (e) {}
        location.reload();
      });
    }
  } catch (e) {}
  window.NOapp = { app: app, tamanho: tamanho, lista: lista, salvo: salvo, salvar: salvar, remover: remover, seguro: seguro };

  /* nas páginas de notícia: botão "Ouvir esta notícia" (para quem não lê ou enxerga pouco). Usa a voz do próprio aparelho. */
  var lugarOuvir = d.getElementById("noSalvar");
  if (lugarOuvir && window.speechSynthesis && window.SpeechSynthesisUtterance) {
    var bo = d.createElement("button"), falando = false;
    bo.type = "button"; bo.className = "btn b";
    function rotOuvir() { bo.textContent = falando ? "❚❚ Parar a leitura" : "🔊 Ouvir esta notícia"; }
    function texto() {
      var partes = [], h = d.querySelector("h1");
      if (h) partes.push(h.textContent);
      var ps = d.querySelectorAll(".res");
      for (var i = 0; i < ps.length; i++) partes.push(ps[i].textContent.replace(/^Trecho:\s*/, ""));
      return partes.join(". ").replace(/R\$\s*/g, "").slice(0, 3500);
    }
    function vozBR() {
      var vs = speechSynthesis.getVoices() || [];
      for (var i = 0; i < vs.length; i++) if (/^pt[-_]BR/i.test(vs[i].lang)) return vs[i];
      for (var j = 0; j < vs.length; j++) if (/^pt/i.test(vs[j].lang)) return vs[j];
      return null;
    }
    bo.onclick = function () {
      if (falando) { speechSynthesis.cancel(); falando = false; rotOuvir(); return; }
      var u = new SpeechSynthesisUtterance(texto());
      u.lang = "pt-BR"; u.rate = 0.95; var v = vozBR(); if (v) u.voice = v;
      u.onend = u.onerror = function () { falando = false; rotOuvir(); };
      speechSynthesis.cancel(); speechSynthesis.speak(u); falando = true; rotOuvir();
    };
    rotOuvir(); lugarOuvir.insertBefore(bo, lugarOuvir.firstChild);
  }

  /* nas páginas de notícia: botão "Salvar" (só no app) */
  var lugar = d.getElementById("noSalvar");
  if (lugar && app) {
    var p = location.pathname.replace(/^\//, "");
    var h1 = d.querySelector("h1"), tag = d.querySelector(".tag");
    var b = d.createElement("button");
    b.type = "button"; b.className = "btn o";
    function rot() { b.textContent = salvo(p) ? "✓ Salva no aparelho (tocar para tirar)" : "🔖 Salvar para ler sem internet"; }
    b.onclick = function () {
      if (salvo(p)) { remover(p); rot(); return; }
      b.textContent = "Salvando…";
      salvar({ p: p, t: h1 ? h1.textContent : "", c: tag ? tag.textContent : "" }).then(rot);
    };
    rot(); lugar.appendChild(b);
  }
})();
