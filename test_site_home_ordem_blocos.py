"""Ordem comercial dos blocos da home: catálogo antes do institucional.

Renderiza a home com a mesma configuração de produção (visual HF48,
mascotes, galeria) e conteúdo administrável presente, e confere que os
blocos aparecem na ordem definida em _ORDEM_BLOCOS_HOME, sem nenhum bloco
removido/duplicado e com as âncoras do menu intactas.
"""
from __future__ import annotations

import unittest

from site_alphafest.site_completo_service import _ORDEM_BLOCOS_HOME, gerar_html_site_completo


def _render_home():
    empresa = {
        "nome": "AlphaFest", "cidade": "Itatiba", "uf": "SP",
        "endereco": "Av. Manoel Virgínio de Almeida, 442", "cep": "13251-530",
        "email": "alphafesti@gmail.com", "celular": "(11) 97294-9533",
    }
    catalogo = [
        {"Nome": "Caneca Teste", "DescricaoCompleta": "Caneca personalizada.",
         "Categoria": "PERSONALIZADOS", "Subcategoria": "CANECAS",
         "Imagens": ["https://example.invalid/caneca.png"],
         "PublicarSite": True, "Ativo": True,
         "EntregaRapidaSite": True, "CarrosselSite": True},
        {"Nome": "Chaveiro Teste", "DescricaoCompleta": "Chaveiro 3D.",
         "Categoria": "PERSONALIZADOS", "Subcategoria": "LEMBRANÇAS",
         "Imagens": ["https://example.invalid/chaveiro.png"],
         "PublicarSite": True, "Ativo": True, "CarrosselSite": True},
    ]
    galeria = [{
        "id": "t1", "categoria": "PERSONALIZADOS", "subcategoria": "CANECAS",
        "fotos": ["foto.png"], "produto": "Caneca Teste", "arquivado": False,
        "autorizado_publicacao": True, "selecionado_site": True,
    }]
    home_cfg = {
        "banners": [{"image_src": "https://example.invalid/banner.png",
                     "title": "Banner", "active": True}],
        "testimonials": [{"kind": "text", "name": "Cliente",
                          "text": "Adorei o trabalho!", "active": True}],
        "clients": [{"company": "Empresa X", "headline": "Cliente atendido",
                     "active": True}],
    }
    dicas = [{"title": "Dica teste", "summary": "Resumo",
              "body": "Texto da dica.", "status": "publicado"}]
    posts = [{"id": "p1", "title": "Novidade teste", "description": "Desc",
              "category": "Outros",
              "image_data_uri": "data:image/png;base64,iVBORw0KGgo=",
              "status": "publicado"}]
    return gerar_html_site_completo(
        catalogo, empresa, modo_preview=False, usar_taxonomia_catalogo=True,
        galeria_trabalhos=galeria, incluir_galeria=True,
        limite_fotos_galeria=48, visual_hf48=True, mascotes_hf48=True,
        home_content_config=home_cfg, dicas_content=dicas,
        posts_content=posts,
    )


class TestOrdemBlocosHome(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pagina = _render_home()

    def test_blocos_na_ordem_comercial(self):
        posicoes = []
        for bloco_id in _ORDEM_BLOCOS_HOME:
            pos = self.pagina.find(f'id="{bloco_id}"')
            self.assertGreaterEqual(pos, 0, f"bloco ausente: {bloco_id}")
            posicoes.append(pos)
        self.assertEqual(posicoes, sorted(posicoes))

    def test_catalogo_antes_do_institucional(self):
        produtos = self.pagina.find('id="produtos"')
        for bloco_id in ("quem-somos", "contato", "fale-alphafest"):
            self.assertLess(produtos, self.pagina.find(f'id="{bloco_id}"'))

    def test_nenhum_bloco_removido_ou_duplicado(self):
        for bloco_id in ("inicio",) + _ORDEM_BLOCOS_HOME:
            self.assertEqual(
                self.pagina.count(f'id="{bloco_id}"'), 1, bloco_id)
        self.assertIn('<footer class="footer">', self.pagina)
        self.assertLess(
            self.pagina.find('id="fale-alphafest"'),
            self.pagina.find('<footer class="footer">'),
        )

    def test_ancoras_do_menu_presentes(self):
        for ancora in ("categorias", "servicos", "quem-somos", "depoimentos"):
            self.assertIn(f'id="{ancora}"', self.pagina)
            self.assertTrue(
                f'data-site-scroll="{ancora}"' in self.pagina
                or f'href="#{ancora}"' in self.pagina,
                f"menu sem destino para #{ancora}",
            )


if __name__ == "__main__":
    unittest.main()
