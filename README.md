# Console de Administração de Serviços — N2

## Objetivo
Desenvolver uma aplicação web para monitorar e administrar
serviços de um servidor Linux Debian.

## Tecnologias
- Python 3
- Django 5.2
- SQLite
- Paramiko
- psutil
- Debian e Ubuntu
- Apache, FTP, SSH, Postfix e Dovecot

## Funcionalidades
- Autenticação de usuários
- Controle de acesso por permissões
- Monitoramento de CPU, memória e disco
- Consulta ao estado dos serviços
- Gerenciamento de arquivos FTP
- Publicação de arquivos no Apache
- Envio e leitura de e-mails
- Administração remota via SSH
- Consulta aos logs dos serviços

## Ambiente do laboratório
Servidor: Debian — 192.168.100.10
Cliente: Ubuntu — 192.168.100.20

## Executar a aplicação
1. Acessar a pasta console-n2.
2. Ativar o ambiente virtual:
   source .venv/bin/activate
3. Iniciar o Django:
   python manage.py runserver 192.168.100.10:8000
4. No Ubuntu, acessar:
   http://192.168.100.10:8000/

## Dependências
Instalar as bibliotecas Python com:
pip install -r requirements.txt

Os serviços Linux e as configurações de rede,
usuários e permissões precisam ser preparados separadamente.

## Segurança
- Autenticação obrigatória
- Operações administrativas restritas
- Credenciais armazenadas fora do Git
- Chave secreta carregada de arquivo privado

## Observações
Projeto desenvolvido em ambiente de laboratório.
A configuração atual utiliza HTTP e DEBUG ativado,
não sendo destinada à publicação na internet.
