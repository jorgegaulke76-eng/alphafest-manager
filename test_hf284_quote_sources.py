"""HF284 — os tres orcamentos de especialidades preservam a origem ate a proposta."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import io
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from site_alphafest.site_quote_origin import PILOTOS, CANAIS, ler_origem, resumo_propostas_site
from site_alphafest.site_quote_import_service import SITE_END, analisar_mensagem, preparar_rascunho
from site_alphafest.site_production_service import gerar_pacote_producao
from site_alphafest.site_cloudflare_publish_service import extrair_pacote_publico
import site_alphafest.site_metrics_service as metrics


SITES = {
    "topos-de-bolo": "Topos de bolo",
    "papel-de-arroz": "Papel de arroz",
    "impressao-3d": "Impressão 3D",
}
CODE = "AF-A1B2C3D4E5F60708"


class QuoteSourcesHF284(unittest.TestCase):
    def test_cada_codigo_de_origem_novo_e_reconhecido(self):
        for slug, label in SITES.items():
            with self.subTest(slug=slug):
                self.assertEqual(PILOTOS[slug], (label, "af-" + slug))
                for campaign in ("-", "af-" + slug):
                    marker = f"Código do site: {CODE} | {slug} | google-perfil | {campaign}"
                    parsed = ler_origem(marker)
                    self.assertEqual(parsed["codigo"], CODE)
                    self.assertEqual(parsed["pagina"], slug)
                    self.assertEqual(parsed["canal"], "google-perfil")
                    self.assertEqual(parsed["campanha"], "" if campaign == "-" else "af-" + slug)

    def test_nao_aceita_pagina_campanha_ou_codigo_adulterados(self):
        marker = f"Código do site: {CODE} | impressao-3d | google | af-impressao-3d"
        for corrupted in (
            marker.replace("impressao-3d |", "pagina-desconhecida |"),
            marker.replace("af-impressao-3d", "af-baloes"),
            marker.replace(" | google | ", " | canal-malicioso | "),
            marker.replace(CODE, "AF-INVALID"),
            marker + "\n" + marker,
        ):
            with self.subTest(corrupted=corrupted[:50]):
                self.assertEqual(ler_origem(corrupted), {})

    def test_importacao_e_resumo_com_pedido_de_impressao_3d(self):
        marker = f"Código do site: {CODE} | impressao-3d | google | af-impressao-3d"
        msg = "1. Chaveiro 3D\nQuantidade: 2\nPersonalização/observações: Modelo sob consulta\n\n" + SITE_END + "\n\n" + marker
        catalog = [{"Nome": "Chaveiro 3D", "Preco": 20, "Ativo": True, "CatalogoId": "ch3d"}]
        analysis = analisar_mensagem(msg, catalog)
        self.assertEqual(analysis["erros"], [])
        self.assertEqual(analysis["origem_site"]["pagina"], "impressao-3d")
        draft = preparar_rascunho(analysis, analysis["itens"])
        self.assertEqual(draft["origem_site"], ler_origem(marker))
        rows = resumo_propostas_site([{"numero_proposta":"PROP-HF284", **draft,
                                      "enviado_em":"2026-12-09", "status":"aprovado"}])
        self.assertEqual(rows[0]["Página"], "Impressão 3D")
        self.assertEqual(rows[0]["Canal informado"], CANAIS["google"])
        self.assertEqual(rows[0]["Propostas salvas"], 1)

    def test_snapshot_das_tres_paginas_emite_mesma_referencia(self):
        home = '<!doctype html><html lang="pt-BR"><head><title>AlphaFest</title></head><body><h1>Home</h1></body></html>'
        pack = gerar_pacote_producao(home, dicas_whatsapp="11972949533",
                                      corporate_products=[], dicas_content=[], posts_content=[])
        assets, _ = extrair_pacote_publico(pack)
        with ZipFile(io.BytesIO(pack)) as zf:
            sitemap = zf.read("sitemap.xml").decode("utf-8")
        for slug in SITES:
            with self.subTest(slug=slug):
                path = "/" + slug + "/index.html"
                self.assertIn(path, assets)
                content = assets[path].decode("utf-8")
                self.assertEqual(content.count('id="alphafest-quote-origin"'), 1)
                self.assertIn('window.alphafestQuoteReference?.(config.pagina)', content)
                self.assertIn('"pagina": "' + slug + '"', content)
                self.assertIn('"af-' + slug + '"', content)
                self.assertIn("https://alphafest.com.br/" + slug + "/", sitemap)

    def test_painel_conta_visita_e_whatsapp_separadamente(self):
        now = datetime(2026, 12, 9, 21, tzinfo=timezone.utc)
        at = datetime(2026, 12, 9, 20, tzinfo=timezone.utc).isoformat()
        rows = []
        for slug in SITES:
            path = "/" + slug + "/"
            rows.append({"session_id":slug,"created_at":at,"event_type":"page_view",
                         "page_path":path, "device_type":"Celular"})
            rows.append({"session_id":slug,"created_at":at,"event_type":"whatsapp_click",
                         "page_path":path, "event_context":slug})
        rows.append({"session_id":"unrelated","created_at":at,"event_type":"whatsapp_click",
                     "page_path":"/impressao-3d/", "event_context":"site"})
        with patch.object(metrics, "_dashboard_rows", return_value=rows):
            pilot = metrics.dashboard_summary(now)["quote_pilot_30d"]
        by_name = {row["pagina"]:row for row in pilot}
        for slug, label in SITES.items():
            with self.subTest(slug=slug):
                self.assertEqual(by_name[label]["visualizacoes"], 1)
                self.assertEqual(by_name[label]["visualizacoes_celular"], 1)
                self.assertEqual(by_name[label]["cliques_formulario"], 1)
        self.assertEqual(len(pilot), 5)

    def test_links_de_campanha_permitidos_no_manager(self):
        ui = (Path(__file__).resolve().parent / "site_alphafest/site_alphafest/site_metrics_dashboard_ui.py").read_text(encoding="utf-8")
        for slug, label in SITES.items():
            self.assertIn("'" + label + "':'https://alphafest.com.br/" + slug + "/'", ui)
        self.assertIn("'Gráfica rápida':'https://alphafest.com.br/grafica-rapida/'", ui)


if __name__ == "__main__":
    unittest.main()
