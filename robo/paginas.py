# Gera uma página própria (n/ID-titulo.html) e uma imagem de compartilhamento (n/ID.jpg) para cada notícia.
import os, re, sys, html, json, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from datetime import datetime

SITE = "https://noticiariooeirense.github.io/"
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fontes")
CORES = {"Polícia": "#c62828", "Política": "#1d4f8a", "Saúde": "#0f8a5f", "Educação": "#6a3fb5", "Esporte": "#0a7d3b",
         "Cultura": "#b0247a", "Economia": "#9a6400", "Cidade": "#1747a6", "Região": "#0b6f8f"}
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
e = lambda s: html.escape(str(s or ""), quote=True)


def slug(t):
    t = "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:70].rstrip("-")


def data_br(n):
    try:
        d = datetime.strptime(n["d"], "%Y-%m-%d")
        s = f"{d.day} {MESES[d.month-1]} {d.year}"
    except Exception:
        s = n.get("d", "")
    return s + (f", {n['h']}" if n.get("h") else "")


def _quebra(px, txt, f, larg):
    linhas, linha = [], ""
    for p in txt.split():
        t = (linha + " " + p).strip()
        if px.textlength(t, font=f) > larg and linha:
            linhas.append(linha)
            linha = p
        else:
            linha = t
    linhas.append(linha)
    return linhas


def _fonte(tam, negrito=True):
    from PIL import ImageFont
    return ImageFont.truetype(os.path.join(FONTES, "DejaVuSans-Bold.ttf" if negrito else "DejaVuSans.ttf"), tam)


def _ilustra(n, largura):
    """Desenha a ilustração única da notícia (robo/arte.py) e devolve como imagem."""
    import tempfile
    from PIL import Image
    import arte
    svg = arte.svg(n)
    open(os.path.join(RAIZ, "n", f"{n['id']}.svg"), "w", encoding="utf-8").write(svg)
    tmp = tempfile.mktemp(suffix=".png")
    if not arte.para_png(svg, tmp, largura):
        raise RuntimeError("não consegui desenhar a ilustração")
    im = Image.open(tmp).convert("RGB")
    os.unlink(tmp)
    return im


def _degrade(im, y0, y1, cor, a0, a1):
    from PIL import Image, ImageDraw
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for y in range(y0, y1):
        t = (y - y0) / max(1, y1 - y0)
        d.line([(0, y), (im.size[0], y)], fill=cor + (int(a0 + (a1 - a0) * t),))
    return Image.alpha_composite(im.convert("RGBA"), ov)


