import time

from gerenciamento.validacao import validar_uuid, validar_maquina
from gerenciamento.virtualbox import _executar, _informacoes


PROPRIEDADE = "/ConsoleN2/Ready"


def limpar_confirmacao(vbox_uuid):
    vbox_uuid = validar_maquina(vbox_uuid)

    if _informacoes(vbox_uuid).get("VMState") != "poweroff":
        raise ValueError("Maquina precisa estar desligada")

    if _executar(["guestproperty", "get", vbox_uuid, PROPRIEDADE]).strip() != "No value set!":
        _executar(["guestproperty", "delete", vbox_uuid, PROPRIEDADE])

    resposta = _executar([
        "guestproperty", "get",
        vbox_uuid, PROPRIEDADE
    ])

    if resposta.strip() != "No value set!":
        raise RuntimeError("Limpeza da confirmacao nao validada")


def aguardar_preparacao(vbox_uuid, identificador, timeout=300):
    vbox_uuid = validar_maquina(vbox_uuid)
    identificador = validar_uuid(identificador)

    limite = time.monotonic() + timeout

    while time.monotonic() < limite:
        dados = _informacoes(vbox_uuid)

        if dados.get("VMState") != "running":
            raise RuntimeError("Maquina interrompida durante preparacao")

        if any(dados.get(f"cableconnected{i}") != "off"
               for i in (1, 2)):
            raise RuntimeError("Rede conectada durante preparacao")

        resposta = _executar([
            "guestproperty", "get",
            vbox_uuid, PROPRIEDADE
        ])

        if resposta.strip() == "Value: " + identificador:
            return True

        time.sleep(5)

    raise RuntimeError("Tempo limite de preparacao excedido")
