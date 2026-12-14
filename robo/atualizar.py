# Robô do Noticiário Oeirense: busca notícias novas, previsão do tempo e grava a locução.
# Roda no GitHub Actions (veja .github/workflows/atualizar.yml). Nunca apaga o que já existe se uma fonte falhar.
import json, re, html, hashlib, unicodedata, subprocess, sys, os
from datetime import datetime, timedelta, timezone
from urllib.request import Request, urlopen
from urllib.parse import urljoin
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import juridico  # robô jurídico: regras da lei, vigia das fontes e conferente das páginas

TZ = timezone(timedelta(hours=-3))
AGORA = datetime.now(TZ)
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARQ = os.path.join(RAIZ, "dados.json")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
MAX_NOVAS = 15      # páginas novas lidas por execução
MAX_LISTA = 40      # notícias guardadas
DIAS = 10           # notícias mais velhas que isso saem


def baixar(url, t=20):
    r = Request(url, headers={"User-Agent": UA, "Accept-Language": "pt-BR,pt;q=0.9"})
    with urlopen(r, timeout=t) as f:
        b = f.read()
        cs = f.headers.get_content_charset() or "utf-8"
    try:
        return b.decode(cs, "replace")
    except LookupError:
        return b.decode("utf-8", "replace")


def sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def limpar(s):
    s = re.sub(r"<[^>]+>", " ", html.unescape(s or ""))
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"\s*(O post|A postagem) .* apareceu primeiro em .*$", "", s)
    s = re.sub(r"^Portal Integra..o\s*[–-]\s*Not.cias de Oeiras, Sul do Piau. e Regi.o\s*", "", s)
    return s


def resumo(s, n=160):
    s = limpar(s)
    m = re.match(r"(.{40,}?[.!?])\s", s + " ")
    if m and len(m.group(1)) <= n:
        return m.group(1).strip()
    if len(s) <= n:
        return s
    corte = s[:n]
    p = max(corte.rfind(". "), corte.rfind("; "))
    return (corte[: p + 1] if p > 80 else corte.rsplit(" ", 1)[0] + "...").strip()


REGIAO = ["oeiras", "colonia do piaui", "sao jose do peixe", "francinopolis", "sao miguel do fidalgo", "santa rosa do piaui",
          "ipiranga do piaui", "tanque do piaui", "cajazeiras do piaui", "sao joao da varjota", "valenca do piaui", "picos",
          "aroeiras do itaim", "floriano", "pio ix", "santo inacio do piaui", "nazare do piaui", "wall ferraz", "dom expedito",
          "inhuma", "elesbao veloso", "sao francisco do piaui", "bocaina", "itainopolis", "paqueta", "pimenteiras", "piaui", "pi-"]


def regional(txt):
    t = sem_acento(txt)
    return any(r in t for r in REGIAO)


CATS = [
    ("Polícia", "police", ["preso", "presa", "prisao", "policia", "delegacia", "suspeito", "crime", "homicid", "assassin", "trafico", "droga", "furto", "roubo", "assalto", "operacao", "pm ", "pm-", "flagrante", "morre", "morto", "acidente", "baleado", "esfaque"]),
    ("Política", "court", ["prefeito", "vereador", "camara", "eleic", "deputad", "senador", "governador", "mpf", "ministerio publico", "licitac", "tcu", "tce", "denuncia", "justica", "partido"]),
    ("Saúde", "health", ["saude", "hospital", "vacina", "ubs", "medic", "dengue", "sus ", "samu", "doenca", "atendimento"]),
    ("Educação", "school", ["escola", "aluno", "estudante", "educac", "professor", "enem", "universid", "ifpi", "uespi", "ufpi", "bolsa", "creche", "matricula"]),
    ("Esporte", "sport", ["futebol", "campeonato", "jogos", "atleta", "medalha", "torneio", "copa", "esporte", "time "]),
    ("Cultura", "stage", ["cultura", "show", "festival", "teatro", "musica", "artista", "natal", "festa", "mostra", "patrimonio", "iphan", "historic"]),
    ("Economia", "money", ["emprego", "empresa", "loja", "comercio", "investimento", "economia", "agro", "safra", "preco", "salario", "vagas"]),
    ("Cidade", "build", ["obra", "rua", "pavimenta", "agua", "energia", "moradia", "casa", "praca", "reforma", "prefeitura", "chuva", "estrada"]),
]


