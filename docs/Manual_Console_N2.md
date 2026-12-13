# Manual técnico de instalação e reprodução — Console N2

**Leonardo Gomes Olinda Leite | IFCE – Engenharia de Software | 4º semestre | 2026**

Referência: commit `7920847`, branch `master`, https://github.com/Leoleite4871/console-n2. Este manual combina procedimentos observados no laboratório e orientações para uma instalação nova. A reprodução integral do zero ainda não foi validada. Não execute etapas de instalação sobre o ambiente existente sem backup.

## 1. Infraestrutura e redes

Host Windows com VirtualBox 7.2.16 e Python 3.12.10; Debian servidor e Ubuntu cliente. No laboratório, o host possui cerca de 16 GB de RAM. A disponibilidade de memória e disco deve ser verificada antes de criar ou iniciar instâncias.

- Debian: adaptador 1 NAT (10.0.2.15 no ambiente observado), adaptador 2 rede interna de serviços (192.168.100.10/24), adaptador 3 host-only (192.168.56.10/24).
- Ubuntu: NAT para internet e mesma rede interna de serviços do Debian. Obter endereço livre ou via DHCP do laboratório. Não conectar o DHCP experimental à rede física.
- Windows: interface host-only 192.168.56.1/24. Agente HTTPS na porta 8765; RDP local nas portas 13389 e 13390 das instâncias existentes.
- Django: Gunicorn em 127.0.0.1:8001, atrás do Apache HTTPS na porta 443. DNS do laboratório: console.empresa.test.

No Debian, conferir as interfaces antes de editar configurações:

```bash
ip -br addr
ip route
ss -lntup
```

Não adicionar gateway padrão às interfaces internas. Confirmar nomes das interfaces, rede interna e ausência de conflitos de IP. A rede de laboratório das instâncias é distinta da rede de serviços; NAT não constitui isolamento completo da LAN.

## 2. Debian — serviços e código

Em instalação nova, como root, instalar os componentes básicos. A seleção abaixo é uma orientação; revisar os arquivos de infraestrutura do repositório antes de configurar os serviços.

```bash
apt update
apt install git python3 python3-venv python3-pip apache2 \
  libapache2-mod-security2 modsecurity-crs openssl sudo \
  openssh-server vsftpd postfix dovecot-imapd bind9
```

O DHCP deve utilizar a implementação e os arquivos efetivamente registrados no repositório (não substituir o daemon em uso). Configurar zona DNS, registros, faixa DHCP, interfaces de escuta, contas FTP, domínio de correio e autenticação SSH conforme o ambiente. Não há receita integral desses serviços validada neste manual.

Como usuário de aplicação, com acesso autorizado ao repositório:

```bash
git clone https://github.com/Leoleite4871/console-n2.git
cd console-n2
git checkout 7920847
python3 -m venv .venv
```

Instalar dependências a partir do manifesto Django do repositório, se presente; caso ausente, obter a lista do ambiente original com `.venv/bin/python -m pip freeze`. Não usar o requirements do agente Windows para o Django. Gunicorn 23 foi utilizado no servidor.

Configurar os valores locais exigidos por config/settings.py e pelos serviços de FTP, e-mail e SSH. Gerar chave Django exclusiva, manter DEBUG=False e restringir ALLOWED_HOSTS. Não copiar credenciais para Git. No ambiente original, arquivos .env e .agente são privados.

```bash
.venv/bin/python manage.py migrate
.venv/bin/python manage.py createsuperuser
.venv/bin/python manage.py collectstatic --noinput
.venv/bin/python manage.py check
.venv/bin/python -m pip check
```

## 3. Debian — HTTPS, Gunicorn e WAF

Usar os arquivos de referência `infraestrutura/https/console-n2.service` e `infraestrutura/https/console-n2.conf`. Conferir usuário, grupo, WorkingDirectory, caminhos de certificados e estáticos. O ambiente original utiliza /home/leonardo01/console-n2 e /var/www/console-n2-static. Copiar os estáticos coletados para o diretório servido pelo Apache, sem abrir permissões da pasta pessoal.

