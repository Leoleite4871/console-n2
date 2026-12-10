import json
import ssl
import urllib.request
from pathlib import Path
from django.conf import settings

URL_AGENTE = "https://192.168.56.1:8765"
PASTA = Path(settings.BASE_DIR) / ".agente"


def consultar_agente(rota):
    if rota not in {"saude", "inventario"}:
        raise ValueError("Rota nao autorizada")

    try:
        token = (PASTA / "token.txt").read_text().strip()

        contexto = ssl.create_default_context(
            cafile=str(PASTA / "agente.crt")
        )

        requisicao = urllib.request.Request(
            f"{URL_AGENTE}/{rota}",
            headers={"X-Agent-Token": token}
        )

        with urllib.request.urlopen(
            requisicao,
            context=contexto,
            timeout=30
        ) as resposta:
            return json.load(resposta)

    except Exception as erro:
        raise RuntimeError(
            "Falha na comunicacao com o agente Windows"
        ) from erro


def consultar_saude():
    return consultar_agente("saude")


def consultar_inventario():
    return consultar_agente("inventario")
