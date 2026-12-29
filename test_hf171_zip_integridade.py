"""HF171: arquivos ZIP ficticios; sem Cloudflare e sem dados de clientes."""
import io
import unittest
import warnings
import zipfile

from site_alphafest.site_cloudflare_publish_service import (
    CloudflarePublishError, extrair_pacote_publico
)


def zip_ficticio(entradas):
    buf = io.BytesIO()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        with zipfile.ZipFile(buf, "w") as arquivo:
            for nome, conteudo in entradas:
                arquivo.writestr(nome, conteudo)
    return buf.getvalue()


PAGINAS = [
    ("index.html", "<h1>AlphaFest ficticia</h1>"),
    ("privacidade/index.html", "<p>Politica ficticia</p>"),
    ("como-encomendar/index.html", "<p>Como encomendar</p>"),
]


class IntegridadeZipHF171(unittest.TestCase):
    def test_pacote_valido_preserva_paginas_e_modulos(self):
        pacote = zip_ficticio(PAGINAS + [
            ("_headers", "/assets/img/*\n  Cache-Control: public"),
            ("README-PRODUCAO.txt", "Nao publicar"),
        ])
        arquivos, especiais = extrair_pacote_publico(pacote)
        self.assertEqual(len(arquivos), 3)
        self.assertIn("/index.html", arquivos)
        self.assertIn("/privacidade/index.html", arquivos)
        self.assertIn("_headers", especiais)
        self.assertNotIn("/README-PRODUCAO.txt", arquivos)

    def test_entrada_duplicada_bloqueia_publicacao(self):
        for nome in ("index.html", "privacidade/index.html", "_headers"):
            entradas = PAGINAS + [(nome, "conteudo original"), (nome, "conteudo substituto")]
            with self.subTest(nome=nome), self.assertRaisesRegex(
                CloudflarePublishError, "duplicados"
            ):
                extrair_pacote_publico(zip_ficticio(entradas))

    def test_caminhos_ambiguos_ou_perigosos_bloqueados(self):
        for nome in (
            "../index.html", "dicas/../index.html", "./index.html",
            "/index.html", "dicas//index.html", "C:/index.html",
            "dicas\\index.html",
        ):
            with self.subTest(nome=nome), self.assertRaisesRegex(
                CloudflarePublishError, "inseguro"
            ):
                extrair_pacote_publico(zip_ficticio(PAGINAS + [(nome, "teste")]))

    def test_sem_pagina_institucional_continua_bloqueado(self):
        with self.assertRaisesRegex(
            CloudflarePublishError, "institucionais"
        ):
            extrair_pacote_publico(zip_ficticio([("index.html", "home")]))

    def test_pagina_nova_nao_pode_sumir_do_upload(self):
        # HF281: uma nova rota no ZIP nunca pode ser descartada silenciosamente.
        pacote = zip_ficticio(PAGINAS + [
            ("nova-pagina/index.html", "<h1>Página fictícia</h1>"),
        ])
        with self.assertRaisesRegex(
            CloudflarePublishError, "páginas ausentes do upload"
        ):
            extrair_pacote_publico(pacote)

    def test_zip_corrompido_continua_bloqueado(self):
        with self.assertRaises(CloudflarePublishError):
            extrair_pacote_publico(b"nao e zip")


if __name__ == "__main__":
    unittest.main()
