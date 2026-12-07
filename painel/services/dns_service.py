import subprocess


DNS_SERVER = "192.168.100.10"
DNS_ZONE = "empresa.test"


def status_dns():
    resultado = subprocess.run(
        ["systemctl", "is-active", "named"],
        capture_output=True,
        text=True,
        timeout=5
    )

    return resultado.stdout.strip()


def consultar_dns(nome, tipo="A"):
    resultado = subprocess.run(
        [
            "dig",
            "@" + DNS_SERVER,
            nome,
            tipo,
            "+short",
            "+time=2",
            "+tries=1"
        ],
        capture_output=True,
        text=True,
        timeout=5
    )

    if resultado.returncode != 0:
        raise RuntimeError("Falha na consulta DNS")

    return resultado.stdout.strip()


def resumo_dns():
    return {
        "status": status_dns(),
        "servidor": DNS_SERVER,
        "zona": DNS_ZONE,
        "porta": 53,
        "site": consultar_dns("site.empresa.test"),
        "mail": consultar_dns("mail.empresa.test"),
        "console": consultar_dns("console.empresa.test"),
        "mx": consultar_dns(DNS_ZONE, "MX"),
    }

def listar_registros():
    registros = []

    zonas = [
        ("/etc/bind/db.empresa.test", False),
        ("/etc/bind/db.192.168.100", True)
    ]

    for caminho, reversa in zonas:
        with open(caminho, "r") as arquivo:
            for linha in arquivo:
                partes = linha.split(";")[0].strip().split()

                if len(partes) < 4:
                    continue

                if partes[1] != "IN":
                    continue

                nome = partes[0]
                tipo = partes[2]
                valor = " ".join(partes[3:])

                if reversa:
                    if tipo != "PTR" or not nome.isdigit():
                        continue

                    nome = "192.168.100." + nome

                elif tipo not in (
                    "A", "AAAA", "CNAME", "MX", "NS", "TXT"
                ):
                    continue

                registros.append({
                    "nome": nome,
                    "tipo": tipo,
                    "valor": valor
                })

    return registros


def executar_dns(dados):
    import json

    try:
        resultado = subprocess.run(
            [
                "/usr/bin/sudo",
                "-n",
                "/usr/local/sbin/console-n2-dns"
            ],
            input=json.dumps(dados),
            capture_output=True,
            text=True,
            timeout=60
        )

        resposta = json.loads(resultado.stdout)

        if resultado.returncode != 0:
            raise RuntimeError(
                resposta.get("erro", "Falha na operacao DNS.")
            )

        if resposta.get("sucesso") is not True:
            raise RuntimeError("Operacao DNS nao confirmada.")

        return resposta

    except subprocess.TimeoutExpired:
        raise RuntimeError(
            "Tempo limite excedido. Verifique o DNS."
        )

    except json.JSONDecodeError:
        raise RuntimeError(
            "Resposta invalida do executor DNS."
        )


def executar_dns_auditado(usuario, dados):
    import uuid
    from painel.services.auditoria_service import (
        registrar_auditoria_dns
    )

    correlacao = uuid.uuid4()
    dados = dados.copy()

    dados["correlacao"] = str(correlacao)

    if dados.get("tipo") == "PTR":
        dados["acao"] = dados["acao"].replace(
            "_tipado", "_ptr"
        )
        dados.pop("tipo")

    acao = dados["acao"].removesuffix(
        "_tipado"
    ).removesuffix("_ptr")
    recurso = dados.get("nome", dados.get("backup", ""))

    if "tipo" in dados:
        recurso += "/" + dados["tipo"]
    elif dados["acao"] == "restauracao_ptr":
        recurso = "PTR/" + recurso
    elif dados["acao"].endswith("_ptr"):
        recurso += "/PTR"



    if acao in ("iniciar", "parar", "reiniciar"):
        recurso = "named"

    registrar_auditoria_dns(
        usuario, acao, recurso,
        "iniciada", correlacao
    )

    try:
        resposta = executar_dns(dados)

    except RuntimeError:
        registrar_auditoria_dns(
            usuario, acao, recurso,
            "nao_confirmada", correlacao,
            "Operacao sem confirmacao de sucesso."
        )
        raise

    registrar_auditoria_dns(
        usuario, acao, recurso,
        "sucesso", correlacao
    )

    return resposta


def monitoramento_dns():
    from datetime import datetime
    import re

    dados = {
        "estado": "indisponivel",
        "subestado": "-",
        "pid": "-",
        "ativacao": "-",
        "tcp": "indisponivel",
        "udp": "indisponivel",
        "latencia": None,
        "serial": "-",
        "consulta": "indisponivel",
        "coleta": datetime.now().astimezone().isoformat(
            timespec="seconds"
        )
    }

    def executar(comando):
        try:
            resultado = subprocess.run(
                comando,
                capture_output=True,
                text=True,
                timeout=5
            )
            if resultado.returncode == 0:
                return resultado.stdout
        except (OSError, subprocess.TimeoutExpired):
            pass
        return None

    estado = executar([
        "systemctl", "show", "named",
        "--property=ActiveState,SubState,MainPID,ActiveEnterTimestamp"
    ])

    if estado is not None:
        propriedades = dict(
            linha.split("=", 1)
            for linha in estado.splitlines()
            if "=" in linha
        )

        dados["estado"] = propriedades.get("ActiveState", "-")
        dados["subestado"] = propriedades.get("SubState", "-")
        dados["pid"] = propriedades.get("MainPID", "-")
        dados["ativacao"] = propriedades.get(
            "ActiveEnterTimestamp", "-"
        )

    portas = executar(["ss", "-H", "-lntu"])

    if portas is not None:
        for protocolo in ("tcp", "udp"):
            encontrado = any(
                linha.split()[0] == protocolo
                and DNS_SERVER + ":53" in linha.split()
                for linha in portas.splitlines()
                if linha.strip()
            )

            dados[protocolo] = (
                "aberta" if encontrado else "fechada"
            )

    consulta = executar([
        "dig", "@" + DNS_SERVER,
        DNS_ZONE, "SOA",
        "+noall", "+comments", "+answer",
        "+stats", "+time=2", "+tries=1"
    ])

    if consulta is not None:
        status = re.search(r"status:\s*(\w+)", consulta)
        tempo = re.search(r"Query time:\s*(\d+)", consulta)

        if status:
            dados["consulta"] = status.group(1)

        if tempo:
            dados["latencia"] = int(tempo.group(1))

        for linha in consulta.splitlines():
            partes = linha.split()

            if len(partes) >= 11 and partes[3] == "SOA":
                dados["serial"] = partes[6]
                break

    return dados
