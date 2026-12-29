"""HF173: ranking agregado de peso, sem alterar ZIP ou expor nomes."""
import io
import json
import unittest
import zipfile
from relatorio_peso_zip_hf172 import relatorio_peso_zip_hf172
from site_alphafest.site_production_service import gerar_pacote_producao

class PriorizacaoHF173(unittest.TestCase):
    def test_ranking_respeita_peso_comprimido(self):
        dados = io.BytesIO()
        with zipfile.ZipFile(dados, "w", compression=zipfile.ZIP_STORED) as z:
            z.writestr("index.html", "h" * 200)
            z.writestr("assets/img/" + "a" * 24 + ".webp", bytes(range(256)) * 8)
            z.writestr("robots.txt", "r" * 10)
        antes = dados.getvalue()
        resumo = relatorio_peso_zip_hf172(antes)
        depois = dados.getvalue()
        self.assertEqual(antes, depois)
        prioridades = resumo["hf173_prioridades_analise"]
        self.assertEqual(prioridades[0]["grupo"], "imagens")
        self.assertEqual(prioridades[1]["grupo"], "paginas_html")
        self.assertEqual(prioridades[2]["grupo"], "pwa_e_estaticos")
        self.assertEqual(sum(p["bytes_zip"] for p in prioridades), resumo["bytes_comprimidos_entradas"])
        self.assertFalse(resumo["hf173_economia_estimativa"])
        self.assertFalse(resumo["medicao_rede_real"])
        self.assertFalse(resumo["houve_deploy"])
        self.assertNotIn("index.html", json.dumps(prioridades))
        self.assertNotIn("a" * 24, json.dumps(prioridades))

    def test_zip_sem_arquivos_nao_inventa_prioridade(self):
        dados = io.BytesIO()
        with zipfile.ZipFile(dados, "w"):
            pass
        resumo = relatorio_peso_zip_hf172(dados.getvalue())
        self.assertEqual(resumo["hf173_prioridades_analise"], [])
        self.assertEqual(resumo["hf173_criterio"], "peso_comprimido_das_entradas")

    def test_producao_preserva_paginas_e_inclui_ranking_no_status(self):
        html = '<html><head><title>AlphaFest</title></head><body>Teste</body></html>'
        pacote = gerar_pacote_producao(html, dicas_content=[])
        with zipfile.ZipFile(io.BytesIO(pacote)) as z:
            arquivos = set(z.namelist())
            self.assertTrue({"index.html", "sitemap.xml", "privacidade/index.html",
                             "como-encomendar/index.html"}.issubset(arquivos))
            status = json.loads(z.read("STATUS-PRODUCAO.json"))
            report = status["hf172_peso_pacote"]
            self.assertIn("hf173_prioridades_analise", report)
            self.assertEqual(sum(x["arquivos"] for x in report["hf173_prioridades_analise"]),
                             report["quantidade_arquivos"])
            self.assertIsNone(report["bytes_zip_completo"])

if __name__ == "__main__":
    unittest.main()
