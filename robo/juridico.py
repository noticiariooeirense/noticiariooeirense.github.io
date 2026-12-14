# Robô jurídico: o "administrador" automático das notícias.
# Confere cada notícia com regras tiradas da lei e, se achar risco, TIRA DO AR e manda para o painel
# do dono com o motivo. Nada é apagado de vez sem o dono: ele aprova ou apaga no painel (admin.html).
# Também vigia as fontes (se a matéria original sumiu, a nossa sai do ar) e confere as páginas geradas.
# Não usa IA e é grátis. São regras automáticas: ajudam muito, mas não substituem um advogado.
import json, os, re, sys, unicodedata
from datetime import timedelta

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFD", str(s or "").lower()) if unicodedata.category(c) != "Mn")


# ---------- regras ----------
CPF = re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b")
RG = re.compile(r"\brg\s*(n[ºo°.]?\s*)?\d[\d.\-]{5,}", re.I)
TELEFONE = re.compile(r"(\(?\b\d{2}\)?\s*)?\b9\s?\d{4}-?\d{4}\b")
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b")
MENOR = re.compile(r"\b(crianca|adolescente|menor de idade|menor infrator|menino|menina|garoto|garota|bebe|recem-nascid[oa]|"
                   r"estudante de \d{1,2} anos|(?:de|com) (?:[1-9]|1[0-7]) anos)\b")
CULPA = re.compile(r"\b(bandid[oa]s?|assassin[oa]s?|ladr(ao|oes|ona)|estuprador(es)?|criminos[oa]s?|traficantes?|vagabund[oa]s?|"
                   r"marginal|marginais|meliantes?|pedofil[oa]s?)\b")
CRIME = re.compile(r"\b(crime|preso|presa|prisao|apreendid[oa]|apreensao|homicidio|estupro|abuso|assalto|roubo|furto|droga|"
                   r"trafico|policia|delegacia|morte|morreu|morto|morta|acidente|agress|violencia|ato infracional|maus.tratos|negligencia|abandon)")


SEXUAL = re.compile(r"\b(estupr|abuso sexual|abusad[oa] sexualmente|importunacao sexual|assedio sexual|exploracao sexual)")
ACUSADO = r"(?:suspeit[oa]s?|acusad[oa]s?|pres[oa]s?|detid[oa]s?|investigad[oa]s?|denunciad[oa]s?|indiciad[oa]s?|autuad[oa]s?|capturad[oa]s?)"
NOME = r"([A-ZÁÉÍÓÚÂÊÔÃÕÇ][a-záéíóúâêôãõç]{2,}(?:\s+(?:d[aeo]s?\s+)?[A-ZÁÉÍÓÚÂÊÔÃÕÇ][a-záéíóúâêôãõç]{2,})+)"
NOME_ACUSADO = re.compile(r"\b" + NOME + r"(?:,\s*(?:de\s+)?\d{1,3}\s+anos,?)?\s+(?:foi|é|e|segue|está|esta|ficou)\s+" + ACUSADO
                          + r"|\b" + ACUSADO + r"[^.]{0,40}?(?:identificad[oa]\s+como|chamad[oa]|conhecid[oa]\s+como)\s+" + NOME)
NAO_PESSOA = {"policia", "militar", "civil", "federal", "rodoviaria", "piaui", "oeiras", "teresina", "picos", "floriano", "brasil",
              "justica", "ministerio", "publico", "tribunal", "delegacia", "batalhao", "prefeitura", "camara", "estado", "governo",
              "sao", "santa", "santo", "rua", "avenida", "praca", "bairro", "operacao", "secretaria", "hospital", "regional",
              "pio", "elesbao", "veloso", "fidalgo", "colonia", "nacional", "guarda", "municipal"}


def nome_de_acusado(texto):
    """Procura nome completo de suspeito ou preso (ex.: "João Silva foi preso"). Iniciais (F.D.S.) não contam."""
    for m in NOME_ACUSADO.finditer(texto):
        nome = m.group(1) or m.group(2) or ""
        partes = [sem_acento(p) for p in nome.split() if len(p) > 2]
        if len(partes) >= 2 and not any(p in NAO_PESSOA for p in partes):
            return nome
    return ""


def _lista_ofensas():
    try:
        L = json.load(open(os.path.join(RAIZ, "moderacao.json"), encoding="utf-8"))
        return [sem_acento(r) for r in L.get("raizes", []) if len(r) >= 4]
    except Exception:
        return []


