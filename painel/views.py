from django.contrib.auth.decorators import user_passes_test

def administrador(usuario):
    return usuario.is_authenticated and usuario.is_superuser


import psutil
from django.shortcuts import render
from django.contrib.auth.decorators import login_required


@login_required
def inicio(request):
    cpu = psutil.cpu_percent(interval=0.5)
    memoria = psutil.virtual_memory()
    disco = psutil.disk_usage('/')

    contexto = {
        'cpu': cpu,
        'memoria': memoria.percent,
        'disco': disco.percent,
    }

    return render(request, 'painel/inicio.html', contexto)

from django.http import JsonResponse


@login_required
def dados_monitoramento(request):
    return JsonResponse({
        'cpu': psutil.cpu_percent(interval=0.1),
        'memoria': psutil.virtual_memory().percent,
        'disco': psutil.disk_usage('/').percent,
    })

import subprocess
from django.http import JsonResponse


@login_required
def status_servicos(request):
    servicos = {
        'Apache HTTP': 'apache2',
        'DNS': 'named',
        'DHCP': 'kea-dhcp4-server',
        'FTP': 'vsftpd',
        'SMTP': 'postfix',
        'IMAP': 'dovecot',
        'SSH': 'ssh',
    }

    resultado = {}

    for nome, servico in servicos.items():
        try:
            processo = subprocess.run(
                ['systemctl', 'is-active', servico],
                capture_output=True,
                text=True,
                timeout=3,
                check=False
            )

            resultado[nome] = (
                'Ativo'
                if processo.returncode == 0
                and processo.stdout.strip() == 'active'
                else 'Inativo'
            )

        except (subprocess.TimeoutExpired, OSError):
            resultado[nome] = 'Indisponível'

    return JsonResponse(resultado)


from django.contrib import messages
from django.http import FileResponse, Http404
from django.views.decorators.http import require_POST
from painel.services import ftp_service


@user_passes_test(administrador, login_url='/login/')
def pagina_ftp(request):
    try:
        arquivos = ftp_service.listar()
        erro = None
    except Exception:
        arquivos = []
        erro = "Não foi possível consultar o servidor FTP."

    return render(request, "painel/ftp.html", {
        "arquivos": arquivos,
        "erro": erro,
    })


@user_passes_test(administrador, login_url='/login/')
@require_POST
def upload_ftp(request):
    arquivo = request.FILES.get("arquivo")

    if not arquivo:
        messages.error(request, "Selecione um arquivo.")
    elif arquivo.size > 20 * 1024 * 1024:
        messages.error(request, "O limite é de 20 MB.")
    else:
        try:
            ftp_service.enviar(arquivo)
            messages.success(request, "Arquivo enviado com sucesso!")
        except Exception:
            messages.error(request, "Falha ao enviar arquivo pelo FTP.")

    return redirect("pagina_ftp")


@user_passes_test(administrador, login_url='/login/')
def download_ftp(request, nome):
    try:
        conteudo = ftp_service.baixar(nome)
        return FileResponse(
            conteudo,
            as_attachment=True,
            filename=nome,
        )
    except Exception:
        raise Http404("Arquivo não encontrado ou indisponível.")


from django.shortcuts import redirect


from painel.services.publicacao_service import publicar
from django.core.exceptions import PermissionDenied


@user_passes_test(administrador, login_url='/login/')
@require_POST
def publicar_ftp(request):
    if not request.user.is_superuser:
        raise PermissionDenied("Somente administradores podem publicar arquivos.")

    nome = request.POST.get("nome", "")

    try:
        resultado = publicar(nome)

        messages.success(
            request,
            "Publicado: "
            + resultado["nome"]
            + " | SHA-256: "
            + resultado["sha256"]
        )

    except (ValueError, FileExistsError) as erro:
        messages.error(request, str(erro))

    except Exception:
        messages.error(request, "Não foi possível publicar o arquivo.")

    return redirect("pagina_ftp")


from django.contrib.auth.decorators import user_passes_test
from painel.services import email_service



@user_passes_test(administrador, login_url="/login/")
def pagina_email(request):
    conta = request.GET.get("conta", "ALUNO").upper()
    pasta = request.GET.get("pasta", "INBOX")

    if conta not in ("ALUNO", "SUPORTE"):
        conta = "ALUNO"

    if pasta not in ("INBOX", "Sent"):
        pasta = "INBOX"

    try:
        mensagens_email = email_service.listar_mensagens(conta, pasta)
        erro = None
    except Exception:
        mensagens_email = []
        erro = "Não foi possível consultar as mensagens."

    return render(request, "painel/email.html", {
        "conta": conta,
        "pasta": pasta,
        "mensagens_email": mensagens_email,
        "erro": erro,
    })


