"""HF185: conferencias offline de propostas sem envio e retornos."""
import ast
import copy
from pathlib import Path
import unittest
from historico_unico_hf185 import filtrar_propostas_unicas_hf185
from retornos_sem_envio_hf63 import listar_sem_registro_envio


class HistoricoUnicoHF185(unittest.TestCase):
    def test_isola_todas_ocorrencias_ambiguas_independente_da_ordem(self):
        fichas = [
            {"numero_proposta": " A ", "enviado": False},
            {"numero_proposta": "A", "enviado": True},
            {"numero_proposta": "B", "enviado": False},
            {"numero_proposta": "C", "enviado": True},
            {"numero_proposta": None},
            123,
        ]
        original = copy.deepcopy(fichas)
        for registros in (fichas, list(reversed(fichas))):
            r = filtrar_propostas_unicas_hf185(registros)
            self.assertEqual({p["numero_proposta"] for p in r["propostas"]}, {"B", "C"})
            self.assertEqual(r["numeros_ambiguos"], 1)
            self.assertEqual(r["registros_repetidos"], 2)
            self.assertEqual(r["sem_numero"], 1)
            self.assertEqual(r["invalidos"], 1)
            self.assertEqual([p["numero_proposta"] for p in listar_sem_registro_envio(registros)], ["B"])
        self.assertEqual(fichas, original)

    def test_preserva_legados_com_numero_unico(self):
        dados = [{"numero_proposta": "L1", "enviado": False},
                 {"numero_proposta": "L2", "enviado": True}]
        self.assertEqual([p["numero_proposta"] for p in listar_sem_registro_envio(dados)], ["L1"])
        self.assertEqual(len(filtrar_propostas_unicas_hf185(dados)["propostas"]), 2)

    def test_interface_filtra_antes_de_montar_retornos(self):
        source = Path("operacao/central_oportunidades.py").read_text(encoding="utf-8")
        ast.parse(source)
        self.assertIn('historico_seguro_hf185 = filtro_hf185["propostas"]', source)
        self.assertIn('montar_retornos_comerciais(historico_seguro_hf185, hoje, limite=200)', source)
        self.assertIn('filtro_hf185["numeros_ambiguos"]', source)
        self.assertIn('filtrar_propostas_unicas_hf185(historico)', source)


if __name__ == "__main__":
    unittest.main()
