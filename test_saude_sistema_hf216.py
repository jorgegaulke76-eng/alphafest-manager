"""HF216 — tests offline: no credentials, production access or real network."""
import ast
import copy
import math
from pathlib import Path
import unittest
from unittest.mock import patch

from saude_sistema_hf216 import (
    SITE_PUBLICO, _sondar_site_publico,
    resumir_saude_sistema_hf216, verificar_site_publico_hf216,
)


class ResumoSaudeHF216(unittest.TestCase):
    def test_indicadores_internos_com_limites_explicitos(self):
        dados = {
            "supabase_ok": True, "integridade_ok": True,
            "problemas": [], "schema_version": 5, "backup_ok": True,
            "backup_idade_horas": 2.5, "auditorias": 12, "lixeira": 3,
        }
        original = copy.deepcopy(dados)
        r = resumir_saude_sistema_hf216(dados)
        self.assertIn("reportada", r["supabase_rotulo"])
        self.assertIn("sem teste de gravação", r["integracoes"][0]["Limite"])
        self.assertEqual(r["schema_rotulo"], "v5")
        self.assertEqual(r["problemas_total"], 0)
        self.assertEqual(r["auditorias"], 12)
        self.assertFalse(r["dados_operacionais_alterados"])
        self.assertEqual(dados, original)

    def test_false_textual_nao_vira_verdadeiro(self):
        r = resumir_saude_sistema_hf216({
            "supabase_ok": "false", "integridade_ok": "true",
            "problemas": []})
        self.assertIn("Não verificado", r["supabase_rotulo"])
        self.assertIn("Não verificado", r["integridade_rotulo"])

    def test_booleans_numericos_nao_sao_aceitos(self):
        r = resumir_saude_sistema_hf216({
            "supabase_ok": 1, "integridade_ok": 0,
            "auditorias": True, "lixeira": -1,
            "schema_version": "5", "backup_idade_horas": True})
        self.assertIn("Não verificado", r["supabase_rotulo"])
        self.assertIsNone(r["auditorias"])
        self.assertIsNone(r["lixeira"])
        self.assertIsNone(r["backup_idade_horas"])
        self.assertEqual(r["schema_rotulo"], "Não verificado")

    def test_contingencia_nao_vira_online(self):
        r = resumir_saude_sistema_hf216({
            "supabase_ok": False, "integridade_ok": False,
            "problemas": ["registro incompleto"]})
        self.assertIn("Contingência", r["supabase_rotulo"])
        self.assertIn("Atenção", r["integridade_rotulo"])
        self.assertEqual(r["problemas_total"], 1)

    def test_nao_exibe_erro_com_segredos(self):
        token = "password=segredo-hipotetico-123"
        dados = {
            "supabase_ok": False, "integridade_ok": False,
            "supabase_mensagem": token,
            "problemas": [token],
            "contagens": {"tokens": token},
        }
        result = resumir_saude_sistema_hf216(dados)
        self.assertNotIn(token, str(result))
        self.assertEqual(result["problemas_total"], 1)

    def test_idade_backup_ausente_invalida(self):
        for valor in (float("nan"), float("inf"), -1, "5h", 99999999):
            self.assertIsNone(
                resumir_saude_sistema_hf216({"backup_idade_horas": valor})[
                    "backup_idade_horas"])
        self.assertEqual(
            resumir_saude_sistema_hf216({"backup_idade_horas": 48.25})[
                "backup_idade_horas"], 48.25)

    def test_sem_diagnostico_nao_finge_que_tudo_esta_normal(self):
        for entrada in (None, "online", {}, []):
            r = resumir_saude_sistema_hf216(entrada)
            self.assertIsNone(r["problemas_total"])
            self.assertIn("Não verificado", r["supabase_rotulo"])
            self.assertFalse(r["segredos_exibidos"])

    def test_integrações_privadas_nao_tem_status_falso(self):
        r = resumir_saude_sistema_hf216({"supabase_ok": True})
        for i in r["integracoes"][2:]:
            self.assertEqual(i["Estado"], "Não verificado")

    def test_resumo_nao_dispara_rede(self):
        with patch("urllib.request.build_opener", side_effect=AssertionError("rede")):
            resumir_saude_sistema_hf216({"supabase_ok": True})


class ProbeSiteHF216(unittest.TestCase):
    def test_http_200_apenas_alcance(self):
        r = verificar_site_publico_hf216(sondar=lambda url, timeout: 200)
        self.assertEqual(r["estado"], "respondeu")
        self.assertEqual(r["codigo_http"], 200)
        self.assertFalse(r["conteudo_validado"])
        self.assertFalse(r["integracoes_privadas_testadas"])

    def test_redirect_nao_indica_site_validado(self):
        r = verificar_site_publico_hf216(sondar=lambda u, t: 302)
        self.assertEqual(r["estado"], "redirecionamento")
        self.assertFalse(r["conteudo_validado"])

    def test_http_erro_503(self):
        r = verificar_site_publico_hf216(sondar=lambda u, t: 503)
        self.assertEqual(r["estado"], "erro_http")

    def test_sem_resposta_e_excecao_nao_vazam_segredo(self):
        def erro(url, timeout):
            raise OSError("Authorization: Bearer segredo-ficticio")
        r = verificar_site_publico_hf216(sondar=erro)
        self.assertEqual(r["estado"], "indisponivel")
        self.assertNotIn("segredo", str(r))

    def test_status_invalido_rejeitado(self):
        for valor in (True, "200", None, 700, -1):
            r = verificar_site_publico_hf216(sondar=lambda u, t: valor)
            self.assertIsNone(r["codigo_http"])

    def test_alvo_da_sondagem_e_fixo(self):
        capturado = []
        def mock_probe(u, t):
            capturado.append((u, t))
            return 200
        verificar_site_publico_hf216(sondar=mock_probe)
        self.assertEqual(capturado, [(SITE_PUBLICO, 4)])
        with self.assertRaisesRegex(ValueError, "alvo_nao_autorizado"):
            _sondar_site_publico(url="http://localhost:5432")

    def test_ui_nao_dispara_sondagem_no_boot_e_nao_expoe_erro(self):
        source = Path("system_health_ui.py").read_text(encoding="utf-8")
        ast.parse(source)
        self.assertIn('saude_hf216 = resumir_saude_sistema_hf216(diag)', source)
        self.assertIn('key="hf216_probe_site"', source)
        self.assertIn('verificar_site_publico_hf216()', source)
        self.assertNotIn('st.caption(diag["supabase_mensagem"])', source)
        self.assertNotIn('st.error(problema)', source)
        self.assertIn('estado_backup_saude_hf167(diag)', source)


if __name__ == "__main__":
    unittest.main()
