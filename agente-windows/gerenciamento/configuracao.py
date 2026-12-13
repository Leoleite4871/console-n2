from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

VBOX = r"C:\Program Files\Oracle\VirtualBox\VBoxManage.exe"

PASTA_DADOS = RAIZ / "dados"
PASTA_ISOS = PASTA_DADOS / "isos"
BANCO = PASTA_DADOS / "instancias.sqlite3"

BASE_UUID = "2690a158-0abe-4919-ab99-e72edc961062"

MAQUINAS_PROTEGIDAS = frozenset({
    "dcca0675-52ab-496f-ba4b-7e95b66e8319",
    "b8df36e3-a94c-4327-9f0b-97003b32d904",
    BASE_UUID,
    "894d1bae-8ff4-417f-877e-e947c1e0adc4",
})

PERFIS = {
    "basico": {
        "nome": "Basico",
        "cpus": 1,
        "ram_mb": 1536,
        "disco_gb": 20,
    },
    "intermediario": {
        "nome": "Intermediario",
        "cpus": 2,
        "ram_mb": 2048,
        "disco_gb": 20,
    },
}

RESERVA_RAM_MB = 2048
RESERVA_DISCO_GB = 30
LIMITE_INSTANCIAS = 2

REDE_INTERNA = "lab"
