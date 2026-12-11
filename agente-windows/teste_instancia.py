from provisionamento.preparar_instancia import preparar_instancia
import pycdlib

resultado = preparar_instancia(
    "provisionamento/teste-instancia.iso",
    "lab-teste-001",
    "aluno001"
)

print("ID:", resultado["id"])
print("Hostname:", resultado["hostname"])
print("Usuario:", resultado["usuario"])
print("Comprimento da senha:", len(resultado["senha"]))

iso = pycdlib.PyCdlib()
iso.open("provisionamento/teste-instancia.iso")

try:
    for nome in ["meta-data", "user-data"]:
        iso.get_record(rr_path="/" + nome)
        print(nome + ": OK")
finally:
    iso.close()

print("Provisionamento gerado com sucesso.")
