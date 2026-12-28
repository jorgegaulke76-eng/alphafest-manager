"""Testes sem credenciais ou dados do Manager."""
from copy import deepcopy
from datetime import date, datetime
from unittest import TestCase
from unittest.mock import patch

import contas_pagar_service as s


AGORA = datetime(2026, 12, 28, 9, 30)
HOJE = AGORA.date()
AUTOR = "Jorge"


def cadastrar(base=None, nome="Energia", dia=31, aviso=10, inicio="2026-12"):
    return s.cadastrar(base or {}, inicio, s.regra(nome, "Energia", 102.05, dia, aviso), AGORA, AUTOR)


def primeira(doc):
    return next(iter(doc["contas"]))


def pagar(doc, ref="2026-12", dia=31):
    return s.atualizar_mes(doc, primeira(doc), ref, AGORA, AUTOR,
                           vencimento=date.fromisoformat(f"{ref}-{dia:02d}"),
                           valor=102.05, pago_em=HOJE, pago=100.12)


class TestContas(TestCase):
    def test_meses_curtos_e_virada(self):
        doc = cadastrar()
        copia = deepcopy(doc)
        for ref, venc in (("2026-12", 31), ("2027-01", 31), ("2027-02", 28), ("2027-03", 31),
                          ("2028-02", 29), ("2028-04", 30)):
            itens = s.listar(doc, HOJE, ref)
            self.assertEqual([x["vencimento"] for x in itens], [f"{ref}-{venc}"])
        self.assertFalse(s.listar(doc, HOJE, "2026-11"))
        self.assertEqual(doc, copia)

    def test_alertas_incluem_passado_hoje_e_proximo_ano(self):
        doc = cadastrar(dia=5)
        doc = cadastrar(doc, "Teste", 28, 0)
        doc = cadastrar(doc, "Fora da janela", 6, 8, "2027-01")
        self.assertEqual([(x["vencimento"], x["situacao"]) for x in s.listar(doc, HOJE)], [
            ("2026-12-05", "Vencida"), ("2026-12-28", "Vence hoje"), ("2027-01-05", "A vencer")])
        self.assertEqual(len(s.listar(doc, date(2026, 12, 29))), 4)
        self.assertEqual(s.listar(doc, HOJE, "2027-01")[1]["situacao"], "Em aberto")

    def test_baixa_e_correcao_sem_afetar_outros_meses(self):
        base = cadastrar()
        pago = pagar(base)
        self.assertFalse(s.listar(pago, HOJE))
        self.assertEqual(s.totais(s.listar(pago, HOJE, "2026-12")),
                         {"previsto": 10205, "aberto": 0, "atrasado": 0, "pago": 10012})
        self.assertEqual(s.listar(base, HOJE, "2027-01"), s.listar(pago, HOJE, "2027-01"))
        with self.assertRaises(ValueError):
            pagar(pago)
        chave = primeira(pago)
        reaberto = s.atualizar_mes(pago, chave, "2026-12", AGORA, AUTOR, reabrir=True)
        self.assertEqual(s.listar(reaberto, HOJE), s.listar(base, HOJE))
        self.assertEqual(reaberto["contas"][chave]["historico"][-1]["anterior"]["pago"], 10012)
        with self.assertRaises(ValueError):
            s.atualizar_mes(reaberto, chave, "2026-12", AGORA, AUTOR, reabrir=True)

    def test_reajuste_e_excecao_isolados(self):
        doc = pagar(cadastrar())
        chave = primeira(doc)
        doc = s.atualizar_mes(doc, chave, "2027-02", AGORA, AUTOR,
                              vencimento=date(2027, 2, 8), valor=112.11, nota="Valor da fatura")
        nova = s.alterar_regra(doc, chave, "2027-01", s.regra("Luz", "Energia", 125, 10), AGORA, AUTOR)
        for ref, esperado in [("2026-12", 10205), ("2027-01", 12500), ("2027-02", 11211), ("2027-03", 12500)]:
            self.assertEqual(s.listar(nova, HOJE, ref)[0]["previsto"], esperado)
        self.assertEqual(s.listar(nova, HOJE, "2026-12")[0]["pago"], 10012)
        self.assertEqual(s.listar(nova, HOJE, "2027-02")[0]["nota"], "Valor da fatura")

    def test_encerrar_sem_apagar_historico(self):
        doc = pagar(cadastrar())
        chave = primeira(doc)
        with self.assertRaises(ValueError):
            s.encerrar(doc, chave, "2026-12", AGORA, AUTOR)
        fim = s.encerrar(doc, chave, "2027-01", AGORA, AUTOR)
        self.assertEqual(s.listar(fim, HOJE, "2026-12")[0]["situacao"], "Paga")
        self.assertFalse(s.listar(fim, date(2028, 1, 1)))
        corrigido = s.desfazer_encerramento(fim, chave, AGORA, AUTOR)
        self.assertEqual(s.listar(corrigido, HOJE, "2027-01"), s.listar(doc, HOJE, "2027-01"))

    def test_duplicidade_e_limites(self):
        base = cadastrar()
        with self.assertRaises(ValueError):
            cadastrar(base, "  ENERGiA ")
        self.assertEqual(s.reais(s.centavos(1200401.73)), "R$ 1.200.401,73")
        for valor in [0, -1, float("nan"), None]:
            with self.assertRaises(ValueError):
                s.centavos(valor)
        for invalido in [{"pago": 15}, {"pago_em": HOJE}, {"pago_em": date(2027, 1, 1), "pago": 102.05}]:
            with self.assertRaises(ValueError):
                s.atualizar_mes(base, primeira(base), "2026-12", AGORA, AUTOR, vencimento=HOJE,
                                 valor=102.05, **invalido)
        with self.assertRaises(ValueError):
            s.atualizar_mes(base, primeira(base), "2026-12", AGORA, AUTOR,
                             vencimento=date(2027, 1, 1), valor=102.05)


