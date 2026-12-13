# Robô do resumo do dia: às 18h monta a página resumo.html com as 5 notícias principais do dia,
# um áudio (resumo.mp3) para quem prefere ouvir e um texto pronto para mandar no WhatsApp.
import html, os, re, subprocess, sys
from urllib.parse import quote

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://noticiariooeirense.github.io/"
HORA = 18
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]


def escolher(d, hoje):
    N = [n for n in d.get("noticias", []) if re.fullmatch(r"n/[0-9]+-[a-z0-9-]+\.html", str(n.get("p") or ""))]
    dest = [n for n in N if n.get("dest")]
    hoje_local = [n for n in N if n.get("d") == hoje and not n.get("xz") and str(n.get("lo")) == "1"]
    hoje_outras = [n for n in N if n.get("d") == hoje and not n.get("xz")]
    recentes = [n for n in N if not n.get("xz")]
    xadrez = [n for n in N if n.get("xz")]
    out, vistos = [], set()
    for n in dest + hoje_local + hoje_outras + recentes + xadrez:
        if str(n.get("id")) not in vistos:
            vistos.add(str(n.get("id")))
            out.append(n)
    return out[:5]


def _falavel(t):
    t = re.sub(r"R\$\s*([\d.,]+)\s*(milhão|milhões|bilhão|bilhões)\b", r"\1 \2 de reais", str(t or ""))
    t = re.sub(r"R\$\s*([\d.,]+)\s*mil\b", r"\1 mil reais", t)
    t = re.sub(r"R\$\s*([\d.,]+)", r"\1 reais", t)
    return re.sub(r"\s+", " ", t.replace("%", " por cento")).strip(" .")


def pagina(itens, data_txt, zap, audio):
    e = lambda s: html.escape(str(s or ""), quote=True)
    lis = "".join(f'<li><span class="c">{e(n.get("c"))}</span><a href="{e(n["p"])}">{e(n.get("t"))}</a>'
                  f'<p>{e(n.get("s"))}</p></li>' for n in itens)
    player = ('<p><audio controls preload="none" src="resumo.mp3" style="width:100%"></audio><br>'
              '<a href="resumo.mp3">Ouvir o resumo em áudio</a></p>') if audio else ""
    return f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light dark"><title>Resumo do dia {e(data_txt)} · Noticiário Oeirense</title>
<meta name="description" content="As 5 notícias principais do dia no Noticiário Oeirense, para ler ou ouvir.">
<link rel="canonical" href="{SITE}resumo.html"><link rel="icon" href="no-icone-192.png">
<meta property="og:title" content="Resumo do dia {e(data_txt)} · Noticiário Oeirense"><meta property="og:image" content="{SITE}capa.jpg?v=2">
<style>*{{box-sizing:border-box}}body{{margin:0;background:#f3f5f9;font:17px/1.6 system-ui,-apple-system,"Segoe UI",Roboto,Verdana,sans-serif;color:#111827}}
a{{color:#12357f}}.hd{{background:#0a2463;border-bottom:3px solid #f5c542;color:#fff;padding:12px 16px;font:800 1.25rem Georgia,serif}}.hd b{{color:#f5c542}}.hd a{{color:#fff;text-decoration:none}}
main{{max-width:780px;margin:0 auto;padding:16px}}h1{{font:800 1.6rem/1.2 Georgia,serif;color:#0a2463;margin:8px 0}}
.bx{{background:#fff;border:1px solid #e5e8ee;border-radius:14px;padding:16px 18px;margin:0 0 14px}}ol{{padding-left:22px;margin:0}}li{{margin:0 0 16px}}
li a{{font:700 1.1rem/1.3 Georgia,serif;display:block}}li p{{margin:4px 0 0;color:#344054}}.c{{font-size:.72rem;font-weight:800;text-transform:uppercase;color:#b07a00}}
.zap{{display:inline-block;background:#128c4a;color:#fff;padding:12px 16px;border-radius:12px;font-weight:700;text-decoration:none}}
footer{{text-align:center;font-size:.85rem;color:#4a5868;padding:20px}}
@media(prefers-color-scheme:dark){{body{{background:#0a1020;color:#e8edf7}}.bx{{background:#111a2e;border-color:#24324f}}h1{{color:#fff}}a{{color:#ffd96a}}li p{{color:#c5cee0}}}}</style></head>
<body><header class="hd"><a href="./">Noticiário <b>Oeirense</b></a></header><main>
<h1>Resumo do dia · {e(data_txt)}</h1>
<section class="bx">{player}<ol>{lis}</ol></section>
<p><a class="zap" href="https://wa.me/?text={quote(zap)}" target="_blank" rel="noopener">Mandar o resumo no WhatsApp</a></p>
<p><a href="./">Ver todas as notícias</a> · <a href="arquivo.html">Arquivo</a></p>
</main><footer>© Noticiário Oeirense · <a href="privacidade.html">Privacidade e termos</a></footer></body></html>
"""


def gerar(d, agora, gravar_audio=True):
    """Gera o resumo uma vez por dia, a partir das 18h. Devolve 1 se gerou (para publicar)."""
    hoje = agora.strftime("%Y-%m-%d")
    feito = (d.get("resumo") or {}).get("data") == hoje and os.path.exists(os.path.join(RAIZ, "resumo.html"))
    if agora.hour < HORA or feito:
        return 0
    itens = escolher(d, hoje)
    if not itens:
        return 0
    data_txt = f"{agora.day} de {MESES[agora.month - 1]}"
    zap = f"📰 *Resumo do dia {data_txt} · Noticiário Oeirense*\n\n" + "\n\n".join(
        f"{i + 1}. {n.get('t')}\n{SITE}{n['p']}" for i, n in enumerate(itens)) + f"\n\nOuça o resumo: {SITE}resumo.html"
    fala = (f"Noticiário Oeirense. Resumo do dia {data_txt}. "
            + " ".join(f"Notícia {i + 1}: {_falavel(n.get('t'))}." for i, n in enumerate(itens))
            + " Leia e ouça mais no Noticiário Oeirense.")
    audio = False
    if gravar_audio:
        try:
            subprocess.run(["edge-tts", "--voice", "pt-BR-FranciscaNeural", "--rate=-6%", "--text", fala,
                            "--write-media", os.path.join(RAIZ, "resumo.mp3")], check=True, timeout=180)
            audio = True
        except Exception as ex:
            print("áudio do resumo falhou:", ex, file=sys.stderr)
    open(os.path.join(RAIZ, "resumo.html"), "w", encoding="utf-8").write(pagina(itens, data_txt, zap, audio))
    d["resumo"] = {"data": hoje, "ids": [n.get("id") for n in itens]}
    print("resumo do dia gerado com", len(itens), "notícias")
    return 1
