import unittest
import tempfile
import uuid
from pathlib import Path
from unittest.mock import patch
from contextlib import ExitStack

from gerenciamento import banco, exclusao, recuperacao
from gerenciamento.configuracao import BASE_UUID


class TesteLaboratorio(unittest.TestCase):

    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)

        temp = self.stack.enter_context(
            tempfile.TemporaryDirectory()
        )

        self.pasta = Path(temp)
        self.db = self.pasta / "teste.sqlite3"

        self.stack.enter_context(
            patch.object(banco, "BANCO", self.db)
        )
        self.stack.enter_context(
            patch.object(banco, "PASTA_DADOS", self.pasta)
        )
        self.stack.enter_context(
            patch.object(banco, "PASTA_ISOS", self.pasta / "isos")
        )
        self.stack.enter_context(
            patch.object(exclusao, "PASTA_DADOS", self.pasta)
        )

        self.inventario = self.stack.enter_context(
            patch.object(recuperacao, "listar_maquinas", return_value=[])
        )
        banco.inicializar_banco()

        self.id = str(uuid.uuid4())
        self.vm = str(uuid.uuid4())
        self.nome = "lab-teste-seguro"
        self.dono = "leonardo"

        self.dir_vm = self.pasta / "maquinas" / self.nome
        self.dir_vm.mkdir(parents=True)

        self.cfg = self.dir_vm / "teste.vbox"
        self.disco = self.dir_vm / "teste.vdi"

        self.cfg.touch()
        self.disco.touch()

        with banco.conectar() as c:
            c.execute("""
                INSERT INTO instancias (
                    id, operacao_id, vbox_uuid, nome,
                    proprietario, usuario, perfil, estado,
                    imagem_base, criado_em, atualizado_em,
                    preparada
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                self.id, str(uuid.uuid4()), self.vm,
                self.nome, self.dono, "aluno01",
                "basico", "desligada", BASE_UUID,
                "2026-12-12", "2026-12-12", 1
            ))

        self.info = {
            "name": self.nome,
            "VMState": "poweroff",
            "CfgFile": str(self.cfg),
            "SATA-0-0": str(self.disco),
            "SATA-1-0": "emptydrive"
        }

        self.informacoes = self.stack.enter_context(
            patch.object(exclusao, "_informacoes",
                         return_value=self.info)
        )

        self.executar = self.stack.enter_context(
            patch.object(exclusao, "_executar",
                         return_value="")
        )

    def estado(self):
        with banco.conectar() as c:
            return c.execute(
                "SELECT estado FROM instancias WHERE id=?",
                (self.id,)
            ).fetchone()[0]

    def alterar_estado(self, estado):
        with banco.conectar() as c:
            c.execute(
                "UPDATE instancias SET estado=? WHERE id=?",
                (estado, self.id)
            )

    def test_banco_integro(self):
        with banco.conectar() as c:
            self.assertEqual(
                c.execute("PRAGMA integrity_check").fetchone()[0],
                "ok"
            )

    def test_maquina_ligada_bloqueada(self):
        self.info["VMState"] = "running"
        with self.assertRaises(ValueError):
            exclusao.excluir_instancia(self.id, self.dono)
        self.executar.assert_not_called()

    def test_proprietario_invalido(self):
        with self.assertRaises((ValueError, PermissionError)):
            exclusao.excluir_instancia(self.id, "outro")
        self.executar.assert_not_called()

    def test_maquina_protegida(self):
        with banco.conectar() as c:
            c.execute(
                "UPDATE instancias SET vbox_uuid=? WHERE id=?",
                (BASE_UUID, self.id)
            )
        with self.assertRaises(ValueError):
            exclusao.excluir_instancia(self.id, self.dono)
        self.executar.assert_not_called()

    def test_exclusao_controlada(self):
        r = exclusao.excluir_instancia(self.id, self.dono)
        self.assertEqual(r["estado"], "excluida")
        self.assertEqual(self.estado(), "excluida")
        self.assertTrue(self.disco.exists())
        self.assertTrue(self.cfg.exists())
        self.executar.assert_any_call(
            ["unregistervm", self.vm], timeout=60
        )

    def test_falha_exclusao(self):
        self.executar.side_effect = RuntimeError("Falha simulada")
        with self.assertRaises(RuntimeError):
            exclusao.excluir_instancia(self.id, self.dono)
        self.assertEqual(self.estado(), "falha")

    def test_recuperacao_criacao(self):
        self.alterar_estado("em_criacao")
        recuperacao.recuperar_operacoes()
        self.assertEqual(self.estado(), "falha")

    def test_recuperacao_inventario_indisponivel(self):
        self.alterar_estado("em_exclusao")
        self.inventario.side_effect = RuntimeError("indisponivel")
        recuperacao.recuperar_operacoes()
        self.assertEqual(self.estado(), "falha")

    def test_recuperacao_exclusao(self):
        self.alterar_estado("em_exclusao")
        recuperacao.recuperar_operacoes()
        self.assertEqual(self.estado(), "falha")


if __name__ == "__main__":
    unittest.main(verbosity=2)
