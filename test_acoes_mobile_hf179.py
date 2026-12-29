"""HF179: garantir preservacao das ações e controles ao reorganizar layout."""
import ast
from pathlib import Path
import unittest


class AcoesMobileHF179(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fonte = Path("operacao/central_oportunidades.py").read_text(encoding="utf-8")
        cls.arvore = ast.parse(cls.fonte)

    def test_pares_em_vez_de_quatro_colunas(self):
        fonte = self.fonte
        self.assertIn('b1, b2 = st.columns(2, gap="small")', fonte)
        self.assertIn('b3, b4 = st.columns(2, gap="small")', fonte)
        self.assertIn('r1, r2 = st.columns(2, gap="small")', fonte)
        self.assertIn('r3, _espaco_hf179 = st.columns(2, gap="small")', fonte)
        self.assertNotIn('b1, b2, b3, b4 = st.columns(4)', fonte)
        self.assertNotIn('r1, r2, r3 = st.columns(3)', fonte)

    def test_todas_acoes_preservadas(self):
        fonte = self.fonte
        for texto in (
            'key=f"opp_salvar_{item.get(\'id\')}"',
            'key=f"opp_convite_enviado_{item.get(\'id\')}"',
            'key=f"opp_migrou_{item.get(\'id\')}"',
            'key=f"opp_descartar_{item.get(\'id\')}"',
            'key=f"opp_recusar_{item.get(\'id\')}"',
            'key=f"opp_orcamento_{item.get(\'id\')}"',
            'key=f"opp_venda_{item.get(\'id\')}"',
        ):
            self.assertIn(texto, fonte)

    def test_bloqueios_mantidos(self):
        fonte = self.fonte
        self.assertIn('disabled=not _tem_orcamento_vinculado(item, propostas_map)', fonte)
        self.assertIn('disabled=not _tem_venda_confirmada(item, propostas_map)', fonte)
        self.assertIn('salvar_atendimentos(dados_at)', fonte)
        self.assertIn('abrir_orcamento({', fonte)


if __name__ == "__main__":
    unittest.main()
