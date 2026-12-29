"""HF98: preenchimento conservador dos dados comerciais de modelos 3D."""
import ast
from pathlib import Path
import unittest
from catalogo.biblioteca_3d_ficha_service import ficha_sugerida, aplicar_sugestoes


class TestHF98Ficha(unittest.TestCase):
    def test_campos_sugeridos(self):
        dados=ficha_sugerida("CHAVEIRO_HARRY-POTTER.3mf")
        self.assertEqual(dados["nome"], "CHAVEIRO HARRY POTTER")
        self.assertEqual(dados["subcategoria"], "CHAVEIROS 3D")
        self.assertIn("CHAVEIRO HARRY POTTER",dados["descricao_curta"])
        self.assertIn("sob encomenda",dados["descricao_completa"])
        self.assertIn("impressão 3D",dados["palavras_chave"])
        self.assertNotIn("preco",dados)
        self.assertNotIn("material",dados)

    def test_mantem_textos_personalizados(self):
        keys={"nome":"n","descricao_curta":"d","descricao_completa":"c"}
        state={"n":"Meu nome","d":"Minha descricao","c":""}
        aplicar_sugestoes(state,keys,{"nome":"Novo","descricao_curta":"Automatica","descricao_completa":"Completa"},"auto_")
        self.assertEqual(state["n"],"Meu nome")
        self.assertEqual(state["d"],"Minha descricao")
        self.assertEqual(state["c"],"Completa")
        aplicar_sugestoes(state,keys,{"nome":"Outro","descricao_curta":"Novo auto","descricao_completa":"Outra completa"},"auto_")
        self.assertEqual(state["n"],"Meu nome")
        self.assertEqual(state["d"],"Minha descricao")
        self.assertEqual(state["c"],"Outra completa")

    def test_integra_sem_mexer_preco_custo_material_tempo(self):
        src=Path(__file__).with_name("app.py").read_text(encoding="utf-8")
        ast.parse(src)
        start=src.index('with st.expander("➕ Salvar novo modelo 3D"')
        form=src.index('with st.form("biblioteca_3d_novo_form"',start)
        pre=src[start:form]
        self.assertIn("_b3d_aplicar_sugestoes(",pre)
        for field in ('"nome"','"subcategoria"','"descricao_curta"','"descricao_completa"','"palavras_chave"'):
            self.assertIn(field,pre)
        for field in ('"preco"','"custo"','"material"','"tempo_producao"'):
            self.assertNotIn(field,pre[pre.index('_b3d_campos_auto = {'):pre.index('_b3d_arquivo_assinatura')])
        self.assertIn('key=_b3d_campos_auto["nome"]',src[form:form+1800])
        self.assertIn('key=_b3d_campos_auto["descricao_completa"]',src[form:form+2100])


if __name__=="__main__":
    unittest.main()
