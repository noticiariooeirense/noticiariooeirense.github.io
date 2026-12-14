# Robô do painel: lê as ordens que o administrador deu no painel do site (painel.html)
# e aplica no robo/controle.json, que o robô de notícias segue.
# As ordens ficam no Firestore do Firebase (coleção "comandos"). Só a conta do administrador
# consegue criar ordens (regra do Firestore); este robô só lê, então não precisa de chave secreta.
import json, os, re, sys
from datetime import datetime, timedelta, timezone
from urllib.request import Request, urlopen
from urllib.parse import urlencode

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTROLE = os.path.join(RAIZ, "robo", "controle.json")
TZ = timezone(timedelta(hours=-3))
EDITORIAS = {"Cidade", "Política", "Polícia", "Saúde", "Educação", "Economia", "Cultura", "Esporte", "Região"}


def config():
    txt = open(os.path.join(RAIZ, "conta-config.js"), encoding="utf-8").read()
    pega = lambda k: (re.search(k + r'\s*:\s*"([^"]+)"', txt) or [None, ""])[1]
    return pega("apiKey"), pega("projectId")


def _valor(v):
    if not isinstance(v, dict):
        return None
    for k in ("stringValue", "booleanValue", "timestampValue"):
        if k in v:
            return v[k]
    if "integerValue" in v:
        return int(v["integerValue"])
    return None


def ler_comandos(baixar=None):
    chave, proj = config()
    if not chave or not proj:
        return []
    base = f"https://firestore.googleapis.com/v1/projects/{proj}/databases/(default)/documents/comandos"
    baixar = baixar or (lambda u: json.loads(urlopen(Request(u, headers={"User-Agent": "Robo-Noticiario"}), timeout=20).read()))
    out, pag = [], ""
    for _ in range(20):
        q = {"pageSize": 300, "key": chave}
        if pag:
            q["pageToken"] = pag
        j = baixar(base + "?" + urlencode(q))
        for doc in j.get("documents", []) or []:
            f = {k: _valor(v) for k, v in (doc.get("fields") or {}).items()}
            f["_id"] = doc.get("name", "").rsplit("/", 1)[-1]
            out.append(f)
        pag = j.get("nextPageToken", "")
        if not pag:
            break
    out.sort(key=lambda c: str(c.get("em") or ""))
    return out


def _txt(v, n):
    return re.sub(r"\s+", " ", str(v or "")).strip()[:n]