class TestTela(TestCase):
    def setUp(self):
        from streamlit.testing.v1 import AppTest
        self.doc = {}
        self.enterContext(patch('cloud_db.credential_mode', return_value='service'))
        self.leitura = self.enterContext(patch('cloud_db.load_document_confirmed',
                                                side_effect=lambda *_: deepcopy(self.doc)))
        self.escrita = self.enterContext(patch('cloud_db.save_document_cas', side_effect=self.gravar))
        self.app = AppTest.from_string(
            "from datetime import datetime\nimport contas_pagar_ui as ui\n"
            "ui.render(datetime(2026,12,28,12,0),'Jorge')", default_timeout=10)
        self.app.secrets["DAS_MEI_ACCESS_CODE"] = "exemplo-apenas-em-memoria"

    def gravar(self, chave, base, novo, caminho):
        self.assertEqual(chave, s.DOC_KEY)
        self.assertIsNone(caminho)
        if self.doc != base:
            return False, "conflito"
        self.doc = deepcopy(novo)
        return True, "online"

    def abrir(self):
        t = self.app.run()
        self.assertFalse(t.exception)
        self.leitura.assert_not_called()
        t.text_input[0].input(t.secrets["DAS_MEI_ACCESS_CODE"])
        t.button[0].click().run()
        self.assertFalse(t.exception)
        self.assertEqual(self.leitura.call_count, 1)
        return t

    def clicar(self, nome):
        next(b for b in self.app.button if b.label == nome).click().run()
        self.assertFalse(self.app.exception)

    def test_cadastrar_baixar_e_desfazer(self):
        t = self.abrir()
        t.text_input[0].input("Aluguel")
        t.number_input[0].set_value(1234.56)
        t.date_input[0].set_value(date(2026, 12, 31))
        self.clicar("Cadastrar conta mensal")
        self.assertEqual(t.metric[1].value, "R$ 1.234,56")
        self.assertIn("a vencer", t.warning[0].value)
        self.clicar("Registrar baixa")
        self.assertEqual(self.escrita.call_count, 1)
        self.assertTrue(t.error)
        t.checkbox[0].check()
        self.clicar("Registrar baixa")
        self.assertFalse(t.warning)
        self.assertEqual(t.metric[3].value, "R$ 1.234,56")
        t.checkbox[0].check().run()
        self.clicar("Desfazer baixa")
        self.assertEqual(t.metric[3].value, "R$ 0,00")
        self.assertIn("a vencer", t.warning[0].value)
        self.clicar("🔒 Bloquear contas")
        self.assertFalse(t.metric)
        self.assertNotIn("_cp_base", t.session_state)

    def test_atalho_entre_anos_e_conflito(self):
        self.doc = cadastrar(dia=3)
        t = self.abrir()
        lembrete = next(w for w in t.selectbox if w.label == "Ir para uma pendência")
        lembrete.select_index(1).run()
        self.assertFalse(t.exception)
        self.assertEqual((t.selectbox(key="cp_ano").value, t.selectbox(key="cp_mes").value), (2027, 1))
        self.doc = cadastrar(self.doc, nome="Internet")
        t.checkbox[0].check()
        self.clicar("Registrar baixa")
        self.assertIn("outra sessão", t.error[0].value)
        self.assertFalse(t.success)
        self.clicar("Atualizar")
        self.assertEqual(t.metric[1].value, "R$ 204,10")
        self.assertEqual(t.metric[3].value, "R$ 0,00")

    def test_central_sem_detalhes_financeiros(self):
        from streamlit.testing.v1 import AppTest
        self.doc = cadastrar(nome="Fornecedor confidencial", dia=3)
        t = AppTest.from_string("from datetime import date\nimport contas_pagar_ui as ui\n"
                                "ui.lembrete_central(date(2026,12,28))").run()
        texto = t.warning[0].value
        self.assertIn("1 vencida", texto)
        self.assertIn("1 a vencer", texto)
        self.assertNotIn("Fornecedor", texto)
        self.assertNotIn("102", texto)
        self.escrita.assert_not_called()

    def test_falha_na_consulta_nao_inicia_base_vazia(self):
        self.leitura.side_effect = RuntimeError("sem rede")
        t = self.abrir()
        self.assertTrue(t.error)
        self.assertFalse(t.number_input)
        self.escrita.assert_not_called()

    def test_csv_protegido(self):
        from contas_pagar_ui import _csv
        exportado = _csv([{"Conta": "=123", "Valor": "R$ 1.000,00"}]).decode('utf-8-sig')
        self.assertIn("'=123;R$ 1.000,00", exportado)


