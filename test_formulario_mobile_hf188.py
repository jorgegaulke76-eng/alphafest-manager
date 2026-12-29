"""HF188: verificar campos legiveis e integridade das acoes da Central."""
import ast
from pathlib import Path
import unittest


class FormularioMobileHF188(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path("operacao/central_oportunidades.py").read_text(encoding="utf-8")
        ast.parse(cls.source)
        cls.formulario = cls.source[
            cls.source.index('                # HF188: campos da ficha'):
            cls.source.index('                mensagem_convite = (')
        ]

    def test_campos_principais_em_largura_total(self):
        self.assertIn('esq, dir_ = st.container(), st.container()', self.formulario)
        self.assertIn('s1, s2 = st.container(), st.container()', self.formulario)
        self.assertIn('s3, s4 = st.container(), st.container()', self.formulario)
        self.assertNotIn('st.columns([2, 1])', self.formulario)
        self.assertNotIn('s1, s2 = st.columns(2)', self.formulario)
        self.assertNotIn('s3, s4 = st.columns(2)', self.formulario)

    def test_preserva_campos_e_chaves(self):
        for key in ('opp_etapa_', 'opp_motivo_', 'opp_wa_', 'opp_tipo_',
                    'opp_titulo_', 'opp_camp_', 'opp_prod_', 'opp_url_',
                    'opp_modelo_3d_hf113_', 'opp_usar_3d_hf113_'):
            self.assertIn(key, self.formulario)

    def test_preserva_bloqueios_e_saves(self):
        for key in ('opp_salvar_', 'opp_convite_enviado_', 'opp_migrou_',
                    'opp_descartar_', 'opp_orcamento_', 'opp_venda_'):
            self.assertIn(key, self.source)
        self.assertIn('disabled=not _tem_venda_confirmada(item, propostas_map)', self.source)
        self.assertIn('salvar_atendimentos(dados_at)', self.source)
        self.assertIn('if situacao_id_hf181 != "seguro":', self.source)


if __name__ == "__main__":
    unittest.main()
