import json, subprocess
from django.contrib.auth.decorators import user_passes_test
from django.views.decorators.http import require_GET, require_POST
from django.views.decorators.csrf import csrf_protect
from django.shortcuts import render, redirect
from django.contrib import messages
from django.http import HttpResponseBadRequest
from painel.models import AuditoriaWAF

def admin(u): return u.is_authenticated and u.is_superuser

def consultar(*args):
    r=subprocess.run(['/usr/bin/sudo','-n','/usr/local/sbin/console-n2-waf',*args],capture_output=True,text=True,timeout=30,check=True)
    return json.loads(r.stdout)

@user_passes_test(admin,login_url='/login/')
@require_GET
def pagina_waf(request):
    try: estado=consultar('estado')
    except (OSError,ValueError,subprocess.SubprocessError): estado=None
    return render(request,'painel/waf.html',{'estado':estado,'auditoria':AuditoriaWAF.objects.all()[:30]})

@user_passes_test(admin,login_url='/login/')
@require_POST
@csrf_protect
def modo_waf(request):
    modo=request.POST.get('modo')
    if modo not in ('On','DetectionOnly') or request.POST.get('confirmacao')!='sim': return HttpResponseBadRequest('Operacao invalida')
    evento=AuditoriaWAF.objects.create(usuario=request.user.get_username(),modo=modo,resultado='iniciado')
    try:
        consultar('modo',modo)
        evento.resultado='sucesso'
        messages.success(request,'Configuracao aplicada.')
    except (OSError,ValueError,subprocess.SubprocessError):
        evento.resultado='nao confirmado'
        messages.error(request,'Operacao nao confirmada. Verifique o estado.')
    evento.save(update_fields=['resultado'])
    return redirect('pagina_waf')
