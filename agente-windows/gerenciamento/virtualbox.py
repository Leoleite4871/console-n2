import re
import subprocess

from gerenciamento.configuracao import VBOX, BASE_UUID
from gerenciamento.validacao import validar_uuid
from gerenciamento.instancias import obter_uuid_autorizado


class ErroVirtualBox(RuntimeError):
    pass


def _executar(argumentos, timeout=30):
    try:
        resultado = subprocess.run(
            [VBOX, *argumentos],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=True,
            shell=False
        )

        return resultado.stdout.strip()

    except subprocess.TimeoutExpired as erro:
        raise ErroVirtualBox(
            "Tempo limite do VirtualBox excedido"
        ) from erro

    except (OSError, subprocess.CalledProcessError) as erro:
        raise ErroVirtualBox(
            "Falha na operacao do VirtualBox"
        ) from erro


def listar_maquinas():
    saida = _executar(["list", "vms"])
    maquinas = []

    for linha in saida.splitlines():
        resultado = re.fullmatch(
            r'"(.*)"\s+\{([a-fA-F0-9-]+)\}',
            linha.strip()
        )

        if resultado:
            maquinas.append({
                "nome": resultado.group(1),
                "uuid": validar_uuid(resultado.group(2))
            })

    return maquinas


def _informacoes(uuid):
    uuid = validar_uuid(uuid)

    saida = _executar([
        "showvminfo",
        uuid,
        "--machinereadable"
    ])

    dados = {}

    for linha in saida.splitlines():
        if "=" in linha:
            chave, valor = linha.split("=", 1)
            dados[chave.strip('"')] = valor.strip('"')

    return dados


def verificar_base():
    dados = _informacoes(BASE_UUID)

    if dados.get("VMState") != "poweroff":
        raise ErroVirtualBox(
            "Imagem base precisa estar desligada"
        )

    return {
        "uuid": BASE_UUID,
        "nome": dados.get("name"),
        "estado": dados.get("VMState"),
        "ram_mb": int(dados["memory"]),
        "cpus": int(dados["cpus"])
    }


def consultar_estado(identificador, proprietario):
    uuid = obter_uuid_autorizado(
        identificador, proprietario
    )

    dados = _informacoes(uuid)

    return {
        "uuid": uuid,
        "nome": dados.get("name"),
        "estado": dados.get("VMState"),
        "ram_mb": int(dados["memory"]),
        "cpus": int(dados["cpus"])
    }
