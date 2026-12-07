# Modulo DNS - BIND9

## Objetivo

Administrar a resolucao de nomes da rede interna
por meio do console integrado de servicos.

## Infraestrutura

- Servidor: Debian
- Cliente: Ubuntu
- Hipervisor: VirtualBox
- Rede interna: 192.168.100.0/24
- Servidor DNS: 192.168.100.10
- Cliente: 192.168.100.20
- Porta DNS: 53 TCP e UDP
- Zona direta: empresa.test
- Zona reversa: 100.168.192.in-addr.arpa
- Servico: named

## Arquitetura

Navegador Ubuntu -> Django -> Executor administrativo
-> BIND9 -> Resolucao DNS no cliente.

O Django executa como usuario sem privilegios de root.
O executor recebe solicitacoes JSON pela entrada padrao.

## Funcionalidades

- Listagem de registros DNS.
- Cadastro, edicao e exclusao de A, AAAA, CNAME, MX e PTR.
- Validacao de nomes, valores e duplicidades.
- Protecao dos registros essenciais.
- Backup anterior a cada alteracao.
- Restauracao das zonas direta e reversa.
- Atualizacao do serial.
- Validacao da zona antes da aplicacao.
- Confirmacao da recarga.
- Inicio, parada e reinicio do servico.
- Monitoramento automatico a cada cinco segundos.
- Consulta de logs com filtros e paginacao.
- Auditoria persistente com identificador de correlacao.

## Seguranca

- Operacoes administrativas restritas ao administrador.
- Protecao CSRF nos formularios.
- Validacao no Django e no executor.
- Executor com permissoes sudo especificas.
- Consultas e recursao restritas a rede autorizada.
- Transferencias de zona desabilitadas.
- Backups e logs administrativos protegidos.

## Arquivos principais

- painel/forms.py
- painel/views.py
- painel/models.py
- painel/services/dns_service.py
- painel/services/auditoria_service.py
- painel/templates/painel/dns.html
- infraestrutura/dns/

## Backups em producao

Zona direta:
 /var/backups/console-dns/

Zona reversa:
 /var/backups/console-dns-reverso/

Auditoria do executor:
 /var/log/console-n2/dns-audit.log

## Instalacao e recuperacao

Instalar os pacotes:

    apt install bind9 bind9-utils dnsutils

Utilizar os arquivos de referencia em infraestrutura/dns/.
Preservar os arquivos existentes antes da substituicao.

Instalar o executor como root, com permissao 755.
Criar os diretorios de backup e auditoria com permissao 700.

Configurar a regra especifica em /etc/sudoers.d/console-n2-dns:

    leonardo01 ALL=(root) NOPASSWD: /usr/local/sbin/console-n2-dns ""

Validar com visudo -c.

Validar a configuracao e as zonas antes de iniciar o servico.

## Testes de aceitacao

- Consultas DNS por UDP e TCP.
- Resolucao direta e reversa.
- Consulta MX.
- Resposta NXDOMAIN.
- Acesso ao Apache pelo nome.
- Cadastro, edicao e exclusao pelo navegador.
- Restauracao de registros.
- Recusa de operacoes nao autorizadas.

## Evidencia da restauracao reversa

PTR restaurado: hostptr.empresa.test.
Registro A preservado: 192.168.100.75
PTR original: ns.empresa.test.
Site: 192.168.100.10
Serial direto observado: 2026120343
Serial reverso observado: 2026120309

## Limitacoes e pendencias

- Ambiente de laboratorio isolado.
- HTTPS pendente na revisao geral.
- Perfil leitor pendente.
- Politica de retencao de backups e auditoria pendente.
- Auditoria geral de consultas e recusas pendente.
- Um registro por nome e tipo nas operacoes administrativas.
- Implantacao integral em ambiente novo ainda nao testada.
- Registros temporarios de demonstracao devem ser revisados.
- Evidencias completas e rastreabilidade devem ser consolidadas.
