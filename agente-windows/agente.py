import os
import secrets
import subprocess
import psutil

from datetime import datetime, timezone
from fastapi import FastAPI, Request, HTTPException

from contextlib import asynccontextmanager
from gerenciamento.banco import inicializar_banco
from gerenciamento.recuperacao import recuperar_operacoes


@asynccontextmanager
async def lifespan(app):
    inicializar_banco()

    recuperadas = recuperar_operacoes()

    print("Operacoes interrompidas:", len(recuperadas))

    yield


app = FastAPI(
    lifespan=lifespan,
    title="Console N2 - Agente Virtual",
    docs_url=None,
    redoc_url=None,
    openapi_url=None
)

VBOX = r"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe"
TOKEN = os.environ["AGENTE_TOKEN"]
ORIGENS = {"192.168.56.10", "192.168.56.1"}


@app.middleware("http")
async def proteger(request: Request, call_next):
    from fastapi.responses import JSONResponse

    if request.client.host not in ORIGENS:
        return JSONResponse(
            status_code=403,
            content={"erro": "Origem nao autorizada"}
        )

    recebido = request.headers.get("X-Agent-Token", "")

    if not secrets.compare_digest(recebido, TOKEN):
        return JSONResponse(
            status_code=401,
            content={"erro": "Credencial invalida"}
        )

    return await call_next(request)


def executar_vbox(argumentos):
    try:
        resultado = subprocess.run(
            [VBOX, *argumentos],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
            check=True
        )
        return resultado.stdout.strip()

    except (OSError, subprocess.SubprocessError):
        raise HTTPException(
            status_code=503,
            detail="VirtualBox indisponivel"
        )


@app.get("/saude")
def saude():
    return {
        "estado": "ativo",
        "versao": "0.1.0",
        "virtualbox": executar_vbox(["--version"]),
        "data": datetime.now(timezone.utc).isoformat()
    }


@app.get("/inventario")
def inventario():
    memoria = psutil.virtual_memory()
    disco = psutil.disk_usage("C:\\")

    return {
        "cpu_percentual": psutil.cpu_percent(interval=1),
        "nucleos_fisicos": psutil.cpu_count(logical=False),
        "processadores_logicos": psutil.cpu_count(),
        "ram_total_mb": memoria.total // 1048576,
        "ram_disponivel_mb": memoria.available // 1048576,
        "ram_percentual": memoria.percent,
        "disco_livre_gb": round(disco.free / 1073741824, 2),
        "maquinas": executar_vbox(["list", "vms"]),
        "maquinas_ativas": executar_vbox(["list", "runningvms"]),
        "data": datetime.now(timezone.utc).isoformat(),
        "fonte": "Host Windows - psutil e VBoxManage"
    }

from gerenciamento.api import router as gerenciamento_router

app.include_router(gerenciamento_router)
