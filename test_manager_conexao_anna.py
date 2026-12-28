"""Testes sem rede da entrada do Manager e do atalho de orçamento."""
import ast
from pathlib import Path
from unittest import TestCase
from unittest.mock import Mock, patch

import requests
import cloud_db


class ConexaoAnnaTest(TestCase):
    def test_leitura_unica_sem_escrever_nem_importar_contingencia(self):
        with patch.object(cloud_db, "_config", return_value=("https://local.invalid", "teste")), \
             patch.object(cloud_db, "_SESSION") as session, \
             patch.object(cloud_db, "_read_local", side_effect=AssertionError("leitura local")):
            session.get.return_value.json.return_value = [
                {"key": "config_empresa", "value": {"nome": "Loja"}},
                {"key": "usuarios_config", "value": None},
                {"key": "atendimentos_db", "value": []},
                {"key": "nao_pedido", "value": {}},
            ]
            self.assertEqual(cloud_db.load_startup_documents(), {"config_empresa": {"nome": "Loja"}})
            session.get.assert_called_once()
            session.get.side_effect = requests.ReadTimeout()
            self.assertEqual(cloud_db.load_startup_documents(), {})
            session.post.assert_not_called()

    def test_sessao_pode_verificar_de_novo_sem_perder_o_rascunho(self):
        tree = ast.parse(Path(__file__).with_name("app.py").read_text(encoding="utf-8"))
        functions = {f.name: f for f in tree.body if isinstance(f, ast.FunctionDef)}
        ui = Mock(session_state={"anna_modal_cliente": "Teste"})
        db = Mock()
        db.connection_test.side_effect = [(False, "ReadTimeout"), (True, "OK")]
        scope = {"_cloud_db": db, "st": ui, "time": Mock(), "CONNECTION_CACHE_TTL_SECONDS": 120}
        scope["time"].monotonic.return_value = 20
        exec(compile(ast.Module(body=[functions["connection_test"]], type_ignores=[]), "app.py", "exec"), scope)
        check = scope["connection_test"]
        self.assertFalse(check()[0])
        self.assertFalse(check()[0])
        self.assertTrue(check(force_refresh=True)[0])
        self.assertTrue(check()[0])
        self.assertEqual(db.connection_test.call_count, 2)
        self.assertEqual(ui.session_state["anna_modal_cliente"], "Teste")
        workspace = functions["renderizar_workspace_anna_isolado"]
        self.assertIn("_atalho_novo_orcamento_anna()", ast.unparse(workspace.body[-1]))
