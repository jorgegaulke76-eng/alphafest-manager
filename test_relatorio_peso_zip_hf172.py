"""HF172: relatório do ZIP não remove ativos nem divulga conteúdo."""
import io
import json
import unittest
import zipfile

from relatorio_peso_zip_hf172 import relatorio_peso_zip_hf172
from site_alphafest.site_production_service import gerar_pacote_producao


class PacotePesoHF172(unittest.TestCase):
    def test_resumo_agrupado_e_exato(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr("index.html", "<html>TESTE</html>")
            z.writestr("assets/img/" + "a" * 24 + ".webp", b"x" * 2500)
            z.writestr("robots.txt", "User-agent: *")
        resumo = relatorio_peso_zip_hf172(buf.getvalue())
        self.assertEqual(resumo["quantidade_arquivos"], 3)
        self.assertEqual(resumo["bytes_zip_completo"], len(buf.getvalue()))
        self.assertEqual(resumo["grupos"]["imagens"]["arquivos"], 1)
        self.assertEqual(resumo["grupos"]["paginas_html"]["arquivos"], 1)
        self.assertEqual(resumo["grupos"]["pwa_e_estaticos"]["arquivos"], 1)
        self.assertFalse(resumo["medicao_rede_real"])
        self.assertFalse(resumo["houve_deploy"])
        self.assertNotIn("index.html", json.dumps(resumo))

    def test_status_de_producao_contem_relatorio_sem_excluir_paginas(self):
        html = '<html><head><title>AlphaFest</title></head><body>Teste</body></html>'
        pacote = gerar_pacote_producao(html, dicas_content=[])
        with zipfile.ZipFile(io.BytesIO(pacote)) as z:
            nomes = z.namelist()
            self.assertIn("index.html", nomes)
            self.assertIn("privacidade/index.html", nomes)
            self.assertIn("como-encomendar/index.html", nomes)
            self.assertIn("sitemap.xml", nomes)
            status = json.loads(z.read("STATUS-PRODUCAO.json"))
            resumo = status["hf172_peso_pacote"]
            # Status é gravado depois da medição: não conta a si mesmo.
            self.assertEqual(resumo["quantidade_arquivos"], len(nomes) - 1)
            self.assertIsNone(resumo["bytes_zip_completo"])
            self.assertEqual(resumo["grupos"]["metadados_pacote"]["arquivos"], 1)

    def test_zip_duplicado_rejeitado(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("index.html", "1")
            z.writestr("index.html", "2")
        with self.assertRaisesRegex(ValueError, "duplicados"):
            relatorio_peso_zip_hf172(buf.getvalue())

    def test_zip_invalido(self):
        with self.assertRaises((ValueError, zipfile.BadZipFile)):
            relatorio_peso_zip_hf172(b"nao-e-zip")


if __name__ == "__main__":
    unittest.main()
