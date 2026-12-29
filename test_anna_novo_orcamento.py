"""Regressão da abertura do orçamento da Anna, sem credenciais ou dados reais."""
import ast
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

APP = Path(__file__).resolve().with_name("app.py")


class NovoOrcamentoAnnaTest(unittest.TestCase):
    def test_atalho_usa_fragmento_sem_recarregar_central(self):
        # O AppTest simula uma execução completa ao clicar. Verifique também
        # o limite de reexecução que o navegador recebe do Streamlit.
        tree = ast.parse(APP.read_text(encoding="utf-8"))
        func = next(f for f in tree.body if isinstance(f, ast.FunctionDef)
                    and f.name == "_atalho_novo_orcamento_anna")
        self.assertIn("st.fragment", [ast.unparse(d) for d in func.decorator_list])
        calls = [ast.unparse(n.func) for n in ast.walk(func) if isinstance(n, ast.Call)]
        self.assertIn("dialog_orcamento_anna", calls)
        self.assertNotIn("carregar_historico", calls)
        self.assertNotIn("st.rerun", calls)

    def test_anna_consegue_abrir_e_retomar_campos(self):
        import requests
        from streamlit.testing.v1 import AppTest
        from marketing import alpha_live
        import cloud_db

        with tempfile.TemporaryDirectory() as root, \
             patch.dict(os.environ, {"SUPABASE_URL": "", "SUPABASE_KEY": "", "SUPABASE_SERVICE_KEY": ""}), \
             patch.object(requests.Session, "request", side_effect=requests.ConnectionError("offline")), \
             patch.object(cloud_db, "online_configured", return_value=False), \
             patch.object(alpha_live, "registrar_atividade") as presenca:
            previous = Path.cwd()
            try:
                os.chdir(root)
                app = AppTest.from_file(str(APP), default_timeout=45)
                app.session_state["usuario_atual_fallback"] = "Anna"
                app.run()
                self.assertFalse(app.exception)
                app.button(key="anna_novo_orcamento").click().run()
                self.assertFalse(app.exception)
                self.assertFalse(app.text_input(key="anna_modal_cliente").disabled)
                self.assertFalse(app.text_input(key="anna_modal_prod_1_livre").disabled)
                self.assertTrue(any(c.args[1] == "Digitando novo orçamento" for c in presenca.call_args_list))
                app.text_input(key="anna_modal_cliente").input("Cliente de teste")
                app.text_input(key="anna_modal_evento").input("Evento local")
                app.text_input(key="anna_modal_prod_1_livre").input("Peça livre")
                app.button(key="anna_novo_orcamento").click().run()
                self.assertFalse(app.exception)
                self.assertEqual(app.text_input(key="anna_modal_cliente").value, "Cliente de teste")
                self.assertEqual(app.text_input(key="anna_modal_evento").value, "Evento local")
                self.assertEqual(app.text_input(key="anna_modal_prod_1_livre").value, "Peça livre")
            finally:
                os.chdir(previous)