Criar uma CA local e um certificado de servidor com SAN DNS:console.empresa.test e IP:192.168.100.10. A CA deve ter CA:TRUE e a folha CA:FALSE, serverAuth. Instalar a folha e chave nos caminhos abaixo; manter a chave privada e a chave da CA restritas ao root. Distribuir apenas o certificado público da CA por canal confiável e conferir sua impressão digital.

- /etc/apache2/ssl/console-n2.crt
- /etc/apache2/ssl/console-n2.key
- /etc/apache2/ssl/console-ca.crt

Em instalação nova, como root, após revisar os arquivos e criar backups de qualquer configuração preexistente:

```bash
cd /home/leonardo01/console-n2
install -m 644 infraestrutura/https/console-n2.service /etc/systemd/system/console-n2.service
install -m 644 infraestrutura/https/console-n2.conf /etc/apache2/sites-available/console-n2.conf
install -m 644 infraestrutura/waf/modsecurity.conf /etc/modsecurity/modsecurity.conf
install -o root -g root -m 750 infraestrutura/waf/console-n2-waf.py /usr/local/sbin/console-n2-waf
install -o root -g root -m 440 infraestrutura/waf/console-n2-waf.sudoers /etc/sudoers.d/console-n2-waf
visudo -c
a2enmod ssl proxy proxy_http headers rewrite security2
a2ensite console-n2.conf
apache2ctl configtest
systemctl daemon-reload
systemctl enable --now console-n2
systemctl reload apache2
```

Confirmar inclusão do OWASP CRS e SecRuleEngine On no virtual host HTTPS. O helper WAF deve permitir apenas estado e modos autorizados (On e DetectionOnly), nunca comandos arbitrários. Ajustar sudoers ao usuário real e validar antes de ativar. Para DNS/DHCP e outros helpers, revisar permissões e arquivos específicos no repositório.

## 4. Windows — agente e imagem-base

Preparar uma VM Debian 13 XFCE chamada BASE-LINUX-v1, com cloud-init, SSH, XRDP e Guest Additions. Perfil básico: 1 vCPU, 1536 MB RAM, disco de 20 GB; intermediário: 2 vCPU, 2048 MB RAM, disco de 20 GB. Preparar a imagem sem credenciais reutilizáveis, com identidades regeneráveis e desligada antes de clonar. A receita completa e checksum da imagem-base não estão disponíveis neste manual; validar a preparação antes de automatizar clones.

Copiar o conteúdo de `agente-windows` do commit para uma pasta local, por exemplo C:\Users\leona\console-n2-agente. No PowerShell:

```powershell
cd "$HOME\console-n2-agente"
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
& "C:\Program Files\Oracle\VirtualBox\VBoxManage.exe" list vms
```

Revisar gerenciamento/configuracao.py: caminho do VBoxManage, UUID da base e UUIDs protegidos, perfis, rede interna lab, reserva de 2048 MB RAM e 30 GB de disco, limite de duas instâncias. Nunca reutilizar UUIDs de outro host sem conferir. Não alterar o banco existente para forçar uma vaga.