def imagem(n, caminho, caminho_ig=None):
    """Imagem de compartilhamento (1200x630) e do Instagram (1080x1350), com a ilustração única."""
    from PIL import Image, ImageDraw
    cor = CORES.get(n.get("c"), "#1747a6")
    tag = str(n.get("c", "Notícia")).upper()
    ilu = _ilustra(n, 1200)
    # --- 1200x630 (link no WhatsApp, Facebook, Google) ---
    W, H = 1200, 630
    im = ilu.crop((0, 45, 1200, 675))
    im = _degrade(im, 0, 330, (6, 18, 50), 225, 0)
    px = ImageDraw.Draw(im)
    for tam in (52, 46, 40, 36):
        f = _fonte(tam)
        linhas = _quebra(px, n["t"], f, W - 120)
        if len(linhas) <= 3:
            break
    b = _fonte(24)
    tw = px.textlength(tag, font=b)
    px.rounded_rectangle([60, 40, 60 + tw + 32, 82], 10, fill=cor, outline="white", width=2)
    px.text((76, 46), tag, font=b, fill="white")
    y = 100
    for l in linhas[:3]:
        px.text((62, y + 3), l, font=f, fill=(0, 0, 0, 160))
        px.text((60, y), l, font=f, fill="white")
        y += int(tam * 1.18)
    px.rectangle([0, H - 78, W, H], fill=(10, 22, 51))
    px.rectangle([0, H - 82, W, H - 78], fill=(245, 197, 66))
    m = _fonte(32)
    px.text((60, H - 58), "Noticiário", font=m, fill="white")
    px.text((60 + px.textlength("Noticiário ", font=m), H - 58), "Oeirense", font=m, fill=(245, 197, 66))
    s = _fonte(22, False)
    fonte = "Fonte: " + str(n.get("f", "")) + "  ·  Ilustração"
    px.text((W - 60 - px.textlength(fonte, font=s), H - 52), fonte, font=s, fill=(200, 210, 222))
    im.convert("RGB").save(caminho, quality=86)
    if not caminho_ig:
        return
    # --- 1080x1350 (post do Instagram) ---
    W, H = 1080, 1350
    ig = Image.new("RGBA", (W, H), (10, 36, 99, 255))
    g = ImageDraw.Draw(ig)
    for y in range(H):
        t = y / H
        g.line([(0, y), (W, y)], fill=(int(29 - 19 * t), int(79 - 55 * t), int(184 - 110 * t), 255))
    top = 118
    g.rectangle([0, 0, W, top], fill=(10, 36, 99, 255))
    g.rectangle([0, top - 6, W, top], fill=(245, 197, 66, 255))
    try:
        lg = Image.open(os.path.join(RAIZ, "no-icone-192.png")).convert("RGBA").resize((76, 76))
        ig.paste(lg, (40, 20), lg)
    except Exception:
        pass
    m = _fonte(44)
    g.text((136, 34), "Noticiário", font=m, fill="white")
    g.text((136 + g.textlength("Noticiário ", font=m), 34), "Oeirense", font=m, fill=(245, 197, 66))
    il = ilu.resize((W, int(W * 675 / 1200)))
    ig.paste(il, (0, top))
    yb = top + il.size[1]
    g.rectangle([0, yb, W, yb + 6], fill=(245, 197, 66, 255))
    b = _fonte(30)
    tw = g.textlength(tag, font=b)
    g.rounded_rectangle([56, yb + 44, 56 + tw + 40, yb + 100], 12, fill=cor, outline="white", width=3)
    g.text((76, yb + 52), tag, font=b, fill="white")
    for tam in (66, 60, 54, 48, 42):
        f = _fonte(tam)
        linhas = _quebra(g, n["t"], f, W - 112)
        if len(linhas) * tam * 1.2 <= H - yb - 260:
            break
    y = yb + 130
    for l in linhas[:6]:
        g.text((59, y + 3), l, font=f, fill=(0, 0, 0, 140))
        g.text((56, y), l, font=f, fill="white")
        y += int(tam * 1.2)
    s = _fonte(28, False)
    g.rectangle([0, H - 96, W, H], fill=(6, 18, 50, 255))
    g.text((56, H - 64), "@noticiariooeirense", font=_fonte(30), fill=(245, 197, 66))
    fonte = "Fonte: " + str(n.get("f", ""))
    g.text((W - 56 - g.textlength(fonte, font=s), H - 62), fonte, font=s, fill=(200, 210, 222))
    ig.convert("RGB").save(caminho_ig, quality=88)


