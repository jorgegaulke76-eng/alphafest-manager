"""HF134: sequencia manual de revisao dos produtos 3D pendentes."""
import ast
import copy
from pathlib import Path
import unittest
from catalogo.catalogo_3d_proximo_pendente_hf134 import proximo_produto_pendente_3d


class TestHF134(unittest.TestCase):
    def test_proximo_usa_ordem_visual_sem_id_duplicado(self):
        linhas = [
            {"ID": "a", "Prioridade": "Sem pendencia obrigatoria"},
            {"ID": "b", "Prioridade": "Sincronizacao"},
            {"ID": "c", "Prioridade": "Ficha comercial"},
            {"ID": "c", "Prioridade": "Ficha comercial"},
            {"ID": "d", "Prioridade": "Sincronizacao e ficha"},
            {"ID": "duplicado", "Prioridade": "Ficha comercial"},
            {"ID": "", "Prioridade": "Ficha comercial"},
        ]
        original = copy.deepcopy(linhas)
        validos = {"a": "A", "b": "B", "c": "C", "d": "D"}
        self.assertEqual(proximo_produto_pendente_3d(linhas, validos), "b")
        self.assertEqual(proximo_produto_pendente_3d(linhas, validos, "b"), "c")
        self.assertEqual(proximo_produto_pendente_3d(linhas, validos, "c"), "d")
        self.assertEqual(proximo_produto_pendente_3d(linhas, validos, "d"), "")
        self.assertEqual(proximo_produto_pendente_3d(linhas, validos, "fora"), "b")
        self.assertEqual(linhas, original)

    def test_vazio_e_conferidos(self):
        self.assertEqual(proximo_produto_pendente_3d(None, {}), "")
        self.assertEqual(proximo_produto_pendente_3d([
            {"ID": "x", "Prioridade": "Sem pendencia obrigatoria"},
        ], {"x": "X"}), "")

    def test_ui_abre_editor_sem_salvar_e_registra_progresso_so_no_sucesso(self):
        src = Path("app.py").read_text(encoding="utf-8")
        ast.parse(src)
        a = src.index('with st.expander("📋 Central de Pendências do Catálogo 3D (HF123)"')
        b = src.index('if st.button("🔄 Sincronizar Catálogo 3D → Propostas e Site"', a)
        central = src[a:b]
        self.assertIn('proximo_produto_pendente_3d(', central)
        self.assertIn('hf134_abrir_proximo_pendente', central)
        self.assertIn('st.session_state["_biblioteca3d_editar_id"] = proximo_id_hf134', central)
        self.assertNotIn('salvar_catalogo(', central)
        a = src.index('if salvar_ed_b3d:')
        b = src.index('if publicar_b3d:', a)
        salvar = src[a:b]
        self.assertLess(
            salvar.index('if _ok_cat_ed_b3d and salvar_catalogo(_cat_ed_b3d):'),
            salvar.index('st.session_state["_biblioteca3d_ultimo_revisado_hf134"] = _id_b3d'),
        )
        a = src.index('if cancelar_ed_b3d:')
        b = src.index('if salvar_ed_b3d:', a)
        self.assertNotIn('_biblioteca3d_ultimo_revisado_hf134', src[a:b])


if __name__ == "__main__":
    unittest.main()
