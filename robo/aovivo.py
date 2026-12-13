# Robô do "AO VIVO": olha se o canal do YouTube do Noticiário está transmitindo agora.
# Não usa senha nem chave: só lê a página pública /live do canal, como um visitante.
# Roda junto com o robô de notícias (a cada 10 minutos) e grava o resultado em dados.json -> "aovivo".
import re, sys
from datetime import datetime, timedelta, timezone
from urllib.request import Request, urlopen

CANAL = "UCEK-Bz_Pp0AS3RuRUeEStVw"
TZ = timezone(timedelta(hours=-3))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"


def ler(canal=CANAL, t=20):
    r = Request(f"https://www.youtube.com/channel/{canal}/live",
                headers={"User-Agent": UA, "Accept-Language": "pt-BR,pt;q=0.9", "Cookie": "CONSENT=YES+1; SOCS=CAI"})
    with urlopen(r, timeout=t) as f:
        return f.read().decode("utf-8", "replace")


def esta_ao_vivo(html):
    """Devolve (ao_vivo, id_do_video). Só diz que está ao vivo com sinal claro do YouTube."""
    vivo = '"isLiveNow":true' in html
    m = re.search(r'<link rel="canonical" href="https://www\.youtube\.com/watch\?v=([A-Za-z0-9_-]{11})"', html)
    return vivo, (m.group(1) if (vivo and m) else "")


def atualizar(d, agora=None):
    """Atualiza d["aovivo"]. Devolve True se mudou (para o site ser publicado na hora)."""
    agora = agora or datetime.now(TZ)
    antes = d.get("aovivo") or {}
    try:
        vivo, vid = esta_ao_vivo(ler())
    except Exception as e:
        print("ao vivo: não consegui ver o YouTube:", e, file=sys.stderr)
        return False  # se falhar, deixa como estava
    if vivo == bool(antes.get("agora")) and vid == antes.get("video", ""):
        return False
    d["aovivo"] = {"agora": vivo, "video": vid, "desde": agora.strftime("%Y-%m-%dT%H:%M:00-03:00")}
    print("ao vivo:", "COMEÇOU" if vivo else "terminou", vid)
    return True


if __name__ == "__main__":
    c = sys.argv[1] if len(sys.argv) > 1 else CANAL
    print(c, esta_ao_vivo(ler(c)))
