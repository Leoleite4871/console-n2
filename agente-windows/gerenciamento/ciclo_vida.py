from gerenciamento.banco import conectar
from gerenciamento.instancias import agora
from gerenciamento.validacao import validar_uuid, validar_maquina
from gerenciamento.virtualbox import _informacoes



def sincronizar_estado(identificador, proprietario):
    from gerenciamento.rdp import verificar_rdp
    from gerenciamento.seguranca import verificar_seguranca

    identificador = validar_uuid(identificador)

    with conectar() as conexao:
        conexao.execute("BEGIN IMMEDIATE")

        registro = conexao.execute("""
            SELECT * FROM instancias
            WHERE id = ? AND proprietario = ?
        """, (identificador, proprietario)).fetchone()

        if registro is None:
            raise ValueError("Instancia indisponivel")

        anterior = registro["estado"]

        if anterior not in {
            "desligada", "iniciando", "disponivel"
        }:
            raise ValueError("Estado nao permite sincronizacao")

        if not registro["vbox_uuid"]:
            raise ValueError("Instancia nao provisionada")

        uuid = validar_maquina(registro["vbox_uuid"])
        dados = _informacoes(uuid)

        if dados.get("name") != registro["nome"]:
            raise ValueError("Identidade da maquina divergente")

        real = dados.get("VMState")
        erro = None
        rdp = False
        seguro = False

        if real == "running":
            novo = "iniciando"

            if not registro["preparada"] or not registro["porta_rdp"]:
                erro = "Instancia ainda nao preparada"

            else:
                seguranca = verificar_seguranca(dados, registro["porta_rdp"], "rdp-" + registro["nome"][4:])
                seguro = seguranca["seguro"]

                if not seguro:
                    erro = "; ".join(seguranca["problemas"])

                else:
                    rdp = verificar_rdp(registro["porta_rdp"])

                    if rdp:
                        novo = "disponivel"
                    else:
                        erro = "Aguardando resposta RDP"

        elif real == "poweroff":
            novo = "desligada"

        else:
            novo = "iniciando"
            erro = f"Estado VirtualBox nao tratado: {real}"

        if anterior != novo or registro["erro"] != erro:
            data = agora()

            conexao.execute("""
                UPDATE instancias
                SET estado = ?, atualizado_em = ?,
                    erro = ?, ip = NULL
                WHERE id = ? AND proprietario = ?
            """, (
                novo, data, erro,
                identificador, proprietario
            ))

            resultado = f"{anterior} -> {novo}"

            if erro:
                resultado += f": {erro}"

            conexao.execute("""
                INSERT INTO auditoria (
                    instancia_id, operacao,
                    responsavel, resultado, data
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                identificador, "sincronizar",
                proprietario, resultado, data
            ))

        return {
            "id": identificador,
            "nome": registro["nome"],
            "estado_anterior": anterior,
            "estado_atual": novo,
            "estado_virtualbox": real,
            "seguranca_validada": seguro,
            "rdp_disponivel": rdp,
            "alterado": anterior != novo,
            "erro": erro
        }


def iniciar_instancia(identificador, proprietario):
    from gerenciamento.capacidade import exigir_capacidade
    from gerenciamento.virtualbox import _executar

    identificador = validar_uuid(identificador)

    with conectar() as conexao:
        conexao.execute("BEGIN IMMEDIATE")

        registro = conexao.execute("""
            SELECT * FROM instancias
            WHERE id = ? AND proprietario = ?
        """, (identificador, proprietario)).fetchone()

        if registro is None:
            raise ValueError("Instancia indisponivel")

        if registro["estado"] != "desligada":
            raise ValueError("Instancia nao esta desligada")

        if not registro["vbox_uuid"]:
            raise ValueError("Instancia nao provisionada")

        uuid = validar_maquina(registro["vbox_uuid"])
        dados = _informacoes(uuid)

        if dados.get("name") != registro["nome"]:
            raise ValueError("Identidade da maquina divergente")

        if dados.get("VMState") != "poweroff":
            raise ValueError("Maquina nao esta desligada")

        from gerenciamento.seguranca import verificar_seguranca

        if not registro["preparada"] or not registro["porta_rdp"]:
            raise ValueError("Instancia ainda nao preparada")

        seguranca = verificar_seguranca(dados, registro["porta_rdp"], "rdp-" + registro["nome"][4:])

        if dados.get("localhostReachable") == "1":
            simulado = dict(dados)
            simulado["localhostReachable"] = "0"

            if verificar_seguranca(simulado, registro["porta_rdp"], "rdp-" + registro["nome"][4:])["seguro"]:
                _executar([
                    "modifyvm", uuid,
                    "--nat-localhostreachable1=off"
                ], timeout=30)

                dados = _informacoes(uuid)

                if (
                    dados.get("name") != registro["nome"]
                    or dados.get("VMState") != "poweroff"
                ):
                    raise ValueError(
                        "Identidade ou estado divergente"
                    )

                seguranca = verificar_seguranca(dados, registro["porta_rdp"], "rdp-" + registro["nome"][4:])

                if seguranca["seguro"]:
                    conexao.execute("""
                        INSERT INTO auditoria (
                            instancia_id, operacao,
                            responsavel, resultado, data
                        )
                        VALUES (?, ?, ?, ?, ?)
                    """, (
                        identificador,
                        "corrigir_nat",
                        proprietario,
                        "localhostReachable corrigido e validado",
                        agora()
                    ))

        if not seguranca["seguro"]:
            raise ValueError(
                "Inicializacao bloqueada: "
                + "; ".join(seguranca["problemas"])
            )

        exigir_capacidade(registro["perfil"])

        data = agora()

        conexao.execute("""
            UPDATE instancias
            SET estado = 'iniciando',
                atualizado_em = ?,
                erro = NULL
            WHERE id = ?
        """, (data, identificador))

        conexao.execute("""
            INSERT INTO auditoria (
                instancia_id, operacao,
                responsavel, resultado, data
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            identificador, "iniciar",
            proprietario, "solicitado", data
        ))

        try:
            _executar([
                "startvm", uuid,
                "--type", "headless"
            ], timeout=60)

            resultado = "comando aceito"
            erro = None

        except Exception as exc:
            resultado = "resultado incerto"
            erro = str(exc)

        conexao.execute("""
            UPDATE instancias
            SET erro = ?, atualizado_em = ?
            WHERE id = ?
        """, (erro, agora(), identificador))

        conexao.execute("""
            INSERT INTO auditoria (
                instancia_id, operacao,
                responsavel, resultado, data
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            identificador, "iniciar",
            proprietario, resultado, agora()
        ))

    if erro:
        raise RuntimeError(
            "Inicializacao incerta. Sincronize o estado."
        )

    return sincronizar_estado(
        identificador, proprietario
    )

def desligar_instancia(identificador, proprietario):
    from gerenciamento.virtualbox import _executar
    from time import sleep, monotonic

    identificador = validar_uuid(identificador)

    with conectar() as conexao:
        conexao.execute("BEGIN IMMEDIATE")

        registro = conexao.execute("""
            SELECT * FROM instancias
            WHERE id = ? AND proprietario = ?
        """, (identificador, proprietario)).fetchone()

        if registro is None:
            raise ValueError("Instancia indisponivel")

        if registro["estado"] not in {
            "iniciando", "disponivel", "desligada"
        }:
            raise ValueError("Estado nao permite desligamento")

        if not registro["vbox_uuid"]:
            raise ValueError("Instancia nao provisionada")

        uuid = validar_maquina(registro["vbox_uuid"])
        dados = _informacoes(uuid)

        if dados.get("name") != registro["nome"]:
            raise ValueError("Identidade da maquina divergente")

        real = dados.get("VMState")

        if real not in {"running", "poweroff"}:
            raise ValueError("Estado VirtualBox nao permitido")

        erro = None

        if real == "running":
            try:
                _executar([
                    "controlvm", uuid,
                    "acpipowerbutton"
                ], timeout=30)

                limite = monotonic() + 60

                while monotonic() < limite:
                    real = _informacoes(uuid).get("VMState")

                    if real == "poweroff":
                        break

                    sleep(2)

            except Exception as exc:
                erro = str(exc)

        if real == "poweroff":
            resultado = "sucesso"

            conexao.execute("""
                UPDATE instancias
                SET estado = 'desligada',
                    atualizado_em = ?,
                    erro = NULL,
                    ip = NULL
                WHERE id = ?
            """, (agora(), identificador))

        else:
            resultado = "desligamento nao confirmado"
            erro = erro or "Tempo limite de desligamento"

            conexao.execute("""
                UPDATE instancias
                SET erro = ?, atualizado_em = ?
                WHERE id = ?
            """, (erro, agora(), identificador))

        conexao.execute("""
            INSERT INTO auditoria (
                instancia_id, operacao,
                responsavel, resultado, data
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            identificador, "desligar",
            proprietario, resultado, agora()
        ))

    return {
        "id": identificador,
        "nome": registro["nome"],
        "estado_virtualbox": real,
        "resultado": resultado,
        "erro": erro
    }
