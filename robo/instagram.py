# Robô do Instagram: posta sozinho cada notícia nova de Oeiras no @noticiariooeirense,
# pela API oficial da Meta (grátis). Não usa IA.
# Precisa dos segredos do GitHub: IG_TOKEN (chave do Instagram) e, para renovar a chave
# sozinho, GH_PAT (chave do GitHub com permissão "Secrets: Read and write").
import json, os, sys, time, base64, unicodedata
from datetime import datetime, timedelta, timezone
from urllib.request import Request, urlopen
from urllib.parse import urlencode

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://noticiariooeirense.github.io/"
API = "https://graph.instagram.com/v21.0"
TZ = timezone(timedelta(hours=-3))
AGORA = datetime.now(TZ)
REG = os.path.join(RAIZ, "robo", "instagram_postados.json")
MAX_DIA = 4             # no máximo 4 posts por dia
INTERVALO_H = 2.5       # e pelo menos 2h30 entre um post e outro
# assuntos que exigem revisão humana: o robô NÃO posta (regra editorial)
SENSIVEL = ["morte", "morre", "morreu", "morto", "obito", "assassin", "homicid", "estupro", "abuso", "crianca", "menor de idade",
            "adolescente", "vitima", "ferido", "acidente", "tiro", "facada", "preso", "prisao", "suspeito", "acusad", "denuncia",
            "investiga", "furto", "roubo", "trafico", "droga", "arma", "violencia", "agress", "suicid", "estupr", "mpox", "surto",
            "eleic", "candidat"]
EMO = {"Polícia": "🚨", "Política": "🏛️", "Cidade": "🏠", "Educação": "🎓", "Saúde": "🏥", "Esporte": "⚽", "Cultura": "🎭",
       "Economia": "💰", "Região": "📍"}


def sa(s):
    return "".join(c for c in unicodedata.normalize("NFD", str(s).lower()) if unicodedata.category(c) != "Mn")


def chamar(metodo, url, dados=None):
    corpo = urlencode(dados).encode() if dados else None
    req = Request(url, data=corpo, method=metodo)
    with urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())


def legenda(n):
    tags = "#Oeiras #OeirasPI #Piauí #NoticiárioOeirense"
    resumo = str(n.get("s", "")).strip()
    fonte = "Noticiário Oeirense" if n.get("ex") else n.get("f", "")
    return (f"{EMO.get(n.get('c'), '📰')} {str(n.get('c', 'Notícia')).upper()}\n{n['t']}\n\n{resumo}\n\n"
            f"📰 Fonte: {fonte}\n🔗 Notícia completa no site (link na bio)\n📲 Mande sua notícia pelo site: noticiariooeirense.github.io/enviar.html\n\n{tags}")[:2100]


def renovar(token):
    """A chave do Instagram dura 60 dias. Uma vez por semana o robô pede uma nova e guarda no GitHub."""
    pat = os.environ.get("GH_PAT", "")
    reg = carregar()
    ult = reg.get("renovado", "")
    if not pat or (ult and ult > (AGORA - timedelta(days=7)).isoformat()):
        return
    try:
        j = chamar("GET", f"https://graph.instagram.com/refresh_access_token?grant_type=ig_refresh_token&access_token={token}")
        novo = j.get("access_token")
        if not novo:
            return
        from nacl import encoding, public
        repo = os.environ.get("GITHUB_REPOSITORY", "noticiariooeirense/noticiariooeirense.github.io")
        h = {"Authorization": f"Bearer {pat}", "Accept": "application/vnd.github+json"}
        with urlopen(Request(f"https://api.github.com/repos/{repo}/actions/secrets/public-key", headers=h), timeout=30) as r:
            pk = json.loads(r.read().decode())
        caixa = public.SealedBox(public.PublicKey(pk["key"].encode(), encoding.Base64Encoder()))
        cifrado = base64.b64encode(caixa.encrypt(novo.encode())).decode()
        req = Request(f"https://api.github.com/repos/{repo}/actions/secrets/IG_TOKEN", method="PUT", headers=h,
                      data=json.dumps({"encrypted_value": cifrado, "key_id": pk["key_id"]}).encode())
        urlopen(req, timeout=30).read()
        reg["renovado"] = AGORA.isoformat()
        salvar(reg)
        print("chave do Instagram renovada")
    except Exception as e:
        print("não consegui renovar a chave:", e, file=sys.stderr)


