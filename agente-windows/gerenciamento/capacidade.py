import psutil

from gerenciamento.configuracao import (
    RESERVA_RAM_MB,
    RESERVA_DISCO_GB,
    RAIZ,
)
from gerenciamento.validacao import validar_perfil


def medir_recursos():
    memoria = psutil.virtual_memory()
    disco = psutil.disk_usage(str(RAIZ.anchor))

    return {
        "ram_disponivel_mb": memoria.available // 1048576,
        "disco_livre_gb": disco.free / 1073741824,
        "cpus_logicas": psutil.cpu_count(logical=True) or 0,
    }


def avaliar_capacidade(perfil, recursos=None):
    configuracao = validar_perfil(perfil)

    if recursos is None:
        recursos = medir_recursos()

    ram_necessaria = (
        configuracao["ram_mb"] + RESERVA_RAM_MB
    )

    disco_necessario = (
        configuracao["disco_gb"] + RESERVA_DISCO_GB
    )

    motivos = []

    if recursos["ram_disponivel_mb"] < ram_necessaria:
        motivos.append("Memoria RAM insuficiente")

    if recursos["disco_livre_gb"] < disco_necessario:
        motivos.append("Espaco em disco insuficiente")

    if recursos["cpus_logicas"] < configuracao["cpus"]:
        motivos.append("Processadores insuficientes")

    return {
        "perfil": perfil,
        "permitido": not motivos,
        "motivos": motivos,
        "ram_necessaria_mb": ram_necessaria,
        "disco_necessario_gb": disco_necessario,
        "recursos": recursos,
    }


def exigir_capacidade(perfil):
    resultado = avaliar_capacidade(perfil)

    if not resultado["permitido"]:
        raise ValueError(
            "; ".join(resultado["motivos"])
        )

    return resultado
