# Robô moderador: de hora em hora confere os nomes de usuário das contas do site
# e SUSPENDE (desativa) as contas com palavrão, ofensa ou que imitam a redação/autoridades.
# Usa a lista moderacao.json (a mesma do cadastro). Não usa IA e é grátis.
# Precisa do segredo FIREBASE_SA no GitHub (chave da conta de serviço do Firebase). Sem ele, fica desligado.
# Não grava nomes nem e-mails no repositório: só mostra a contagem no resumo da execução.
import json, os, re, sys, unicodedata

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "8": "b", "@": "a", "$": "s"})


def sem(s):
    return "".join(c for c in unicodedata.normalize("NFD", str(s or "").lower()) if unicodedata.category(c) != "Mn")


def limpa(s):
    return sem(s).translate(LEET)


def um(s):
    return re.sub(r"(.)\1+", r"\1", s)


def dois(s):
    return re.sub(r"(.)\1{2,}", r"\1\1", s)


def _checa(n, L):
    tokens = [um(t) for t in re.split(r"[^a-z]+", n) if t]
    cola = re.sub(r"[^a-z]", "", n)
    junto = um(cola)
    if any(sem(r) in dois(cola) for r in L.get("raizes", [])):
        return "ofensivo"
    if any(um(sem(w)) in tokens or junto == um(sem(w)) for w in L.get("inteiras", [])):
        return "ofensivo"
    if any(um(sem(r)) in junto for r in L.get("reservados", [])):
        return "reservado"
    return ""


def nome_proibido(nome, L):
    return _checa(limpa(nome), L) or _checa(sem(nome), L)


def main():
    L = json.load(open(os.path.join(RAIZ, "moderacao.json"), encoding="utf-8"))
    sa = os.environ.get("FIREBASE_SA", "").strip()
    if not sa:
        print("Sem FIREBASE_SA: robô moderador desligado até a chave ser cadastrada.")
        return
    from google.oauth2 import service_account
    from google.auth.transport.requests import AuthorizedSession
    info = json.loads(sa)
    cred = service_account.Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/identitytoolkit", "https://www.googleapis.com/auth/cloud-platform"])
    s = AuthorizedSession(cred)
    base = f"https://identitytoolkit.googleapis.com/v1/projects/{info['project_id']}"
    admin_hash = ""
    try:
        m = re.search(r'ADMIN_HASH\s*=\s*"([0-9a-f]{64})"', open(os.path.join(RAIZ, "conta-config.js"), encoding="utf-8").read())
        admin_hash = m.group(1) if m else ""
    except Exception:
        pass
    import hashlib
    vistos = suspensos = 0
    token = ""
    while True:
        r = s.get(base + "/accounts:batchGet", params={"maxResults": 500, **({"nextPageToken": token} if token else {})}, timeout=60)
        r.raise_for_status()
        j = r.json()
        for u in j.get("users", []):
            vistos += 1
            if u.get("disabled"):
                continue
            if admin_hash and hashlib.sha256(str(u.get("email", "")).strip().lower().encode()).hexdigest() == admin_hash:
                continue  # nunca suspende o administrador
            motivo = nome_proibido(u.get("displayName", ""), L)
            if motivo:
                s.post(base + "/accounts:update", json={"localId": u["localId"], "disableUser": True}, timeout=60).raise_for_status()
                suspensos += 1
        token = j.get("nextPageToken", "")
        if not token:
            break
    txt = f"## Robô moderador\nContas conferidas: {vistos}\nContas suspensas agora: {suspensos}"
    print(txt)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8").write(txt + "\n")


if __name__ == "__main__":
    main()
