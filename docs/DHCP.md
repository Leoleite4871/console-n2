# Modulo DHCP - Console Integrado

## 1. Objetivo

Administrar a distribuicao de enderecos IP e parametros
de rede pelo console web integrado ao servidor Debian.

## 2. Tecnologia

- Kea DHCPv4
- Django
- SQLite
- NetworkManager
- VirtualBox
- Socket UNIX para consultas reais ao Kea

## 3. Configuracao da rede

- Rede interna: lab
- Interface do Debian: enp0s8
- Sub-rede: 192.168.100.0/24
- Servidor Debian: 192.168.100.10
- DNS: 192.168.100.10
- Dominio: empresa.test
- Reserva do Ubuntu: 192.168.100.20
- MAC do Ubuntu: 08:00:27:fe:16:a5
- Faixa dinamica: 192.168.100.100-150
- Faixa administrativa de reservas: 192.168.100.160-199
- Validade da concessao: 3600 segundos
- Renovacao: 1800 segundos
- Reassociacao: 3150 segundos

O DHCP atende somente a rede interna.
Nenhum gateway interno e anunciado pelo Kea.

## 4. Funcionalidades

- Consulta do estado real do servico.
- Listagem de concessoes reais.
- Cadastro, edicao e exclusao de reservas.
- Validacao preventiva da configuracao.
- Backups e restauracao de reservas.
- Consulta e pesquisa de logs.
- Auditoria persistente.
- Monitoramento a cada cinco segundos.
- Controle de inicio, parada e reinicio.
- Integracao ao painel principal.

## 5. Seguranca

O Django executa operacoes administrativas por meio
de um executor dedicado, com comandos permitidos
explicitamente e argumentos estruturados em JSON.

O executor utiliza permissao sudo restrita.
As operacoes administrativas exigem autorizacao.
Os formularios utilizam protecao CSRF.
Os controles do servico exigem confirmacao.

A reserva original do Ubuntu e protegida.

## 6. Testes realizados

- Obtencao do IP reservado: 192.168.100.20.
- Renovacao automatica da concessao.
- Obtencao do IP dinamico: 192.168.100.110.
- Identificacao do servidor DHCP: 192.168.100.10.
- Recebimento automatico do DNS.
- Resolucao de site.empresa.test.
- Comunicacao sem perda de pacotes.
- Cadastro, edicao e exclusao de reservas.
- Recusa de reservas duplicadas e invalidas.
- Restauracao de backups.
- Controle do servico pelo navegador.
- Bloqueio de comandos nao autorizados.
- Protecao CSRF.
- Auditoria das operacoes.
- Restauracao do MAC original do Ubuntu.

## 7. Resultados experimentais

Cliente dinamico:
- IP: 192.168.100.110
- MAC: 02:00:00:00:00:91
- Latencia media: 0,742 ms
- Perda de pacotes: 0%
- Consulta DNS: 4,8 ms

Cliente restaurado:
- IP: 192.168.100.20
- Latencia media: 0,985 ms
- Perda de pacotes: 0%
- Consulta DNS: 4,2 ms

## 8. Reserva e concessao

Uma reserva associa um identificador a um endereco IP.
Uma concessao representa a atribuicao efetiva de um
endereco durante determinado periodo.

Excluir uma reserva nao revoga necessariamente
uma concessao ainda ativa.

## 9. Arquivos de infraestrutura

- /etc/kea/kea-dhcp4.conf
- /usr/local/sbin/console-n2-dhcp
- /etc/sudoers.d/console-n2-dhcp
- /var/backups/console-dhcp/
- /var/log/console-n2/dhcp-audit.log

## 10. Limitacoes e pendencias

Ambiente academico virtualizado.
A aplicacao de alteracoes pode exigir breve reinicio
do servico DHCP.

A alteracao de MAC pelo NetworkManager apresentou
timeout. O teste funcionou alterando o MAC diretamente
no VirtualBox. A causa exata nao foi comprovada.

A revisao global de HTTPS, perfis de acesso, retencao
de auditoria e recuperacao de falhas permanece pendente.

Conflitos com equipamentos desligados e enderecos
estaticos dependem de inventario da rede.
