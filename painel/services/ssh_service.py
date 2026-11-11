import paramiko
from pathlib import Path


BASE = Path(__file__).resolve().parents[2]


def configuracao():
    dados = {}

    for linha in (BASE / ".env.ssh").read_text().splitlines():
        if "=" in linha and not linha.startswith("#"):
            chave, valor = linha.split("=", 1)
            dados[chave.strip()] = valor.strip()

    return dados


def executar(operacao):
    comandos = {
        "hostname": ["hostname"],
        "sistema": ["cat", "/etc/os-release"],
        "uptime": ["uptime", "-p"],
        "usuario": ["whoami"],
    }

    if operacao not in comandos:
        raise ValueError("Operação não permitida.")

    cfg = configuracao()

    cliente = paramiko.SSHClient()
    cliente.load_host_keys(str(BASE / "ssh_known_hosts"))
    cliente.set_missing_host_key_policy(paramiko.RejectPolicy())

    try:
        cliente.connect(
            hostname=cfg["SSH_HOST"],
            port=int(cfg["SSH_PORT"]),
            username=cfg["SSH_USER"],
            password=cfg["SSH_PASSWORD"],
            timeout=10,
            auth_timeout=10,
            look_for_keys=False,
            allow_agent=False,
        )

        comando = " ".join(comandos[operacao])

        _, stdout, stderr = cliente.exec_command(
            comando,
            timeout=10,
        )

        saida = stdout.read().decode(errors="replace")
        erro = stderr.read().decode(errors="replace")
        codigo = stdout.channel.recv_exit_status()

        if codigo != 0:
            raise RuntimeError(erro or "Falha na execução.")

        return saida.strip()

    finally:
        cliente.close()


def alterar_hostname(acao):
    """Altera ou restaura o hostname usando um script autorizado."""
    comandos = {
        "alterar": "sudo -n /usr/local/sbin/console-n2-hostname definir debian-n2",
        "restaurar": "sudo -n /usr/local/sbin/console-n2-hostname restaurar",
    }

    if acao not in comandos:
        raise ValueError("Operação não autorizada.")

    cfg = configuracao()

    cliente = paramiko.SSHClient()
    cliente.load_host_keys(str(BASE / "ssh_known_hosts"))
    cliente.set_missing_host_key_policy(paramiko.RejectPolicy())

    try:
        cliente.connect(
            hostname=cfg["SSH_HOST"],
            port=int(cfg["SSH_PORT"]),
            username=cfg["SSH_USER"],
            password=cfg["SSH_PASSWORD"],
            timeout=10,
            auth_timeout=10,
            look_for_keys=False,
            allow_agent=False,
        )

        _, stdout, stderr = cliente.exec_command(
            comandos[acao],
            timeout=15,
        )

        saida = stdout.read().decode(errors="replace")
        erro = stderr.read().decode(errors="replace")
        codigo = stdout.channel.recv_exit_status()

        if codigo != 0:
            raise RuntimeError(erro or "Falha ao alterar hostname.")

        return saida.strip() or "Operação concluída."

    finally:
        cliente.close()
