import io
import json
import unittest
from zipfile import ZipFile
from unittest.mock import Mock, patch

import cloud_db
from propostas.proposal_status_service import aplicar_status_na_proposta
from site_alphafest.site_cloudflare_publish_service import criar_manifesto, extrair_pacote_publico
from site_alphafest.site_production_service import gerar_pacote_producao
from site_alphafest.site_quote_import_service import SITE_END, analisar_mensagem, preparar_rascunho
from site_alphafest.site_quote_origin import SolicitacaoJaSalva, inserir_proposta_site, ler_origem, resumo_propostas_site
from marketing.thu_comercial_service import aplicar_registro_envio


REFERENCIA = "Código do site: AF-A1B2C3D4E5F60708 | empresas | google-perfil | af-empresas"
CATALOGO = [{"Nome": "Caneca", "CatalogoId": "caneca", "Preco": 20, "Ativo": True}]


class SolicitacaoSiteTest(unittest.TestCase):
    def test_pacote_publica_os_dois_formularios_com_o_codigo_do_site(self):
        home = (
            '<!doctype html><html><head><title>AlphaFest</title></head><body>'
            '<footer>AlphaFest</footer></body></html>'
        )
        versao = "20.4.9-I8.13.5-HF53.3-HF8-HF65.24.61-HF262"
        pacote = gerar_pacote_producao(home, dicas_whatsapp="5500000000000", versao_manager=versao)
        assets, _ = extrair_pacote_publico(pacote)
        manifesto, _ = criar_manifesto(assets)
        for rota in ("/index.html", "/baloes-personalizados/index.html", "/empresas/index.html"):
            self.assertIn(rota, manifesto)
            self.assertIn("</footer>", assets[rota].decode())
        self.assertIn("Repetir pedido anterior / reposição", assets["/empresas/index.html"].decode())
        self.assertIn("A equipe confirma arte, quantidade, valores e prazo", assets["/empresas/index.html"].decode())
        for rota, conteudo in assets.items():
            if rota.endswith(".html"):
                with self.subTest(rota=rota):
                    pagina_html = conteudo.decode()
                    self.assertNotIn('id="af-site-release"', pagina_html)
                    self.assertNotIn(versao, pagina_html)
        with ZipFile(io.BytesIO(pacote)) as arquivos:
            status = json.loads(arquivos.read("STATUS-PRODUCAO.json"))
            self.assertEqual(status["versao_manager"], versao)
            sitemap = arquivos.read("sitemap.xml").decode()
            for pagina, caminho in (("baloes", "baloes-personalizados"), ("empresas", "empresas")):
                with self.subTest(pagina=pagina):
                    self.assertEqual(sitemap.count(f"<loc>https://alphafest.com.br/{caminho}/</loc>"), 1)
                    html = arquivos.read(f"{caminho}/index.html").decode()
                    self.assertEqual(html.count('id="alphafest-quote-origin"'), 1)
                    self.assertIn(f'"pagina": "{pagina}"', html)
                    self.assertIn("window.alphafestQuoteReference?.(config.pagina)", html)
                    self.assertIn('class="af-orcamento-atalho" href="#af-orcamento"', html)
                    self.assertEqual(html.count('id="af-orcamento" tabindex="-1"'), 1)

    def test_mensagem_importada_mantem_origem_ao_salvar_enviar_e_aprovar(self):
        mensagem = f"1. Caneca\nQuantidade: 2\nPersonalização/observações: Azul\n\n{SITE_END}\n\n{REFERENCIA}"
        analise = analisar_mensagem(mensagem, CATALOGO)
        self.assertEqual(analise["erros"], [])
        self.assertEqual(analise["itens"][0]["especificacoes"], "Azul")
        self.assertEqual(analise["observacoes_gerais"], "")
        rascunho = preparar_rascunho(analise, analise["itens"])
        self.assertIn(REFERENCIA, rascunho["observacoes"])
        self.assertEqual(rascunho["origem_site"], ler_origem(REFERENCIA))
        proposta = {"numero_proposta": "PROP-1", **rascunho}
        historico = inserir_proposta_site([], proposta)
        self.assertEqual(resumo_propostas_site(historico)[0]["Envios registrados"], 0)
        self.assertEqual(resumo_propostas_site(historico)[0]["Aprovadas"], 0)
        aplicar_registro_envio(historico[0], now_text="08/12/2026 16:00", usuario="Teste")
        aplicar_status_na_proposta(
            historico[0], {"aprovado": True, "pago": False, "pronto": False, "entregue": False},
            now_text="08/12/2026 16:05", usuario="Teste",
        )
        self.assertEqual(resumo_propostas_site(historico), [{
            "Página": "Empresas", "Canal informado": "Perfil da Empresa no Google",
            "Campanha": "af-empresas", "Propostas salvas": 1, "Envios registrados": 1, "Aprovadas": 1,
        }])

    def test_metadado_duplicado_ou_fora_do_piloto_nao_e_atribuido(self):
        self.assertEqual(ler_origem(f"{REFERENCIA}\n{REFERENCIA}"), {})
        self.assertEqual(ler_origem(REFERENCIA.replace("af-empresas", "af-baloes")), {})
        self.assertEqual(ler_origem(REFERENCIA.replace("google-perfil", "formulario-externo")), {})
        self.assertEqual(ler_origem(REFERENCIA.replace("af-empresas", "-"))["campanha"], "")
        self.assertEqual(resumo_propostas_site([{"numero_proposta": "PROP-legada", "aprovado": True}]), [])

    def test_concorrencia_reconsulta_e_recusa_codigo_gravado_por_outra_sessao(self):
        proposta = {"numero_proposta": "PROP-A", "origem_site": ler_origem(REFERENCIA)}
        existente = {**proposta, "numero_proposta": "PROP-B"}
        servidor = Mock()
        servidor.get.side_effect = [Mock(json=lambda: [{"value": [], "updated_at": "1"}]),
                                    Mock(json=lambda: [{"value": [existente], "updated_at": "2"}])]
        servidor.patch.return_value.json.return_value = []
        with (
            patch.object(cloud_db, "_SESSION", servidor),
            patch.object(cloud_db, "_config", return_value=("https://example.invalid", "teste")),
            patch.object(cloud_db, "_write_local") as cache,
            self.assertRaises(SolicitacaoJaSalva),
        ):
            cloud_db.mutate_document(
                "historico_orcamentos", "nao-usado.json", [],
                lambda atual: inserir_proposta_site(atual, proposta),
            )
        self.assertEqual(servidor.get.call_count, 2)
        servidor.patch.assert_called_once()
        cache.assert_not_called()
