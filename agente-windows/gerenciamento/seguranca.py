def verificar_seguranca(dados, porta, regra):
    if type(porta) is not int or not 1024 <= porta <= 65535:
        raise ValueError("Porta invalida")

    if not isinstance(regra, str) or not regra.startswith("rdp-"):
        raise ValueError("Regra RDP invalida")

    requisitos = {
        "nic1": "nat",
        "nic2": "intnet",
        "intnet2": "lab",
        "cableconnected1": "on",
        "cableconnected2": "off",
        "localhostReachable": "0",
        "clipboard": "disabled",
        "clipboard_file_transfers": "off",
        "draganddrop": "disabled",
        "Forwarding(0)": f"{regra},tcp,127.0.0.1,{porta},,3389"
    }

    problemas = []

    for chave, esperado in requisitos.items():
        atual = dados.get(chave)

        if atual != esperado:
            problemas.append(
                f"{chave}: esperado {esperado}, encontrado {atual}"
            )

    for chave in dados:
        if chave.startswith("Forwarding(") and chave != "Forwarding(0)":
            problemas.append("Redirecionamento adicional nao autorizado")

    for numero in range(3, 9):
        if dados.get(f"nic{numero}") != "none":
            problemas.append(f"Adaptador {numero} nao autorizado")

    return {
        "seguro": not problemas,
        "problemas": problemas
    }


def verificar_seguranca_piloto(dados):
    return verificar_seguranca(dados, 13389, "rdp-piloto")