def classificar(titulo, txt):
    t = " " + sem_acento(titulo + " " + titulo + " " + txt) + " "
    melhor, pontos = ("Cidade", "build"), 0
    for cat, k, chaves in CATS:
        p = sum(t.count(c) for c in chaves)
        if p > pontos:
            melhor, pontos = (cat, k), p
    cat, k = melhor
    tl = sem_acento(titulo)
    if cat == "Cultura" and "natal" in tl:
        k = "christmas"
    if cat == "Cidade" and ("chuva" in tl or "temporal" in tl):
        k = "storm"
    if cat == "Cidade" and ("estrada" in tl or "rodovia" in tl or "br-" in tl or "pi-" in tl):
        k = "road"
    if cat == "Cidade" and "agua" in tl:
        k = "water"
    if cat == "Economia" and "agro" in tl:
        k = "agro"
    if cat == "Polícia" and ("acidente" in tl or "bate" in tl or "moto" in tl):
        k = "road"
    if cat == "Cidade" and "oeiras" not in sem_acento(titulo + " " + txt):
        cat = "Região"
    return cat, k


def meta(pagina, nome):
    for pat in (rf'<meta[^>]+(?:property|name)=["\']{nome}["\'][^>]+content=["\']([^"\']*)["\']',
                rf'<meta[^>]+content=["\']([^"\']*)["\'][^>]+(?:property|name)=["\']{nome}["\']'):
        m = re.search(pat, pagina, re.I)
        if m:
            return html.unescape(m.group(1)).strip()
    return ""


def ler_pagina(url):
    p = baixar(url)
    titulo = meta(p, "og:title") or limpar((re.search(r"<title>(.*?)</title>", p, re.S | re.I) or [None, ""])[1])
    titulo = re.sub(r"\s*[|\-–]\s*(O Oeirense|Mural da Vila|Portal Integra[cç][aã]o|Prefeitura.*)$", "", titulo).strip()
    desc = meta(p, "og:description") or meta(p, "description")
    quando = meta(p, "article:published_time") or meta(p, "og:updated_time")
    if not quando:
        m = re.search(r'"datePublished"\s*:\s*"([^"]+)"', p)
        quando = m.group(1) if m else ""
    if not desc:
        m = re.search(r"<article.*?<p[^>]*>(.*?)</p>", p, re.S | re.I)
        desc = m.group(1) if m else ""
    return titulo, resumo(desc), quando


def data_de(txt):
    if not txt:
        return None
    try:
        d = datetime.fromisoformat(txt.replace("Z", "+00:00"))
        return d.astimezone(TZ) if d.tzinfo else d.replace(tzinfo=TZ)
    except Exception:
        pass
    try:
        return parsedate_to_datetime(txt).astimezone(TZ)
    except Exception:
        return None


# ---------- fontes ----------
def fonte_feed(url, nome):
    xml = baixar(url)
    raiz = ET.fromstring(xml.encode("utf-8"))
    out = []
    for it in raiz.iter("item"):
        t = limpar(it.findtext("title"))
        link = (it.findtext("link") or "").strip()
        d = data_de(it.findtext("pubDate"))
        desc = resumo(it.findtext("description") or "")
        if t and link:
            out.append({"t": t, "u": link, "dt": d, "s": desc, "f": nome})
    return out


def fonte_links(url, nome, padrao):
    p = baixar(url)
    vistos, out = set(), []
    for m in re.finditer(r'href=["\']([^"\']+)["\']', p):
        u = urljoin(url, html.unescape(m.group(1))).split("#")[0]
        if re.search(padrao, u) and u not in vistos:
            vistos.add(u)
            out.append({"u": u, "f": nome})
    return out[:15]


