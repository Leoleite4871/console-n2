from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.http import require_GET

from painel.services.agente_service import consultar_inventario


@staff_member_required(login_url="/login/")
@require_GET
def laboratorio(request):
    if not request.user.is_superuser:
        return JsonResponse({"erro": "Acesso negado"}, status=403)

    return render(request, "painel/laboratorio.html")


@staff_member_required(login_url="/login/")
@require_GET
def laboratorio_monitoramento(request):
    if not request.user.is_superuser:
        return JsonResponse({"erro": "Acesso negado"}, status=403)

    try:
        dados = consultar_inventario()
        dados["estado"] = "ativo"
        resposta = JsonResponse(dados)
    except RuntimeError:
        resposta = JsonResponse(
            {"estado": "indisponivel"},
            status=503
        )

    resposta["Cache-Control"] = "no-store"
    return resposta


from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_protect

from painel.services.agente_service import (
    listar_instancias,
    consultar_capacidade,
    operar_instancia,
    ErroAgente
)


@staff_member_required(login_url="/login/")
@require_GET
def laboratorio_instancias(request):
    if not request.user.is_superuser:
        return JsonResponse(
            {"erro": "Acesso negado"}, status=403
        )

    try:
        resposta = JsonResponse(listar_instancias())
    except ErroAgente as erro:
        resposta = JsonResponse(
            {"erro": str(erro)}, status=erro.status
        )

    resposta["Cache-Control"] = "no-store"
    return resposta


@staff_member_required(login_url="/login/")
@require_GET
def laboratorio_capacidade(request):
    if not request.user.is_superuser:
        return JsonResponse(
            {"erro": "Acesso negado"}, status=403
        )

    try:
        resposta = JsonResponse(consultar_capacidade())
    except ErroAgente as erro:
        resposta = JsonResponse(
            {"erro": str(erro)}, status=erro.status
        )

    resposta["Cache-Control"] = "no-store"
    return resposta


@staff_member_required(login_url="/login/")
@require_POST
@csrf_protect
def laboratorio_operacao(request, identificador, operacao):
    if not request.user.is_superuser:
        return JsonResponse(
            {"erro": "Acesso negado"}, status=403
        )

    if operacao not in {
        "iniciar", "desligar", "sincronizar", "excluir"
    }:
        return JsonResponse(
            {"erro": "Operacao invalida"}, status=400
        )

    if operacao == "excluir":
        try:
            registro = consultar_instancia(identificador)
            if registro["nome"] == "lab-piloto" or request.POST.get("confirmacao") != registro["nome"]:
                return JsonResponse({"erro": "Confirmacao invalida ou piloto protegida"}, status=409)
        except ErroAgente as erro:
            return JsonResponse({"erro": str(erro)}, status=erro.status)

    try:
        resposta = JsonResponse(
            operar_instancia(identificador, operacao)
        )
    except ValueError:
        resposta = JsonResponse(
            {"erro": "Solicitacao invalida"}, status=400
        )
    except ErroAgente as erro:
        resposta = JsonResponse(
            {"erro": str(erro)}, status=erro.status
        )

    resposta["Cache-Control"] = "no-store"
    return resposta


import re
from uuid import UUID
from painel.services.agente_service import criar_instancia, consultar_instancia

@staff_member_required(login_url="/login/")
@require_POST
@csrf_protect
def laboratorio_criar(request):
    if not request.user.is_superuser:
        return JsonResponse({"erro": "Acesso negado"}, status=403)
    if not request.is_secure():
        return JsonResponse({"erro": "Criacao exige HTTPS para proteger a senha inicial"}, status=403)
    try:
        dados = {k: request.POST.get(k, "") for k in ("operacao_id", "nome", "usuario", "perfil")}
        dados["operacao_id"] = str(UUID(dados["operacao_id"]))
        if not re.fullmatch(r"lab-[a-z0-9]+(?:-[a-z0-9]+)*", dados["nome"]) or len(dados["nome"]) > 44:
            raise ValueError()
        if not re.fullmatch(r"[a-z][a-z0-9]{2,19}", dados["usuario"]) or dados["usuario"] in {"root", "labadmin", "debian"}:
            raise ValueError()
        if dados["perfil"] not in {"basico", "intermediario"}:
            raise ValueError()
        resposta = JsonResponse(criar_instancia(dados), status=201)
    except ValueError:
        resposta = JsonResponse({"erro": "Dados invalidos"}, status=400)
    except ErroAgente as erro:
        resposta = JsonResponse({"erro": str(erro)}, status=erro.status)
    resposta["Cache-Control"] = "no-store"
    return resposta
