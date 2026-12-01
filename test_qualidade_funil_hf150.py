"""HF150 — testes sem banco nem rede."""
import copy
import unittest
from qualidade_funil_hf150 import avaliar_qualidade_funil_hf150
from funil_comercial_hf148 import diagnostico_funil_hf148


class QualidadeHF150(unittest.TestCase):
    def test_base_limpida_sem_taxa_inventada(self):
        historico = [{"numero_proposta":"1","aprovado":True},
                     {"numero_proposta":"2","enviado":True},
                     {"numero_proposta":"3","status_comercial":"recusado"}]
        before = copy.deepcopy(historico)
        res = avaliar_qualidade_funil_hf150(diagnostico_funil_hf148(historico))
        self.assertEqual(res["estado"],"sem_alertas_estruturais")
        self.assertFalse(res["taxa_conversao_disponivel"])
        self.assertEqual(historico,before)

    def test_duplicata_e_registro_invalido_pedem_revisao(self):
        data = [{"numero_proposta":"1"},{"numero_proposta":"1"},
                {"numero_proposta":""},None]
        res = avaliar_qualidade_funil_hf150(diagnostico_funil_hf148(data))
        self.assertEqual(res["estado"],"revisao_necessaria")
        self.assertEqual(res["conferencias"],3)

    def test_contagens_inconsistentes_bloqueiam(self):
        r = diagnostico_funil_hf148([{"numero_proposta":"1"}])
        r["abertas_nao_aprovadas"] = 7
        self.assertEqual(avaliar_qualidade_funil_hf150(r)["estado"],"dados_inconsistentes")

    def test_entrada_invalida_e_ausente(self):
        for data in (None, {}, {"total_identificadas":True}):
            self.assertEqual(avaliar_qualidade_funil_hf150(data)["estado"],"dados_insuficientes")

    def test_vazio_nao_significa_100_por_cento_conversao(self):
        res = avaliar_qualidade_funil_hf150(diagnostico_funil_hf148([]))
        self.assertEqual(res["estado"],"sem_propostas_identificadas")
        self.assertFalse(res["taxa_conversao_disponivel"])


if __name__ == "__main__":
    unittest.main()
