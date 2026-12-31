"""Ensaios dos lotes e da presença com respostas sintéticas, sem rede."""
import ast
import copy
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import threading
from unittest import TestCase
from unittest.mock import Mock, patch

import requests

from marketing import alpha_live
import cloud_db


class LeiturasTest(TestCase):
    @classmethod
    def setUpClass(cls):
        tree = ast.parse(Path(__file__).with_name("app.py").read_text(encoding="utf-8"))
        nomes = {"_document_cache", "_preparar_leitura_inicial", "_ler_lotes_manager",
                 "_ler_central_manager", "load_document", "carregar_historico", "carregar_producao"}
        funcoes = [f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name in nomes]
        cls.codigo = compile(ast.Module(body=funcoes, type_ignores=[]), "app.py", "exec")

    def setUp(self):
        cloud_db._clear_document_cache()
        self.addCleanup(cloud_db._clear_document_cache)
        self.scope = dict(st=Mock(session_state={}), time=Mock(), _cloud_db=cloud_db,
                          copy=copy, ThreadPoolExecutor=ThreadPoolExecutor, DOCUMENT_CACHE_TTL_SECONDS=30,
                          ARQUIVO_HISTORICO="", ARQUIVO_PRODUCAO="", registrar_atividade=Mock())
        self.scope["time"].monotonic.return_value = 10
        exec(self.codigo, self.scope)
        for attr, value in [("_config", Mock(return_value=("https://teste.invalid", "chave"))),
                            ("_SESSION", Mock()), ("_read_local", Mock(side_effect=AssertionError("local")))]:
            p = patch.object(cloud_db, attr, value)
            p.start()
            self.addCleanup(p.stop)

    def test_boot_com_backup_mas_sem_reaproveitar_base_antiga(self):
        cloud_db._SESSION.get.return_value.json.return_value = [{"key":"backup_config", "value":{"ativo":True}}]
        self.assertTrue(self.scope["_preparar_leitura_inicial"]())
        self.assertIn("backup_config", cloud_db._SESSION.get.call_args.kwargs["params"]["key"])
        self.assertFalse(self.scope["_preparar_leitura_inicial"]())

    def test_dois_lotes_isolados_e_historico_fresco_em_cada_execucao(self):
        principal = threading.get_ident()
        barreira = threading.Barrier(2)
        consultas = []
        def ler(url, **kwargs):
            self.assertNotEqual(threading.get_ident(), principal)
            filtro = kwargs["params"]["key"]
            consultas.append(filtro)
            if len(consultas) <= 2:
                barreira.wait(timeout=5)
            resposta = Mock()
            resposta.json.return_value = [
                {"key":"historico_orcamentos", "value":[{"revisao":len(consultas)}]},
                {"key":"producao_db", "value":[]}, {"key":"agenda_anna_snapshots_db", "value":{}},
                {"key":"das_mei_controle_db", "value":{}}, {"key":"auditoria_db", "value":[]},
                {"key":"catalogo_db", "value":[]},
            ]
            return resposta
        self.scope["registrar_atividade"].side_effect = lambda *a: self.assertEqual(threading.get_ident(), principal)
        with patch.object(requests, "get", side_effect=ler):
            hist, prod = self.scope["_ler_central_manager"](presenca_anna="Anna")
            self.assertEqual((len(consultas), prod), (2, []))
            self.assertNotIn("auditoria_db", self.scope["_document_cache"]())
            hist.clear()
            self.assertTrue(self.scope["carregar_historico"]())
            hist, _ = self.scope["_ler_central_manager"](presenca_anna="Anna")
            self.assertEqual(consultas[2], "in.(historico_orcamentos,producao_db)")
            self.assertEqual(hist, [{"revisao":3}])
        cloud_db._SESSION.get.assert_not_called()

    def test_resposta_parcial_nao_valida_historico_antigo(self):
        self.scope["_document_cache"]()["historico_orcamentos"] = {"value":["antigo"],"time":10}
        resposta = Mock()
        resposta.json.return_value = [{"key":"historico_orcamentos","value":{}},
                                      {"key":"producao_db","value":[]}]
        with patch.object(requests, "get", return_value=resposta), \
             patch.object(cloud_db, "load_document", return_value=["novo"]) as individual:
            self.assertEqual(self.scope["_ler_central_manager"](), (["novo"], []))
            individual.assert_called_once_with("historico_orcamentos","",[])

    def test_orcamento_ttl_da_sessao_e_rejeicao_de_filtro_externo(self):
        self.assertIsNone(cloud_db.prepare_manager_read(("contas_a_pagar_db",)))
        grupo = ("clientes_db","catalogo_db","orientacoes_thu")
        cloud_db._SESSION.get.return_value.json.return_value = [
            {"key":k, "value":[] if k.endswith("_db") else {}} for k in grupo]
        ler = self.scope["_ler_lotes_manager"]
        self.assertEqual(ler(grupo), set(grupo))
        self.assertEqual(ler(grupo), set())
        self.assertEqual(cloud_db._SESSION.get.call_count, 1)
        self.scope["time"].monotonic.return_value = 41
        cloud_db._SESSION.get.side_effect = requests.ReadTimeout()
        self.assertEqual(ler(grupo), set())
        self.assertEqual(self.scope["_document_cache"]()["clientes_db"]["time"], 10)
        cloud_db._SESSION.post.assert_not_called()
        cloud_db._SESSION.patch.assert_not_called()


class PresencaTest(TestCase):
    def test_sem_repetir_presenca_mas_preserva_eventos_e_mudanca_de_tela(self):
        with patch.object(alpha_live,"st", Mock(session_state={})), \
             patch.object(alpha_live, "_carregar", side_effect=lambda **kw: {"usuarios":{}, "eventos":[]}), \
             patch.object(alpha_live, "_salvar", return_value=True) as salvar, \
             patch.object(alpha_live, "time") as relogio:
            relogio.monotonic.return_value = 10
            registrar = alpha_live.registrar_atividade
            registrar("Teste", "Central")
            registrar("Teste", "Central")
            self.assertEqual(salvar.call_count, 1)
            relogio.monotonic.return_value = 41
            registrar("Teste", "Central")
            registrar("Teste", "Orçamento")
            registrar("Teste", "Orçamento", evento=True)
            registrar("Teste", "Orçamento", evento=True)
            self.assertEqual(salvar.call_count, 5)
            self.assertTrue(salvar.call_args.args[0]["eventos"])

    def test_timeout_da_presenca_nao_publica_contingencia(self):
        with patch.object(alpha_live,"st",Mock(session_state={})), \
             patch.object(cloud_db, "online_configured", return_value=True), \
             patch.object(cloud_db, "load_document_confirmed", side_effect=RuntimeError("timeout")), \
             patch.object(alpha_live, "load_document") as local, patch.object(alpha_live,"_salvar") as salvar:
            alpha_live.registrar_atividade("Teste", "Central")
            salvar.assert_not_called()
            local.assert_not_called()
