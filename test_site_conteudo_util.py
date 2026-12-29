"""Testes isolados do guia de conteúdo útil do site AlphaFest."""
import unittest

from site_alphafest.site_conteudo_util_service import PERGUNTAS, inject_conteudo_util


class GuiaConteudoUtilTests(unittest.TestCase):
    def setUp(self):
        self.base = '<!doctype html><html><head><title>AlphaFest</title></head><body><main>Produtos</main><footer class="footer">Contato</footer></body></html>'

    def test_insere_guia_e_mantem_rodape(self):
        page = inject_conteudo_util(self.base)
        self.assertIn('id="guia-personalizacao-alphafest"', page)
        self.assertIn('<footer class="footer">Contato</footer>', page)
        self.assertLess(page.index('guia-personalizacao-alphafest'), page.index('<footer class="footer">'))
        self.assertIn('Como escolher balões para um evento?', page)

    def test_idempotencia(self):
        once = inject_conteudo_util(self.base)
        self.assertEqual(once, inject_conteudo_util(once))

    def test_nao_altera_sem_rodape(self):
        self.assertEqual('<html></html>', inject_conteudo_util('<html></html>'))

    def test_guia_kit_festa_aparece_e_linka_ao_artigo(self):
        html = inject_conteudo_util(self.base)
        self.assertIn("Como escolher um kit festa para o meu espaço?", html)
        self.assertIn("Como montar um kit festa personalizado?", html)
        self.assertIn('href="/dicas/como-escolher-e-montar-um-kit-festa-personalizado/"', html)
        self.assertEqual(html.count('id="guia-personalizacao-alphafest"'), 1)

    def test_informacoes_comerciais_no_guia(self):
        html = inject_conteudo_util(self.base)
        self.assertIn("Quais são as formas de pagamento?", html)
        self.assertIn("Aceitamos Pix, cartão e dinheiro.", html)
        self.assertIn("Qual é o prazo de produção?", html)
        self.assertIn("de 2 a 3 dias", html)
        self.assertIn("até 5 dias", html)
        self.assertIn("Vocês fazem entrega ou é só retirada?", html)
        self.assertIn("Av. Manoel Virgínio de Almeida, 442", html)

    def test_conteudo_nao_vazio(self):
        self.assertGreaterEqual(len(PERGUNTAS), 5)
        self.assertTrue(all(title and answer for title, answer in PERGUNTAS))


if __name__ == "__main__":
    unittest.main()
