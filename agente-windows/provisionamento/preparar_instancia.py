import json
import re
import secrets
import string
import uuid

from passlib.hash import sha512_crypt
from provisionamento.gerar_iso import gerar_iso


def preparar_instancia(destino, hostname, usuario, instancia_id=None):
    if not re.fullmatch(r"lab-[a-z0-9-]{1,40}", hostname):
        raise ValueError("Hostname invalido")

    if not re.fullmatch(r"[a-z][a-z0-9]{2,19}", usuario):
        raise ValueError("Usuario invalido")

    if usuario in {"root", "labadmin", "debian"}:
        raise ValueError("Usuario reservado")

    identificador = str(uuid.UUID(instancia_id)) if instancia_id is not None else str(uuid.uuid4())
    senha = "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(16))
    senha_hash = sha512_crypt.hash(senha)

    metadata = json.dumps({
        "instance-id": identificador,
        "local-hostname": hostname
    })

    config = {
        "hostname": hostname,
        "preserve_hostname": False,
        "manage_etc_hosts": True,
        "disable_root": True,
        "ssh_pwauth": False,
        "ssh_deletekeys": True,
        "users": [
            {
                "name": usuario,
                "shell": "/bin/bash",
                "lock_passwd": False,
                "hashed_passwd": senha_hash
            }
        ],
        "runcmd": [
            [
                "/bin/bash",
                "-ec",
                "/usr/local/sbin/laboratorio-finalizar"
                " && usermod -L labadmin"
                " && passwd -S root | grep -q '^root L '"
                " && passwd -S labadmin | grep -q '^labadmin L '"
                " && id " + usuario +
                " && ! id -nG " + usuario + " | grep -qw sudo" +
                " && test $(hostname) = " + hostname +
                " && systemctl is-active --quiet xrdp"
                " && systemctl is-active --quiet ssh"
                " && touch /etc/cloud/cloud-init.disabled"
                " && VBoxControl guestproperty set /ConsoleN2/Ready "
                + identificador
            ]
        ]
    }

    userdata = "#cloud-config\n" + json.dumps(config, indent=2)

    gerar_iso(destino, metadata, userdata)

    return {
        "id": identificador,
        "hostname": hostname,
        "usuario": usuario,
        "senha": senha
    }
