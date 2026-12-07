from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.shortcuts import render, redirect
from django.views.decorators.http import require_POST, require_GET

from painel.forms_dhcp import (
    ReservaDHCPForm,
    ExcluirReservaDHCPForm,
    RestaurarDHCPForm
)

from painel.services.auditoria_dhcp_service import (
    executar_dhcp_auditado
)


def administrador(usuario):
    return usuario.is_authenticated and usuario.is_superuser


@user_passes_test(administrador)
@require_GET
def pagina_dhcp(request):
    contexto = {}
    erros = []

    consultas = {
        "estado": "estado",
        "configuracao": "configuracao",
        "reservas": "listar_reservas",
        "concessoes": "listar_concessoes",
        "backups": "listar_backups",
        "validacao": "validar_configuracao"
    }

    for chave, acao in consultas.items():
        try:
            contexto[chave] = executar_dhcp_auditado(
                request.user,
                {"acao": acao}
            )

        except RuntimeError:
            contexto[chave] = None
            erros.append(chave)

    for subrede in (contexto["configuracao"] or {}).get("subredes", []):
        subrede["option_data"] = subrede.get("option-data", [])

    contexto["erros"] = erros

    contexto["total_ativas"] = sum(
        1 for item in (contexto["concessoes"] or [])
        if item["estado"] == "ativa"
    )

    return render(
        request,
        "painel/dhcp.html",
        contexto
    )


def processar_formulario(request, classe, acao):
    formulario = classe(request.POST)

    if request.POST.get("confirmacao") != "sim":
        messages.error(request, "Confirme a operacao.")
        return redirect("pagina_dhcp")

    if not formulario.is_valid():
        for campo, erros in formulario.errors.items():
            for erro in erros:
                messages.error(request, f"{campo}: {erro}")

        return redirect("pagina_dhcp")

    dados = {
        "acao": acao,
        **formulario.cleaned_data
    }

    try:
        executar_dhcp_auditado(request.user, dados)

        messages.success(
            request,
            "Operacao DHCP realizada com sucesso."
        )

    except RuntimeError:
        messages.error(
            request,
            "Operacao recusada ou nao confirmada. "
            "Confira os dados e a configuracao aplicada."
        )

    return redirect("pagina_dhcp")


@user_passes_test(administrador)
@require_POST
def cadastrar_dhcp(request):
    return processar_formulario(
        request, ReservaDHCPForm, "cadastrar_reserva"
    )


@user_passes_test(administrador)
@require_POST
def editar_dhcp(request):
    return processar_formulario(
        request, ReservaDHCPForm, "editar_reserva"
    )


@user_passes_test(administrador)
@require_POST
def excluir_dhcp(request):
    return processar_formulario(
        request, ExcluirReservaDHCPForm, "excluir_reserva"
    )


@user_passes_test(administrador)
@require_POST
def restaurar_dhcp(request):
    return processar_formulario(
        request, RestaurarDHCPForm, "restaurar_backup"
    )


from django.core.paginator import Paginator
from painel.models import AuditoriaDHCP


@user_passes_test(administrador)
@require_GET
def auditoria_dhcp(request):
    registros = AuditoriaDHCP.objects.all()

    usuario = request.GET.get("usuario", "").strip()[:150]
    acao = request.GET.get("acao", "").strip()[:50]
    resultado = request.GET.get("resultado", "").strip()[:30]

    if usuario:
        registros = registros.filter(
            nome_usuario__icontains=usuario
        )

    if acao:
        registros = registros.filter(acao=acao)

    if resultado:
        registros = registros.filter(resultado=resultado)

    pagina = Paginator(registros, 20).get_page(
        request.GET.get("page")
    )

    return render(request, "painel/auditoria_dhcp.html", {
        "pagina": pagina,
        "usuario": usuario,
        "acao": acao,
        "resultado": resultado
    })


@user_passes_test(administrador)
@require_GET
def logs_dhcp(request):
    busca = request.GET.get("busca", "").strip()[:200]
    erro = ""

    try:
        registros = executar_dhcp_auditado(
            request.user,
            {"acao": "listar_logs"}
        )

        registros = list(reversed(registros))

        if busca:
            registros = [
                linha for linha in registros
                if busca.lower() in linha.lower()
            ]

    except RuntimeError:
        registros = []
        erro = "Logs indisponiveis."

    pagina = Paginator(registros, 20).get_page(
        request.GET.get("page")
    )

    return render(request, "painel/logs_dhcp.html", {
        "pagina": pagina,
        "busca": busca,
        "erro": erro
    })


from django.http import JsonResponse
from painel.services.dhcp_service import monitoramento_dhcp


@user_passes_test(administrador)
@require_GET
def monitoramento_dhcp_json(request):
    try:
        dados = monitoramento_dhcp()
        resposta = JsonResponse(dados)

    except RuntimeError:
        resposta = JsonResponse({
            "erro": "Monitoramento indisponivel"
        }, status=503)

    resposta["Cache-Control"] = "no-store"

    return resposta


@user_passes_test(administrador)
@require_POST
def controlar_dhcp(request):
    acao = request.POST.get("acao", "")

    if acao not in ("iniciar", "parar", "reiniciar"):
        messages.error(request, "Acao nao autorizada.")
        return redirect("pagina_dhcp")

    if request.POST.get("confirmacao") != "sim":
        messages.error(request, "Confirme a operacao.")
        return redirect("pagina_dhcp")

    try:
        resultado = executar_dhcp_auditado(
            request.user,
            {"acao": acao}
        )

        messages.success(
            request,
            f"Operacao {acao} realizada. "
            f"Estado: {resultado['estado']}."
        )

    except RuntimeError:
        messages.error(
            request,
            "Operacao recusada ou nao confirmada."
        )

    return redirect("pagina_dhcp")
