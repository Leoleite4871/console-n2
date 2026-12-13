import uuid
from django.db import models
from django.conf import settings


class AuditoriaDNS(models.Model):
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    nome_usuario = models.CharField(max_length=150)
    perfil = models.CharField(max_length=50)
    acao = models.CharField(max_length=30)
    recurso = models.CharField(max_length=255)
    resultado = models.CharField(max_length=30)
    detalhes = models.TextField(blank=True)

    correlacao = models.UUIDField(
        default=uuid.uuid4,
        db_index=True,
        editable=False
    )

    data = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-data"]

    def __str__(self):
        return f"{self.nome_usuario} - {self.acao} - {self.resultado}"


class AuditoriaDHCP(models.Model):
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    nome_usuario = models.CharField(max_length=150)
    perfil = models.CharField(max_length=50)
    acao = models.CharField(max_length=50)
    recurso = models.CharField(max_length=255)
    resultado = models.CharField(max_length=30)
    detalhes = models.TextField(blank=True)

    correlacao = models.UUIDField(
        default=uuid.uuid4,
        db_index=True,
        editable=False
    )

    data = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-data"]

    def __str__(self):
        return (
            f"{self.nome_usuario} - "
            f"{self.acao} - {self.resultado}"
        )


class AuditoriaWAF(models.Model):
    usuario = models.CharField(max_length=150)
    modo = models.CharField(max_length=20)
    resultado = models.CharField(max_length=30)
    data = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["-data"]
