# Gera uma página própria (n/ID-titulo.html) e uma imagem de compartilhamento (n/ID.jpg) para cada notícia.
import os, re, html, json, unicodedata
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


def imagem(n, caminho):
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1200, 630
    im = Image.new("RGB", (W, H))
    px = ImageDraw.Draw(im)
    for y in range(H):  # degradê laranja
        t = y / H
        c = (int(58 - 48 * t), int(123 - 87 * t), int(224 - 125 * t))
        px.line([(0, y), (W, y)], fill=c)
    for x in range(-H, W, 70):  # raios suaves
        px.line([(x, 0), (x + H, H)], fill=(70, 135, 230), width=18)
    px.rectangle([0, 0, W, 6], fill=(245, 197, 66))
    b = ImageFont.truetype(os.path.join(FONTES, "DejaVuSans-Bold.ttf"), 30)
    cor = CORES.get(n.get("c"), "#1747a6")
    tag = n.get("c", "Notícia").upper()
    tw = px.textlength(tag, font=b)
    px.rounded_rectangle([60, 56, 60 + tw + 40, 110], 12, fill=cor, outline="white", width=3)
    px.text((80, 64), tag, font=b, fill="white")
    # título com quebra automática
    for tam in (66, 60, 54, 48, 42):
        f = ImageFont.truetype(os.path.join(FONTES, "DejaVuSans-Bold.ttf"), tam)
        linhas, linha = [], ""
        for p in n["t"].split():
            tst = (linha + " " + p).strip()
            if px.textlength(tst, font=f) > W - 130:
                linhas.append(linha)
                linha = p
            else:
                linha = tst
        linhas.append(linha)
        if len(linhas) * tam * 1.18 <= 330:
            break
    y = 150
    for l in linhas[:6]:
        px.text((63, y + 4), l, font=f, fill=(5, 20, 60))
        px.text((60, y), l, font=f, fill="white")
        y += int(tam * 1.18)
    px.rectangle([0, H - 96, W, H], fill=(10, 22, 51))
    px.rectangle([0, H - 100, W, H - 96], fill=(245, 197, 66))
    m = ImageFont.truetype(os.path.join(FONTES, "DejaVuSans-Bold.ttf"), 38)
    px.text((60, H - 72), "Noticiário", font=m, fill="white")
    px.text((60 + px.textlength("Noticiário ", font=m), H - 72), "Oeirense", font=m, fill=(245, 197, 66))
    s = ImageFont.truetype(os.path.join(FONTES, "DejaVuSans.ttf"), 26)
    fonte = "Fonte: " + n.get("f", "")
    px.text((W - 60 - px.textlength(fonte, font=s), H - 64), fonte, font=s, fill=(200, 210, 222))
    im.save(caminho, quality=85)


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
.nota{font-size:.72rem;color:#5b6878;margin-top:14px}footer{text-align:center;font-size:.75rem;color:#5b6878;padding:20px}"""


def pagina(n, outras):
    url = SITE + n["p"]
    img = SITE + n["pi"]
    cor = CORES.get(n.get("c"), "#1747a6")
    texto_wa = f"{n['t']}\n{url}"
    ld = {"@context": "https://schema.org", "@type": "NewsArticle", "headline": n["t"][:110], "description": n.get("s", ""),
          "image": [img], "datePublished": n.get("d", ""), "mainEntityOfPage": url,
          "publisher": {"@type": "Organization", "name": "Noticiário Oeirense", "logo": {"@type": "ImageObject", "url": SITE + "icone-512.png"}},
          "isBasedOn": n.get("u", "")}
    mais = "".join(f'<li><span class="meta">{e(o.get("c"))}</span><br><a href="{e(SITE + o["p"])}">{e(o["t"])}</a></li>' for o in outras)
    fonte_link = f'<a class="btn o" href="{e(n["u"])}" target="_blank" rel="noopener">Ler a matéria completa no {e(n.get("f"))} ›</a>' if n.get("u", "").startswith("https://") else ""
    from urllib.parse import quote
    return f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(n['t'])} | Noticiário Oeirense</title><meta name="description" content="{e(n.get('s'))}"><link rel="canonical" href="{e(url)}">
