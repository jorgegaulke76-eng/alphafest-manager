"""Testes sintéticos HF236-HF240."""
import ast
import unittest
from pathlib import Path
from datetime import date, datetime, timezone, timedelta
from unittest.mock import patch
from operacao.anna_agenda_service import resumo_agenda_anna, montar_agenda_anna
from agenda_anna_prazos_hf238_239 import resumo_prazos_anna_hf238, conferir_snapshot_anna_hf239
from operacao.anna_pdf_sob_demanda_hf240 import pdf_sob_demanda_hf240

class AgendaAnna(unittest.TestCase):
    def test_hf236_reutiliza_status(self):
        estado = {"ativa": True, "aprovado": True, "pronto": False, "mensalista": False, "pago": True}
        with patch("operacao.anna_agenda_service.resumo_status", return_value=estado) as fn, patch("operacao.anna_agenda_service.resumo_produtos_pedido",return_value="Item"):
            r=montar_agenda_anna([{"numero_proposta":"1","data_entrega":"03/12/2026"}],date(2026,12,3))
        self.assertEqual(fn.call_count,1)
        self.assertEqual(len(r),1)
    def test_hf237_contagem(self):
        x=resumo_agenda_anna(iter([{"status":"Aprovado · Pago"},{"status":"Aguardando aprovação"},{"status":"SAÍDA ATRASADA · Pronto / aguardando retirada ou entrega"}]))
        self.assertEqual((x["abertas"],x["em_producao"],x["prontas"],x["atrasadas"]),(3,1,1,1))
    def test_hf238_agrupamento(self):
        rows=[{"numero_proposta":"1","data_entrega":"02/12/2026","cliente_nome":"SEGREDO"},{"numero_proposta":"1","data_entrega":"03/12/2026"},{"numero_proposta":"—","data_entrega":"04/12/2026"},{"numero_proposta":"3","data_entrega":"inválida"}]
        x=resumo_prazos_anna_hf238(rows,date(2026,12,3))
        counts={item["Conferência"]:item["Total"] for item in x["linhas"]}
        self.assertEqual(counts["Números repetidos a conferir"],1)
        self.assertEqual(counts["Sem data de entrega válida"],1)
        self.assertNotIn("SEGREDO",str(x))
    def test_hf239_carimbo(self):
        now=datetime(2026,12,3,12,tzinfo=timezone(timedelta(hours=-3)))
        self.assertEqual(conferir_snapshot_anna_hf239({"linhas":[],"registrado_em":"2026-12-03T08:00:00-03:00"},date(2026,12,3),now)["situacao"],"Registro datado hoje")
        self.assertEqual(conferir_snapshot_anna_hf239({"linhas":[],"registrado_em":"2026-12-03T08:00:00"},date(2026,12,3),now)["situacao"],"Não verificável")
    def test_hf240_somente_solicitado(self):
        c={}; calls=[]
        def build():
            calls.append(1)
            return b"%PDF-1.4\nOK"
        self.assertIsNone(pdf_sob_demanda_hf240(c,"atual",{"a":1},construir=build))
        self.assertEqual(len(calls),0)
        self.assertTrue(pdf_sob_demanda_hf240(c,"atual",{"a":1},solicitado=True,construir=build))
        self.assertTrue(pdf_sob_demanda_hf240(c,"atual",{"a":1},construir=build))
        self.assertEqual(len(calls),1)
        self.assertIsNone(pdf_sob_demanda_hf240(c,"atual",{"a":2},construir=build))
    def test_integracao(self):
        text=Path("app.py").read_text(encoding="utf-8")
        ast.parse(text)
        trecho=text.split('st.markdown("### 🗓️ Agenda diária para impressão")',1)[1].split('st.markdown("### 🗓️ Orçamentos lançados hoje")',1)[0]
        self.assertEqual(trecho.count("_anna_pdf_sob_demanda_hf240("),3)
        self.assertNotIn("_document_cache_get_or_build(",trecho)
        self.assertIn("_anna_resumo_prazos_hf238",trecho)
        self.assertIn("_anna_conferir_snapshot_hf239",trecho)

if __name__=="__main__":
    unittest.main()