FONTES = [
    lambda: fonte_feed("https://portalintegracao.com.br/feed/", "Portal Integração"),
    lambda: fonte_feed("https://ooeirense.com.br/feed/", "O Oeirense"),
    lambda: fonte_links("https://ooeirense.com.br/", "O Oeirense", r"^https://ooeirense\.com\.br/[a-z0-9-]+/[a-z0-9-]{25,}/?$"),
    lambda: fonte_links("https://www.muraldavila.com.br/", "Mural da Vila", r"^https://www\.muraldavila\.com\.br/noticias/[a-z0-9-]+-\d+\.html$"),
    lambda: fonte_links("https://oeiras.pi.gov.br/oeiras/portalnoticias", "Prefeitura de Oeiras", r"^https://oeiras\.pi\.gov\.br/oeiras/portalnoticias/noticia/\d{2}-\d{2}-\d{4}/[a-z0-9-]+"),
]
LOCAIS = {"O Oeirense", "Mural da Vila", "Prefeitura de Oeiras"}


ANUNCIO = ["oferta", "desconto", "promocao", "imperdive", "aproveite", "patrocinad", "publieditorial", "sorteio de premios"]


def palavras(t):
    return {w for w in re.findall(r"[a-z0-9]+", sem_acento(t)) if len(w) > 3}


def parecida(t, titulos):
    a = palavras(t)
    if not a:
        return False
    return any(len(a & b) / max(1, min(len(a), len(b))) >= 0.6 for b in titulos)


def chave_url(u):
    return re.sub(r"^https?://(www\.)?", "", u).rstrip("/").lower()


def atualizar_noticias(d):
    lista = d.get("noticias", [])
    pend = d.get("pendentes", [])
    conhecidas = {chave_url(n["u"]) for n in lista + pend + d.get("removidas", []) if n.get("u")}
    try:
        _c = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "controle.json"), encoding="utf-8"))
        conhecidas |= {chave_url(x) for x in _c.get("apagadas", []) if str(x).startswith("http")}
    except Exception:
        pass
    titulos = [palavras(n["t"]) for n in lista + pend]
    prox = max([n.get("id", 0) for n in lista + pend if n.get("id", 0) < 900000000] + [0]) + 1
    novas, lidas = [], 0
    for f in FONTES:
        try:
            itens = f()
        except Exception as e:
            print("fonte falhou:", e, file=sys.stderr)
            continue
        for it in itens:
            k = chave_url(it["u"])
            if k in conhecidas:
                continue
            conhecidas.add(k)
            t, s, dt = it.get("t", ""), it.get("s", ""), it.get("dt")
            if t and (not regional(t) or parecida(t, titulos)):
                continue
            if s and (len(s) < 60 or sem_acento(s).startswith(sem_acento(t)[:40])):
                s = ""
            if (not t or not s or not dt) and lidas < MAX_NOVAS:
                lidas += 1
                try:
                    t2, s2, q = ler_pagina(it["u"])
                    t, s = t or t2, s or s2
                    dt = dt or data_de(q)
                except Exception as e:
                    print("página falhou:", it["u"], e, file=sys.stderr)
            if not t:
                continue
            if not dt:
                m = re.search(r"/(\d{2})-(\d{2})-(\d{4})/", it["u"])
                dt = datetime(int(m.group(3)), int(m.group(2)), int(m.group(1)), tzinfo=TZ) if m else AGORA
            if dt < AGORA - timedelta(days=DIAS):
                continue
            if not regional(t + " " + s) or parecida(t, titulos):
                continue
            if any(x in sem_acento(t + " " + s) for x in ANUNCIO):
                continue
            titulos.append(palavras(t))
            cat, kk = classificar(t, s)
            lo = 1 if "oeiras" in sem_acento(t + " " + s) else 0
            tem_hora = not (dt.hour == 0 and dt.minute == 0)
            novas.append({"c": cat, "lo": lo, "d": dt.strftime("%Y-%m-%d"), "h": dt.strftime("%Hh%M") if tem_hora else "",
                          "t": t, "s": s or "Leia a matéria completa na fonte.", "f": it["f"], "u": it["u"], "k": kk, "id": prox})
            prox += 1
    limite = (AGORA - timedelta(days=DIAS)).strftime("%Y-%m-%d")
    lista = [n for n in novas + lista if n.get("d", "") >= limite or n.get("dest")]
    lista.sort(key=lambda n: (n.get("d", ""), n.get("h") or "00h00"), reverse=True)
    d["noticias"] = lista[:MAX_LISTA]
    print(f"{len(novas)} notícia(s) nova(s)")
    return len(novas)



