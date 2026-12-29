"""HF158: testes de politica sintetica de destino, sem rede."""
import copy
import unittest
from backup.destino_backup_hf158 import avaliar_destino_hf158, REQUIRED


class DestinoBackupHF158(unittest.TestCase):
    def setUp(self):
        self.politica = {k: True for k in REQUIRED}
        self.politica["dias_retencao"] = 30

    def test_politica_completa_apenas_apta_a_revisao(self):
        antes = copy.deepcopy(self.politica)
        r = avaliar_destino_hf158(self.politica)
        self.assertTrue(r["apto_para_revisao"])
        self.assertEqual(r["pendencias"], [])
        self.assertEqual(r["dias_retencao"], 30)
        self.assertFalse(r["destino_real_verificado"])
        self.assertFalse(r["backup_executado"])
        self.assertEqual(self.politica, antes)

    def test_ausencia_de_controles_bloqueia(self):
        for campo in REQUIRED:
            p = dict(self.politica)
            del p[campo]
            r = avaliar_destino_hf158(p)
            self.assertFalse(r["apto_para_revisao"])
            self.assertIn(campo, r["pendencias"])

    def test_valores_nao_booleanos_nao_passam(self):
        for valor in ("true", 1, None, [], {}):
            p = dict(self.politica)
            p["acesso_privado"] = valor
            r = avaliar_destino_hf158(p)
            self.assertFalse(r["apto_para_revisao"])

    def test_retencao_precisa_ser_inteiro_positivo(self):
        for valor in (None, 0, -1, 3651, 7.0, True, "30"):
            p = dict(self.politica)
            p["dias_retencao"] = valor
            r = avaliar_destino_hf158(p)
            self.assertFalse(r["apto_para_revisao"])
            self.assertIn("dias_retencao_valido", r["pendencias"])

    def test_sem_politica_falha_fechado(self):
        for p in (None, {}, [], False):
            r = avaliar_destino_hf158(p)
            self.assertFalse(r["apto_para_revisao"])
            self.assertFalse(r["destino_real_verificado"])
            self.assertFalse(r["backup_executado"])


if __name__ == "__main__":
    unittest.main()
