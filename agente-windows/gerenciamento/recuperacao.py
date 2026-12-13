from gerenciamento.banco import conectar
from gerenciamento.instancias import agora
from gerenciamento.validacao import validar_maquina
from gerenciamento.virtualbox import listar_maquinas


def recuperar_operacoes():
    recuperadas = []
    with conectar() as c:
        c.execute('BEGIN IMMEDIATE')
        registros = c.execute("SELECT * FROM instancias WHERE estado IN ('em_criacao','em_exclusao')").fetchall()
        if not registros:
            return recuperadas
        try:
            inventario = {m['uuid']: m['nome'] for m in listar_maquinas()}
        except Exception:
            inventario = None
        for r in registros:
            try:
                vm = validar_maquina(r['vbox_uuid'])
            except ValueError:
                vm = None
            estado = 'falha'
            if inventario is None or vm is None:
                mensagem = 'Operacao interrompida; inventario ou identidade nao confirmado.'
            elif vm in inventario:
                mensagem = 'Operacao interrompida; UUID presente no VirtualBox; revisao manual necessaria.'
            else:
                mensagem = 'Operacao interrompida; UUID ausente do cadastro VirtualBox; revisar arquivos antes de liberar recursos.'
            c.execute('UPDATE instancias SET estado=?, erro=?, atualizado_em=? WHERE id=?', (estado,mensagem,agora(),r['id']))
            c.execute('INSERT INTO auditoria(instancia_id,operacao,responsavel,resultado,data) VALUES(?,?,?,?,?)',(r['id'],'recuperar','sistema',mensagem,agora()))
            recuperadas.append(r['nome'])
    return recuperadas
