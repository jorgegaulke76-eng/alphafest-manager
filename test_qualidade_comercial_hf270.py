"""Testes isolados da HF270, sem dependencias externas nem dados reais."""
import unittest
from qualidade_comercial_hf270 import (
    cobertura_custos_catalogo,
    registrar_primeira_resposta_manual,
    resumo_primeira_resposta,
)


class QualidadeComercialHF270Tests(unittest.TestCase):
    def test_registro_de_resposta_exige_confirmacao_e_e_unico(self):
        item = {"id": "at-01", "criado_em": "09/12/2026 09:00"}
        self.assertTrue(registrar_primeira_resposta_manual(item, "09/12/2026 10:30", "WhatsApp"))
        self.assertFalse(registrar_primeira_resposta_manual(item, "09/12/2026 11:00", "Instagram"))
        self.assertEqual(item["primeira_resposta_canal"], "WhatsApp")
        self.assertEqual(item["primeira_resposta_em"], "09/12/2026 10:30")
        self.assertTrue(item["primeira_resposta_confirmada"])

    def test_nao_inventa_resposta_ao_mudar_etapa(self):
        dados = [
            {"id": "a", "criado_em": "09/12/2026 09:00", "etapa_captacao": "Migrou para WhatsApp"},
            {"id": "b", "criado_em": "2026-12-09T12:00:00Z", "primeira_resposta_confirmada": True,
             "primeira_resposta_em": "09/12/2026 10:30"},
        ]
        resumo = resumo_primeira_resposta(dados)
        self.assertEqual(resumo["respostas_confirmadas"], 1)
        self.assertEqual(resumo["sem_registro"], 1)
        self.assertEqual(resumo["mediana_minutos"], 90)

    def test_sem_metricas_quando_falta_evidencia(self):
        resumo = resumo_primeira_resposta([{"id": "a", "criado_em": "09/12/2026 09:00"}])
        self.assertIsNone(resumo["mediana_minutos"])
        self.assertEqual(resumo["respostas_confirmadas"], 0)

    def test_ids_ambiguos_e_cronologia_invalida(self):
        itens = [
            {"id": "duplicado", "criado_em": "09/12/2026 09:00",
             "primeira_resposta_em": "09/12/2026 09:10", "primeira_resposta_confirmada": True},
            {"id": "duplicado", "criado_em": "09/12/2026 09:00",
             "primeira_resposta_em": "09/12/2026 09:10", "primeira_resposta_confirmada": True},
            {"id": "valido", "criado_em": "09/12/2026 10:00",
             "primeira_resposta_em": "09/12/2026 09:59", "primeira_resposta_confirmada": True},
        ]
        resumo = resumo_primeira_resposta(itens)
        self.assertEqual(resumo["ids_ambiguos"], 1)
        self.assertEqual(resumo["datas_invalidas"], 1)
        self.assertIsNone(resumo["mediana_minutos"])

    def test_custo_cadastrado_nao_se_converte_em_margem(self):
        produtos = [
            {"Ativo": True, "Nome": "Caixa", "Preco": "25,00", "Custo": ""},
            {"Ativo": True, "Nome": "Topo", "Preco": 20, "Custo": 5},
            {"Ativo": True, "Nome": "Tag", "Preco": "7,00", "Custo": 0},
            {"Ativo": False, "Nome": "Inativo", "Preco": 20, "Custo": 5},
        ]
        resumo = cobertura_custos_catalogo(produtos)
        self.assertEqual(resumo["produtos_ativos"], 3)
        self.assertEqual(resumo["com_custo_cadastrado"], 1)
        self.assertEqual(resumo["sem_custo_valido"], 2)
        self.assertEqual(resumo["com_preco_sem_custo"], 2)
        self.assertNotIn("margem", resumo)


if __name__ == "__main__":
    unittest.main()
