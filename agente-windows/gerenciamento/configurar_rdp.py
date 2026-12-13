import socket

from gerenciamento.validacao import validar_maquina, validar_nome
from gerenciamento.virtualbox import _executar, _informacoes
from gerenciamento.seguranca import verificar_seguranca


def configurar_rdp(vbox_uuid, nome, porta):
    vbox_uuid = validar_maquina(vbox_uuid)
    nome = validar_nome(nome)

    if type(porta) is not int or not 13389 <= porta <= 13488:
        raise ValueError("Porta RDP invalida")

    dados = _informacoes(vbox_uuid)

    if dados.get("name") != nome:
        raise ValueError("Identidade divergente")

    if dados.get("VMState") != "poweroff":
        raise ValueError("Maquina precisa estar desligada")

    if any(dados.get(f"cableconnected{i}") != "off"
           for i in (1, 2)):
        raise ValueError("Rede precisa estar desconectada")

    if any(k.startswith("Forwarding(") for k in dados):
        raise ValueError("Redirecionamento preexistente")

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as teste:
        teste.setsockopt(
            socket.SOL_SOCKET,
            socket.SO_EXCLUSIVEADDRUSE,
            1
        )
        teste.bind(("127.0.0.1", porta))

    regra = "rdp-" + nome[4:]

    _executar([
        "modifyvm", vbox_uuid,
        "--nat-localhostreachable1=off",
        "--natpf1",
        f"{regra},tcp,127.0.0.1,{porta},,3389"
    ])

    dados = _informacoes(vbox_uuid)

    if dados.get("cableconnected1") != "off":
        raise RuntimeError("Rede liberada prematuramente")

    simulado = dict(dados)
    simulado["cableconnected1"] = "on"

    resultado = verificar_seguranca(simulado, porta, regra)

    if not resultado["seguro"]:
        raise RuntimeError("Configuracao RDP insegura")

    _executar([
        "modifyvm", vbox_uuid,
        "--cableconnected1", "on"
    ])

    dados = _informacoes(vbox_uuid)
    resultado = verificar_seguranca(dados, porta, regra)

    if not resultado["seguro"]:
        _executar([
            "modifyvm", vbox_uuid,
            "--cableconnected1", "off"
        ])
        raise RuntimeError("Validacao final de seguranca falhou")

    return {
        "uuid": vbox_uuid,
        "porta": porta,
        "regra": regra,
        "seguro": True
    }