@user_passes_test(administrador, login_url="/login/")
@require_POST
def enviar_email(request):
    conta = request.POST.get("conta", "")
    destino = request.POST.get("destino", "")
    assunto = request.POST.get("assunto", "").strip()
    corpo = request.POST.get("corpo", "").strip()

    if conta not in ("ALUNO", "SUPORTE"):
        messages.error(request, "Conta inválida.")
        return redirect("pagina_email")

    if not assunto or not corpo or len(assunto) > 200:
        messages.error(request, "Preencha o assunto e a mensagem.")
    elif len(corpo) > 10000:
        messages.error(request, "Mensagem muito longa.")
    else:
        try:
            email_service.enviar(conta, destino, assunto, corpo)
            messages.success(request, "Mensagem enviada com sucesso!")
        except Exception:
            messages.error(
                request,
                "Não foi possível concluir o envio. "
                "Verifique as caixas antes de tentar novamente."
            )

    return redirect("/email/?conta=" + conta)


@user_passes_test(administrador, login_url="/login/")
def pagina_ssh(request):
    resultados = {}
    erro = None

    if request.method == "POST":
        operacao = request.POST.get("operacao", "")

        permitidas = ("hostname", "sistema", "uptime", "usuario")

        if operacao not in permitidas:
            erro = "Operação não permitida."
        else:
            try:
                from painel.services.ssh_service import executar
                resultados[operacao] = executar(operacao)
            except Exception:
                erro = "Não foi possível executar a consulta SSH."

    return render(request, "painel/ssh.html", {
        "resultados": resultados,
        "erro": erro,
    })


@user_passes_test(administrador, login_url="/login/")
@require_POST
def gerenciar_hostname(request):
    acao = request.POST.get("acao", "")

    if acao not in ("alterar", "restaurar"):
        messages.error(request, "Operação inválida.")
        return redirect("pagina_ssh")

    try:
        from painel.services.ssh_service import alterar_hostname

        alterar_hostname(acao)

        if acao == "alterar":
            messages.success(request, "Hostname alterado para debian-n2!")
        else:
            messages.success(request, "Hostname restaurado para debian-servidor!")

    except Exception:
        messages.error(request, "Não foi possível modificar o hostname.")

    return redirect("pagina_ssh")


@user_passes_test(administrador, login_url="/login/")
def pagina_logs(request):
    from painel.services.log_service import consultar_logs

    servico = request.GET.get("servico", "ssh")
    permitidos = ("apache", "ssh", "ftp")

    if servico not in permitidos:
        servico = "ssh"

    try:
        registros = consultar_logs(servico)
        erro = None
    except Exception:
        registros = ""
        erro = "Não foi possível consultar os registros."

    return render(request, "painel/logs.html", {
        "servico": servico,
        "registros": registros,
        "erro": erro,
    })
from django.contrib.auth.decorators import user_passes_test
from django.shortcuts import render
from painel.services.dns_service import resumo_dns, listar_registros


@user_passes_test(lambda u: u.is_active and u.is_superuser)
def pagina_dns(request):
    try:
        dados = resumo_dns()
        registros = listar_registros()
        erro = None

    except Exception:
        dados = None
        registros = []
        erro = "Servico DNS indisponivel."

    try:
        resposta = executar_dns({
            "acao": "listar_backups"
        })

        backups = resposta.get("backups", [])
        erro_backups = None

    except RuntimeError:
        backups = []
        erro_backups = "Nao foi possivel listar os backups."

    try:
        resposta_ptr = executar_dns({
            "acao": "listar_backups_ptr"
        })

        backups_ptr = resposta_ptr.get("backups", [])
        erro_backups_ptr = None

    except RuntimeError:
        backups_ptr = []
        erro_backups_ptr = "Backups reversos indisponiveis."

    return render(request, "painel/dns.html", {
        "dns": dados,
        "registros": registros,
        "erro": erro,
        "backups": backups,
        "erro_backups": erro_backups,
        "backups_ptr": backups_ptr,
        "erro_backups_ptr": erro_backups_ptr
    })


from django.contrib import messages
from django.shortcuts import redirect
from django.views.decorators.http import require_POST
from painel.forms import RegistroDNSForm
from painel.services.dns_service import executar_dns


@user_passes_test(lambda u: u.is_active and u.is_superuser)
@require_POST
def cadastrar_dns(request):
    form = RegistroDNSForm(request.POST)

    if not form.is_valid():
        messages.error(
            request,
            "Dados do registro DNS invalidos."
        )
        return redirect("pagina_dns")

    try:
        executar_dns_auditado(request.user, {
            "acao": "cadastro_tipado",
            "tipo": form.cleaned_data["tipo"],
            "nome": form.cleaned_data["nome"],
            "valor": form.cleaned_data["valor"]
        })

        messages.success(
            request,
            "Registro DNS cadastrado com sucesso."
        )

    except RuntimeError as erro:
        messages.error(request, str(erro))

    return redirect("pagina_dns")


@user_passes_test(lambda u: u.is_active and u.is_superuser)
@require_POST
def editar_dns(request):
    form = RegistroDNSForm(request.POST)

    if not form.is_valid():
        messages.error(
            request,
            "Dados do registro DNS invalidos."
        )
        return redirect("pagina_dns")

    try:
        executar_dns_auditado(request.user, {
            "acao": "edicao_tipado",
            "tipo": form.cleaned_data["tipo"],
            "nome": form.cleaned_data["nome"],
            "valor": form.cleaned_data["valor"]
        })

        messages.success(
            request,
            "Registro DNS atualizado com sucesso."
        )

    except RuntimeError as erro:
        messages.error(request, str(erro))

    return redirect("pagina_dns")


