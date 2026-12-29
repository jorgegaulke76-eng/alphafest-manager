"""HF65: popup da campanha aparece no máximo uma vez por visita.

Fechar o popup e voltar à home na mesma sessão não pode exibi-lo de novo,
mesmo se a campanha for editada/republicada no Manager nesse meio-tempo.
"""
import json
import re
import unittest

from site_alphafest.site_campaign_service import inject_campaign

HTML = '<!doctype html><html><head><title>AlphaFest</title></head><body><p>Home</p></body></html>'
EMPRESA = {"whatsapp_catalogo": "11972949533"}


def _config_js(page):
    match = re.search(r"const C=(\{.*?\});", page)
    assert match, "configuração JS da campanha não encontrada"
    return json.loads(match.group(1))


class PopupUmaVezPorVisita(unittest.TestCase):
    def test_chave_estavel_ao_editar_campanha(self):
        base = {
            "enabled": True,
            "campaign_name": "Bem-vindo, 2027!",
            "image_src": "https://example.com/ano-novo.webp",
            "start_date": "2026-12-28",
            "end_date": "2027-01-05",
            "cta_text": "Quero aproveitar",
        }
        editada = dict(
            base,
            image_src="https://example.com/ano-novo-v2.webp",
            end_date="2027-01-10",
            cta_text="Pedir orçamento",
        )
        chave_base = _config_js(inject_campaign(HTML, base, EMPRESA))["key"]
        chave_editada = _config_js(inject_campaign(HTML, editada, EMPRESA))["key"]
        self.assertEqual(chave_base, chave_editada)

    def test_campanhas_diferentes_tem_chaves_diferentes(self):
        cfg_a = {"enabled": True, "campaign_name": "Bem-vindo, 2027!",
                 "image_src": "https://example.com/a.webp"}
        cfg_b = {"enabled": True, "campaign_name": "Carnaval 2027",
                 "image_src": "https://example.com/a.webp"}
        self.assertNotEqual(
            _config_js(inject_campaign(HTML, cfg_a, EMPRESA))["key"],
            _config_js(inject_campaign(HTML, cfg_b, EMPRESA))["key"],
        )

    def test_script_marca_e_confere_ja_visto_na_sessao(self):
        cfg = {"enabled": True, "campaign_name": "Bem-vindo, 2027!",
               "image_src": "https://example.com/ano-novo.webp"}
        page = inject_campaign(HTML, cfg, EMPRESA)
        self.assertTrue(_config_js(page)["once"])
        # Confere antes de exibir e marca ao exibir, com reserva em cookie
        # de sessão para navegadores que bloqueiam o sessionStorage.
        self.assertIn("seenBefore()", page)
        self.assertIn("sessionStorage.getItem(storageKey)", page)
        self.assertIn("sessionStorage.setItem(storageKey,'1')", page)
        self.assertIn("document.cookie=storageKey+'=1; path=/; SameSite=Lax'", page)


if __name__ == "__main__":
    unittest.main()
