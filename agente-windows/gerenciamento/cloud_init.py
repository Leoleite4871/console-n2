from pathlib import Path
from gerenciamento.validacao import validar_uuid

from gerenciamento.configuracao import PASTA_ISOS
from gerenciamento.instancias import obter_uuid_autorizado
from gerenciamento.virtualbox import _executar, _informacoes


def montar_iso(instancia_id, proprietario, arquivo):
    vbox_uuid = obter_uuid_autorizado(
        instancia_id, proprietario
    )

    arquivo = Path(arquivo).resolve()
    pasta = PASTA_ISOS.resolve()

    if arquivo.parent != pasta:
        raise ValueError("ISO fora da pasta autorizada")

    if arquivo.suffix.lower() != ".iso":
        raise ValueError("Formato de arquivo invalido")

    identificador = validar_uuid(instancia_id)

    if arquivo.name != identificador + ".iso":
        raise ValueError("ISO nao pertence a instancia")

    if not arquivo.is_file():
        raise ValueError("ISO nao encontrada")

    info = _informacoes(vbox_uuid)

    if info.get("VMState") != "poweroff":
        raise ValueError("A maquina precisa estar desligada")

    if info.get("storagecontrollername0") != "SATA":
        raise ValueError("Controladora SATA nao encontrada")

    if info.get("SATA-1-0") != "emptydrive":
        raise ValueError("Unidade de DVD indisponivel")

    _executar([
        "storageattach",
        vbox_uuid,
        "--storagectl", "SATA",
        "--port", "1",
        "--device", "0",
        "--type", "dvddrive",
        "--medium", str(arquivo)
    ], timeout=60)

    info = _informacoes(vbox_uuid)
    montado = info.get("SATA-1-0", "")

    if Path(montado).resolve() != arquivo:
        raise RuntimeError("Montagem nao confirmada")

    return {
        "uuid": vbox_uuid,
        "iso": str(arquivo),
        "montada": True
    }
