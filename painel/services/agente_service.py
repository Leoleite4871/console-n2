import json
import ssl
import urllib.request
import urllib.error
from pathlib import Path
from uuid import UUID
from django.conf import settings

URL_AGENTE = "https://192.168.56.1:8765"
PASTA = Path(settings.BASE_DIR) / ".agente"


class ErroAgente(RuntimeError):
    def __init__(self, mensagem, status=503):
        super().__init__(mensagem)
        self.status = status


def _requisitar(rota, metodo="GET", dados=None, timeout=None):
    try:
        token = (PASTA / "token.txt").read_text().strip()

        contexto = ssl.create_default_context(
            cafile=str(PASTA / "agente.crt")
        )

        requisicao = urllib.request.Request(
            f"{URL_AGENTE}/{rota}",
            headers={"X-Agent-Token": token, "Content-Type": "application/json"},
            data=json.dumps(dados).encode() if dados is not None else None,
            method=metodo
        )

        with urllib.request.urlopen(
            requisicao,
            context=contexto,
            timeout=timeout or (150 if metodo == "POST" else 30)
        ) as resposta:
            return json.load(resposta)

    except urllib.error.HTTPError as erro:
        status = erro.code

        if status not in {400, 404, 409, 503}:
            status = 503

        raise ErroAgente(
            "Operacao nao confirmada pelo agente",
            status
        ) from erro

    except Exception as erro:
        raise ErroAgente(
            "Falha na comunicacao com o agente Windows"
        ) from erro


def consultar_agente(rota):
    if rota not in {
        "saude",
        "inventario",
        "instancias",
        "capacidade"
    }:
        raise ValueError("Rota nao autorizada")

    return _requisitar(rota)


def consultar_saude():
    return consultar_agente("saude")


def consultar_inventario():
    return consultar_agente("inventario")


def listar_instancias():
    return consultar_agente("instancias")


def consultar_capacidade():
    return consultar_agente("capacidade")


def consultar_instancia(identificador):
    identificador = str(UUID(str(identificador)))

    return _requisitar(
        f"instancias/{identificador}"
    )


def operar_instancia(identificador, operacao):
    identificador = str(UUID(str(identificador)))

    if operacao not in {
        "iniciar",
        "desligar",
        "sincronizar", "excluir"
    }:
        raise ValueError("Operacao nao autorizada")

    return _requisitar(
        f"instancias/{identificador}/{operacao}",
        metodo="POST"
    )


def criar_instancia(dados):
    return _requisitar("instancias", "POST", dados, timeout=2400)
