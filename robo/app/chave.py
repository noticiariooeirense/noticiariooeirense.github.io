# Cria a chave de assinatura do app Android a partir da senha ANDROID_SENHA (segredo do GitHub).
# A mesma senha gera sempre a mesma chave, então nada precisa ficar guardado no repositório:
# só quem tem a senha consegue assinar uma atualização do app.
# Uso: SENHA=... python chave.py saida.p12   (imprime a impressão digital SHA-256 do certificado)
import hashlib, os, sys
from datetime import datetime, timezone
from Crypto.PublicKey import RSA
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import NameOID

SAL = b"noticiario-oeirense-app-android-v1"


class Fluxo:
    """Gerador de bytes determinístico (SHAKE-256) a partir da senha."""
    def __init__(self, semente):
        self.semente, self.pos = semente, 0

    def __call__(self, n):
        out = hashlib.shake_256(self.semente + self.pos.to_bytes(8, "big")).digest(n)
        self.pos += 1
        return out


def chave(senha):
    semente = hashlib.scrypt(senha.encode(), salt=SAL, n=2 ** 15, r=8, p=1, maxmem=2 ** 27, dklen=64)
    k = RSA.generate(3072, randfunc=Fluxo(semente), e=65537)
    nums = rsa.RSAPrivateNumbers(p=k.p, q=k.q, d=k.d, dmp1=k.d % (k.p - 1), dmq1=k.d % (k.q - 1), iqmp=pow(k.q, -1, k.p),
                                 public_numbers=rsa.RSAPublicNumbers(e=k.e, n=k.n))
    return nums.private_key()


def certificado(priv):
    nome = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Noticiario Oeirense"),
                      x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Noticiario Oeirense"),
                      x509.NameAttribute(NameOID.COUNTRY_NAME, "BR")])
    serie = int.from_bytes(hashlib.sha256(priv.public_key().public_bytes(serialization.Encoding.DER,
                           serialization.PublicFormat.SubjectPublicKeyInfo)).digest()[:16], "big") >> 1
    return (x509.CertificateBuilder().subject_name(nome).issuer_name(nome).public_key(priv.public_key())
            .serial_number(serie).not_valid_before(datetime(2026, 1, 1, tzinfo=timezone.utc))
            .not_valid_after(datetime(2076, 1, 1, tzinfo=timezone.utc)).sign(priv, hashes.SHA256()))


if __name__ == "__main__":
    senha = os.environ.get("SENHA", "")
    if len(senha) < 12:
        sys.exit("A senha ANDROID_SENHA precisa ter 12 letras ou mais.")
    priv = chave(senha)
    cert = certificado(priv)
    dados = pkcs12.serialize_key_and_certificates(b"noticiario", priv, cert, None,
                                                  serialization.BestAvailableEncryption(senha.encode()))
    open(sys.argv[1], "wb").write(dados)
    fp = cert.fingerprint(hashes.SHA256()).hex().upper()
    print(":".join(fp[i:i + 2] for i in range(0, len(fp), 2)))