# ---------- urgente (Brasil e mundo) ----------
FEEDS_URG = [("https://agenciabrasil.ebc.com.br/rss/ultimasnoticias/feed.xml", "Agência Brasil"),
             ("https://g1.globo.com/rss/g1/", "g1"),
             ("https://www.cnnbrasil.com.br/feed/", "CNN Brasil")]
URG_CHAVES = ["urgente", "tiroteio", "operacao policial", "massacre", "chacina", "atentado", "ataque terrorista",
              "explosao", "terremoto", "tsunami", "furacao", "ciclone", "enchente", "inundac", "deslizamento", "desabamento",
              "queda de aviao", "acidente aereo", "aviao cai", "aeronave cai", "rompimento de barragem", "barragem rompe", "apagao",
              "bombardeio", "estado de sitio", "estado de calamidade", "calamidade publica", "refens", "evacuac",
              "incendio de grandes proporcoes", "renuncia", "e eleito", "golpe de estado"]
URG_FORA = ["quem era", "veja ", "video:", "assista", "se despedem", "despedida", "sepultad", "velorio", "enterro", "receita",
            "horoscopo", "bbb", "novela", "jogo de hoje", "onde assistir", "melhores momentos",
            "se inspira", "relata", "drama", "como ", "historia", "relembra", "depoimento", "superar", "apos enchente",
            "apos as enchentes", "desconhecido", "foram alvo", "entenda", "o que se sabe", "anos depois", "anos apos",
            "um ano", "homenage", "lembra ", "conta como", "diz que", "opina", "analise"]
NUM = r"(\d{1,4}|tres|quatro|cinco|seis|sete|oito|nove|dez|dezenas|centenas)"


def e_urgente(txt):
    t = " " + txt + " "
    if "'" in txt or '"' in txt or "\u201c" in txt:
        return False  # titulo com citacao costuma ser reportagem, nao alerta
    if any(x in t for x in URG_FORA):
        return False
    if any(c in t for c in URG_CHAVES):
        return True
    m = re.search(NUM + r"\s+(mortos|mortes|vitimas|feridos|pessoas morrem|morrem)", t)
    if m:
        n = m.group(1)
        return (not n.isdigit()) or int(n) >= 3
    return False