Criar certificado TLS do agente válido para 192.168.56.1, com chave privada e token aleatório forte. Armazenar em seguranca/agente.crt, seguranca/agente.key e seguranca/token.txt, restringindo ACL ao usuário do agente. Se usar CA própria, instalar a CA correspondente no Debian; o código deve confiar na cadeia correta. Copiar apenas o certificado público de confiança e o token por canal seguro para .agente/agente.crt e .agente/token.txt no Debian; nunca copiar a chave privada. Restringir pasta a 700 e arquivos a 600. Conferir URL do agente e origens permitidas no código. Limitar firewall do Windows à interface host-only e origem Debian autorizada.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s testes -p "test_*.py" -v
.\iniciar-agente.ps1
```

Esperado: nove testes aprovados na versão de entrega; agente escutando em 192.168.56.1:8765. Manter o terminal aberto. Não usar descoberta de testes na raiz: scripts antigos podem executar operações reais.

## 5. Ubuntu — acesso e demonstração

Importar a CA pública do Console N2 após conferir a impressão digital com a origem confiável. Para confiança do sistema, copiar a CA para /usr/local/share/ca-certificates/console-ca.crt e executar sudo update-ca-certificates. Se necessário, importar a mesma CA nas autoridades do Firefox. Não desativar a verificação TLS.

Acessar https://192.168.100.10 ou https://console.empresa.test (com DNS configurado). Entrar com conta autorizada. Conferir serviços, DNS, DHCP, laboratório e WAF. No laboratório, iniciar uma instância preparada apenas se houver capacidade; sincronizar até disponível. No Windows, acessar o RDP local da instância:

```powershell
mstsc /v:127.0.0.1:13390
```

Porta 13390 corresponde à lab-demonstracao no ambiente original; consultar a porta real antes de conectar. Usar credencial inicial fornecida na criação e alterar a senha conforme política local. Encerrar sessão e desligar pelo painel. Não excluir as duas instâncias existentes.

## 6. Verificações e resultados de referência

No Debian, como root:

```bash
systemctl is-active apache2 console-n2
apache2ctl configtest
/usr/local/sbin/console-n2-waf estado
curl --cacert /etc/apache2/ssl/console-ca.crt -s -o /dev/null \
  -w 'HTTP: %{http_code}\n' https://192.168.100.10/login/
```

Como usuário da aplicação, na pasta do projeto:

```bash
.venv/bin/python manage.py check
.venv/bin/python manage.py makemigrations --check --dry-run
.venv/bin/python manage.py shell -c 'from painel.services.agente_service import consultar_agente; print(consultar_agente("saude")); print(consultar_agente("instancias"))'
```

Resultados observados: Apache e Console N2 ativos; configuração Syntax OK; WAF On; requisição normal HTTP 200; testes locais de SQL Injection e XSS HTTP 403; transição DetectionOnly e retorno On pela interface com auditoria. Média de 30 requisições por cenário: 9,00 ms sem WAF e 9,55 ms com WAF. Nove testes do agente aprovados. Duas instâncias preparadas e desligadas. Esses resultados são referência histórica, não garantia de desempenho em outra instalação.

## 7. Manutenção, recuperação e entrega

Antes de mudanças, salvar configurações, código e banco SQLite por backup consistente (API de backup SQLite ou serviço parado). Preservar imagem-base e discos. Proteger backups com permissões restritas e nunca publicar dados, tokens, chaves ou logs brutos.

Se o painel falhar, acessar Debian por SSH independente, consultar `systemctl status console-n2 apache2` e `journalctl -u console-n2 -n 50`. Validar Apache antes de recarregar. Se o agente falhar, conferir terminal Windows, porta 8765, certificado e token; reiniciar com Ctrl+C e iniciar-agente.ps1. A recuperação consulta o inventário e sinaliza estados incertos; não executar exclusão automática de discos. Conferir inventário antes de qualquer intervenção manual.

Para encerramento, desligar instâncias pelo painel, confirmar estado desligado, parar agente com Ctrl+C e desligar Ubuntu e Debian normalmente. Não desligar o host durante provisionamento.

Limitações: exclusão real não demonstrada, recuperação testada por simulação, RDP demonstrado pelo host Windows, rollback forçado do WAF não testado, reprodução limpa ainda pendente. Evidências DNS/DHCP e serviços-base precisam de consolidação. Este manual não substitui a revisão dos arquivos de configuração e a validação de uma instalação nova. A tag final de entrega ainda não foi criada.
