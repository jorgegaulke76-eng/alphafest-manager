"""HF174: medir apenas assets publicáveis com ZIPs sintéticos."""
import io
import unittest
import zipfile

from backup.peso_publicavel_hf174 import avaliar_peso_publicavel_hf174
from site_alphafest.site_production_service import gerar_pacote_producao
from site_alphafest.site_cloudflare_publish_service import CloudflarePublishError


def zip_teste(itens):
    buff = io.BytesIO()
    with zipfile.ZipFile(buff, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for nome, dados in itens:
            z.writestr(nome, dados)
    return buff.getvalue()


class PesoPublicavelHF174(unittest.TestCase):
    def test_relatorio_separa_assets_de_arquivos_administrativos(self):
        itens = [
            ("index.html", b"home"),
            ("privacidade/index.html", b"privacidade"),
            ("como-encomendar/index.html", b"compras"),
            ("_headers", b"headers"),
            ("README-PRODUCAO.txt", b"interno"),
            ("STATUS-PRODUCAO.json", b"{}"),
        ]
        pacote = zip_teste(itens)
        r = avaliar_peso_publicavel_hf174(pacote)
        self.assertEqual(r["arquivos_zip"], 6)
        self.assertEqual(r["arquivos_publicaveis"], 3)
        self.assertEqual(r["modulos_especiais"], 1)
        self.assertEqual(r["arquivos_nao_publicados"], 2)
        self.assertEqual(r["bytes_publicaveis_total"],
                         sum(len(dados) for _, dados in itens[:4]))
        self.assertEqual(r["bytes_nao_publicados"],
                         sum(len(dados) for _, dados in itens[4:]))
        self.assertEqual(r["bytes_zip_completo"], len(pacote))
        self.assertFalse(r["deploy_executado"])
        self.assertFalse(r["velocidade_mobile_medida"])
        self.assertFalse(r["economia_de_trafego_estimativa"])
        for nome, _ in itens:
            self.assertNotIn(nome, str(r))

    def test_pacote_real_gerado_com_conteudo_sintetico(self):
        html = "<html><head><title>AlphaFest</title></head><body>Teste</body></html>"
        pacote = gerar_pacote_producao(html, dicas_content=[], posts_content=[])
        r = avaliar_peso_publicavel_hf174(pacote)
        self.assertGreater(r["arquivos_publicaveis"], 2)
        self.assertGreater(r["arquivos_zip"], r["arquivos_publicaveis"])
        self.assertGreaterEqual(r["arquivos_nao_publicados"], 2)
        self.assertGreater(r["bytes_publicaveis_total"], 0)
        self.assertEqual(r["bytes_zip_completo"], len(pacote))

    def test_ausencia_de_pagina_obrigatoria_e_rejeitada(self):
        pacote = zip_teste([("index.html", "home")])
        with self.assertRaises(CloudflarePublishError):
            avaliar_peso_publicavel_hf174(pacote)

    def test_zip_invalido_e_rejeitado(self):
        with self.assertRaises((ValueError, zipfile.BadZipFile)):
            avaliar_peso_publicavel_hf174(b"nao e zip")


if __name__ == "__main__":
    unittest.main()
