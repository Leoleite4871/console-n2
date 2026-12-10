from pathlib import Path
from datetime import datetime, timedelta, timezone
import ipaddress
import secrets

from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa

pasta = Path("seguranca")

arquivos = ["agente.key", "agente.crt", "token.txt"]

if any((pasta / nome).exists() for nome in arquivos):
    raise SystemExit("Arquivos existentes. Geracao cancelada.")

chave = rsa.generate_private_key(
    public_exponent=65537,
    key_size=3072
)

nome = x509.Name([
    x509.NameAttribute(
        NameOID.COMMON_NAME,
        "Console N2 Agente"
    )
])

agora = datetime.now(timezone.utc)

certificado = (
    x509.CertificateBuilder()
    .subject_name(nome)
    .issuer_name(nome)
    .public_key(chave.public_key())
    .serial_number(x509.random_serial_number())
    .not_valid_before(agora - timedelta(minutes=5))
    .not_valid_after(agora + timedelta(days=365))
    .add_extension(
        x509.SubjectAlternativeName([
            x509.IPAddress(
                ipaddress.ip_address("192.168.56.1")
            )
        ]),
        critical=False
    )
    .add_extension(
        x509.BasicConstraints(ca=False, path_length=None),
        critical=True
    )
    .sign(chave, hashes.SHA256())
)

(pasta / "agente.key").write_bytes(
    chave.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption()
    )
)

(pasta / "agente.crt").write_bytes(
    certificado.public_bytes(serialization.Encoding.PEM)
)

(pasta / "token.txt").write_text(
    secrets.token_hex(32),
    encoding="ascii"
)

print("Certificado HTTPS criado.")
print("Chave privada criada.")
print("Token permanente criado.")
print("Geracao concluida com sucesso.")
