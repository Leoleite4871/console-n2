from pathlib import Path
from gerenciamento.banco import conectar
from gerenciamento.configuracao import PASTA_DADOS, PASTA_ISOS
from gerenciamento.instancias import agora, consultar_instancia
from gerenciamento.validacao import validar_maquina, validar_nome
from gerenciamento.virtualbox import _executar, _informacoes


def excluir_instancia(identificador, proprietario):
    r = consultar_instancia(identificador, proprietario)
    if r['estado'] not in ('desligada', 'falha'):
        raise ValueError('Estado nao permite exclusao')
    nome = validar_nome(r['nome'])
    uuid = validar_maquina(r['vbox_uuid'])
    d = _informacoes(uuid)
    pasta = (PASTA_DADOS / 'maquinas' / nome).resolve()
    if d.get('name') != nome or d.get('VMState') != 'poweroff':
        raise ValueError('Identidade ou estado divergente')
    if pasta.parent != (PASTA_DADOS / 'maquinas').resolve():
        raise ValueError('Pasta invalida')
    cfg = Path(d.get('CfgFile','')).resolve()
    disco = Path(d.get('SATA-0-0','')).resolve()
    if cfg.parent != pasta or disco.parent != pasta or disco.suffix.lower() != '.vdi':
        raise ValueError('Arquivos fora da pasta autorizada')
    if d.get('SATA-1-0') != 'emptydrive' or any(k.startswith('SnapshotUUID') for k in d):
        raise ValueError('Midia ou snapshot presente')
    # Conservative removal: unregister only; preserve disk files for manual recovery.
    with conectar() as c:
        c.execute('BEGIN IMMEDIATE')
        n = c.execute("UPDATE instancias SET estado='em_exclusao', atualizado_em=? WHERE id=? AND proprietario=? AND estado=?", (agora(),identificador,proprietario,r['estado'])).rowcount
        if n != 1:
            raise ValueError('Estado alterado')
        c.execute('INSERT INTO auditoria(instancia_id,operacao,responsavel,resultado,data) VALUES(?,?,?,?,?)',(identificador,'excluir',proprietario,'iniciado',agora()))
    try:
        _executar(['unregistervm',uuid],timeout=60)
        saida = _executar(['list','vms'])
        if uuid.lower() in saida.lower():
            raise RuntimeError('Exclusao nao confirmada')
    except Exception:
        with conectar() as c:
            c.execute("UPDATE instancias SET estado='falha', erro='Exclusao incerta', atualizado_em=? WHERE id=?",(agora(),identificador))
            c.execute('INSERT INTO auditoria(instancia_id,operacao,responsavel,resultado,data) VALUES(?,?,?,?,?)',(identificador,'excluir',proprietario,'falha',agora()))
        raise
    with conectar() as c:
        c.execute("UPDATE instancias SET estado='excluida', preparada=0, erro=NULL, atualizado_em=? WHERE id=?",(agora(),identificador))
        c.execute('INSERT INTO auditoria(instancia_id,operacao,responsavel,resultado,data) VALUES(?,?,?,?,?)',(identificador,'excluir',proprietario,'desregistrada; arquivos preservados',agora()))
    return {'id':identificador,'resultado':'sucesso','estado':'excluida','arquivos_preservados':True}
