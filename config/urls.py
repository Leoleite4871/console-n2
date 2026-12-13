from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views
from painel.views import inicio, dados_monitoramento, status_servicos

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', inicio, name='inicio'),
    path(
        'login/',
        auth_views.LoginView.as_view(
            template_name='registration/login.html'
        ),
        name='login'
    ),
    path(
        'logout/',
        auth_views.LogoutView.as_view(),
        name='logout'
    ),
	path('api/monitoramento/', dados_monitoramento, name='dados_monitoramento'),
	path('api/servicos/', status_servicos, name='status_servicos'),
]

from painel.views import pagina_ftp, upload_ftp, download_ftp

urlpatterns += [
    path("ftp/", pagina_ftp, name="pagina_ftp"),
    path("ftp/upload/", upload_ftp, name="upload_ftp"),
    path("ftp/download/<str:nome>/", download_ftp, name="download_ftp"),
]

from painel.views import publicar_ftp

urlpatterns += [
    path("ftp/publicar/", publicar_ftp, name="publicar_ftp"),
]

from painel.views import pagina_email, enviar_email

urlpatterns += [
    path("email/", pagina_email, name="pagina_email"),
    path("email/enviar/", enviar_email, name="enviar_email"),
]

from painel.views import pagina_ssh

urlpatterns += [
    path("ssh/", pagina_ssh, name="pagina_ssh"),
]

from painel.views import gerenciar_hostname

urlpatterns += [
    path("ssh/hostname/", gerenciar_hostname, name="gerenciar_hostname"),
]

from painel.views import pagina_logs

urlpatterns += [
    path("logs/", pagina_logs, name="pagina_logs"),
]
from painel.views import pagina_dns

urlpatterns += [
    path("dns/", pagina_dns, name="pagina_dns"),
]


from painel.views import cadastrar_dns

urlpatterns += [
    path("dns/cadastrar/", cadastrar_dns, name="cadastrar_dns"),
]


from painel.views import editar_dns

urlpatterns += [
    path("dns/editar/", editar_dns, name="editar_dns"),
]


from painel.views import excluir_dns

urlpatterns += [
    path("dns/excluir/", excluir_dns, name="excluir_dns"),
]


from painel.views import restaurar_dns

urlpatterns += [
    path("dns/restaurar/", restaurar_dns, name="restaurar_dns"),
]


from painel.views import auditoria_dns

urlpatterns += [
    path(
        "dns/auditoria/",
        auditoria_dns,
        name="auditoria_dns"
    ),
]


from painel.views import api_monitoramento_dns

urlpatterns += [
    path(
        "dns/monitoramento/",
        api_monitoramento_dns,
        name="api_monitoramento_dns"
    ),
]


from painel.views import controlar_dns

urlpatterns += [
    path(
        "dns/controle/",
        controlar_dns,
        name="controlar_dns"
    ),
]


from painel.views import logs_dns

urlpatterns += [
    path("dns/logs/", logs_dns, name="logs_dns"),
]


from painel.views_dhcp import (
    pagina_dhcp,
    cadastrar_dhcp,
    editar_dhcp,
    excluir_dhcp,
    restaurar_dhcp
)

urlpatterns += [
    path("dhcp/", pagina_dhcp, name="pagina_dhcp"),
    path("dhcp/cadastrar/", cadastrar_dhcp, name="cadastrar_dhcp"),
    path("dhcp/editar/", editar_dhcp, name="editar_dhcp"),
    path("dhcp/excluir/", excluir_dhcp, name="excluir_dhcp"),
    path("dhcp/restaurar/", restaurar_dhcp, name="restaurar_dhcp"),
]


from painel.views_dhcp import auditoria_dhcp, logs_dhcp

urlpatterns += [
    path("dhcp/auditoria/", auditoria_dhcp, name="auditoria_dhcp"),
    path("dhcp/logs/", logs_dhcp, name="logs_dhcp"),
]


from painel.views_dhcp import monitoramento_dhcp_json

urlpatterns += [
    path(
        "dhcp/monitoramento/",
        monitoramento_dhcp_json,
        name="monitoramento_dhcp"
    ),
]


from painel.views_dhcp import controlar_dhcp

urlpatterns += [
    path(
        "dhcp/controle/",
        controlar_dhcp,
        name="controlar_dhcp"
    ),
]


from painel.views_laboratorio import (
    laboratorio,
    laboratorio_monitoramento
)

urlpatterns += [
    path("laboratorio/", laboratorio, name="laboratorio"),
    path(
        "laboratorio/monitoramento/",
        laboratorio_monitoramento,
        name="laboratorio_monitoramento"
    ),
]


from painel.views_laboratorio import (
    laboratorio_instancias,
    laboratorio_capacidade,
    laboratorio_operacao
)

urlpatterns += [
    path(
        "laboratorio/instancias/",
        laboratorio_instancias,
        name="laboratorio_instancias"
    ),
    path(
        "laboratorio/capacidade/",
        laboratorio_capacidade,
        name="laboratorio_capacidade"
    ),
    path(
        "laboratorio/instancias/<uuid:identificador>/<str:operacao>/",
        laboratorio_operacao,
        name="laboratorio_operacao"
    ),
]

from painel.views_laboratorio import laboratorio_criar
urlpatterns += [path("laboratorio/criar/", laboratorio_criar, name="laboratorio_criar")]

from painel.views_waf import pagina_waf, modo_waf
urlpatterns += [path("waf/", pagina_waf, name="pagina_waf"), path("waf/modo/", modo_waf, name="modo_waf")]
