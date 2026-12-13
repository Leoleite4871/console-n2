import time
from uuid import uuid4

from gerenciamento.banco import conectar
from gerenciamento.instancias import agora, consultar_instancia
from gerenciamento.validacao import validar_uuid, validar_maquina
from gerenciamento.clonagem import clonar_maquina
from gerenciamento.virtualbox import _executar, _informacoes
from gerenciamento.prontidao import limpar_confirmacao, aguardar_preparacao
from gerenciamento.configurar_rdp import configurar_rdp
from gerenciamento.configuracao import PASTA_ISOS
from gerenciamento.cloud_init import montar_iso
from provisionamento.preparar_instancia import preparar_instancia


def provisionar_instancia(identificador, proprietario):
    identificador = validar_uuid(identificador)
    vbox_uuid = validar_maquina(str(uuid4()))

    with conectar() as conexao:
        conexao.execute("BEGIN IMMEDIATE")

        registro = conexao.execute(
            """
            SELECT * FROM instancias
            WHERE id = ? AND proprietario = ?
            """,
            (identificador, proprietario)
        ).fetchone()

        if registro is None:
            raise ValueError("Instancia indisponivel")

        if registro["estado"] != "solicitada":
            raise ValueError("Estado nao permite provisionamento")

        if registro["vbox_uuid"] is not None:
            raise ValueError("Instancia ja possui UUID")

        conexao.execute("""
            UPDATE instancias
            SET estado = 'em_criacao',
                vbox_uuid = ?,
                atualizado_em = ?
            WHERE id = ?
        """, (vbox_uuid, agora(), identificador))

        conexao.execute("""
            INSERT INTO auditoria (
                instancia_id, operacao, responsavel,
                resultado, data
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            identificador, "provisionar",
            proprietario, "iniciado", agora()
        ))

    try:
        clonar_maquina(
            registro["nome"],
            registro["perfil"],
            vbox_uuid
        )

        arquivo_iso = PASTA_ISOS / (identificador + ".iso")

        if arquivo_iso.exists():
            raise ValueError("ISO da instancia ja existe")

        credenciais = preparar_instancia(
            arquivo_iso,
            registro["nome"],
            registro["usuario"],
            identificador
        )

        montar_iso(
            identificador,
            proprietario,
            arquivo_iso
        )

        dados = _informacoes(vbox_uuid)

        if dados.get("name") != registro["nome"]:
            raise RuntimeError("Identidade divergente")

        if dados.get("VMState") != "poweroff":
            raise RuntimeError("Estado inesperado")

        if any(dados.get(f"cableconnected{i}") != "off"
               for i in (1, 2)):
            raise RuntimeError("Rede precisa estar desconectada")

        limpar_confirmacao(vbox_uuid)

        _executar([
            "startvm", vbox_uuid,
            "--type", "headless"
        ], timeout=60)

        aguardar_preparacao(
            vbox_uuid, identificador
        )

        _executar([
            "controlvm", vbox_uuid,
            "acpipowerbutton"
        ])

        limite = time.monotonic() + 120

        while time.monotonic() < limite:
            if _informacoes(vbox_uuid).get("VMState") == "poweroff":
                break
            time.sleep(3)
        else:
            raise RuntimeError("Desligamento nao confirmado")

        _executar([
            "storageattach", vbox_uuid,
            "--storagectl", "SATA",
            "--port", "1",
            "--device", "0",
            "--type", "dvddrive",
            "--medium", "emptydrive"
        ], timeout=60)

        if _informacoes(vbox_uuid).get("SATA-1-0") != "emptydrive":
            raise RuntimeError("Remocao da ISO nao confirmada")

        arquivo_iso.unlink()

        configurar_rdp(
            vbox_uuid,
            registro["nome"],
            registro["porta_rdp"]
        )



    except Exception as erro:
        recuperacao = "Estado requer verificacao manual"

        try:
            dados = _informacoes(vbox_uuid)

            if dados.get("name") == registro["nome"]:
                estado_real = dados.get("VMState")

                if estado_real == "running":
                    for adaptador in (1, 2):
                        _executar([
                            "controlvm", vbox_uuid,
                            f"setlinkstate{adaptador}", "off"
                        ])

                    _executar([
                        "controlvm", vbox_uuid,
                        "acpipowerbutton"
                    ])

                    recuperacao = "Isolamento e desligamento solicitados"

                elif estado_real == "poweroff":
                    _executar([
                        "modifyvm", vbox_uuid,
                        "--cableconnected1", "off",
                        "--cableconnected2", "off"
                    ])

                    recuperacao = "Maquina desligada; isolamento solicitado"

        except Exception:
            recuperacao = "Recuperacao automatica nao confirmada"

        with conectar() as conexao:
            conexao.execute("""
                UPDATE instancias
                SET estado = 'falha',
                    erro = ?,
                    atualizado_em = ?
                WHERE id = ?
            """, (
                type(erro).__name__ + ": " + recuperacao,
                agora(), identificador
            ))

            conexao.execute("""
                INSERT INTO auditoria (
                    instancia_id, operacao, responsavel,
                    resultado, data
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                identificador, "provisionar",
                proprietario, "falha", agora()
            ))

        raise

    with conectar() as conexao:
        conexao.execute("""
            UPDATE instancias
            SET estado = 'desligada',
                preparada = 1,
                erro = NULL,
                atualizado_em = ?
            WHERE id = ?
        """, (agora(), identificador))

        conexao.execute("""
            INSERT INTO auditoria (
                instancia_id, operacao, responsavel,
                resultado, data
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            identificador, "provisionar",
            proprietario, "sucesso", agora()
        ))

    resultado = consultar_instancia(
        identificador, proprietario
    )

    resultado["senha_inicial"] = credenciais["senha"]

    return resultado
