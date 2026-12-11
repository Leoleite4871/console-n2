
import io
from pathlib import Path

import pycdlib


def gerar_iso(destino, metadata, userdata):
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)

    iso = pycdlib.PyCdlib()

    iso.new(
        interchange_level=3,
        joliet=3,
        rock_ridge="1.09",
        vol_ident="CIDATA"
    )

    try:
        for nome, conteudo in [
            ("meta-data", metadata),
            ("user-data", userdata)
        ]:
            dados = conteudo.encode("utf-8")

            iso.add_fp(
                io.BytesIO(dados),
                len(dados),
                iso_path="/" + nome.upper().replace("-", "_") + ";1",
                rr_name=nome,
                joliet_path="/" + nome
            )

        iso.write(str(destino))
    finally:
        iso.close()

    return destino
