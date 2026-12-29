"""HF113: o operador escolhe o modelo antes do registro manual."""
import ast
from pathlib import Path
import unittest

class TestHF113Integracao(unittest.TestCase):
    def test_selecao_opcional_e_persistencia_explicita(self):
        s=Path("operacao/central_oportunidades.py").read_text(encoding="utf-8")
        ast.parse(s)
        start=s.index("# HF113: seletor opcional")
        end=s.index('url = st.text_input("Link do conteúdo"',start)
        bloco=s[start:end]
        self.assertIn("opcoes_modelos_3d(catalogo_produtos)", bloco)
        self.assertIn("Não alterar produto informado", bloco)
        self.assertIn("Usar modelo 3D selecionado", bloco)
        self.assertIn("st.session_state[_produto_key_hf113] = _seletor_3d_hf113", bloco)
        self.assertIn('produto = s4.text_input("Produto relacionado", key=_produto_key_hf113)', bloco)
        for proibido in ("salvar_atendimentos(", "abrir_orcamento(", "_evento(", "save_document("):
            self.assertNotIn(proibido,bloco)
        self.assertIn('"produto_interesse": produto.strip()',s)
        self.assertIn('if b1.button("💾 Salvar"',s)

if __name__=="__main__":
    unittest.main()
