"""HF106: simulador sem gravar ou inventar valores de producao."""
import unittest
from decimal import Decimal
from catalogo.biblioteca_3d_custos_service import simular_custo_3d, Calculo3DError


class TestHF106(unittest.TestCase):
    def parametros(self):
        return dict(peso_gramas="100", custo_filamento_kg="100",
                    horas_impressao="2", potencia_media_watts="100",
                    tarifa_kwh="1", custo_maquina_hora="2",
                    minutos_mao_obra="30", custo_mao_obra_hora="20",
                    consumiveis="1", outros_custos="0", perdas_percentual="0",
                    margem_percentual="20")

    def test_calculo_por_margem_real(self):
        r = simular_custo_3d(**self.parametros())
        self.assertEqual(r["custo_filamento"], Decimal("10.00"))
        self.assertEqual(r["custo_energia"], Decimal("0.20"))
        self.assertEqual(r["custo_maquina"], Decimal("4.00"))
        self.assertEqual(r["custo_mao_obra"], Decimal("10.00"))
        self.assertEqual(r["custo_total"], Decimal("25.20"))
        self.assertEqual(r["preco_sugerido"], Decimal("31.50"))
        self.assertFalse(r["salvo_em_catalogo"])

    def test_valores_brasileiros(self):
        p = self.parametros()
        p["custo_filamento_kg"] = "100,00"
        self.assertEqual(simular_custo_3d(**p)["custo_filamento"], Decimal("10.00"))

    def test_nao_aceita_ausencia_de_peso(self):
        p = self.parametros()
        p["peso_gramas"] = None
        with self.assertRaises(Calculo3DError):
            simular_custo_3d(**p)

    def test_rejeita_percentual_invalido(self):
        p = self.parametros()
        p["margem_percentual"] = "100"
        with self.assertRaises(Calculo3DError):
            simular_custo_3d(**p)

    def test_rejeita_numero_nao_finito(self):
        p = self.parametros()
        p["tarifa_kwh"] = "NaN"
        with self.assertRaises(Calculo3DError):
            simular_custo_3d(**p)


if __name__ == "__main__":
    unittest.main()
