"""HF124: abrir o formulario existente sem criar produtos ou alterar o banco."""
import ast
import copy
from pathlib import Path
import unittest

from catalogo.catalogo_3d_editor_hf124 import ids_editaveis, priorizar_modelo_para_edicao


class TestHF124(unittest.TestCase):
    def test_prioriza_por_id_sem_duplicar_e_sem_mutar(self):
        modelos = [
            {"id": "a", "nome": "Gato Felix"},
            {"id": "b", "nome": "Groot"},
            {"id": "c", "nome": "Harry Potter"},
        ]
        filtrados = [modelos[0], modelos[1]]
        antes = copy.deepcopy((modelos, filtrados))
        resultado = priorizar_modelo_para_edicao(filtrados, modelos, "c")
        self.assertEqual([x["id"] for x in resultado], ["c", "a", "b"])
        self.assertEqual((modelos, filtrados), antes)
        self.assertEqual([x["id"] for x in priorizar_modelo_para_edicao(
            modelos, modelos, "b"
        )], ["b", "a", "c"])

    def test_id_ausente_ou_duplicado_nao_abre_editor(self):
        modelos = [
            {"id": "a", "nome": "A"},
            {"id": "a", "nome": "Outro A"},
            {"id": "", "nome": "Sem ID"},
            {"id": "b", "nome": "B"},
        ]
        self.assertEqual(ids_editaveis(modelos), {"b": "B"})
        self.assertEqual(priorizar_modelo_para_edicao([modelos[3]], modelos, "a"),
                         [modelos[3]])
        self.assertEqual(priorizar_modelo_para_edicao([modelos[3]], modelos, "z"),
                         [modelos[3]])

    def test_central_reusa_editor_e_nao_salva(self):
        src = Path("app.py").read_text(encoding="utf-8")
        ast.parse(src)
        inicio = src.index('with st.expander("📋 Central de Pendências do Catálogo 3D (HF123)"')
        fim = src.index('if st.button("🔄 Sincronizar Catálogo 3D → Propostas e Site"', inicio)
        bloco = src[inicio:fim]
        self.assertIn('ids_editaveis(biblioteca_b3d)', bloco)
        self.assertIn('st.session_state["_biblioteca3d_editar_id"] = escolha_hf124', bloco)
        self.assertNotIn("salvar_catalogo(", bloco)
        self.assertNotIn("salvar_biblioteca_3d(", bloco)
        self.assertIn('priorizar_modelo_para_edicao(', src)
        self.assertIn('if st.session_state.get("_biblioteca3d_editar_id") == _id_b3d:', src)
        self.assertIn('with st.form(f"biblioteca3d_editar_form_{_id_b3d}"', src)


if __name__ == "__main__":
    unittest.main()
