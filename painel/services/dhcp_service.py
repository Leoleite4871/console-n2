import json
import subprocess
import uuid


EXECUTOR = "/usr/local/sbin/console-n2-dhcp"


def executar_dhcp(dados, correlacao=None):
    solicitacao = dict(dados)

    correlacao = str(correlacao or uuid.uuid4())

    solicitacao["correlacao"] = correlacao

    try:
        processo = subprocess.run(
            ["sudo", "-n", EXECUTOR],
            input=json.dumps(solicitacao),
            capture_output=True,
            text=True,
            timeout=90
        )

        resposta = json.loads(processo.stdout)

    except (
        subprocess.TimeoutExpired,
        json.JSONDecodeError,
        OSError
    ) as erro:
        raise RuntimeError(
            "Comunicacao com o DHCP nao confirmada."
        ) from erro

    if resposta.get("correlacao") != correlacao:
        raise RuntimeError(
            "Correlacao da resposta invalida."
        )

    if processo.returncode != 0 or not resposta.get("sucesso"):
        raise RuntimeError(
            "Operacao DHCP recusada ou nao confirmada."
        )

    return resposta["resultado"]


def consultar_estado_dhcp():
    return executar_dhcp({"acao": "estado"})


def consultar_configuracao_dhcp():
    return executar_dhcp({"acao": "configuracao"})


def listar_reservas_dhcp():
    return executar_dhcp({"acao": "listar_reservas"})


def listar_concessoes_dhcp():
    return executar_dhcp({"acao": "listar_concessoes"})


def listar_backups_dhcp():
    return executar_dhcp({"acao": "listar_backups"})


def listar_logs_dhcp():
    return executar_dhcp({"acao": "listar_logs"})


def validar_configuracao_dhcp():
    return executar_dhcp({"acao": "validar_configuracao"})


def resumo_dhcp():
    return {
        "estado": consultar_estado_dhcp(),
        "configuracao": consultar_configuracao_dhcp(),
        "reservas": listar_reservas_dhcp(),
        "concessoes": listar_concessoes_dhcp(),
        "validacao": validar_configuracao_dhcp()
    }


def monitoramento_dhcp():
    from datetime import datetime, timezone

    estado = consultar_estado_dhcp()

    concessoes = None
    reservas = None

    if estado == "active":
        concessoes = listar_concessoes_dhcp()
        reservas = listar_reservas_dhcp()

    return {
        "estado": estado,
        "concessoes_ativas": (
            sum(1 for item in concessoes
                if item["estado"] == "ativa")
            if concessoes is not None else None
        ),
        "total_reservas": (
            len(reservas)
            if reservas is not None else None
        ),
        "data": datetime.now(timezone.utc).isoformat(),
        "fonte": "Kea DHCPv4"
    }
