import re
import ipaddress

from django import forms


MAC_UBUNTU = "08:00:27:fe:16:a5"


class ExcluirReservaDHCPForm(forms.Form):
    mac = forms.CharField(
        max_length=17,
        label="Endereco MAC"
    )

    def clean_mac(self):
        mac = self.cleaned_data["mac"].strip().lower()

        if not re.fullmatch(
            r"[0-9a-f]{2}(:[0-9a-f]{2}){5}", mac
        ):
            raise forms.ValidationError("MAC invalido.")

        if mac == "00:00:00:00:00:00" or int(mac[:2], 16) & 1:
            raise forms.ValidationError("MAC nao permitido.")

        if mac == MAC_UBUNTU:
            raise forms.ValidationError(
                "A reserva do Ubuntu esta protegida."
            )

        return mac


class ReservaDHCPForm(ExcluirReservaDHCPForm):
    ip = forms.GenericIPAddressField(
        protocol="IPv4",
        label="Endereco IP"
    )

    hostname = forms.CharField(
        max_length=63,
        label="Nome do cliente"
    )

    def clean_ip(self):
        ip = ipaddress.IPv4Address(
            self.cleaned_data["ip"]
        )

        inicio = ipaddress.IPv4Address("192.168.100.160")
        fim = ipaddress.IPv4Address("192.168.100.199")

        if not inicio <= ip <= fim:
            raise forms.ValidationError(
                "Utilize um IP entre 192.168.100.160 e 192.168.100.199."
            )

        return str(ip)

    def clean_hostname(self):
        hostname = self.cleaned_data["hostname"].strip().lower()

        if not re.fullmatch(
            r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?",
            hostname
        ):
            raise forms.ValidationError(
                "Nome de cliente invalido."
            )

        return hostname


class RestaurarDHCPForm(forms.Form):
    backup = forms.RegexField(
        regex=r"\Aconfig-\d{8}-\d{6}-\d{6}\.json\Z",
        max_length=100,
        label="Backup"
    )
