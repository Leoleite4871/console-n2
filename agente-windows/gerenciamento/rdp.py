import socket


def verificar_rdp(porta):
    if type(porta) is not int or not 1024 <= porta <= 65535:
        raise ValueError("Porta RDP invalida")

    pacote = bytes.fromhex(
        "030000130ee000000000000100080003000000"
    )

    def receber(conexao, quantidade):
        dados = b""
        while len(dados) < quantidade:
            parte = conexao.recv(quantidade - len(dados))
            if not parte:
                raise ConnectionError("Conexao encerrada")
            dados += parte
        return dados

    try:
        with socket.create_connection(
            ("127.0.0.1", porta), timeout=5
        ) as conexao:
            conexao.settimeout(5)
            conexao.sendall(pacote)

            cabecalho = receber(conexao, 4)
            tamanho = int.from_bytes(cabecalho[2:4], "big")

            if cabecalho[:2] != b"\x03\x00" or tamanho != 19:
                return False

            resposta = cabecalho + receber(conexao, tamanho - 4)

            return (
                resposta[4] == 14
                and resposta[5] == 0xd0
                and resposta[11] == 2
                and resposta[13:15] == b"\x08\x00"
                and int.from_bytes(resposta[15:19], "little") in {1, 2}
            )

    except OSError:
        return False


def verificar_rdp_piloto():
    return verificar_rdp(13389)