CSS = """*{box-sizing:border-box}body{margin:0;background:#e3e9f0 linear-gradient(#c9d6e4,#e3e9f0 300px) no-repeat;font-family:Verdana,Tahoma,sans-serif;color:#24323f}
a{color:#1a4f9c}.hd{background:linear-gradient(#5a95ea 0,#2f6fd6 48%,#1d55c0 52%,#123f97);border-bottom:1px solid #0a2463;box-shadow:0 2px 6px rgba(0,0,0,.2)}
.hd a{display:flex;align-items:center;gap:10px;max-width:760px;margin:0 auto;padding:12px 16px;color:#fff;text-decoration:none;font:bold 1.35rem "Trebuchet MS",Verdana,sans-serif;letter-spacing:-.03em;text-shadow:0 1px 1px rgba(0,0,0,.4)}
.hd a b{color:#f5c542}.hd img{width:38px;height:38px;border-radius:9px}
main{max-width:760px;margin:16px auto;padding:0 12px}.box{background:#fff;border:1px solid #c9d3de;border-radius:8px;box-shadow:0 1px 3px rgba(0,0,0,.08);overflow:hidden}
.ct{padding:18px}.tag{display:inline-block;color:#fff;font:bold 11px Verdana;text-transform:uppercase;letter-spacing:.04em;padding:4px 8px;border-radius:4px}
h1{font:bold 1.6rem/1.25 Georgia,"Times New Roman",serif;color:#1a3f75;margin:10px 0}.meta{font-size:.75rem;color:#5b6878}
.res{font-size:1rem;line-height:1.65;margin:16px 0}.pic{display:block;width:100%;height:auto;border-bottom:1px solid #c9d3de}
.btns{display:flex;flex-wrap:wrap;gap:8px;margin-top:8px}.btn{display:inline-flex;align-items:center;gap:6px;padding:11px 16px;border-radius:8px;font:bold .85rem Verdana;color:#fff;text-decoration:none;text-shadow:0 -1px 0 rgba(0,0,0,.25);box-shadow:inset 0 1px 0 rgba(255,255,255,.5),0 1px 2px rgba(0,0,0,.2)}
.o{background:linear-gradient(#fff3b0,#ffd54a 50%,#e8b923 51%,#f5c542);border:1px solid #b07a00;color:#3b2a00!important;text-shadow:none!important}.g{background:linear-gradient(#7ed957,#3fae2a 50%,#2f9a1d 51%,#3aa827);border:1px solid #23780f}.b{background:linear-gradient(#6aa8ea,#2f74c4 50%,#2463ad 51%,#2d74c6);border:1px solid #1d4f8a}
.sh{background:linear-gradient(#6aa8ea,#2f74c4 50%,#2463ad 51%,#2d74c6);color:#fff;font:bold 1rem "Trebuchet MS",Verdana;padding:8px 14px;margin:0;text-shadow:0 -1px 0 rgba(0,0,0,.35)}
ul{list-style:none;margin:0;padding:6px 14px 12px}li{padding:9px 0;border-bottom:1px dotted #c9d3de;font-size:.85rem}li:last-child{border:0}li a{font-weight:bold;text-decoration:none}
.nota{font-size:.72rem;color:#5b6878;margin-top:14px}footer{text-align:center;font-size:.75rem;color:#5b6878;padding:20px}
/* TEMA NOVO 2026 (páginas internas): azul-marinho e dourado, sem brilhos */
body{background:#f3f5f9!important;font-family:system-ui,-apple-system,"Segoe UI",Roboto,Verdana,sans-serif!important;color:#111827!important}
a{color:#12357f}
.hd{background:#0a2463!important;border-bottom:3px solid #f5c542!important;box-shadow:0 6px 18px rgba(10,36,99,.12)!important}
.hd,.hd a,.hd span{font-family:Georgia,"Times New Roman",serif!important;font-weight:800!important;letter-spacing:-.01em!important;text-shadow:none!important}
.hd b{color:#f5c542!important}.hd img{box-shadow:0 0 0 2px #f5c542}
.box,.bx{background:#fff!important;border:1px solid #e5e8ee!important;border-radius:14px!important;box-shadow:0 2px 10px rgba(17,24,39,.06)!important}
h1{font-family:Georgia,"Times New Roman",serif!important;font-weight:800!important;letter-spacing:-.015em}
h1,h2{color:#0a2463!important}
.btn{text-shadow:none!important;box-shadow:none!important;border-radius:10px!important}
.btn.o,.o{background:#f5c542!important;border:1px solid #e0b02a!important;color:#2b1d00!important}
.btn.g,.g{background:#1f9d55!important;border:1px solid #1f9d55!important}
.btn.b,.b{background:#0a2463!important;border:1px solid #0a2463!important}
.sh{background:#fff!important;color:#0a2463!important;text-shadow:none!important;border-bottom:2px solid #e5e8ee;position:relative;font-family:Georgia,serif!important}
.sh::after{content:"";position:absolute;left:14px;bottom:-2px;width:56px;height:3px;background:#f5c542}
input,select,textarea{border-radius:10px!important;border-color:#cfd6e0!important}
form button[type=submit],button.ok{background:#0a2463!important;border:1px solid #0a2463!important;color:#fff!important;text-shadow:none!important;border-radius:10px!important}
button.perigo{background:#c8102e!important;border-color:#c8102e!important}
:focus-visible{outline:3px solid #f5c542!important;outline-offset:2px}
@media(prefers-color-scheme:dark){body{background:#0a1020!important;color:#e8edf7!important}a{color:#ffd96a}
.box,.bx{background:#111a2e!important;border-color:#24324f!important;color:#e8edf7}h1,h2{color:#fff!important}
.meta,.nota,small,.ajuda,.i,p.i,.nt{color:#a9b4c8!important}input,select,textarea{background:#0f1830!important;color:#e8edf7!important;border-color:#2f3f63!important}
.sh{background:#111a2e!important;color:#fff!important;border-color:#24324f}li{border-color:#24324f!important}.res{color:#e8edf7}}
"""


AVISO_POLICIA = ('<p class="nota" style="background:#fff8e1;border:1px solid #f1d27a;border-radius:10px;padding:10px 12px;margin:14px 0 0;color:#3b2a00">'
                 'Pessoas citadas como suspeitas ou investigadas são consideradas inocentes até decisão final da Justiça '
                 '(Constituição Federal, art. 5º, LVII). Esta notícia passou por revisão da redação antes de ser publicada.</p>')


