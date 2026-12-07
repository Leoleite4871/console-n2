from painel.models import AuditoriaDNS


def registrar_auditoria_dns(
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

    return AuditoriaDNS.objects.create(
        usuario=usuario,
        nome_usuario=usuario.get_username(),
        perfil=perfil,
        acao=acao,
        recurso=recurso,
        resultado=resultado,
        correlacao=correlacao,
        detalhes=detalhes
    )