OFENSAS = _lista_ofensas()


def motivos(n, sensivel=None):
    """Lista de motivos para a notícia esperar o dono. Vazia = pode publicar.
    Regra do dono (14/12): notícia de polícia é publicada normalmente; o robô só segura o que tem
    risco real de processo. O parâmetro "sensivel" fica só por compatibilidade e não é mais usado."""
    if n.get("ex"):
        return []  # notícia própria: foi o dono que escreveu e publicou
    texto = " ".join(str(n.get(k) or "") for k in ("t", "s", "txt"))
    s = sem_acento(texto)
    m = []
    if CPF.search(texto) or RG.search(texto) or EMAIL.search(texto) or TELEFONE.search(texto):
        m.append("Tem dado pessoal (CPF, RG, telefone ou e-mail). LGPD, art. 7º")
    if MENOR.search(s) and CRIME.search(s):
        m.append("Pode identificar criança ou adolescente em caso de crime ou violência. ECA, art. 143 e 247")
    if CULPA.search(s):
        m.append("Chama alguém de criminoso antes da condenação. Constituição, art. 5º, LVII (presunção de inocência)")
    nome = nome_de_acusado(texto)
    if nome:
        m.append(f"Cita o nome de suspeito ou preso ({nome}) antes da condenação. Constituição, art. 5º, X e LVII")
    if SEXUAL.search(s) and re.search(NOME, texto):
        m.append("Crime sexual com nome de pessoa: pode expor a vítima. Código Penal, art. 234-B")
    palavras = re.sub(r"[^a-z]", " ", s).split()
    if any(any(p.startswith(o) for o in OFENSAS) for p in palavras):
        m.append("Tem palavrão ou ofensa. Código Penal, arts. 138 a 140 (calúnia, difamação e injúria)")
    return m


# ---------- vigia das fontes ----------
def vigiar_fontes(d, agora, baixar_status=None, intervalo_min=1):
    """A cada rodada do robô (de 2 em 2 minutos), abre a matéria original de cada notícia. Se a fonte apagou (erro 404 ou 410)
    duas vezes seguidas, a notícia sai do ar e vai para a lista "removidas". Devolve quantas saíram."""
    ultimo = d.get("fontes_vistas_em", "")
    if ultimo and ultimo > (agora - timedelta(minutes=intervalo_min)).strftime("%Y-%m-%dT%H:%M"):
        return 0
    d["fontes_vistas_em"] = agora.strftime("%Y-%m-%dT%H:%M")
    baixar_status = baixar_status or _status
    falhas = d.get("fontes_falhas", {})
    novas_falhas, fora = {}, []
    for n in d.get("noticias", []) + d.get("pendentes", []):
        u = str(n.get("u") or "")
        if n.get("ex") or not u.startswith("https://") or "news.google.com" in u:
            continue
        st = baixar_status(u)
        if st in (404, 410):
            k = str(n.get("id"))
            novas_falhas[k] = falhas.get(k, 0) + 1
            if novas_falhas[k] >= 2:
                fora.append(n)
    d["fontes_falhas"] = {k: v for k, v in novas_falhas.items() if k not in {str(n.get("id")) for n in fora}}
    if not fora:
        return 0
    ids = {str(n.get("id")) for n in fora}
    d["noticias"] = [n for n in d.get("noticias", []) if str(n.get("id")) not in ids]
    d["pendentes"] = [n for n in d.get("pendentes", []) if str(n.get("id")) not in ids]
    rem = d.get("removidas", [])
    for n in fora:
        rem.insert(0, {"id": n.get("id"), "t": n.get("t"), "f": n.get("f"), "u": n.get("u"), "p": n.get("p", ""),
                       "em": agora.strftime("%Y-%m-%d %H:%M"), "motivo": "A fonte apagou a matéria original"})
        _apaga_pagina(n.get("p"))
    d["removidas"] = rem[:50]
    print(f"jurídico: {len(fora)} notícia(s) saíram do ar porque a fonte apagou a matéria")
    return len(fora)


