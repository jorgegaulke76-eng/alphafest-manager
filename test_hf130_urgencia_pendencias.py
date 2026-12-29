"""HF130: ordenacao consultiva e visual das pendencias 3D."""
import ast
import copy
from pathlib import Path
import unittest
from catalogo.catalogo_3d_central_pendencias_hf123 import (
    ordenar_pendencias_por_urgencia_3d, urgencia_pendencia_3d
)


class TestHF130(unittest.TestCase):
    def test_prioriza_combinadas_e_preserva_ordem_nos_empates(self):
        linhas = [
            {"ID": "ok", "Prioridade": "Sem pendencia obrigatoria"},
            {"ID": "sync", "Prioridade": "Sincronizacao"},
            {"ID": "ficha1", "Prioridade": "Ficha comercial", "Campos comerciais pendentes": 1},
            {"ID": "dupla", "Prioridade": "Sincronizacao e ficha", "Campos comerciais pendentes": 2},
            {"ID": "ficha2", "Prioridade": "Ficha comercial", "Campos comerciais pendentes": 3},
            {"ID": "ficha3", "Prioridade": "Ficha comercial", "Campos comerciais pendentes": 3},
        ]
        original = copy.deepcopy(linhas)
        ordenadas = ordenar_pendencias_por_urgencia_3d(linhas)
        self.assertEqual(
            [x["ID"] for x in ordenadas],
            ["dupla", "ficha2", "ficha3", "ficha1", "sync", "ok"]
        )
        self.assertEqual(linhas, original)
        self.assertEqual(urgencia_pendencia_3d(ordenadas[0]), "Alta")
        self.assertEqual(urgencia_pendencia_3d(ordenadas[-1]), "Conferida")

    def test_dados_invalidos_e_lista_vazia(self):
        self.assertEqual(ordenar_pendencias_por_urgencia_3d(None), [])
        self.assertEqual(len(ordenar_pendencias_por_urgencia_3d([None, {}, 42])), 1)
        self.assertEqual(urgencia_pendencia_3d({}), "Revisar classificacao")

    def test_ui_preserva_busca_filtros_e_editor(self):
        src = Path("app.py").read_text(encoding="utf-8")
        ast.parse(src)
        a = src.index('with st.expander("📋 Central de Pendências do Catálogo 3D (HF123)"')
        b = src.index('if st.button("🔄 Sincronizar Catálogo 3D → Propostas e Site"', a)
        bloco = src[a:b]
        self.assertIn("hf130_ordenar_urgencia", bloco)
        self.assertIn("ordenar_pendencias_por_urgencia_3d(linhas_visiveis_hf123)", bloco)
        self.assertIn('"Urgência HF130": urgencia_pendencia_3d', bloco)
        self.assertLess(bloco.index("filtrar_pendencias_3d("),
                        bloco.index("ordenar_pendencias_por_urgencia_3d("))
        self.assertLess(bloco.index("ordenar_pendencias_por_urgencia_3d("),
                        bloco.index("linhas_editaveis_hf124 ="))
        self.assertNotIn("salvar_catalogo(", bloco)
        self.assertNotIn("upload_private_3d_file(", bloco)


if __name__ == "__main__":
    unittest.main()
