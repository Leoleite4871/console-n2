from fastapi import APIRouter, HTTPException
from gerenciamento.operacoes import trava, exigir_vaga_execucao
from pydantic import BaseModel
from gerenciamento.instancias import registrar_solicitacao
from gerenciamento.provisionamento import provisionar_instancia

from gerenciamento.banco import conectar
from gerenciamento.capacidade import avaliar_capacidade
from gerenciamento.validacao import validar_uuid

router = APIRouter()

PROPRIETARIO_PILOTO = "leonardo"


@router.get("/instancias")
def listar_instancias():
    with conectar() as conexao:
        registros = conexao.execute("""
            SELECT id, nome, usuario, perfil,
                   estado, criado_em, atualizado_em, porta_rdp, preparada, erro
            FROM instancias
            WHERE proprietario = ?
              AND estado != 'excluida'
            ORDER BY criado_em DESC
        """, (PROPRIETARIO_PILOTO,)).fetchall()

    return {
        "total": len(registros),
        "instancias": [dict(r) for r in registros]
    }


@router.get("/instancias/{identificador}")
def consultar_instancia_api(identificador: str):
    try:
        identificador = validar_uuid(identificador)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Identificador invalido"
        )

    with conectar() as conexao:
        registro = conexao.execute("""
            SELECT id, nome, usuario, perfil,
                   estado, criado_em, atualizado_em, porta_rdp, preparada, erro
            FROM instancias
            WHERE id = ?
              AND proprietario = ?
              AND estado != 'excluida'
        """, (
            identificador,
            PROPRIETARIO_PILOTO
        )).fetchone()

    if registro is None:
        raise HTTPException(
            status_code=404,
            detail="Instancia indisponivel"
        )

    return dict(registro)


@router.get("/capacidade")
def consultar_capacidade():
    from gerenciamento.configuracao import LIMITE_INSTANCIAS

    with conectar() as conexao:
        quantidade = conexao.execute("""
            SELECT COUNT(*) FROM instancias
            WHERE estado != 'excluida'
        """).fetchone()[0]

    resultado = {
        "basico": avaliar_capacidade("basico"),
        "intermediario": avaliar_capacidade("intermediario"),
        "limite_instancias": LIMITE_INSTANCIAS,
        "instancias_cadastradas": quantidade,
        "vagas_disponiveis": max(0, LIMITE_INSTANCIAS - quantidade)
    }

    for perfil in ("basico", "intermediario"):
        if quantidade >= LIMITE_INSTANCIAS:
            resultado[perfil]["permitido"] = False
            resultado[perfil]["motivos"].append(
                "Limite de instancias atingido"
            )

    return resultado

from gerenciamento.ciclo_vida import (
    iniciar_instancia,
    desligar_instancia,
    sincronizar_estado
)


def executar_operacao(identificador, operacao):
    with trava:
        return _executar_operacao(identificador, operacao)

def _executar_operacao(identificador, operacao):
    registro = consultar_instancia_api(identificador)

    try:
        if operacao is iniciar_instancia:
            exigir_vaga_execucao()
        resultado = operacao(
            registro["id"],
            PROPRIETARIO_PILOTO
        )

    except ValueError:
        raise HTTPException(
            status_code=409,
            detail="Operacao nao permitida no estado atual"
        )

    except RuntimeError:
        raise HTTPException(
            status_code=503,
            detail="Operacao nao confirmada pelo agente"
        )

    if resultado.get("resultado") == "desligamento nao confirmado":
        raise HTTPException(
            status_code=503,
            detail="Desligamento nao confirmado"
        )

    return resultado


@router.post("/instancias/{identificador}/iniciar")
def iniciar_api(identificador: str):
    return executar_operacao(
        identificador, iniciar_instancia
    )


@router.post("/instancias/{identificador}/desligar")
def desligar_api(identificador: str):
    return executar_operacao(
        identificador, desligar_instancia
    )


@router.post("/instancias/{identificador}/sincronizar")
def sincronizar_api(identificador: str):
    return executar_operacao(
        identificador, sincronizar_estado
    )


class Solicitacao(BaseModel):
    operacao_id: str
    nome: str
    usuario: str
    perfil: str

@router.post("/instancias", status_code=201)
def criar_api(dados: Solicitacao):
    from fastapi.responses import JSONResponse
    with trava:
        try:
            exigir_vaga_execucao()
            r = registrar_solicitacao(dados.operacao_id, dados.nome, PROPRIETARIO_PILOTO, dados.usuario, dados.perfil)
            if r['estado'] != 'solicitada':
                raise ValueError('Operacao ja processada; consulte a instancia')
            r = provisionar_instancia(r['id'], PROPRIETARIO_PILOTO)
            return JSONResponse(status_code=201, headers={'Cache-Control':'no-store'}, content={k:r[k] for k in ('id','nome','usuario','estado','porta_rdp','senha_inicial')})
        except ValueError as e:
            raise HTTPException(409, detail='Criacao recusada; consulte capacidade e instancias') from e
        except Exception as e:
            raise HTTPException(503, detail='Criacao nao confirmada; consulte instancias') from e

@router.post("/instancias/{identificador}/excluir")
def excluir_api(identificador: str):
    from gerenciamento.exclusao import excluir_instancia
    return executar_operacao(identificador, excluir_instancia)
