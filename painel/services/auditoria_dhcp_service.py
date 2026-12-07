import uuid

from painel.models import AuditoriaDHCP
from painel.services.dhcp_service import executar_dhcp


def registrar_auditoria_dhcp(
    usuario,
    acao,
    recurso,
    resultado,
    correlacao,
    detalhes=""
):
    perfil = (
        "administrador"
        if usuario.is_superuser
        else "usuario"
    )

    return AuditoriaDHCP.objects.create(
        usuario=usuario,
        nome_usuario=usuario.get_username(),
        perfil=perfil,
        acao=acao,
        recurso=recurso,
        resultado=resultado,
        correlacao=correlacao,
        detalhes=detalhes
    )


def executar_dhcp_auditado(usuario, dados):
    correlacao = uuid.uuid4()

    acao = dados["acao"]

    recurso = dados.get(
        "mac",
        dados.get("backup", "kea-dhcp4")
    )

    if not usuario.is_authenticated:
        raise PermissionError("Autenticacao obrigatoria")

    if not usuario.is_superuser:
        registrar_auditoria_dhcp(
            usuario,
            acao,
            recurso,
            "recusada",
            correlacao,
            "Usuario sem permissao administrativa"
        )

        raise PermissionError("Operacao nao autorizada")

    registrar_auditoria_dhcp(
        usuario,
        acao,
        recurso,
        "iniciada",
        correlacao
    )

    try:
        resultado = executar_dhcp(
            dados,
            correlacao=correlacao
        )

    except RuntimeError:
        registrar_auditoria_dhcp(
            usuario,
            acao,
            recurso,
            "nao_confirmada",
            correlacao,
            "Operacao recusada ou nao confirmada"
        )

        raise

    registrar_auditoria_dhcp(
        usuario,
        acao,
        recurso,
        "sucesso",
        correlacao
    )

    return resultado
