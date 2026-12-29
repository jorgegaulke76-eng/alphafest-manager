"""HF136: instrucoes objetivas, imutaveis, baseadas em diagnosticos existentes."""
import copy
import unittest
from catalogo.catalogo_3d_acoes_hf136 import acoes_pendentes_3d, adicionar_acoes_pendentes_3d


class TestHF136(unittest.TestCase):
    def test_ficha_e_sincronizacao(self):
        linha = {
            "ID": "a", "Prioridade": "Sincronizacao e ficha",
            "Sincronização": "Sem vinculo oficial",
            "Ficha comercial": "Revisar ficha",
            "Detalhes": "Preço sob consulta; Descrição pendente; Subcategoria não definida",
        }
        antes = copy.deepcopy(linha)
        resultado = acoes_pendentes_3d(linha)
        self.assertIn("vinculo ao catalogo oficial", resultado)
        self.assertIn("Descrição pendente", resultado)
        self.assertIn("Subcategoria não definida", resultado)
        self.assertNotIn("Preço sob consulta", resultado)
        self.assertEqual(linha, antes)

    def test_conferido_e_preco_sob_consulta(self):
        self.assertEqual(acoes_pendentes_3d({
            "Sincronização": "Selo HF120 registrado",
            "Ficha comercial": "Conferida / sob consulta",
            "Detalhes": "Preço sob consulta",
        }), "Sem pendencias obrigatorias")

    def test_outros_estados_e_desconhecidos(self):
        self.assertIn("duplicados", acoes_pendentes_3d({
            "Sincronização": "Revisar duplicidade", "Ficha comercial": "Conferida"}))
        self.assertIn("Conferir situacao", acoes_pendentes_3d({
            "Sincronização": "Estado novo", "Ficha comercial": "Conferida"}))
        self.assertIn("ficha", acoes_pendentes_3d({
            "Sincronização": "Selo HF120 registrado",
            "Ficha comercial": "Revisar ficha", "Detalhes": "Preço sob consulta"}))
        self.assertIn("invalido", acoes_pendentes_3d(None))

    def test_preserva_ordem_e_entradas(self):
        linhas = [
            {"ID": "b", "Sincronização": "Selo HF120 registrado"},
            {"ID": "a", "Sincronização": "Pendente de sincronizacao HF120"},
            None,
        ]
        anterior = copy.deepcopy(linhas)
        saida = adicionar_acoes_pendentes_3d(linhas)
        self.assertEqual([x["ID"] for x in saida], ["b", "a"])
        self.assertTrue(all("O que falta corrigir HF136" in x for x in saida))
        self.assertEqual(linhas, anterior)


if __name__ == "__main__":
    unittest.main()
