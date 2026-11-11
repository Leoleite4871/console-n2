import imaplib
import smtplib
from contextlib import contextmanager
from email import policy
from email.message import EmailMessage
from email.parser import BytesParser
from pathlib import Path


def configuracao():
    arquivo = Path(__file__).resolve().parents[2] / ".env.email"
    dados = {}

    for linha in arquivo.read_text().splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#"):
            continue
        chave, separador, valor = linha.partition("=")
        if separador:
            dados[chave.strip()] = valor.strip()

    return dados


def conta(nome):
    if nome not in ("ALUNO", "SUPORTE"):
        raise ValueError("Conta inválida.")

    cfg = configuracao()

    return {
        "email": cfg[f"EMAIL_{nome}"],
        "usuario": cfg[f"IMAP_USER_{nome}"],
        "senha": cfg[f"IMAP_PASSWORD_{nome}"],
    }


@contextmanager
def conectar_imap(nome):
    cfg = configuracao()
    usuario = conta(nome)

    conexao = imaplib.IMAP4(
        cfg["IMAP_HOST"],
        int(cfg["IMAP_PORT"]),
        timeout=10,
    )

    try:
        conexao.login(usuario["usuario"], usuario["senha"])
        yield conexao
    finally:
        try:
            conexao.logout()
        except (imaplib.IMAP4.error, OSError):
            pass


def enviar(remetente, destinatario, assunto, texto):
    cfg = configuracao()
    origem = conta(remetente)

    destinos = {
        conta("ALUNO")["email"],
        conta("SUPORTE")["email"],
    }

    if destinatario not in destinos:
        raise ValueError("Destinatário não permitido.")

    mensagem = EmailMessage()
    mensagem["From"] = origem["email"]
    mensagem["To"] = destinatario
    mensagem["Subject"] = assunto
    mensagem.set_content(texto)

    with smtplib.SMTP(
        cfg["SMTP_HOST"],
        int(cfg["SMTP_PORT"]),
        timeout=10,
    ) as smtp:
        smtp.send_message(mensagem)

    # Guarda uma cópia na pasta Sent da conta remetente.
    with conectar_imap(remetente) as imap:
        tipo, _ = imap.append(
            "Sent",
            None,
            None,
            mensagem.as_bytes(policy=policy.SMTP),
        )
        if tipo != "OK":
            raise RuntimeError("Enviado, mas não salvo em Sent.")

    return True


def listar_mensagens(nome, pasta="INBOX"):
    if pasta not in ("INBOX", "Sent"):
        raise ValueError("Pasta inválida.")

    mensagens = []

    with conectar_imap(nome) as imap:
        tipo, _ = imap.select(f'"{pasta}"', readonly=True)

        if tipo != "OK":
            raise RuntimeError("Não foi possível abrir a pasta.")

        tipo, dados = imap.uid("search", None, "ALL")

        if tipo != "OK":
            raise RuntimeError("Falha na busca de mensagens.")

        identificadores = dados[0].split()[-30:]

        for uid in reversed(identificadores):
            tipo, resultado = imap.uid(
                "fetch",
                uid,
                "(BODY.PEEK[])",
            )

            if tipo != "OK":
                continue

            partes = [
                item[1]
                for item in resultado
                if isinstance(item, tuple)
            ]

            if not partes:
                continue

            mensagem = BytesParser(
                policy=policy.default
            ).parsebytes(partes[0])

            corpo = mensagem.get_body(
                preferencelist=("plain",)
            )

            mensagens.append({
                "uid": uid.decode(),
                "assunto": str(mensagem["subject"] or "(Sem assunto)"),
                "remetente": str(mensagem["from"] or ""),
                "destinatario": str(mensagem["to"] or ""),
                "data": str(mensagem["date"] or ""),
                "corpo": corpo.get_content() if corpo else "",
            })

    return mensagens
