# Robô das notificações: manda "notícia nova" para os celulares e computadores que ligaram as notificações.
# Usa o Firebase Cloud Messaging (grátis). Os aparelhos inscritos ficam no Firestore, coleção "inscritos".
# Precisa do segredo FIREBASE_SA no GitHub. Sem ele, fica desligado e não faz nada.
# Só avisa notícias que JÁ ESTÃO PUBLICADAS (lê o dados.json do último envio ao GitHub, não o rascunho local).
# Notícias esperando sua aprovação nunca são avisadas, porque não estão na lista publicada.
import json, os, subprocess, sys
from datetime import datetime, timedelta, timezone

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ESTADO = os.path.join(RAIZ, "robo", "notificados.json")
SITE = "https://noticiariooeirense.github.io/"
TZ = timezone(timedelta(hours=-3))
SILENCIO = (23, 6)       # das 23h às 6h não manda nada (as notícias da madrugada são só marcadas)
MAX_SEPARADAS = 3        # mais que isso numa rodada vira um aviso só, com a contagem


def publicado():
    try:
        txt = subprocess.run(["git", "show", "HEAD:dados.json"], cwd=RAIZ, capture_output=True, text=True, check=True).stdout
        return json.loads(txt)
    except Exception:
        return json.load(open(os.path.join(RAIZ, "dados.json"), encoding="utf-8"))


def mensagens(novas, agora):
    if not novas:
        return []
    if agora.hour >= SILENCIO[0] or agora.hour < SILENCIO[1]:
        return []
    if len(novas) <= MAX_SEPARADAS:
        return [{"id": str(n["id"]), "titulo": f"{n.get('c') or 'Notícia'} · Noticiário Oeirense", "corpo": str(n.get("t", ""))[:200],
                 "url": SITE + n["p"]} for n in novas]
    return [{"id": "varias", "titulo": f"{len(novas)} notícias novas no Noticiário Oeirense",
             "corpo": "Entre elas: " + str(novas[0].get("t", ""))[:180], "url": SITE}]


def sessao():
    sa = os.environ.get("FIREBASE_SA", "").strip()
    if not sa:
        return None, None
    from google.oauth2 import service_account
    from google.auth.transport.requests import AuthorizedSession
    info = json.loads(sa)
    cred = service_account.Credentials.from_service_account_info(info, scopes=["https://www.googleapis.com/auth/cloud-platform"])
    return AuthorizedSession(cred), info["project_id"]


def inscritos(s, proj):
    base = f"https://firestore.googleapis.com/v1/projects/{proj}/databases/(default)/documents/inscritos"
    pag, out = "", []
    for _ in range(50):
        r = s.get(base, params={"pageSize": 300, **({"pageToken": pag} if pag else {})}, timeout=30)
        if r.status_code == 404:
            return out
        r.raise_for_status()
        j = r.json()
        for doc in j.get("documents", []):
            t = ((doc.get("fields") or {}).get("t") or {}).get("stringValue", "")
            if t:
                out.append((doc["name"], t))
        pag = j.get("nextPageToken", "")
        if not pag:
            break
    return out


def enviar(s, proj, token, m):
    corpo = {"message": {"token": token, "webpush": {"headers": {"TTL": "21600", "Urgency": "high"},
                                                      "data": {k: str(v) for k, v in m.items()}}}}
    return s.post(f"https://fcm.googleapis.com/v1/projects/{proj}/messages:send", json=corpo, timeout=30)


def main(agora=None):
    agora = agora or datetime.now(TZ)
    d = publicado()
    N = [n for n in d.get("noticias", []) if n.get("id") and n.get("p")]
    ids = [str(n["id"]) for n in N]
    if not os.path.exists(ESTADO):
        # primeira vez: só anota o que já existe, para não disparar dezenas de avisos de uma vez
        json.dump({"ids": ids[:200]}, open(ESTADO, "w"), indent=0)
        print("notificações: primeira rodada, só anotei as notícias atuais")
        return 0
    vistos = set(json.load(open(ESTADO)).get("ids", []))
    novas = [n for n in N if str(n["id"]) not in vistos]
    if not novas:
        return 0
    s, proj = sessao()
    if not s:
        json.dump({"ids": (ids + [i for i in vistos if i not in ids])[:200]}, open(ESTADO, "w"), indent=0)
        print("notificações: sem FIREBASE_SA, desligado (só anotei as notícias)")
        return 0
    msgs = mensagens(novas, agora)
    enviadas = removidos = 0
    if msgs:
        for nome, token in inscritos(s, proj):
            for m in msgs:
                r = enviar(s, proj, token, m)
                if r.status_code == 200:
                    enviadas += 1
                elif r.status_code in (400, 404) and ("UNREGISTERED" in r.text or "INVALID_ARGUMENT" in r.text):
                    s.delete(f"https://firestore.googleapis.com/v1/{nome}", timeout=30)
                    removidos += 1
                    break
                else:
                    print("notificações: erro", r.status_code, r.text[:200], file=sys.stderr)
    json.dump({"ids": (ids + [i for i in vistos if i not in ids])[:200]}, open(ESTADO, "w"), indent=0)
    print(f"notificações: {len(novas)} novas, {enviadas} avisos entregues ao Firebase, {removidos} aparelhos que saíram")
    return enviadas


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("notificações falharam:", e, file=sys.stderr)