def pagina(n, outras):
    url = SITE + n["p"]
    img = SITE + n["pi"]
    cor = CORES.get(n.get("c"), "#1747a6")
    texto_wa = f"{n['t']}\n{url}"
    ld = {"@context": "https://schema.org", "@type": "NewsArticle", "headline": n["t"][:110], "description": n.get("s", ""),
          "image": [img], "datePublished": n.get("d", ""), "mainEntityOfPage": url,
          "publisher": {"@type": "Organization", "name": "Noticiário Oeirense", "logo": {"@type": "ImageObject", "url": SITE + "no-icone-512.png"}},
          "isBasedOn": n.get("u", "")}
    mais = "".join(f'<li><span class="meta">{e(o.get("c"))}</span><br><a href="{e(SITE + o["p"])}">{e(o["t"])}</a></li>' for o in outras)
    fonte_link = f'<a class="btn o" href="{e(n["u"])}" target="_blank" rel="noopener">Ler a matéria completa no {e(n.get("f"))} ›</a>' if n.get("u", "").startswith("https://") else ""
    from urllib.parse import quote
    return f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(n['t'])} | Noticiário Oeirense</title><meta name="description" content="{e(n.get('s'))}"><link rel="canonical" href="{e(url)}">
<meta property="og:type" content="article"><meta property="og:site_name" content="Noticiário Oeirense"><meta property="og:title" content="{e(n['t'])}">
<meta property="og:description" content="{e(n.get('s'))}"><meta property="og:url" content="{e(url)}"><meta property="og:image" content="{e(img)}">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0b1f4d"><link rel="icon" href="../no-icone-192.png"><script>try{{var f=parseInt(localStorage.getItem("no-fs")||"100",10);if(f>=80&&f<=160&&f!==100)document.documentElement.style.fontSize=f+"%"}}catch(e){{}}</script><link rel="apple-touch-icon" href="../no-icone-180.png">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace('<', '\\u003c')}</script><style>{CSS}</style></head><body>
<header class="hd"><a href="../"><img src="../no-icone-192.png" alt=""><span>Noticiário <b>Oeirense</b></span></a></header>
<main><article class="box"><img class="pic" src="{e(n['pi'].split('/')[-1])}" alt="Ilustração sobre {e(n.get('c', 'a notícia'))} (imagem ilustrativa, não é foto do fato)" width="1200" height="630"><div class="ct">
<span class="tag" style="background:{cor}">{e(n.get('c'))}</span><h1>{e(n['t'])}</h1><div class="meta">{('<b style="color:#b07a00">EXCLUSIVO NO</b> · ' if n.get('ex') else '')}{e(data_br(n))}{(' · Por ' + e(n['a'])) if n.get('a') else ''} · Fonte: {e(n.get('f'))}</div>
<p class="res">{('' if n.get('ex') else '<span style="color:#5b6878;font-size:.85rem">Trecho: </span>')}{e(n.get('s'))}</p>{''.join(f'<p class="res">{e(par)}</p>' for par in str(n.get('txt') or '').split(chr(10)) if par.strip())}{AVISO_POLICIA if n.get('c') == 'Polícia' else ''}<p class="nota" style="margin:12px 0 0">{'' if n.get('ex') else 'Resumo da matéria publicada pelo veículo citado; as informações são de responsabilidade dele. '}Viu um erro ou foi citado? <a href="../privacidade.html#correcoes">Peça correção ou direito de resposta</a>.</p><div class="btns" id="noSalvar">{fonte_link}<a class="btn g" href="https://wa.me/?text={quote(texto_wa)}" target="_blank" rel="noopener">Compartilhar no WhatsApp</a><a class="btn g" href="https://whatsapp.com/channel/0029VbEqi3Y84OmAfFalbF0l" target="_blank" rel="noopener">Seguir canal no WhatsApp</a><a class="btn b" href="../">Mais notícias</a></div>
<p class="nota">{'Reportagem do Noticiário Oeirense.' if n.get('ex') else 'Resumo feito pelo Noticiário Oeirense a partir da matéria original. Todo o crédito é de ' + e(n.get('f')) + '.'} Viu algo errado? Fale com a redação pelo <a href="https://wa.me/5589994097086">WhatsApp</a>.</p></div></article>
<section class="box" style="margin-top:16px"><h2 class="sh">Mais notícias</h2><ul>{mais}</ul></section></main>
<footer><p class="nota" style="margin:0 0 10px">{'Para reproduzir esta notícia, cite: <b>Fonte: Noticiário Oeirense</b> e o link desta página.' if n.get('ex') else 'Conteúdo original de <b>' + e(n.get('f')) + '</b>. Para reproduzir, cite o veículo original.'} <a href="https://wa.me/5589994097086?text=Ol%C3%A1%21%20Gostaria%20de%20pedir%20a%20remo%C3%A7%C3%A3o%20ou%20corre%C3%A7%C3%A3o%20de%20um%20conte%C3%BAdo%20do%20Notici%C3%A1rio%20Oeirense.%20Link%3A%20">Pedir remoção ou correção</a></p>© Noticiário Oeirense · <a href="../">Página inicial</a> · <a href="https://www.instagram.com/noticiariooeirense/">Instagram</a> · <a href="../privacidade.html">Privacidade e termos</a></footer><script>document.addEventListener("copy",function(e){{try{{var s=String(window.getSelection()||"");if(s.trim().length<40||!e.clipboardData)return;var u=location.href.split("#")[0];e.clipboardData.setData("text/plain",s+"\\n\\n{'Fonte: Noticiário Oeirense' if n.get('ex') else 'Fonte: ' + e(n.get('f')) + ' (via Noticiário Oeirense)'} - "+u);e.preventDefault()}}catch(x){{}}}});</script><script src="../app.js" defer></script></body></html>"""


def leve(d):
    """Versão leve: HTML antigo, sem CSS moderno nem JavaScript.
    Abre em navegador antigo (Windows XP, celulares velhos, Opera Mini)."""
    at = str(d.get("atualizado", ""))
    hora = at[11:16].replace(":", "h") if len(at) > 15 else ""
    L = ['<!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 4.01 Transitional//EN">',
         '<html><head><meta http-equiv="Content-Type" content="text/html; charset=utf-8">',
         '<meta name="viewport" content="width=device-width, initial-scale=1">',
         '<meta name="google-site-verification" content="iJagwTgVXLtp_YF_FjCBipVL6jM3oCk4RqjAR9ahzXU">',
         '<title>Noticiário Oeirense - versão leve</title></head>',
         '<body bgcolor="#ffffff" text="#111111" link="#0a2463" vlink="#4a3a8a">',
         '<table width="100%" cellpadding="8" cellspacing="0" border="0"><tr><td bgcolor="#0a2463">'
         '<font face="Verdana, Arial" size="5" color="#ffffff"><b>Noticiário <font color="#f5c542">Oeirense</font></b></font><br>'
         f'<font face="Verdana, Arial" size="2" color="#dde6ff">Versão leve · atualizado às {e(hora)}</font></td></tr></table>',
         '<font face="Verdana, Arial" size="2"><p><a href="index.html">Abrir versão completa</a>'
         + (' | <a href="manchetes.mp3"><b>Ouvir as notícias em áudio</b></a>' if d.get("voz") else '') + '</p>']
    urg = d.get("nacional") or d.get("urgente") or []
    if urg:
        L.append('<table width="100%" cellpadding="6" cellspacing="0" border="0"><tr><td bgcolor="#0a8a3a"><font color="#ffffff"><b>NACIONAL</b></font></td></tr></table><ul>')
        for u in urg[:8]:
            L.append(f'<li><a href="{e(u.get("u",""))}">{e(u.get("t",""))}</a> ({e(u.get("f",""))})</li>')
        L.append('</ul>')
    L.append('<table width="100%" cellpadding="6" cellspacing="0" border="0"><tr><td bgcolor="#3a7be0"><font color="#ffffff"><b>NOTÍCIAS</b></font></td></tr></table>')
    for n in d.get("noticias", []):
        selo = '<font color="#b07a00"><b>EXCLUSIVO</b></font> · ' if n.get("ex") else ""
        L.append(f'<p><font size="1" color="#666666">{selo}{e(str(n.get("c","")).upper())} · {e(data_br(n))}</font><br>'
                 f'<b><a href="{e(n.get("p",""))}">{e(n.get("t",""))}</a></b><br>{e(n.get("s",""))}<br>'
                 f'<font size="1" color="#666666">Fonte: {e(n.get("f",""))}</font></p><hr size="1" noshade>')
    tempo = d.get("tempo") or []
    if isinstance(tempo, dict):
        tempo = tempo.get("dias") or []
    if tempo:
        L.append('<p><b>Tempo</b><br>')
        for t in tempo[:3]:
            try:
                L.append(f'{e(t[0][8:10])}/{e(t[0][5:7])}: {e(t[1])}° a {e(t[2])}°, {e(t[3])}<br>')
            except Exception:
                pass
        L.append('</p>')
    L.append('<p>Mande sua notícia: (89) 99409-7086<br>Instagram: @noticiariooeirense</p>'
             '<p><font size="1" color="#666666">© Noticiário Oeirense. Resumos com crédito e link para a matéria original. <a href="privacidade.html">Privacidade e termos</a></font></p>'
             '</font></body></html>')
    return "\n".join(L) + "\n"


EMO = {"Polícia": "🚨", "Política": "🏛️", "Cidade": "🏠", "Educação": "🎓", "Saúde": "🏥", "Esporte": "⚽",
       "Cultura": "🎭", "Economia": "💰", "Região": "📍"}


def post_whatsapp(d):
    """Post pronto para o canal do WhatsApp, feito de graça pelo robô."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    agora = datetime.now(ZoneInfo("America/Fortaleza"))
    h = agora.hour
    oi = "Bom dia!" if h < 12 else ("Boa tarde!" if h < 18 else "Boa noite!")
    N = list(d.get("noticias", []))
    chave = lambda n: (n.get("d", ""), n.get("h", "") or "")
    N.sort(key=chave, reverse=True)
    loc = [n for n in N if str(n.get("lo")) == "1"]
    esc_ = (loc[:2] + [n for n in N if n not in loc[:2]])[:2]
    L = [f"📰 *NOTICIÁRIO OEIRENSE* · {oi}", ""]
    for n in esc_:
        L += [f"{EMO.get(n.get('c'), '📰')} *{str(n.get('c', '')).upper()}*", n.get("t", ""), f"👉 {SITE}{n.get('p', '')}", ""]
    urg = [u for u in (d.get("urgente") or []) if u.get("dt", "") >= agora.strftime("%Y-%m-%dT") + "%02d" % max(h - 6, 0)]
    if urg:
        u = urg[0]
        L += [f"🚨 *URGENTE* · {u.get('t', '')} ({u.get('f', '')})", u.get("u", ""), ""]
    L.append("📲 Mande sua notícia: (89) 99409-7086")
    txt = "\n".join(L)
    pagina_ = f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>Post do canal · Noticiário Oeirense</title>
