"""HF274: redirecionamentos antigos e melhoria SEO, sem rede nem dados reais."""
from __future__ import annotations

import io
import re
import unittest
import zipfile

from site_alphafest.site_cloudflare_publish_service import extrair_pacote_publico
from site_alphafest.site_dicas_multicanal_service import paginas_dicas
from site_alphafest.site_redirects_hf274 import (
    REGRAS_LEGADAS_HF274,
    conteudo_redirecionamentos_hf274,
    gravar_redirecionamentos_hf274,
)


class TestLegadoSEOAlphaFestHF274(unittest.TestCase):
    def test_seis_rotas_unicas_e_redirecionamento_permanente(self):
        conteudo = conteudo_redirecionamentos_hf274()
        linhas = [x for x in conteudo.splitlines() if x and not x.startswith("#")]
        self.assertEqual(len(linhas), 6)
        self.assertEqual(len({x.split()[0] for x in linhas}), 6)
        self.assertEqual(len(REGRAS_LEGADAS_HF274), 6)
        self.assertTrue(all(x.endswith(" 301") for x in linhas))
        self.assertIn("/quem-somos /#quem-somos 301", linhas)
        self.assertIn("/personalizados-copos /#categorias 301", linhas)
        self.assertIn("/convites-animados /?produto=convite-digital 301", linhas)
        self.assertNotIn("/dicas/", conteudo)
        self.assertNotIn("/* ", conteudo)

    def test_modulo_especial_passa_pelo_publicador_atual(self):
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, "w") as z:
            z.writestr("index.html", "Home ficticia")
            z.writestr("privacidade/index.html", "Privacidade ficticia")
            z.writestr("como-encomendar/index.html", "Pedidos ficticios")
            gravar_redirecionamentos_hf274(z)
        assets, modulos = extrair_pacote_publico(stream.getvalue())
        self.assertEqual(modulos["_redirects"].decode("utf-8"),
                         conteudo_redirecionamentos_hf274())
        self.assertEqual(assets["/index.html"], b"Home ficticia")
        self.assertNotIn("/_redirects", assets)

    def test_descricao_dicas_mais_completa_sem_modificar_artigo(self):
        exemplo = [{"title": "Montagem de Kit Festa", "slug": "montagem-kit-festa",
                    "summary": "Aprenda como montar", "body": "## Introducao\n\nConfira o espaco.",
                    "status": "publicado"}]
        paginas = paginas_dicas(exemplo, whatsapp="11972949533")
        html = paginas["dicas/index.html"]
        desc = re.search(r'<meta name="description" content="([^"]+)"', html)
        self.assertIsNotNone(desc)
        self.assertTrue(80 <= len(desc.group(1)) <= 160)
        self.assertIn("Itatiba", desc.group(1))
        self.assertIn("kits festa", desc.group(1))
        self.assertEqual(html.count('name="description"'), 1)
        self.assertEqual(html.count('rel="canonical"'), 1)
        self.assertIn("Montagem de Kit Festa", html)
        self.assertIn("dicas/montagem-kit-festa/index.html", paginas)


if __name__ == "__main__":
    unittest.main()
