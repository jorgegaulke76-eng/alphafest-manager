"""HF241-HF245 — testes sintéticos offline sem rede ou banco."""
from __future__ import annotations

import ast
import copy
import json
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from operacao.anna_prioridades_hf241_244 import (
    numeros_unicos_hf241, fila_prazos_hf241, resumo_prioridades_hf242,
    retornos_seguros_hf244,
)
from hf245_release_local_service import conferir_release_local_hf245


class HF241HF245Testes(unittest.TestCase):
    def setUp(self):
        self.hoje = date(2026, 12, 3)
        self.historico = [
            {"numero_proposta": "1", "cliente_nome": "FICTICIO-SIGILO"},
            {"numero_proposta": "2"},
            {"numero_proposta": "2"},
            {"numero_proposta": ""},
            {"numero_proposta": "3"},
        ]
        self.unicos = numeros_unicos_hf241(self.historico)

    def test_hf241_identificadores_unicos(self):
        self.assertEqual(self.unicos, frozenset({"1", "3"}))
        self.assertNotIn("2", self.unicos)

    def test_hf241_prazos_em_ordenacao_e_sem_vazamento(self):
        linhas = [
            {"numero_proposta": "1", "data_entrega": "03/12/2026",
             "status": "Aprovado", "cliente_nome": "FICTICIO-SIGILO"},
            {"numero_proposta": "2", "data_entrega": "02/12/2026",
             "status": "Aprovado"},
            {"numero_proposta": "3", "data_entrega": "01/12/2026",
             "status": "Pronto / aguardando retirada ou entrega"},
            {"numero_proposta": "-", "data_entrega": "01/12/2026"},
            {"numero_proposta": "1", "data_entrega": "01/12/2026"},
        ]
        original = copy.deepcopy(linhas)
        itens = fila_prazos_hf241(linhas, self.hoje, self.unicos)
        self.assertEqual([x["numero_proposta"] for x in itens], ["3", "1"])
        self.assertEqual([x["prioridade"] for x in itens], ["Vencido", "Hoje"])
        self.assertNotIn("FICTICIO-SIGILO", str(itens))
        self.assertEqual(linhas, original)

    def test_hf241_respeita_limite(self):
        linhas = [{"numero_proposta": "1", "data_entrega": "2026-12-03"}]
        self.assertEqual(fila_prazos_hf241(linhas, self.hoje, self.unicos, limite=0), [])
        self.assertEqual(len(fila_prazos_hf241(linhas, self.hoje, self.unicos, limite=1)), 1)

    def test_hf242_sem_pessoas_e_numeros_negativos(self):
        dados = {"Entregas vencidas": 3, "Entregas previstas hoje": 1,
                 "Entregas nos próximos 2 dias": 4}
        resultado = resumo_prioridades_hf242(
            dados, novos=2, aguardando=0, retornos=1
        )
        self.assertEqual(resultado[0]["Linhas / sinais"], 3)
        self.assertNotIn("cliente", str(resultado).lower())
        self.assertEqual(
            resumo_prioridades_hf242({}, novos=0, aguardando=0, retornos=0)[0]["Linhas / sinais"],
            0,
        )

    def test_hf244_retorno_so_id_unico_sem_duplicar(self):
        retornos = [
            {"numero_proposta": "2", "nivel": "urgente"},
            {"numero_proposta": "1", "nivel": "aguardar"},
            {"numero_proposta": "1", "nivel": "alta", "dias_sem_retorno": 2},
            {"numero_proposta": "1", "nivel": "alta", "dias_sem_retorno": 2},
            {"numero_proposta": "3", "nivel": "normal", "dias_sem_retorno": 1},
        ]
        resultado = retornos_seguros_hf244(retornos, self.unicos)
        self.assertEqual([x["numero_proposta"] for x in resultado], ["1", "3"])
        self.assertEqual(retornos_seguros_hf244(retornos, self.unicos, limite=0), [])
        self.assertNotIn("FICTICIO-SIGILO", str(resultado))

    def test_hf245_local_e_fuso_release_nao_comprovam_deploy(self):
        with TemporaryDirectory() as d:
            path = Path(d)
            version = "20.4.9-I8.13.5-HF53.3-HF8-HF65.24.61-HF245"
            (path / "VERSAO").write_text(version + "\n", encoding="utf-8")
            (path / "VERSAO.txt").write_text(version + "\n", encoding="utf-8")
            info = {"version": version, "source_commit": "a" * 40,
                    "created_at": "2026-12-03T20:00:00Z"}
            (path / "RELEASE_INFO.json").write_text(json.dumps(info), encoding="utf-8")
            ok = conferir_release_local_hf245(path)
            self.assertEqual(ok["situacao"], "Arquivos locais coerentes")
            self.assertFalse(ok["publicacao_externa_comprovada"])
            (path / "VERSAO").write_text("HF240", encoding="utf-8")
            erro = conferir_release_local_hf245(path)
            self.assertEqual(erro["situacao"], "Revisão necessária")
            (path / "RELEASE_INFO.json").write_text("invalido", encoding="utf-8")
            self.assertEqual(conferir_release_local_hf245(path)["situacao"], "Não verificável")

    def test_integracao_ast_sem_efeitos_de_producao(self):
        app = Path("app.py").read_text(encoding="utf-8")
        ast.parse(app)
        saude = Path("system_health_ui.py").read_text(encoding="utf-8")
        ast.parse(saude)
        agenda = app.split("def renderizar_workspace_anna_isolado():", 1)[1].split(
            "\n_hf53_processar_abertura_pendente()", 1
        )[0]
        self.assertIn("_anna_fila_prazos_hf241(", agenda)
        self.assertIn("_anna_resumo_prioridades_hf242(", agenda)
        self.assertIn("_anna_retornos_seguros_hf244(", agenda)
        self.assertIn("for _fila_item_hf243 in fila:", agenda)
        self.assertIn("_hf55_consultar_proposta(", agenda)
        self.assertIn("conferir_release_local_hf245(", saude)
        self.assertNotIn("publicacao_externa_comprovada = True", saude)
        self.assertGreaterEqual(int(Path("VERSAO.txt").read_text().strip().rsplit("-HF", 1)[-1]), 245)
        with patch("socket.create_connection", side_effect=AssertionError("rede")):
            numeros_unicos_hf241(self.historico)
            fila_prazos_hf241([], self.hoje, self.unicos)
            conferir_release_local_hf245(Path("/caminho/nao-existente"))


if __name__ == "__main__":
    unittest.main()