<meta property="og:type" content="article"><meta property="og:site_name" content="Noticiário Oeirense"><meta property="og:title" content="{e(n['t'])}">
<meta property="og:description" content="{e(n.get('s'))}"><meta property="og:url" content="{e(url)}"><meta property="og:image" content="{e(img)}">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#1747a6"><link rel="icon" href="../icone-192.png"><link rel="apple-touch-icon" href="../icone.png">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace('<', '\\u003c')}</script><style>{CSS}</style></head><body>
<header class="hd"><a href="../"><img src="../icone-192.png" alt=""><span>Noticiário <b>Oeirense</b></span></a></header>
<main><article class="box"><img class="pic" src="{e(n['pi'].split('/')[-1])}" alt="" width="1200" height="630"><div class="ct">
<span class="tag" style="background:{cor}">{e(n.get('c'))}</span><h1>{e(n['t'])}</h1><div class="meta">{('<b style="color:#b07a00">EXCLUSIVO NO</b> · ' if n.get('ex') else '')}{e(data_br(n))}{(' · Por ' + e(n['a'])) if n.get('a') else ''} · Fonte: {e(n.get('f'))}</div>
<p class="res">{('' if n.get('ex') else '<span style="color:#5b6878;font-size:.85rem">Trecho: </span>')}{e(n.get('s'))}</p><div class="btns">{fonte_link}<a class="btn g" href="https://wa.me/?text={quote(texto_wa)}" target="_blank" rel="noopener">Compartilhar no WhatsApp</a><a class="btn g" href="https://whatsapp.com/channel/0029VbEqi3Y84OmAfFalbF0l" target="_blank" rel="noopener">Seguir canal no WhatsApp</a><a class="btn b" href="../">Mais notícias</a></div>
<p class="nota">{'Reportagem do Noticiário Oeirense.' if n.get('ex') else 'Resumo feito pelo Noticiário Oeirense a partir da matéria original. Todo o crédito é de ' + e(n.get('f')) + '.'} Viu algo errado? Fale com a redação pelo <a href="https://wa.me/5589994097086">WhatsApp</a>.</p></div></article>
<section class="box" style="margin-top:16px"><h2 class="sh">Mais notícias</h2><ul>{mais}</ul></section></main>
<footer><p class="nota" style="margin:0 0 10px">{'Para reproduzir esta notícia, cite: <b>Fonte: Noticiário Oeirense</b> e o link desta página.' if n.get('ex') else 'Conteúdo original de <b>' + e(n.get('f')) + '</b>. Para reproduzir, cite o veículo original.'} <a href="https://wa.me/5589994097086?text=Ol%C3%A1%21%20Gostaria%20de%20pedir%20a%20remo%C3%A7%C3%A3o%20ou%20corre%C3%A7%C3%A3o%20de%20um%20conte%C3%BAdo%20do%20Notici%C3%A1rio%20Oeirense.%20Link%3A%20">Pedir remoção ou correção</a></p>© Noticiário Oeirense · <a href="../">Página inicial</a> · <a href="https://www.instagram.com/noticiariooeirense/">Instagram</a></footer><script>document.addEventListener("copy",function(e){{try{{var s=String(window.getSelection()||"");if(s.trim().length<40||!e.clipboardData)return;var u=location.href.split("#")[0];e.clipboardData.setData("text/plain",s+"\\n\\n{'Fonte: Noticiário Oeirense' if n.get('ex') else 'Fonte: ' + e(n.get('f')) + ' (via Noticiário Oeirense)'} - "+u);e.preventDefault()}}catch(x){{}}}});</script></body></html>"""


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
         '<font face="Verdana, Arial" size="2"><p><a href="index.html">Abrir versão completa</a></p>']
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
             '<p><font size="1" color="#666666">© Noticiário Oeirense. Resumos com crédito e link para a matéria original.</font></p>'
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


def gerar(d):
    pasta = os.path.join(RAIZ, "n")
    os.makedirs(pasta, exist_ok=True)
    N = d.get("noticias", [])
    for n in N:
        n["p"] = f"n/{n['id']}-{slug(n['t'])}.html"
        n["pi"] = f"n/{n['id']}.jpg"
        cam = os.path.join(RAIZ, n["pi"])
        if not os.path.exists(cam):
            try:
                imagem(n, cam)
            except Exception as ex:
                print("imagem falhou:", ex)
                n["pi"] = "capa.jpg"
    for i, n in enumerate(N):
        outras = [o for o in N if o is not n][:6]
        txt = pagina(n, outras)
        if n["pi"] == "capa.jpg":
            txt = txt.replace('src="capa.jpg"', 'src="../capa.jpg"')
        open(os.path.join(RAIZ, n["p"]), "w", encoding="utf-8").write(txt)
    try:
        open(os.path.join(RAIZ, "leve.html"), "w", encoding="utf-8").write(leve(d))
        open(os.path.join(RAIZ, "post.html"), "w", encoding="utf-8").write(post_whatsapp(d))
    except Exception as ex:
        print("versão leve falhou:", ex)
    # mapa do site com todas as páginas
    itens = [f' <url><loc>{SITE}</loc><changefreq>hourly</changefreq><priority>1.0</priority></url>']
    for n in N:
        itens.append(f' <url><loc>{SITE}{n["p"]}</loc><lastmod>{n.get("d","")}</lastmod><priority>0.7</priority></url>')
    open(os.path.join(RAIZ, "sitemap.xml"), "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(itens) + "\n</urlset>\n")


if __name__ == "__main__":
    arq = os.path.join(RAIZ, "dados.json")
    d = json.load(open(arq, encoding="utf-8"))
    gerar(d)
    json.dump(d, open(arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