def carregar():
    try:
        return json.load(open(REG, encoding="utf-8"))
    except Exception:
        return {"postados": [], "historico": []}


def salvar(reg):
    reg["historico"] = reg.get("historico", [])[-200:]
    reg["postados"] = reg.get("postados", [])[-500:]
    json.dump(reg, open(REG, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def escolher(d, reg):
    feitos = set(map(str, reg.get("postados", [])))
    falhas = {}
    for h in reg.get("historico", []):
        if not h.get("ok"):
            falhas[str(h.get("id"))] = falhas.get(str(h.get("id")), 0) + 1
    feitos |= {k for k, v in falhas.items() if v >= 2}
    limite = (AGORA - timedelta(hours=48)).strftime("%Y-%m-%d")
    candidatas = []
    for n in d.get("noticias", []):
        if str(n.get("id")) in feitos or str(n.get("lo")) != "1" or n.get("d", "") < limite:
            continue
        if n.get("c") == "Polícia" or any(p in sa(n.get("t", "") + " " + n.get("s", "")) for p in SENSIVEL):
            continue
        if not n.get("ig") or not os.path.exists(os.path.join(RAIZ, n["ig"])):
            continue
        candidatas.append(n)
    candidatas.sort(key=lambda n: (n.get("d", ""), n.get("h") or ""), reverse=False)
    return candidatas[0] if candidatas else None


def main():
    token = os.environ.get("IG_TOKEN", "").strip()
    if not token:
        print("Sem IG_TOKEN: robô do Instagram desligado até a chave ser cadastrada.")
        return
    if os.environ.get("IG_PAUSADO", "") == "1":
        print("Robô do Instagram pausado.")
        return
    reg = carregar()
    renovar(token)
    hoje = AGORA.strftime("%Y-%m-%d")
    do_dia = [h for h in reg.get("historico", []) if h.get("quando", "").startswith(hoje) and h.get("ok")]
    if len(do_dia) >= MAX_DIA:
        print("limite do dia atingido")
        return
    if do_dia and do_dia[-1]["quando"] > (AGORA - timedelta(hours=INTERVALO_H)).isoformat():
        print("ainda é cedo para o próximo post")
        return
    d = json.load(open(os.path.join(RAIZ, "dados.json"), encoding="utf-8"))
    n = escolher(d, reg)
    if not n:
        print("nada novo de Oeiras para postar")
        return
    img = SITE + n["ig"] + "?v=" + str(n["id"])
    item = {"id": n["id"], "t": n["t"], "quando": AGORA.isoformat(), "ok": False}
    try:
        c = chamar("POST", f"{API}/me/media", {"image_url": img, "caption": legenda(n), "access_token": token})
        cid = c["id"]
        for _ in range(20):
            st = chamar("GET", f"{API}/{cid}?fields=status_code&access_token={token}").get("status_code")
            if st == "FINISHED":
                break
            if st == "ERROR":
                raise RuntimeError("a Meta recusou a imagem")
            time.sleep(6)
        p = chamar("POST", f"{API}/me/media_publish", {"creation_id": cid, "access_token": token})
        item.update(ok=True, post=p.get("id"))
        reg.setdefault("postados", []).append(str(n["id"]))
        print("postado no Instagram:", n["t"])
    except Exception as e:
        item["erro"] = str(e)[:300]
        print("falha ao postar:", e, file=sys.stderr)
    reg.setdefault("historico", []).append(item)
    salvar(reg)
    if not item["ok"]:
        sys.exit(1)  # avisa o dono por e-mail (falha no GitHub Actions)


if __name__ == "__main__":
    main()
