"""HF177: paginação segura com entradas sintéticas; sem escrita."""
import unittest
from paginacao_captacao_hf177 import pagina_fila_hf177


class PaginacaoCaptacaoHF177(unittest.TestCase):
    def test_53_registros_em_tres_paginas(self):
        dados = [{"id": str(i)} for i in range(53)]
        copia = [dict(x) for x in dados]
        primeira = pagina_fila_hf177(dados, 1)
        segunda = pagina_fila_hf177(dados, 2)
        ultima = pagina_fila_hf177(dados, 3)
        self.assertEqual([len(x["registros"]) for x in (primeira, segunda, ultima)], [20, 20, 13])
        self.assertEqual(primeira["paginas"], 3)
        self.assertEqual(ultima["inicio"], 40)
        self.assertEqual(ultima["fim"], 53)
        self.assertEqual(
            [x["id"] for p in (primeira, segunda, ultima) for x in p["registros"]],
            [x["id"] for x in dados],
        )
        self.assertEqual(dados, copia)

    def test_filtros_anteriores_permanecem_respeitados(self):
        original = [{"id": i, "canal": "Site" if i % 2 else "Instagram"} for i in range(90)]
        filtrados = [x for x in original if x["canal"] == "Site"]
        resultado = pagina_fila_hf177(filtrados, 2)
        self.assertEqual(resultado["total"], 45)
        self.assertEqual(resultado["inicio"], 20)
        self.assertTrue(all(x["canal"] == "Site" for x in resultado["registros"]))

    def test_pagina_fora_do_intervalo_ajusta_seguro(self):
        self.assertEqual(pagina_fila_hf177(list(range(21)), 99)["pagina"], 2)
        self.assertEqual(pagina_fila_hf177(list(range(21)), -1)["pagina"], 1)
        self.assertEqual(pagina_fila_hf177([], 9)["paginas"], 1)
        self.assertEqual(pagina_fila_hf177([], 9)["registros"], [])

    def test_entradas_invalidas_bloqueadas(self):
        for parametros in ({"pagina": True}, {"tamanho": 0}, {"tamanho": 101},
                           {"tamanho": True}, {"pagina": 1.5}):
            with self.subTest(parametros=parametros), self.assertRaises(ValueError):
                pagina_fila_hf177([1, 2], **parametros)


if __name__ == "__main__":
    unittest.main()
