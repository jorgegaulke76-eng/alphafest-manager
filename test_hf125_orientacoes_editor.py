"""HF125: orientacoes de campos no editor sem alteracao automatica."""
import ast
import copy
from pathlib import Path
import unittest

from catalogo.catalogo_3d_editor_orientacoes_hf125 import orientacoes_editor_3d


class TestHF125(unittest.TestCase):
    def test_identifica_pendencias_sem_alterar_ficha(self):
        modelo = {
            "nome": "Chaveiro", "imagem_path": "privado/chaveiro.png",
            "catalogo_comercial": {"Preco": "", "Subcategoria": "", "TempoProducao": ""},
        }
        original = copy.deepcopy(modelo)
        resultado = orientacoes_editor_3d(modelo)
        self.assertTrue(resultado["preco_sob_consulta"])
        self.assertEqual(len(resultado["avisos"]), 3)
        self.assertEqual(modelo, original)

    def test_preco_sob_consulta_isolado_nao_exige_correcao(self):
        modelo = {
            "nome": "Modelo", "imagem_path": "private/mini.png",
            "tempo_impressao": "1 h", "descricao": "Modelo impresso",
            "catalogo_comercial": {"Subcategoria": "Chaveiros", "Preco": ""},
        }
        resultado = orientacoes_editor_3d(modelo)
        self.assertEqual(resultado["avisos"], [])
        self.assertTrue(resultado["preco_sob_consulta"])

    def test_editor_reusa_formulario_existente_sem_gravacao_automatica(self):
        src = Path("app.py").read_text(encoding="utf-8")
        ast.parse(src)
        a = src.index('from catalogo.catalogo_3d_editor_orientacoes_hf125 import orientacoes_editor_3d')
        b = src.index('with st.form(f"biblioteca3d_editar_form_{_id_b3d}"', a)
        bloco = src[a:b]
        self.assertIn("orientacoes_editor_3d(modelo_b3d)", bloco)
        self.assertIn("st.warning(", bloco)
        self.assertNotIn("salvar_catalogo(", bloco)
        self.assertNotIn("upload_private_3d_file(", bloco)


if __name__ == "__main__":
    unittest.main()
