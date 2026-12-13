# Robô vigia: confere se o site está no ar, se os dados estão frescos e se as páginas e fontes respondem.
# Se algo der errado, o GitHub abre um aviso (issue) e manda e-mail para o dono.
import json, os, sys
from datetime import datetime, timedelta, timezone
from urllib.request import Request, urlopen

SITE = "https://noticiariooeirense.github.io/"
TZ = timezone(timedelta(hours=-3))
problemas = []


def abre(url, t=30):
    req = Request(url, headers={"User-Agent": "Mozilla/5.0 (vigia do Noticiario Oeirense)"})
    with urlopen(req, timeout=t) as r:
        return r.status, r.read()


for pag in ["", "dados.json", "leve.html", "post.html", "enviar.html", "privacidade.html", "sitemap.xml", "manifest.webmanifest", "sw.js"]:
    try:
        st, _ = abre(SITE + pag)
        if st != 200:
            problemas.append(f"{pag or 'página inicial'} respondeu {st}")
    except Exception as e:
        problemas.append(f"{pag or 'página inicial'} fora do ar: {e}")

try:
    _, b = abre(SITE + "dados.json")
    d = json.loads(b.decode())
    at = datetime.fromisoformat(d["atualizado"])
    if datetime.now(TZ) - at > timedelta(hours=3):
        problemas.append(f"o site não se atualiza desde {at:%d/%m %H:%M}")
    for n in d.get("noticias", [])[:8]:
        for k in ("p", "pi"):
            if n.get(k):
                try:
                    abre(SITE + n[k])
                except Exception as e:
                    problemas.append(f"página quebrada: {n[k]} ({e})")
except Exception as e:
    problemas.append(f"não consegui ler os dados do site: {e}")

fontes = ["https://ooeirense.com.br/", "https://portalintegracao.com.br/", "https://www.muraldavila.com.br/"]
for f in fontes:
    try:
        abre(f, 40)
    except Exception as e:
        print("fonte fora do ar (só aviso):", f, e)

rel = os.environ.get("GITHUB_STEP_SUMMARY")
txt = "## Vigia do Noticiário\n" + ("\n".join("- " + p for p in problemas) if problemas else "Tudo funcionando ✅")
if rel:
    open(rel, "a", encoding="utf-8").write(txt + "\n")
print(txt)
open("vigia.txt", "w", encoding="utf-8").write("\n".join(problemas))
sys.exit(1 if problemas else 0)
