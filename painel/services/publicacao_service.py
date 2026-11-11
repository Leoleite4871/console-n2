import hashlib
import os
import tempfile
from pathlib import Path

from painel.services import ftp_service


DESTINO = Path("/var/www/html/publicados")


def publicar(nome):
    nome = ftp_service.validar_nome(nome)

    if nome.startswith("."):
        raise ValueError("Arquivos ocultos não podem ser publicados.")

    if Path(nome).suffix.lower() not in {".txt", ".pdf", ".png", ".jpg", ".jpeg"}:
        raise ValueError("Tipo de arquivo não permitido para publicação.")

    DESTINO.mkdir(exist_ok=True)

    arquivo_destino = DESTINO / nome

    if arquivo_destino.exists():
        raise FileExistsError("Já existe um arquivo publicado com esse nome.")

    sha256 = hashlib.sha256()

    with tempfile.TemporaryFile() as temporario:
        with ftp_service.conectar() as ftp:
            def receber(bloco):
                sha256.update(bloco)
                temporario.write(bloco)

            ftp.retrbinary("RETR " + nome, receber)

        temporario.seek(0)

        fd = os.open(
            arquivo_destino,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL,
            0o644
        )

        try:
            with os.fdopen(fd, "wb") as saida:
                while True:
                    bloco = temporario.read(65536)
                    if not bloco:
                        break
                    saida.write(bloco)
        except Exception:
            arquivo_destino.unlink(missing_ok=True)
            raise

    return {
        "nome": nome,
        "sha256": sha256.hexdigest(),
        "url": "/publicados/" + nome,
    }