from painel.forms import ExcluirDNSForm


@user_passes_test(lambda u: u.is_active and u.is_superuser)
@require_POST
def excluir_dns(request):
    form = ExcluirDNSForm(request.POST)

    if not form.is_valid():
        messages.error(
            request,
            "Registro invalido ou protegido."
        )
        return redirect("pagina_dns")

    try:
        executar_dns_auditado(request.user, {
            "acao": "exclusao_tipado",
            "tipo": form.cleaned_data["tipo"],
            "nome": form.cleaned_data["nome"]
        })

        messages.success(
            request,
            "Registro DNS excluido com sucesso."
        )

    except RuntimeError as erro:
        messages.error(request, str(erro))

    return redirect("pagina_dns")


from painel.forms import RestaurarDNSForm


@user_passes_test(lambda u: u.is_active and u.is_superuser)
@require_POST
def restaurar_dns(request):
    form = RestaurarDNSForm(request.POST)

    if not form.is_valid():
        messages.error(
            request,
            "Backup invalido."
        )
        return redirect("pagina_dns")

    try:
        executar_dns_auditado(request.user, {
            "acao": (
                "restauracao_ptr"
                if form.cleaned_data["zona"] == "reversa"
                else "restauracao"
            ),
            "backup": form.cleaned_data["backup"]
        })

        messages.success(
            request,
            "Backup DNS restaurado com sucesso."
        )

    except RuntimeError as erro:
        messages.error(request, str(erro))

    return redirect("pagina_dns")


from painel.services.dns_service import executar_dns_auditado


from painel.models import AuditoriaDNS
from django.core.paginator import Paginator


@user_passes_test(lambda u: u.is_active and u.is_superuser)
def auditoria_dns(request):
    registros = AuditoriaDNS.objects.order_by(
        "-data", "-id"
    )

    usuario = request.GET.get("usuario", "").strip()
    acao = request.GET.get("acao", "").strip()
    resultado = request.GET.get("resultado", "").strip()
    recurso = request.GET.get("recurso", "").strip()

    if usuario:
        registros = registros.filter(
            nome_usuario__icontains=usuario
        )

    if acao:
        registros = registros.filter(acao=acao)

    if resultado:
        registros = registros.filter(resultado=resultado)

    if recurso:
        registros = registros.filter(
            recurso__icontains=recurso
        )

    paginator = Paginator(registros, 20)

    pagina = paginator.get_page(
        request.GET.get("page")
    )

    return render(
        request,
        "painel/auditoria_dns.html",
        {
            "pagina": pagina,
            "usuario": usuario,
            "acao": acao,
            "resultado": resultado,
            "recurso": recurso
        }
    )


from django.http import JsonResponse
from django.views.decorators.http import require_GET
from painel.services.dns_service import monitoramento_dns


@user_passes_test(lambda u: u.is_active and u.is_superuser)
@require_GET
def api_monitoramento_dns(request):
    resposta = JsonResponse(monitoramento_dns())
    resposta["Cache-Control"] = "no-store"
    return resposta


@user_passes_test(lambda u: u.is_active and u.is_superuser)
@require_POST
def controlar_dns(request):
    acao = request.POST.get("acao", "")

    if acao not in ("iniciar", "parar", "reiniciar"):
        messages.error(request, "Operacao invalida.")
        return redirect("pagina_dns")

    if request.POST.get("confirmacao") != "sim":
        messages.error(request, "Confirme a operacao.")
        return redirect("pagina_dns")

    try:
        resposta = executar_dns_auditado(
            request.user,
            {"acao": acao}
        )

        messages.success(
            request,
            "Operacao concluida. Estado: "
            + resposta["estado"]
        )

    except RuntimeError as erro:
        messages.error(request, str(erro))

    return redirect("pagina_dns")


@user_passes_test(lambda u: u.is_active and u.is_superuser)
@require_GET
def logs_dns(request):
    busca = request.GET.get("busca", "").strip()[:200]
    categoria = request.GET.get("categoria", "")
    erro = None
    registros = []

    try:
        resposta = executar_dns({"acao": "listar_logs"})

        for linha in reversed(resposta["logs"]):
            texto = linha.lower()

            if any(p in texto for p in (
                "error", "failed", "failure", "fatal"
            )):
                tipo = "erro"

            elif any(p in texto for p in (
                "warning", "unreachable", "denied",
                "timeout"
            )):
                tipo = "aviso"

            else:
                tipo = "informacao"

            if busca and busca.lower() not in texto:
                continue

            if categoria and categoria != tipo:
                continue

            registros.append({
                "mensagem": linha,
                "tipo": tipo
            })

    except RuntimeError:
        erro = "Nao foi possivel consultar os logs."

    pagina = Paginator(registros, 20).get_page(
        request.GET.get("page")
    )

    return render(request, "painel/logs_dns.html", {
        "pagina": pagina,
        "busca": busca,
        "categoria": categoria,
        "erro": erro
    })
