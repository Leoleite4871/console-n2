import re
from uuid import uuid4
from datetime import datetime, timezone

from gerenciamento.banco import conectar
from gerenciamento.capacidade import exigir_capacidade
from gerenciamento.configuracao import (
    BASE_UUID,
    LIMITE_INSTANCIAS,
)
from gerenciamento.validacao import (
    validar_uuid,
    validar_nome,
    validar_perfil,
    validar_maquina,
)


def agora():
    return datetime.now(timezone.utc).isoformat()


def registrar_solicitacao(
    operacao_id, nome, proprietario, usuario, perfil
):
    operacao_id = validar_uuid(operacao_id)
    nome = validar_nome(nome)
    validar_perfil(perfil)

    if not isinstance(proprietario, str) or not re.fullmatch(
        r"[a-zA-Z0-9_.@+-]{1,150}", proprietario
    ):
        raise ValueError("Proprietario invalido")

    if not isinstance(usuario, str) or not re.fullmatch(
        r"[a-z][a-z0-9]{2,19}", usuario
    ):
        raise ValueError("Usuario invalido")

    if usuario in {"root", "labadmin", "debian"}:
        raise ValueError("Usuario reservado")

    with conectar() as conexao:
        conexao.execute("BEGIN IMMEDIATE")

        existente = conexao.execute(
            "SELECT * FROM instancias WHERE operacao_id = ?",
            (operacao_id,)
        ).fetchone()

        if existente:
            campos = {
                "nome": nome,
                "proprietario": proprietario,
                "usuario": usuario,
                "perfil": perfil,
            }

            if any(existente[k] != v for k, v in campos.items()):
                raise ValueError("Operacao conflitante")

            return dict(existente)

        quantidade = conexao.execute(
            """
            SELECT COUNT(*) FROM instancias
            WHERE estado != 'excluida'
            """
        ).fetchone()[0]

        if quantidade >= LIMITE_INSTANCIAS:
            raise ValueError("Limite de instancias atingido")

        duplicada = conexao.execute(
            "SELECT id FROM instancias WHERE nome = ?",
            (nome,)
        ).fetchone()

        if duplicada:
            raise ValueError("Nome ja utilizado")

        exigir_capacidade(perfil)

        portas_ocupadas = {
            r["porta_rdp"]
            for r in conexao.execute(
                "SELECT porta_rdp FROM instancias WHERE estado != 'excluida'"
            )
            if r["porta_rdp"] is not None
        }

        porta_rdp = next(
            (p for p in range(13389, 13489)
             if p not in portas_ocupadas),
            None
        )

        if porta_rdp is None:
            raise ValueError("Nenhuma porta RDP disponivel")

        identificador = str(uuid4())
        data = agora()

        conexao.execute("""
            INSERT INTO instancias (
                id, operacao_id, nome, proprietario,
                usuario, perfil, estado, imagem_base,
                criado_em, atualizado_em
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            identificador, operacao_id, nome,
            proprietario, usuario, perfil,
            "solicitada", BASE_UUID, data, data
        ))

        conexao.execute("""
            INSERT INTO auditoria (
                instancia_id, operacao, responsavel,
                resultado, data
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            identificador, "solicitar",
            proprietario, "aceita", data
        ))

        conexao.execute(
            "UPDATE instancias SET porta_rdp = ? WHERE id = ?",
            (porta_rdp, identificador)
        )

        registro = conexao.execute(
            "SELECT * FROM instancias WHERE id = ?",
            (identificador,)
        ).fetchone()

        return dict(registro)


def consultar_instancia(identificador, proprietario):
    identificador = validar_uuid(identificador)

    with conectar() as conexao:
        registro = conexao.execute(
            """
            SELECT * FROM instancias
            WHERE id = ? AND proprietario = ?
            """,
            (identificador, proprietario)
        ).fetchone()

        if registro is None:
            raise ValueError("Instancia indisponivel")

        return dict(registro)


def obter_uuid_autorizado(identificador, proprietario):
    registro = consultar_instancia(
        identificador, proprietario
    )

    if registro["estado"] == "excluida":
        raise ValueError("Instancia excluida")

    if not registro["vbox_uuid"]:
        raise ValueError("Instancia ainda nao provisionada")

    return validar_maquina(registro["vbox_uuid"])