def atualizar_urgente(d):
    antigos = d.get("urgente", [])
    vistos = {chave_url(u["u"]) for u in antigos}
    tit = [palavras(u["t"]) for u in antigos]
    novos = []
    nac_ant = d.get("nacional", [])
    nac_vis = {chave_url(u["u"]) for u in nac_ant}
    nac_tit = [palavras(u["t"]) for u in nac_ant]
    nac = []
    for url, nome in FEEDS_URG:
        try:
            itens = fonte_feed(url, nome)
        except Exception as e:
            print("urgente falhou:", nome, e, file=sys.stderr)
            continue
        for it in itens:
            if not it.get("dt") or AGORA - it["dt"] > timedelta(hours=12):
                continue
            k = chave_url(it["u"])
            txt = sem_acento(it["t"] + " " + (it.get("s") or ""))
            if k not in nac_vis and not parecida(it["t"], nac_tit) and not any(x in txt for x in ANUNCIO):
                nac_vis.add(k)
                nac_tit.append(palavras(it["t"]))
                nac.append({"t": it["t"], "u": it["u"], "f": nome, "dt": it["dt"].strftime("%Y-%m-%dT%H:%M:00-03:00")})
            if k in vistos or parecida(it["t"], tit) or not e_urgente(sem_acento(it["t"])):
                continue
            if any(x in txt for x in ANUNCIO):
                continue
            vistos.add(k)
            tit.append(palavras(it["t"]))
            novos.append({"t": it["t"], "s": resumo(it.get("s") or "", 180), "u": it["u"], "f": nome,
                          "dt": it["dt"].strftime("%Y-%m-%dT%H:%M:00-03:00")})
    lim = (AGORA - timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M")
    L = [u for u in novos + antigos if u.get("dt", "") >= lim and e_urgente(sem_acento(u["t"]))]
    L.sort(key=lambda u: u["dt"], reverse=True)
    d["urgente"] = L[:8]
    NL = [u for u in nac + nac_ant if u.get("dt", "") >= lim]
    NL.sort(key=lambda u: u["dt"], reverse=True)
    d["nacional"] = NL[:30]
    print(f"{len(novos)} urgente(s) nova(s)")
    return len(novos)


# ---------- mais lidas (GoatCounter) ----------
def atualizar_mais_lidas(d):
    tok = os.environ.get("GOATCOUNTER_TOKEN", "").strip()
    if not tok:
        return
    try:
        ini = (AGORA - timedelta(days=2)).strftime("%Y-%m-%d")
        r = Request(f"https://noticiariooeirense.goatcounter.com/api/v0/stats/hits?start={ini}&limit=20",
                    headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json", "User-Agent": UA})
        with urlopen(r, timeout=20) as f:
            j = json.loads(f.read().decode("utf-8"))
        pg = []
        for h in j.get("hits", []):
            path = (h.get("path") or "").lstrip("/")
            if path.startswith("n/") and path.endswith(".html") and path not in pg:
                pg.append(path)
        d["maislidas"] = pg[:5]
    except Exception as e:
        print("mais lidas falhou:", e, file=sys.stderr)

# ---------- tempo ----------
WMO = {0: "Céu limpo", 1: "Sol com poucas nuvens", 2: "Sol com algumas nuvens", 3: "Sol com muitas nuvens", 45: "Nevoeiro", 48: "Nevoeiro",
       51: "Garoa", 53: "Garoa", 55: "Garoa", 61: "Chuva fraca", 63: "Chuva", 65: "Chuva forte", 80: "Sol e pancadas de chuva",
       81: "Sol, pancadas de chuva", 82: "Chuva forte", 95: "Sol, pancadas de chuva e trovoadas", 96: "Chuva com trovoadas", 99: "Chuva com trovoadas"}


def atualizar_tempo(d):
    try:
        u = ("https://api.open-meteo.com/v1/forecast?latitude=-7.025&longitude=-42.131&daily=weather_code,temperature_2m_max,"
             "temperature_2m_min,precipitation_probability_max&timezone=America%2FFortaleza&forecast_days=5")
        j = json.loads(baixar(u))["daily"]
        dias = []
        for i, dia in enumerate(j["time"]):
            dias.append([dia, round(j["temperature_2m_min"][i]), round(j["temperature_2m_max"][i]),
                         WMO.get(j["weather_code"][i], "Sol com nuvens"), int(j["precipitation_probability_max"][i] or 0)])
        d["tempo"] = {"fonte": "Open-Meteo", "u": "https://open-meteo.com/", "dias": dias}
    except Exception as e:
        print("tempo falhou:", e, file=sys.stderr)


# ---------- locução ----------
def manchetes(d):
    N = d["noticias"]
    lead = next((n for n in N if n.get("dest")), None)
    ordem = ([lead] if lead else []) + [n for n in N if n is not lead]
    return [n["t"] for n in ordem[:6]]


def _falavel(t):
    t = re.sub(r"https?://\S+", "", str(t or ""))
    t = re.sub(r"R\$\s*([\d.,]+)\s*(milhão|milhões|bilhão|bilhões)\b", r"\1 \2 de reais", t)
    t = re.sub(r"R\$\s*([\d.,]+)\s*mil\b", r"\1 mil reais", t)
    t = re.sub(r"R\$\s*([\d.,]+)", r"\1 reais", t)
    t = t.replace("%", " por cento").replace("&", " e ")
    return re.sub(r"\s+", " ", t).strip(" .")


def texto_leitura(d):
    """Texto lido em voz alta: as 5 notícias mais recentes, com título e um pedacinho do resumo.
    Feito para quem não sabe ler ou enxerga pouco acompanhar as notícias só ouvindo."""
    todas = d["noticias"]
    # as mais recentes, deixando o xadrez (que vem em quantidade) só se faltar notícia
    N = ([n for n in todas if not n.get("xz")] + [n for n in todas if n.get("xz")])[:5]
    if not N:
        return ""
    numeros = ["Primeira", "Segunda", "Terceira", "Quarta", "Quinta"]
    partes = ["Noticiário Oeirense. Estas são as cinco notícias mais recentes."]
    for i, n in enumerate(N):
        t = _falavel(n.get("t"))
        r = _falavel(n.get("s"))
        if r.lower().startswith(("leia a matéria", "notícia de")) or r[:40].lower() == t[:40].lower():
            r = ""
        if len(r) > 220:
            frase = re.match(r"(.{40,220}?[.!?])(\s|$)", r)
            r = frase.group(1) if frase else r[:220].rsplit(" ", 1)[0]
        if r and r[-1] not in ".!?":
            fim = max(r.rfind(". "), r.rfind("! "), r.rfind("? "))
            if fim > 30:
                r = r[:fim + 1]
            else:  # resumo cortado pela fonte: tira as palavrinhas soltas do fim
                r = re.sub(r"(\s+(com|de|da|do|das|dos|e|em|no|na|nos|nas|para|por|que|a|o|as|os|ao|um|uma))+$", "", r, flags=re.I)
        r = r.rstrip(" .")
        cat = _falavel(n.get("c"))
        partes.append(f"{numeros[i]} notícia{', de ' + cat if cat else ''}: {t}." + (f" {r}." if r else ""))
    partes.append("Essas e outras notícias você acompanha no Noticiário Oeirense.")
    return " ".join(partes)


def gravar_voz(d):
    txt = texto_leitura(d)
    if not txt:
        return
    chave = hashlib.sha1(txt.encode()).hexdigest()[:10]
    if d.get("voz_t") == chave and os.path.exists(os.path.join(RAIZ, "manchetes.mp3")):
        return
    try:
        subprocess.run(["edge-tts", "--voice", "pt-BR-AntonioNeural", "--rate=-8%", "--text", txt,
                        "--write-media", os.path.join(RAIZ, "manchetes.mp3")], check=True, timeout=180)
        d["voz"] = AGORA.strftime("%Y%m%d%H%M")
        d["voz_t"] = chave
    except Exception as e:
        print("voz falhou:", e, file=sys.stderr)
        d.pop("voz", None)
        d.pop("voz_t", None)


# ---------- xadrez (vai na editoria Esporte) ----------
XADREZ_FEED = "https://news.google.com/rss/search?q=xadrez+when:3d&hl=pt-BR&gl=BR&ceid=BR:pt-419"


def atualizar_xadrez(d):
    lista = d.get("noticias", [])
    pend = d.get("pendentes", [])
    conhecidas = {chave_url(n["u"]) for n in lista + pend + d.get("removidas", []) if n.get("u")}
    titulos = [palavras(n["t"]) for n in lista + pend]
    prox = max([n.get("id", 0) for n in lista + pend if n.get("id", 0) < 900000000] + [0]) + 1
    try:
        itens = fonte_feed(XADREZ_FEED, "Google Notícias")
    except Exception as e:
        print("xadrez falhou:", e, file=sys.stderr)
        return 0
    novas = []
    for it in itens:
        t, f = it["t"], "Google Notícias"
        if " - " in t:
            t, f = t.rsplit(" - ", 1)
        if "xadrez" not in sem_acento(t) or chave_url(it["u"]) in conhecidas or parecida(t, titulos):
            continue
        dt = it.get("dt") or AGORA
        if dt < AGORA - timedelta(days=3) or any(x in sem_acento(t) for x in ANUNCIO):
            continue
        titulos.append(palavras(t))
        novas.append({"c": "Esporte", "lo": 0, "d": dt.strftime("%Y-%m-%d"), "h": dt.strftime("%Hh%M"),
                      "t": t.strip(), "s": "Notícia de xadrez. Leia a matéria completa na fonte.", "f": f.strip(),
                      "u": it["u"], "k": "sport", "xz": 1, "id": prox})
        prox += 1
        if len(novas) >= 2:
            break
    if novas:
        xz = sorted([n for n in novas + lista if n.get("xz")], key=lambda n: (n["d"], n.get("h", "")), reverse=True)[:4]
        ids = {n["id"] for n in xz}
        lista = [n for n in novas + lista if not n.get("xz") or n["id"] in ids]
        lista.sort(key=lambda n: (n.get("d", ""), n.get("h") or "00h00"), reverse=True)
        d["noticias"] = lista[:MAX_LISTA + 4]
    print(f"{len(novas)} xadrez nova(s)")
    return len(novas)


# ---------- revisão humana: crimes, acidentes, mortes, acusações, menores e justiça ----------
# Essas notícias NÃO aparecem no site sozinhas: ficam em "pendentes" até o dono aprovar no painel.
SENSIVEL = ["morte", "morre", "morreu", "morto", "morta", "obito", "falec", "assassin", "homicid", "estupr", "abuso", "assedi",
            "crianca", "menor de idade", "adolescente", "vitima", "ferid", "acidente", "colisao", "capot", "atropel", "tiro!", "tiros!", "tiroteio",
            "facada", "esfaque", "baleado", "preso", "presa", "prisao", "detido", "suspeit", "acusad", "denuncia", "investiga",
            "furto", "roubo", "assalt", "trafico", "droga!", "drogas!", "arma!", "armas!", "violencia", "agress", "suicid", "corpo", "cadaver",
            "policia", "delegad", "flagrante", "mandado de", "condenad", "julgament", "justica", "juiz", "reu!", "reus!",
            "ministerio publico", "mpf!", "mppi!", "fraude", "golpe", "desvio", "corrupc", "improbidade", "sequestr", "desaparec"]
# cada termo vale só no começo de uma palavra ("arma" não pega "farmácia"); com "!" no fim, só a palavra inteira ("droga!" não pega "drogaria")
_SENS = re.compile("|".join(r"\b" + re.escape(p.rstrip("!")) + (r"\b" if p.endswith("!") else "") for p in SENSIVEL))


def sensivel(n):
    if n.get("ex"):
        return False  # notícia própria: o próprio dono escreveu e publicou
    if n.get("c") == "Polícia":
        return True
    return bool(_SENS.search(sem_acento(str(n.get("t", "")) + " " + str(n.get("s", "")))))


# ---------- painel do administrador (robo/controle.json) ----------
def aplicar_controle(d):
    """Aplica o que o dono decidiu no painel: apagar notícias, destaque e notícias próprias."""
    import hashlib
    cam = os.path.join(os.path.dirname(os.path.abspath(__file__)), "controle.json")
    try:
        txt = open(cam, encoding="utf-8").read()
        c = json.loads(txt)
    except Exception as e:
        print("controle ilegível:", e, file=sys.stderr)
        return 0
    marca = hashlib.sha1(txt.encode("utf-8")).hexdigest()[:12]
    mudou = d.get("controle") != marca
    d["controle"] = marca
    fora = {str(x) for x in c.get("apagadas", [])}
    bloq = [str(x).lower() for x in c.get("fontes_bloqueadas", []) if str(x).strip()]
    def bloqueada(n):
        alvo = (str(n.get("f", "")) + " " + str(n.get("u", ""))).lower()
        return not n.get("ex") and any(b in alvo for b in bloq)
    lista = [n for n in d.get("noticias", []) if str(n.get("id")) not in fora and n.get("u", "") not in fora and not n.get("ex")]
    limite = (AGORA - timedelta(days=DIAS)).strftime("%Y-%m-%d")
    for p in c.get("proprias", []):
        if str(p.get("id")) in fora or not p.get("t") or p.get("d", "") < limite:
            continue
        n = {"c": p.get("c") or "Cidade", "lo": 1, "d": p.get("d") or AGORA.strftime("%Y-%m-%d"), "h": p.get("h", ""),
             "t": p["t"].strip(), "s": (p.get("s") or "").strip(), "f": "Noticiário Oeirense", "u": "", "k": p.get("k") or "",
             "id": int(p["id"]), "ex": 1, "txt": (p.get("texto") or "").strip()}
        if p.get("a"):
            n["a"] = p["a"].strip()
        lista.append(n)
    dest = c.get("destaque")
    for n in lista:
        n.pop("dest", None)
        if dest is not None and str(n.get("id")) == str(dest):
            n["dest"] = 1
    # edições feitas no painel (título e resumo)
    edic = c.get("edicoes", {}) or {}
    for n in lista + d.get("pendentes", []):
        e = edic.get(str(n.get("id")))
        if e:
            if e.get("t"):
                n["t"] = str(e["t"])[:200]
            if e.get("s"):
                n["s"] = str(e["s"])[:400]
    palavras = [sem_acento(x) for x in c.get("palavras_revisar", []) if str(x).strip()]
    pausa = c.get("pausado_desde_id")
    av = c.get("aviso")
    if isinstance(av, dict) and av.get("texto") and str(av.get("ate", "")) > AGORA.strftime("%Y-%m-%dT%H:%M"):
        d["aviso"] = {"texto": str(av["texto"])[:160], "ate": str(av["ate"])}
    else:
        d.pop("aviso", None)
    # revisão humana: o que é sensível e não foi aprovado vai para "pendentes"
    aprov = {str(x) for x in c.get("aprovadas", [])}
    todas = {}
    for n in d.get("pendentes", []) + lista:
        todas[str(n.get("id"))] = n
    lista, pend = [], []
    for k, n in todas.items():
        if k in fora or n.get("u", "") in fora or bloqueada(n):
            continue
        mot = juridico.motivos(n, sensivel) if k not in aprov else []
        if k not in aprov and not n.get("ex"):
            txt = sem_acento(str(n.get("t", "")) + " " + str(n.get("s", "")))
            achou = [w for w in palavras if re.search(r"\b" + re.escape(w), txt)]
            if achou:
                mot = mot + [f"Tem a palavra que você mandou revisar: {achou[0]}"]
            if isinstance(pausa, int) and str(k).isdigit() and int(k) > pausa:
                mot = mot + ["Publicação automática pausada por você no painel"]
        if mot:
            if n.get("d", "") >= limite:
                n.pop("dest", None)
                n["motivo"] = mot
                pend.append(n)
        else:
            n.pop("motivo", None)
            lista.append(n)
    pend.sort(key=lambda n: (n.get("d", ""), n.get("h") or "00h00"), reverse=True)
    d["pendentes"] = pend[:60]
    lista.sort(key=lambda n: (n.get("d", ""), n.get("h") or "00h00"), reverse=True)
    d["noticias"] = lista
    return 1 if mudou else 0


def main():
    d = json.load(open(ARQ, encoding="utf-8"))
    novas = atualizar_noticias(d)
    novas += atualizar_urgente(d)
    novas += atualizar_xadrez(d)
    try:
        import painel
        novas += painel.rodar(d)
    except Exception as e:
        print("painel falhou:", e, file=sys.stderr)
    novas += aplicar_controle(d)
    try:
        novas += juridico.vigiar_fontes(d, AGORA)
    except Exception as e:
        print("vigia das fontes falhou:", e, file=sys.stderr)
    try:
        _c = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "controle.json"), encoding="utf-8"))
        novas += juridico.varrer_antigas(d, {str(x) for x in _c.get("aprovadas", [])}, sensivel, AGORA)
    except Exception as e:
        print("varredura das páginas antigas falhou:", e, file=sys.stderr)
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import aovivo
        live_mudou = aovivo.atualizar(d)
    except Exception as e:
        print("ao vivo falhou:", e, file=sys.stderr)
        live_mudou = False
    try:
        import resumo
        novas += resumo.gerar(d, AGORA)
    except Exception as e:
        print("resumo do dia falhou:", e, file=sys.stderr)
    ultima = data_de(d.get("atualizado", ""))
    if not novas and not live_mudou and ultima and AGORA - ultima < timedelta(minutes=30):
        print("nada novo; sem publicar")  # economiza publicações do GitHub Pages
        return
    atualizar_tempo(d)
    atualizar_mais_lidas(d)
    gravar_voz(d)
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import paginas
        paginas.gerar(d)
        if juridico.conferir(d):
            paginas.gerar(d)  # refaz versão leve, mapa e feed sem as páginas com erro
    except Exception as e:
        print("páginas falharam:", e, file=sys.stderr)
    d.pop("gh_erro", None)
    d["juridico"] = {"em": AGORA.strftime("%Y-%m-%d %H:%M"), "no_ar": len(d.get("noticias", [])),
                     "esperando": len(d.get("pendentes", [])), "removidas": len(d.get("removidas", [])),
                     "retiradas": len(d.get("retiradas", []))}
    d["atualizado"] = AGORA.strftime("%Y-%m-%dT%H:%M:00-03:00")
    json.dump(d, open(ARQ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if False:
        open(os.path.join(RAIZ, "sitemap.xml"), "w", encoding="utf-8").write(
            '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f' <url><loc>https://noticiariooeirense.github.io/</loc><lastmod>{AGORA.strftime("%Y-%m-%dT%H:%M:00-03:00")}</lastmod>'
            '<changefreq>hourly</changefreq><priority>1.0</priority></url>\n</urlset>\n')


if __name__ == "__main__":
    main()
