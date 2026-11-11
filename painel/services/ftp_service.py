import ftplib
import os
from contextlib import contextmanager
from pathlib import Path


def configuracao():
    arquivo = Path(__file__).resolve().parents[2] / ".env.ftp"
    dados = {}

    for linha in arquivo.read_text().splitlines():
        if "=" in linha and not linha.startswith("#"):
            chave, valor = linha.split("=", 1)
            dados[chave.strip()] = valor.strip()

    return dados


@contextmanager
def conectar():
    cfg = configuracao()
    ftp = ftplib.FTP()
    try:
        ftp.connect(cfg["FTP_HOST"], int(cfg["FTP_PORT"]), timeout=10)
        ftp.login(cfg["FTP_USER"], cfg["FTP_PASSWORD"])
        ftp.cwd(cfg["FTP_DIRECTORY"])
        yield ftp
    finally:
        try:
            ftp.quit()
        except (OSError, ftplib.Error):
            ftp.close()


def validar_nome(nome):
    if (
        not nome
        or nome in (".", "..")
        or "/" in nome
        or "\\" in nome
        or "\x00" in nome
    ):
        raise ValueError("Nome de arquivo inválido.")
    return nome


def listar():
    with conectar() as ftp:
        return sorted(ftp.nlst())


def enviar(arquivo):
    nome = validar_nome(os.path.basename(arquivo.name))

    with conectar() as ftp:
        ftp.storbinary("STOR " + nome, arquivo, blocksize=65536)

    return nome


def baixar(nome):
    from io import BytesIO

    nome = validar_nome(nome)
    conteudo = BytesIO()

    with conectar() as ftp:
        ftp.retrbinary("RETR " + nome, conteudo.write)

    conteudo.seek(0)
    return conteudo
