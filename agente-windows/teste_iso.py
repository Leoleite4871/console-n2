
from provisionamento.gerar_iso import gerar_iso
import pycdlib

arquivo = gerar_iso(
    "provisionamento/teste-cidata.iso",
    "instance-id: teste-001\nlocal-hostname: lab-teste-001\n",
    "#cloud-config\n"
)

iso = pycdlib.PyCdlib()
iso.open(str(arquivo))

try:
    for nome in ["meta-data", "user-data"]:
        iso.get_record(rr_path="/" + nome)
        print(nome + ": OK")
finally:
    iso.close()

print("ISO gerada e validada:", arquivo)