class TestPersistencia(TestCase):
    def test_criacao_e_edicao_sem_copia_em_disco(self):
        import cloud_db
        with patch.object(cloud_db, "_config", return_value=("https://example.invalid", "teste")), \
                patch.object(cloud_db, "_SESSION") as api, patch.object(cloud_db, "_write_local") as gravar:
            api.get.return_value.json.return_value = []
            api.post.return_value.json.return_value = [{"key": s.DOC_KEY}]
            base = cadastrar()
            self.assertTrue(cloud_db.save_document_cas(s.DOC_KEY, {}, base, None)[0])
            api.get.return_value.json.return_value = [{"value": base, "updated_at": "2026-12-01"}]
            api.patch.return_value.json.return_value = [{"key": s.DOC_KEY}]
            self.assertTrue(cloud_db.save_document_cas(s.DOC_KEY, base, pagar(base), None)[0])
            self.assertEqual(api.patch.call_args.kwargs["params"]["updated_at"], "eq.2026-12-01")
            gravar.assert_not_called()

    def test_concorrencia_na_primeira_gravacao(self):
        import cloud_db
        with patch.object(cloud_db, "_config", return_value=("https://example.invalid", "teste")), \
                patch.object(cloud_db, "_SESSION") as api:
            api.get.return_value.json.return_value = []
            api.post.return_value.json.return_value = []
            ok, motivo = cloud_db.save_document_cas(s.DOC_KEY, {}, cadastrar(), None)
            self.assertFalse(ok)
            self.assertIn("conflito", motivo)
            api.patch.assert_not_called()
