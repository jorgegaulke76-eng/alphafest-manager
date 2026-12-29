"""HF180: layout responsivo dos filtros sem mudar chaves ou regras."""
import ast
from pathlib import Path
import unittest


class FiltrosMobileHF180(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path("operacao/central_oportunidades.py").read_text(encoding="utf-8")
        cls.tree = ast.parse(cls.source)

    def test_busca_em_largura_total_e_filtros_em_duas_colunas(self):
        fonte = self.source
        self.assertIn('busca = st.text_input(', fonte)
        self.assertIn('"Pesquisar oportunidade", key="opp_busca"', fonte)
        self.assertIn('f2, f3 = st.columns(2, gap="small")', fonte)
        self.assertNotIn('f1, f2, f3 = st.columns([2, 1, 1])', fonte)

    def test_filtros_e_logica_preservados(self):
        fonte = self.source
        for termo in (
            'key="opp_canal"', 'key="opp_etapa"',
            'canal != "Todos" and _origem(item) != canal',
            'etapa_f != "Todas" and _etapa(item) != etapa_f',
            'if busca and busca not in texto:', 'lista.sort(',
            'pagina_fila_hf177(lista)',
        ):
            self.assertIn(termo, fonte)

    def test_acoes_manuais_nao_alteradas(self):
        fonte = self.source
        for chave in ("opp_salvar_", "opp_convite_enviado_", "opp_migrou_",
                      "opp_descartar_", "opp_orcamento_", "opp_venda_"):
            self.assertIn(chave, fonte)
        self.assertIn("disabled=not _tem_venda_confirmada", fonte)


if __name__ == "__main__":
    unittest.main()