<style>body{{margin:0;background:#e6ecf4;font:16px/1.5 Verdana,sans-serif;color:#111}}.hd{{background:linear-gradient(#3a7be0,#0a2463);color:#fff;padding:14px 16px;font:bold 1.15rem "Trebuchet MS",Verdana}}.hd b{{color:#f5c542}}
.w{{max-width:560px;margin:0 auto;padding:14px}}pre{{white-space:pre-wrap;word-wrap:break-word;background:#fff;border:1px solid #c9d3de;border-radius:8px;padding:14px;font:15px/1.5 Verdana,sans-serif;margin:0 0 12px}}
button,a.bt{{display:block;width:100%;box-sizing:border-box;text-align:center;padding:14px;margin:0 0 10px;border-radius:8px;border:1px solid #1b6e14;background:linear-gradient(#5fd34a,#2f9a22);color:#fff;font:bold 1rem Verdana;text-decoration:none}}
a.bt.az{{border-color:#0a2463;background:linear-gradient(#5b9cf2,#1d4fb8)}}small{{color:#5b6878}}</style></head><body>
<div class="hd">Post do canal · <b>Noticiário Oeirense</b></div><div class="w"><pre id="t">{e(txt)}</pre>
<button id="c" type="button">Copiar post</button><a class="bt az" href="https://whatsapp.com/channel/0029VbEqi3Y84OmAfFalbF0l">Abrir o canal no WhatsApp</a>
<small>Atualizado às {agora.strftime('%Hh%M')}. Copie, abra o canal e cole.</small></div>
<script>document.getElementById("c").onclick=function(){{var t=document.getElementById("t").textContent,b=this;function ok(){{b.textContent="Copiado! Agora cole no canal"}}if(navigator.clipboard)navigator.clipboard.writeText(t).then(ok,function(){{}});else{{var a=document.createElement("textarea");a.value=t;document.body.appendChild(a);a.select();document.execCommand("copy");a.remove();ok()}}}}</script></body></html>"""
    return pagina_


def _data_rss(n):
    try:
        h = (n.get("h") or "00h00").replace("h", ":")
        dt = datetime.strptime(f'{n.get("d","")} {h}', "%Y-%m-%d %H:%M")
        dias = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][dt.weekday()]
        meses = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][dt.month - 1]
        return f"{dias}, {dt.day:02d} {meses} {dt.year} {dt.hour:02d}:{dt.minute:02d}:00 -0300"
    except ValueError:
        return ""


def feed(N):
    """Feed RSS: quem usa leitor de notícias (ou o Google Notícias) recebe as manchetes sozinho."""
    x = lambda t: html.escape(str(t or ""), quote=True)
    itens = []
    for n in N[:30]:
        itens.append(
            f"<item><title>{x(n.get('t'))}</title><link>{x(SITE + n['p'])}</link><guid>{x(SITE + n['p'])}</guid>"
            f"<category>{x(n.get('c'))}</category><description>{x(n.get('s'))} (Fonte: {x(n.get('f'))})</description>"
            + (f"<pubDate>{_data_rss(n)}</pubDate>" if _data_rss(n) else "") + "</item>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>'
            f"<title>Noticiário Oeirense</title><link>{SITE}</link><language>pt-BR</language>"
            "<description>Notícias de Oeiras e região, atualizadas ao longo do dia.</description>"
            + "".join(itens) + "</channel></rss>\n")


MESES_ARQ = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho", "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"]


def arquivo():
    """Página arquivo.html: todas as notícias que continuam no site, separadas por mês (mais novas primeiro)."""
    import glob
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import juridico
    itens = []
    for cam in glob.glob(os.path.join(RAIZ, "n", "*.html")):
        p = "n/" + os.path.basename(cam)
        if not re.fullmatch(r"n/[0-9]+-[a-z0-9-]+\.html", p):
            continue
        try:
            n = juridico.ler_pagina(cam)
        except Exception:
            continue
        if n.get("t"):
            n["p"] = p
            itens.append(n)
    itens.sort(key=lambda n: (n.get("d", ""), int(n["p"][2:].split("-", 1)[0])), reverse=True)
    blocos, mes_atual, lis = [], None, []
    def fecha():
        if mes_atual and lis:
            blocos.append(f"<section class=\"bx\"><h2>{e(mes_atual)}</h2><ul>{''.join(lis)}</ul></section>")
    for n in itens:
        dd = n.get("d", "")
        mes = f"{MESES_ARQ[int(dd[5:7]) - 1]} de {dd[:4]}" if re.fullmatch(r"\d{4}-\d{2}-\d{2}", dd) else "Sem data"
        if mes != mes_atual:
            fecha()
            mes_atual, lis = mes, []
        dia = f"{dd[8:10]}/{dd[5:7]}" if len(dd) == 10 else ""
        lis.append(f'<li><span class="m">{e(dia)} · {e(n.get("c"))}</span><a href="{e(n["p"])}">{e(n["t"])}</a></li>')
    fecha()
    return f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light dark"><title>Arquivo de notícias · Noticiário Oeirense</title>
<meta name="description" content="Todas as notícias do Noticiário Oeirense, separadas por mês.">
<link rel="canonical" href="{SITE}arquivo.html"><link rel="icon" href="no-icone-192.png">
<style>*{{box-sizing:border-box}}body{{margin:0;background:#f3f5f9;font:17px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,Verdana,sans-serif;color:#111827}}
a{{color:#12357f}}.hd{{background:#0a2463;border-bottom:3px solid #f5c542;padding:12px 16px;font:800 1.25rem Georgia,serif}}.hd a{{color:#fff;text-decoration:none}}.hd b{{color:#f5c542}}
main{{max-width:780px;margin:0 auto;padding:16px}}h1{{font:800 1.6rem Georgia,serif;color:#0a2463;margin:8px 0}}h2{{font:800 1.15rem Georgia,serif;color:#0a2463;margin:0 0 8px}}
.bx{{background:#fff;border:1px solid #e5e8ee;border-radius:14px;padding:16px 18px;margin:0 0 14px}}ul{{list-style:none;margin:0;padding:0}}li{{padding:8px 0;border-bottom:1px solid #eef0f4}}
li a{{display:block;font-weight:600}}.m{{font-size:.78rem;color:#5d6879}}input{{width:100%;font:16px system-ui,sans-serif;padding:12px;border-radius:12px;border:1px solid #cfd6e2;margin:0 0 14px}}
footer{{text-align:center;font-size:.85rem;color:#4a5868;padding:20px}}
@media(prefers-color-scheme:dark){{body{{background:#0a1020;color:#e8edf7}}.bx{{background:#111a2e;border-color:#24324f}}h1,h2{{color:#fff}}a{{color:#ffd96a}}li{{border-color:#24324f}}.m{{color:#a9b4c8}}input{{background:#0f1830;color:#e8edf7;border-color:#2f3f63}}}}</style></head>
<body><header class="hd"><a href="./">Noticiário <b>Oeirense</b></a></header><main>
<h1>Arquivo de notícias</h1><p>{len(itens)} notícias, das mais novas para as mais antigas.</p>
<label for="f" style="position:absolute;left:-9999px">Procurar no arquivo</label><input id="f" type="search" placeholder="Procurar no arquivo (ex.: escola, chuva)">
{''.join(blocos) or '<p>Nenhuma notícia ainda.</p>'}
</main><footer>© Noticiário Oeirense · <a href="./">Página inicial</a> · <a href="privacidade.html">Privacidade e termos</a></footer>
<script>(function(){{var f=document.getElementById("f");if(!f)return;f.oninput=function(){{var q=f.value.toLowerCase().normalize?f.value.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g,""):f.value.toLowerCase();var L=document.querySelectorAll("li");for(var i=0;i<L.length;i++){{var t=L[i].textContent.toLowerCase();if(t.normalize)t=t.normalize("NFD").replace(/[\u0300-\u036f]/g,"");L[i].style.display=t.indexOf(q)>=0?"":"none"}}}}}})();</script>
</body></html>
"""


def gerar(d):
    pasta = os.path.join(RAIZ, "n")
    os.makedirs(pasta, exist_ok=True)
    N = d.get("noticias", [])
    for n in N:
        n["p"] = f"n/{n['id']}-{slug(n['t'])}.html"
        n["pi"] = f"n/{n['id']}-a2.jpg"
        n["ig"] = f"n/{n['id']}-ig.jpg"
        n["sv"] = f"n/{n['id']}.svg"
        cam = os.path.join(RAIZ, n["pi"])
        if not os.path.exists(cam) or not os.path.exists(os.path.join(RAIZ, n["sv"])):
            try:
                imagem(n, cam, os.path.join(RAIZ, n["ig"]))
            except Exception as ex:
                print("imagem falhou:", ex)
                n["pi"] = "capa.jpg"
    for i, n in enumerate(N):
        mesma = [o for o in N if o is not n and o.get("c") == n.get("c")]
        outras = (mesma + [o for o in N if o is not n and o not in mesma])[:6]
        txt = pagina(n, outras)
        if n["pi"] == "capa.jpg":
            txt = txt.replace('src="capa.jpg"', 'src="../capa.jpg"')
        open(os.path.join(RAIZ, n["p"]), "w", encoding="utf-8").write(txt)
    # notícias esperando revisão do dono: a página delas sai do ar até ele aprovar
    vivas = {n["p"] for n in N}
    for p in d.get("pendentes", []):
        cam = os.path.join(RAIZ, str(p.get("p") or ""))
        if p.get("p") and p["p"] not in vivas and re.fullmatch(r"n/[0-9]+-[a-z0-9-]+\.html", p["p"]) and os.path.isfile(cam):
            os.remove(cam)
    try:
        open(os.path.join(RAIZ, "leve.html"), "w", encoding="utf-8").write(leve(d))
        open(os.path.join(RAIZ, "post.html"), "w", encoding="utf-8").write(post_whatsapp(d))
    except Exception as ex:
        print("versão leve falhou:", ex)
    try:
        open(os.path.join(RAIZ, "arquivo.html"), "w", encoding="utf-8").write(arquivo())
    except Exception as ex:
        print("arquivo falhou:", ex)
    # mapa do site com todas as páginas
    itens = [f' <url><loc>{SITE}</loc><changefreq>hourly</changefreq><priority>1.0</priority></url>']
    for n in N:
        itens.append(f' <url><loc>{SITE}{n["p"]}</loc><lastmod>{n.get("d","")}</lastmod><priority>0.7</priority></url>')
    for fixa in ("arquivo.html", "resumo.html", "baixar.html", "quem-somos.html", "privacidade.html", "enviar.html", "leve.html"):
        if os.path.exists(os.path.join(RAIZ, fixa)):
            itens.append(f' <url><loc>{SITE}{fixa}</loc><priority>0.3</priority></url>')
    try:
        open(os.path.join(RAIZ, "feed.xml"), "w", encoding="utf-8").write(feed(N))
    except Exception as ex:
        print("feed falhou:", ex)
    open(os.path.join(RAIZ, "sitemap.xml"), "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(itens) + "\n</urlset>\n")


if __name__ == "__main__":
    arq = os.path.join(RAIZ, "dados.json")
    d = json.load(open(arq, encoding="utf-8"))
    gerar(d)
    json.dump(d, open(arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
