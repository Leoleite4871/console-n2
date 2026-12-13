from threading import RLock
from gerenciamento.virtualbox import _executar, _informacoes
from gerenciamento.banco import conectar
from gerenciamento.validacao import validar_maquina

trava = RLock()

def exigir_vaga_execucao():
    with conectar() as c:
        registros = c.execute("SELECT vbox_uuid, nome FROM instancias WHERE estado != 'excluida' AND vbox_uuid IS NOT NULL").fetchall()
    for r in registros:
        d = _informacoes(validar_maquina(r['vbox_uuid']))
        if d.get('name') != r['nome'] or d.get('VMState') != 'poweroff':
            raise ValueError('Outra instancia ativa ou estado incerto')
