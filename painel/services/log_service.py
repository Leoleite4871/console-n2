import subprocess

SERVICOS = {
    "apache": "apache2",
    "ssh": "ssh",
    "ftp": "vsftpd",
}


def consultar_logs(servico):
    if servico not in SERVICOS:
        raise ValueError("Serviço não permitido.")

    resultado = subprocess.run(
        [
            "journalctl",
            "--unit", SERVICOS[servico],
            "--lines", "30",
            "--no-pager",
            "--output", "short-iso",
        ],
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )

    if resultado.returncode != 0:
        raise RuntimeError(
            resultado.stderr.strip() or "Falha ao consultar logs."
        )

    return resultado.stdout.strip() or "Nenhum registro encontrado."