def aplicar(c, ctl, d):
    """Aplica uma ordem no controle. Devolve uma frase do que foi feito (ou "" se ignorada)."""
    tipo = _txt(c.get("tipo"), 30)
    alvo = _txt(c.get("id"), 20)
    if tipo == "apagar" and alvo:
        if alvo not in map(str, ctl["apagadas"]):
            ctl["apagadas"].append(alvo)
        ctl["aprovadas"] = [x for x in ctl["aprovadas"] if str(x) != alvo]
        return f"apagou a notícia {alvo}"
    if tipo == "restaurar" and alvo:
        ctl["apagadas"] = [x for x in ctl["apagadas"] if str(x) != alvo]
        return f"restaurou a notícia {alvo}"
    if tipo == "aprovar" and alvo:
        if alvo not in map(str, ctl["aprovadas"]):
            ctl["aprovadas"].append(alvo)
        ctl["apagadas"] = [x for x in ctl["apagadas"] if str(x) != alvo]
        return f"aprovou a notícia {alvo}"
    if tipo == "desaprovar" and alvo:
        ctl["aprovadas"] = [x for x in ctl["aprovadas"] if str(x) != alvo]
        return f"tirou a aprovação da notícia {alvo}"
    if tipo == "destacar":
        ctl["destaque"] = int(alvo) if alvo.isdigit() else None
        return f"destacou a notícia {alvo}" if alvo else "tirou o destaque"
    if tipo == "editar" and alvo:
        e = ctl["edicoes"].get(alvo, {})
        t, s = _txt(c.get("t"), 200), _txt(c.get("s"), 400)
        if t:
            e["t"] = t
        if s:
            e["s"] = s
        if e:
            ctl["edicoes"][alvo] = e
            for p in ctl["proprias"]:
                if str(p.get("id")) == alvo:
                    p.update({k: v for k, v in e.items()})
        return f"editou a notícia {alvo}"
    if tipo == "escrever":
        t = _txt(c.get("t"), 200)
        if len(t) < 8:
            return ""
        agora = datetime.now(TZ)
        ids = [int(n.get("id", 0)) for n in d.get("noticias", []) + d.get("pendentes", [])] + \
              [int(p.get("id", 0)) for p in ctl["proprias"]] + [100000]
        nova = {"id": max(ids) + 1, "t": t, "s": _txt(c.get("s"), 400),
                "texto": str(c.get("texto") or "").replace("\r", "").strip()[:8000],
                "c": _txt(c.get("c"), 20) if _txt(c.get("c"), 20) in EDITORIAS else "Cidade",
                "d": agora.strftime("%Y-%m-%d"), "h": agora.strftime("%Hh%M")}
        if _txt(c.get("a"), 60):
            nova["a"] = _txt(c.get("a"), 60)
        ctl["proprias"].append(nova)
        return f"publicou a notícia própria \"{t[:60]}\""
    if tipo == "bloquear_fonte":
        v = _txt(c.get("valor"), 80).lower()
        if v and v not in ctl["fontes_bloqueadas"]:
            ctl["fontes_bloqueadas"].append(v)
        return f"bloqueou a fonte {v}" if v else ""
    if tipo == "liberar_fonte":
        v = _txt(c.get("valor"), 80).lower()
        ctl["fontes_bloqueadas"] = [x for x in ctl["fontes_bloqueadas"] if x != v]
        return f"liberou a fonte {v}"
    if tipo == "revisar_palavra":
        v = _txt(c.get("valor"), 40).lower()
        if v and v not in ctl["palavras_revisar"]:
            ctl["palavras_revisar"].append(v)
        return f"mandou revisar notícias com \"{v}\"" if v else ""
    if tipo == "liberar_palavra":
        v = _txt(c.get("valor"), 40).lower()
        ctl["palavras_revisar"] = [x for x in ctl["palavras_revisar"] if x != v]
        return f"tirou a palavra \"{v}\" da revisão"
    if tipo == "pausar":
        ids = [int(n.get("id", 0)) for n in d.get("noticias", []) + d.get("pendentes", [])] + [0]
        ctl["pausado_desde_id"] = max(ids)
        return "pausou a publicação automática (notícias novas esperam sua aprovação)"
    if tipo == "retomar":
        ctl.pop("pausado_desde_id", None)
        return "voltou a publicação automática"
    if tipo == "aviso":
        texto = _txt(c.get("valor"), 160)
        if texto:
            horas = max(1, min(72, int(c.get("horas") or 12)))
            ctl["aviso"] = {"texto": texto, "ate": (datetime.now(TZ) + timedelta(hours=horas)).strftime("%Y-%m-%dT%H:%M:00-03:00")}
            return "colocou um aviso no topo do site"
        ctl.pop("aviso", None)
        return "tirou o aviso do topo do site"
    return ""


def rodar(d, baixar=None):
    """Lê e aplica as ordens novas. Devolve quantas aplicou (para o site ser publicado)."""
    try:
        comandos = ler_comandos(baixar)
    except Exception as e:
        print("painel: não consegui ler as ordens:", e, file=sys.stderr)
        return 0
    if not comandos:
        return 0
    try:
        ctl = json.load(open(CONTROLE, encoding="utf-8"))
    except Exception:
        ctl = {}
    for k, v in (("apagadas", []), ("aprovadas", []), ("proprias", []), ("edicoes", {}), ("fontes_bloqueadas", []),
                 ("palavras_revisar", []), ("feitos", [])):
        ctl.setdefault(k, v)
    feitos = set(ctl["feitos"])
    hist = d.get("painel_feitos", [])
    n = 0
    for c in comandos:
        if c["_id"] in feitos:
            continue
        frase = aplicar(c, ctl, d)
        ctl["feitos"].append(c["_id"])
        feitos.add(c["_id"])
        if frase:
            n += 1
            hist.insert(0, {"id": c["_id"], "o": frase, "em": datetime.now(TZ).strftime("%d/%m %H:%M")})
    if n or len(ctl["feitos"]) != len(set(ctl["feitos"])):
        ctl["feitos"] = ctl["feitos"][-2000:]
    json.dump(ctl, open(CONTROLE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    d["painel_feitos"] = hist[:30]
    if n:
        print(f"painel: {n} ordem(ns) aplicada(s)")
    return n
