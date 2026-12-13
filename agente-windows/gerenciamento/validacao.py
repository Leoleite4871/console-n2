import re
from uuid import UUID

from gerenciamento.configuracao import (
    MAQUINAS_PROTEGIDAS,
    PERFIS,
)


def validar_uuid(valor):
    try:
        return str(UUID(str(valor)))
    except (ValueError, TypeError, AttributeError):
        raise ValueError("UUID invalido")


def validar_maquina(valor):
    identificador = validar_uuid(valor)

    if identificador in MAQUINAS_PROTEGIDAS:
        raise ValueError("Maquina protegida")

    return identificador


def validar_nome(nome):
    if not isinstance(nome, str):
        raise ValueError("Nome invalido")

    if not re.fullmatch(r"lab-[a-z0-9]+(?:-[a-z0-9]+)*", nome):
        raise ValueError("Nome invalido")

    if len(nome) > 44:
        raise ValueError("Nome muito longo")

    return nome


def validar_perfil(perfil):
    if not isinstance(perfil, str) or perfil not in PERFIS:
        raise ValueError("Perfil nao autorizado")

    return PERFIS[perfil].copy()
