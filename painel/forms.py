from django import forms



import ipaddress
import re

TIPOS_DNS = [
    ("A", "A - IPv4"),
    ("AAAA", "AAAA - IPv6"),
    ("CNAME", "CNAME - Alias"),
    ("MX", "MX - E-mail"),
    ("PTR", "PTR - Reverso"),
]


class ExcluirDNSForm(forms.Form):
    nome = forms.CharField(max_length=63)

    tipo = forms.ChoiceField(
        choices=TIPOS_DNS,
        required=False
    )

    def clean_tipo(self):
        return self.cleaned_data["tipo"] or "A"



    def clean(self):
        dados = super().clean()

        nome = dados.get("nome")
        tipo = dados.get("tipo")

        if not nome or not tipo:
            return dados

        if tipo == "PTR":
            try:
                ip = ipaddress.IPv4Address(nome)
                rede = ipaddress.IPv4Network("192.168.100.0/24")

                if ip not in rede or ip in (
                    rede.network_address,
                    rede.broadcast_address,
                    ipaddress.IPv4Address("192.168.100.10")
                ):
                    raise ValueError()

                dados["nome"] = str(ip)

            except ValueError:
                self.add_error("nome", "IPv4 invalido ou protegido.")

        else:
            if not re.fullmatch(
                r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?",
                nome
            ) or nome in ("ns", "site", "mail", "console"):
                self.add_error("nome", "Nome invalido ou protegido.")

        return dados


class RegistroDNSForm(ExcluirDNSForm):
    valor = forms.CharField(max_length=255)

    def clean(self):
        dados = super().clean()

        tipo = dados.get("tipo")
        valor = dados.get("valor")
        nome = dados.get("nome")

        if not tipo or not valor or not nome:
            return dados

        try:
            if tipo == "A":
                dados["valor"] = str(
                    ipaddress.IPv4Address(valor)
                )

            elif tipo == "AAAA":
                if "%" in valor:
                    raise ValueError()

                dados["valor"] = str(
                    ipaddress.IPv6Address(valor)
                )

            else:
                prioridade = None

                if tipo == "MX":
                    partes = valor.split()

                    if len(partes) != 2:
                        raise ValueError()

                    prioridade, valor = partes

                    if not re.fullmatch(
                        r"[0-9]{1,5}", prioridade
                    ):
                        raise ValueError()

                    prioridade = int(prioridade)

                    if not 0 <= prioridade <= 65535:
                        raise ValueError()

                destino = valor.lower().rstrip(".")
                partes = destino.split(".")

                if len(destino) > 253 or len(partes) < 2:
                    raise ValueError()

                for parte in partes:
                    if not re.fullmatch(
                        r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?",
                        parte
                    ):
                        raise ValueError()

                if destino == nome + ".empresa.test":
                    raise ValueError()

                destino += "."

                if tipo == "MX":
                    destino = f"{prioridade} {destino}"

                dados["valor"] = destino

        except ValueError:
            self.add_error(
                "valor",
                "Valor invalido para o tipo DNS."
            )

        return dados


class RestaurarDNSForm(forms.Form):
    zona = forms.ChoiceField(
        choices=[
            ("direta", "Zona direta"),
            ("reversa", "Zona reversa")
        ],
        required=False
    )

    def clean_zona(self):
        return self.cleaned_data["zona"] or "direta"


    backup = forms.RegexField(
        regex=r"^zona-\d{8}-\d{6}-\d{6}\.bak$",
        max_length=64,
        label="Backup da zona DNS"
    )
