"""HF231-HF235 — testes sintéticos; sem rede ou dados privados."""
import ast
import copy
from datetime import datetime, timezone
from pathlib import Path
import unittest
from unittest.mock import patch
from painel_exec_eficiencia_hf231_235 import (
    tempos_painel_hf231, contadores_painel_hf232, gestao_pedidos_hf234,
    backup_conservador_hf235, leitura_sessao_hf235,
)


class PainelHF231HF235(unittest.TestCase):
    def test_tempo_pontual_hf231(self):
        r = tempos_painel_hf231({"historico": 0.1, "atendimentos": 0.2})
        self.assertEqual(r["linhas"][0]["Tempo (ms)"], 100.0)
        self.assertIsNone(r["total_monitorado_ms"])
        self.assertFalse(r["prova_de_melhoria"])
        ruim = tempos_painel_hf231({"historico": float("nan")})
        self.assertIsNone(ruim["linhas"][0]["Tempo (ms)"])
        self.assertNotIn("segredo", str(tempos_painel_hf231({"error": "segredo"})))

    def test_hf232_contadores_sem_mutacao(self):
        tarefas = [
            {"data_entrega": "vencido", "status": "Em produção", "prioridade": "urgente"},
            {"data_entrega": "ok", "status": "Pronto", "prioridade": "Normal"},
        ]
        contatos = [
            {"status": "Em atendimento", "criado_em": "hoje"},
            {"status": "Entregue", "criado_em": "hoje"},
            {"status": "Arquivado", "criado_em": "ontem"},
        ]
        original = copy.deepcopy((tarefas, contatos))
        r = contadores_painel_hf232(
            tarefas, contatos,
            classe_prazo=lambda d, st: "Atrasado" if d == "vencido" else "No prazo",
            minutos_aguardando=lambda a: 35,
            registro_hoje=lambda d: d == "hoje",
        )
        self.assertEqual(r, {"atrasados": 1, "urgentes": 1, "aguardando_30": 1,
                             "atendimentos_hoje": 2})
        self.assertEqual((tarefas, contatos), original)

    def test_hf234_conferencia_fonte_unica(self):
        dados = [
            {"numero_proposta": "ABC", "aprovado": True, "cliente_nome": "NOME TESTE"},
            {"numero_proposta": "ABC", "aprovado": False},
            {"numero_proposta": "", "cliente_nome": "SEGREDO"},
            {"numero_proposta": "XYZ", "aprovado": True},
        ]
        original = copy.deepcopy(dados)
        r = gestao_pedidos_hf234(dados)
        self.assertEqual(r["linhas"][1]["Total"], 1)
        self.assertEqual(r["linhas"][0]["Total"], 1)
        self.assertNotIn("SEGREDO", str(r))
        self.assertNotIn("ABC", str(r))
        self.assertFalse(r["divida_comprovada"])
        self.assertEqual(dados, original)

    def test_hf235_sem_verde_e_sem_prova_de_restauração(self):
        now = datetime(2026, 12, 3, 16, tzinfo=timezone.utc)
        r = backup_conservador_hf235("2026-12-03T15:00:00+00:00", agora=now)
        self.assertIn("Registro recente", r["rotulo"])
        self.assertNotIn("🟢", r["rotulo"])
        self.assertFalse(r["restauracao_comprovada"])
        self.assertIsNone(backup_conservador_hf235("2026-12-03T15:00:00", agora=now)["idade_horas"])
        self.assertIn("antigo", backup_conservador_hf235("2026-11-30T15:00:00Z", agora=now)["rotulo"])
        self.assertIsNone(backup_conservador_hf235("2026-12-05T15:00:00Z", agora=now)["idade_horas"])

    def test_hf235_sessao_anterior(self):
        now = datetime(2026, 12, 3, 16, tzinfo=timezone.utc)
        self.assertIn("atualizar", leitura_sessao_hf235("2026-12-03T15:30:00Z", agora=now)["rotulo"])

    def test_sem_efeitos_externos(self):
        with patch("socket.create_connection", side_effect=AssertionError("rede")):
            tempos_painel_hf231({})
            gestao_pedidos_hf234([])
            backup_conservador_hf235(None, agora=None)

    def test_integracao_painel(self):
        texto = Path("app.py").read_text(encoding="utf-8")
        ast.parse(texto)
        for token in ("tempos_painel_hf231(_duracoes_hf231)",
                      "contadores_painel_hf232(", "gestao_pedidos_hf234(historico_exec)",
                      "backup_conservador_hf235(", 'key="hf233_painel_navegacao"'):
            self.assertIn(token, texto)
        painel = texto.split('if pagina_atual == "executivo":', 1)[1].split("\nif pagina_atual == ", 1)[0]
        self.assertNotIn('saude_backup = "🔴 Sem backup"', painel)
        self.assertNotIn("propostas_hoje =", painel)
        self.assertNotIn("abertos_exec =", painel)


if __name__ == "__main__":
    unittest.main()
