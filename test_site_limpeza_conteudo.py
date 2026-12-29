"""Limpeza de conteúdo do site: nomes, descrições e duplicados.

Cobre a normalização de exibição (CAIXA ALTA/grafia), descrições
específicas da galeria, deduplicação de trabalhos/produtos/filtros.
Slugs e dados de origem não são alterados.
"""
import unittest

from site_alphafest.site_galeria_service import gerar_fragmento_galeria, selecionar_trabalhos_site
from site_alphafest.site_texto_exibicao import nome_exibicao
from site_alphafest.site_vitrine_service import gerar_html_vitrine, selecionar_produtos_vitrine


class TestNomeExibicao(unittest.TestCase):
    def test_caixa_alta_e_grafia(self):
        self.assertEqual(
            nome_exibicao("ARCO DE BALÃO DESCONSTRUIDO"),
            "Arco de Balão Desconstruído",
        )
        self.assertEqual(nome_exibicao("CHAVEIRO 3D BUZZ LIGTHYEAR"), "Chaveiro 3D Buzz Lightyear")
        self.assertEqual(nome_exibicao("LETREIRO NEOM"), "Letreiro Néon")
        self.assertEqual(
            nome_exibicao("KIT 50 LONG DRINK CRISTAL 350ML"),
            "Kit 50 Long Drink Cristal 350ml",
        )

    def test_texto_normal_preservado(self):
        self.assertEqual(nome_exibicao("Kit Festa Top"), "Kit Festa Top")
        self.assertEqual(nome_exibicao("Bubble 55 cm com base"), "Bubble 55 cm com base")


def _trabalho(**kw):
    base = {
        "id": "t1",
        "produto": "SACOLINHA PERSONALIZADA",
        "categoria": "PAPELARIA",
        "subcategoria": "Sacolinhas",
        "fotos": ["https://exemplo.com/a.jpg"],
        "autorizado_publicacao": True,
        "selecionado_site": True,
    }
    base.update(kw)
    return base


class TestGaleriaLimpeza(unittest.TestCase):
    def test_descricao_especifica_sem_generica(self):
        frag = gerar_fragmento_galeria([_trabalho()], {"whatsapp_catalogo": "11972949533"})
        self.assertNotIn("Personalizado produzido pela AlphaFest.", frag["html"])
        self.assertIn("Item de Sacolinhas produzido sob encomenda", frag["html"])
        self.assertIn("<h3>Sacolinha Personalizada</h3>", frag["html"])

    def test_trabalho_duplicado_e_foto_repetida(self):
        trabalhos = selecionar_trabalhos_site([
            _trabalho(fotos=["https://exemplo.com/a.jpg", "https://exemplo.com/a.jpg"]),
            _trabalho(id="t2"),
            _trabalho(id="t3", fotos=["https://exemplo.com/b.jpg"]),
        ])
        self.assertEqual(len(trabalhos), 2)
        self.assertEqual(len(trabalhos[0]["fotos"]), 1)

    def test_filtros_sem_duplicar(self):
        frag = gerar_fragmento_galeria([
            _trabalho(),
            _trabalho(id="t2", categoria="Papelaria", fotos=["https://exemplo.com/b.jpg"]),
            _trabalho(id="t3", categoria="GRAVAÇÃO", fotos=["https://exemplo.com/c.jpg"]),
        ], {"whatsapp_catalogo": "11972949533"})
        html = frag["html"]
        self.assertEqual(html.count('value="papelaria"'), 1)
        self.assertEqual(html.count('value="sacolinhas"'), 1)
        self.assertIn('data-parents="gravacao|papelaria"', html)


def _produto(**kw):
    base = {
        "Nome": "ARCO DE BALÃO DESCONSTRUIDO",
        "Descricao": "Arco desconstruído sob encomenda.",
        "Categoria": "Balões",
        "Imagens": ["https://exemplo.com/arco.jpg"],
        "PublicarSite": True,
        "Ativo": True,
    }
    base.update(kw)
    return base


class TestVitrineLimpeza(unittest.TestCase):
    def test_produto_duplicado(self):
        produtos = selecionar_produtos_vitrine([
            _produto(),
            _produto(),
            _produto(Imagens=["https://exemplo.com/outra.jpg"]),
        ])
        self.assertEqual(len(produtos), 2)

    def test_nome_exibicao_e_slug_original(self):
        html = gerar_html_vitrine([_produto()], {"whatsapp_catalogo": "11972949533"})
        self.assertIn("<h3>Arco de Balão Desconstruído</h3>", html)
        self.assertIn('data-product="arco-de-balao-desconstruido"', html)


if __name__ == "__main__":
    unittest.main()
