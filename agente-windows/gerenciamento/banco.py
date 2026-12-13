import sqlite3
from contextlib import contextmanager

from gerenciamento.configuracao import BANCO, PASTA_DADOS, PASTA_ISOS


@contextmanager
def conectar():
    PASTA_DADOS.mkdir(parents=True, exist_ok=True)

    conexao = sqlite3.connect(BANCO, timeout=15)
    conexao.row_factory = sqlite3.Row

    try:
        conexao.execute("PRAGMA foreign_keys = ON")
        yield conexao
        conexao.commit()
    except Exception:
        conexao.rollback()
        raise
    finally:
        conexao.close()


def inicializar_banco():
    PASTA_ISOS.mkdir(parents=True, exist_ok=True)

    with conectar() as conexao:
        conexao.executescript("""
            CREATE TABLE IF NOT EXISTS instancias (
                id TEXT PRIMARY KEY,
                operacao_id TEXT NOT NULL UNIQUE,
                vbox_uuid TEXT UNIQUE,
                nome TEXT NOT NULL UNIQUE,
                proprietario TEXT NOT NULL,
                usuario TEXT NOT NULL,
                perfil TEXT NOT NULL,
                estado TEXT NOT NULL CHECK (
                    estado IN (
                        'solicitada',
                        'em_criacao',
                        'iniciando',
                        'disponivel',
                        'desligada',
                        'falha',
                        'em_exclusao',
                        'excluida'
                    )
                ),
                imagem_base TEXT NOT NULL,
                ip TEXT,
                erro TEXT,
                criado_em TEXT NOT NULL,
                atualizado_em TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS auditoria (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                instancia_id TEXT NOT NULL,
                operacao TEXT NOT NULL,
                responsavel TEXT NOT NULL,
                resultado TEXT NOT NULL,
                data TEXT NOT NULL,
                FOREIGN KEY (instancia_id)
                    REFERENCES instancias(id)
            );

            CREATE INDEX IF NOT EXISTS idx_instancias_proprietario
                ON instancias(proprietario);

            CREATE INDEX IF NOT EXISTS idx_instancias_estado
                ON instancias(estado);
        """)


        conexao.execute("BEGIN IMMEDIATE")

        colunas = {
            r["name"]
            for r in conexao.execute("PRAGMA table_info(instancias)")
        }

        if "porta_rdp" not in colunas:
            conexao.execute("""
                ALTER TABLE instancias
                ADD COLUMN porta_rdp INTEGER
                CHECK (porta_rdp BETWEEN 1024 AND 65535)
            """)

        if "preparada" not in colunas:
            conexao.execute("""
                ALTER TABLE instancias
                ADD COLUMN preparada INTEGER NOT NULL DEFAULT 0
                CHECK (preparada IN (0, 1))
            """)

        conexao.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS idx_porta_rdp
            ON instancias(porta_rdp)
            WHERE estado != 'excluida'
        """)
