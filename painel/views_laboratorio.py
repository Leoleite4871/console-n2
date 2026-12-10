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