def _status(u):
    from urllib.request import Request, urlopen
    from urllib.error import HTTPError
    try:
        r = Request(u, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124 Safari/537.36"})
        with urlopen(r, timeout=15) as f:
            return f.status
    except HTTPError as e:
        return e.code
    except Exception:
        return 0  # sem resposta não conta como apagada


def _apaga_pagina(p):
    p = str(p or "")
    cam = os.path.join(RAIZ, p)
    if re.fullmatch(r"n/[0-9]+-[a-z0-9-]+\.html", p) and os.path.isfile(cam):
        os.remove(cam)


# ---------- conferente das páginas ----------
def conferir_pagina(n):
    """Confere a página gerada de uma notícia. Devolve o problema, ou "" se estiver tudo certo."""
    p = str(n.get("p") or "")
    if not re.fullmatch(r"n/[0-9]+-[a-z0-9-]+\.html", p):
        return "endereço da página inválido"
    cam = os.path.join(RAIZ, p)
    if not os.path.isfile(cam):
        return "a página não foi criada"
    h = open(cam, encoding="utf-8").read()
    if len(h) < 1500:
        return "página vazia ou cortada"
    for falta, nome in (("<h1>", "título"), ('rel="canonical"', "endereço oficial"), ("</html>", "fim da página"),
                        ("Noticiário Oeirense", "nome do jornal")):
        if falta not in h:
            return f"falta {nome}"
    if not n.get("ex") and str(n.get("f") or "") and str(n.get("f")) not in h:
        return "falta o crédito da fonte"
    if n.get("c") == "Polícia" and "presunção de inocência" not in h.lower() and "presuncao de inocencia" not in sem_acento(h):
        return "falta o aviso de presunção de inocência"
    if re.search(r">\s*None\s*<|\{e\(|\{n\[", h):
        return "texto quebrado na página"
    return ""


def conferir(d):
    """Tira do ar (para o painel) as notícias cuja página saiu com erro. Devolve quantas."""
    ruins = []
    for n in d.get("noticias", []):
        prob = conferir_pagina(n)
        if prob:
            n["motivo"] = ["Página com erro: " + prob]
            ruins.append(n)
    if ruins:
        ids = {str(n.get("id")) for n in ruins}
        d["noticias"] = [n for n in d["noticias"] if str(n.get("id")) not in ids]
        d["pendentes"] = ruins + d.get("pendentes", [])
        print(f"jurídico: {len(ruins)} página(s) com erro foram para o painel", file=sys.stderr)
    return len(ruins)


# ---------- páginas antigas ----------
def ler_pagina(cam):
    """Tira título, resumo, data e editoria de uma página de notícia já publicada."""
    import html as H
    h = open(cam, encoding="utf-8").read()
    m = re.search(r'<script type="application/ld\+json">(.*?)</script>', h, re.S)
    try:
        j = json.loads(m.group(1).replace("\\u003c", "<")) if m else {}
    except ValueError:
        j = {}
    cat = re.search(r'<span class="tag"[^>]*>([^<]*)</span>', h)
    fonte = re.search(r"Conteúdo original de <b>([^<]*)</b>", h)
    return {"t": j.get("headline", ""), "s": j.get("description", ""), "d": j.get("datePublished", ""),
            "c": H.unescape(cat.group(1)) if cat else "", "f": H.unescape(fonte.group(1)) if fonte else "",
            "ex": "EXCLUSIVO NO" in h}


def varrer_antigas(d, aprovadas, sensivel, agora):
    """Confere as páginas antigas que continuam no site (já saíram da página inicial).
    As que hoje precisariam de revisão saem do ar e ficam listadas no painel. Devolve quantas."""
    import glob
    vivas = {str(n.get("p")) for n in d.get("noticias", [])}
    existentes = {os.path.basename(c).split("-", 1)[0] for c in glob.glob(os.path.join(RAIZ, "n", "*.html"))}
    ret = [r for r in d.get("retiradas", []) if str(r.get("id")) not in existentes]  # página que voltou sai da lista
    saiu = 0
    for cam in sorted(glob.glob(os.path.join(RAIZ, "n", "*.html"))):
        p = "n/" + os.path.basename(cam)
        k = p[2:].split("-", 1)[0]
        if p in vivas or k in aprovadas or not re.fullmatch(r"n/[0-9]+-[a-z0-9-]+\.html", p):
            continue
        n = ler_pagina(cam)
        mot = motivos(n, sensivel)
        if mot:
            os.remove(cam)
            ret.insert(0, {"id": k, "t": n["t"], "f": n["f"], "em": agora.strftime("%Y-%m-%d %H:%M"), "motivo": mot})
            saiu += 1
    d["retiradas"] = ret[:100]
    if saiu:
        print(f"jurídico: {saiu} página(s) antiga(s) saíram do ar")
    return saiu
