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
