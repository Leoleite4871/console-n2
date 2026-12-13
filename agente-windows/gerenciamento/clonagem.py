from gerenciamento.configuracao import (
    BASE_UUID,
    PASTA_DADOS,
    REDE_INTERNA,
)
from gerenciamento.validacao import (
    validar_nome,
    validar_perfil,
    validar_maquina,
)
from gerenciamento.virtualbox import (
    _executar,
    listar_maquinas,
    verificar_base,
    _informacoes,
    ErroVirtualBox,
)
from gerenciamento.capacidade import exigir_capacidade


def clonar_maquina(nome, perfil, vbox_uuid):
    nome = validar_nome(nome)
    hardware = validar_perfil(perfil)
    vbox_uuid = validar_maquina(vbox_uuid)

    verificar_base()
    exigir_capacidade(perfil)

    for maquina in listar_maquinas():
        if maquina["nome"].casefold() == nome.casefold():
            raise ValueError("Nome de maquina ja existente")

        if maquina["uuid"] == vbox_uuid:
            raise ValueError("UUID ja utilizado")

    pasta = PASTA_DADOS / "maquinas"
    pasta.mkdir(parents=True, exist_ok=True)

    if (pasta / nome).exists():
        raise ValueError("Pasta da maquina ja existente")

    _executar([
        "clonevm",
        BASE_UUID,
        "--name", nome,
        "--uuid", vbox_uuid,
        "--basefolder", str(pasta),
        "--mode", "machine",
        "--register",
    ], timeout=1800)

    _executar([
        "modifyvm",
        vbox_uuid,
        "--memory", str(hardware["ram_mb"]),
        "--cpus", str(hardware["cpus"]),
        "--nic1", "nat",
        "--nic2", "intnet",
        "--intnet2", REDE_INTERNA,
        "--cableconnected1", "off",
        "--cableconnected2", "off",
        "--clipboard-mode", "disabled",
        "--clipboard-file-transfers", "disabled",
        "--nat-localhostreachable1", "off",
        "--drag-and-drop", "disabled",
    ], timeout=60)

    dados = _informacoes(vbox_uuid)

    if (
        dados.get("name") != nome
        or dados.get("VMState") != "poweroff"
        or int(dados["memory"]) != hardware["ram_mb"]
        or int(dados["cpus"]) != hardware["cpus"]
        or dados.get("nic1") != "nat"
        or dados.get("nic2") != "intnet"
        or dados.get("intnet2") != REDE_INTERNA
        or dados.get("cableconnected1") != "off"
        or dados.get("cableconnected2") != "off"
        or dados.get("clipboard") != "disabled"
        or dados.get("clipboard_file_transfers") != "off"
        or dados.get("draganddrop") != "disabled"
        or any(dados.get(f"nic{i}") != "none" for i in range(3, 9))
        or any(k.startswith("Forwarding(") for k in dados)
    ):
        raise ErroVirtualBox(
            "Configuracao da maquina nao confirmada"
        )

    return {
        "uuid": vbox_uuid,
        "nome": nome,
        "estado": dados["VMState"],
        "ram_mb": int(dados["memory"]),
        "cpus": int(dados["cpus"]),
    }
