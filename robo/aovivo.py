# Robô do "AO VIVO": olha se o canal do YouTube do Noticiário está transmitindo agora.
# Não usa senha nem chave: só lê a página pública /live do canal, como um visitante.
# Roda junto com o robô de notícias (a cada 10 minutos) e grava o resultado em dados.json -> "aovivo".
#
# Como o YouTube responde na página /live do canal:
#   - live agendada  -> status LIVE_STREAM_OFFLINE, com a hora marcada (scheduledStartTime)
#   - transmitindo   -> status OK com isLive, ou LOGIN_REQUIRED (o YouTube pede login a robôs só nas lives que estão no ar)
#   - nada no ar     -> a página do canal, sem player, ou um vídeo gravado (status OK sem isLive)
import json, re, sys
from datetime import datetime, timedelta, timezone
from urllib.request import Request, urlopen

CANAL = "UCEK-Bz_Pp0AS3RuRUeEStVw"
TZ = timezone(timedelta(hours=-3))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
MARCA = "ytInitialPlayerResponse = "


def ler(canal=CANAL, t=20):
    r = Request(f"https://www.youtube.com/channel/{canal}/live",
                headers={"User-Agent": UA, "Accept-Language": "pt-BR,pt;q=0.9", "Cookie": "CONSENT=YES+1; SOCS=CAI"})
    with urlopen(r, timeout=t) as f:
        return f.read().decode("utf-8", "replace")


def situacao(html):
    """Devolve {"agora": bool, "video": id ou "", "programada": epoch ou 0}."""
    i = html.find(MARCA)
    if i < 0:
        return {"agora": False, "video": "", "programada": 0}
    try:
        pr, _ = json.JSONDecoder().raw_decode(html[i + len(MARCA):])
    except ValueError:
        return {"agora": False, "video": "", "programada": 0}
    ps = pr.get("playabilityStatus") or {}
    vd = pr.get("videoDetails") or {}
    st = ps.get("status", "")
    vid = vd.get("videoId", "") or ""
    if st == "LIVE_STREAM_OFFLINE" or vd.get("isUpcoming"):
        lsr = ((ps.get("liveStreamability") or {}).get("liveStreamabilityRenderer") or {})
        slate = ((lsr.get("offlineSlate") or {}).get("liveStreamOfflineSlateRenderer") or {})
        try:
            prog = int(slate.get("scheduledStartTime") or 0)
        except ValueError:
            prog = 0
        return {"agora": False, "video": vid or lsr.get("videoId", ""), "programada": prog}
    if st == "OK" and vd.get("isLive"):
        return {"agora": True, "video": vid, "programada": 0}
    if st == "LOGIN_REQUIRED":
        return {"agora": True, "video": vid, "programada": 0}
    return {"agora": False, "video": "", "programada": 0}


def atualizar(d, agora=None):
    """Atualiza d["aovivo"]. Devolve True se mudou (para o site ser publicado na hora)."""
    agora = agora or datetime.now(TZ)
    antes = d.get("aovivo") or {}
    try:
        s = situacao(ler())
    except Exception as e:
        print("ao vivo: não consegui ver o YouTube:", e, file=sys.stderr)
        return False  # se falhar, deixa como estava
    if s["programada"] and s["programada"] < agora.timestamp() - 6 * 3600:
        s["programada"] = 0  # horário marcado que já passou faz tempo não serve para a contagem
    if all(s[k] == antes.get(k, False if k == "agora" else (0 if k == "programada" else "")) for k in s):
        return False
    novo = dict(s)
    novo["desde"] = antes.get("desde") if s["agora"] == bool(antes.get("agora")) and antes.get("desde") else agora.strftime("%Y-%m-%dT%H:%M:00-03:00")
    d["aovivo"] = novo
    print("ao vivo:", "NO AR" if s["agora"] else "fora do ar", s["video"], s["programada"] or "")
    return True


if __name__ == "__main__":
    c = sys.argv[1] if len(sys.argv) > 1 else CANAL
    print(c, situacao(ler(c)))
