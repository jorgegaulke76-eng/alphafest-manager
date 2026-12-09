from decimal import Decimal
from unittest import TestCase
from unittest.mock import Mock, patch

import cloud_db
from fichas_operacionais import acao_na_ficha, apurar_custo, baixa_liberada, registrar_baixa_automatica


class FichaOperacionalTests(TestCase):
    def setUp(self):
        self.pedido = {"numero_proposta": "42", "Aprovado": "Sim", "pago": True}

    def test_baixa_exige_dois_status_salvos_e_independe_da_producao(self):
        self.assertTrue(baixa_liberada(self.pedido))
        self.assertTrue(baixa_liberada({**self.pedido, "entregue": True}))
        self.assertFalse(baixa_liberada({**self.pedido, "pago": False, "pronto": True}))
        self.assertFalse(baixa_liberada({**self.pedido, "aprovado": False}))
        self.assertFalse(baixa_liberada({**self.pedido, "cancelado_cliente": True}))

    def test_acesso_ao_fluxo_legado_e_permissao_de_leitura_configurada(self):
        anna = {"abas": ["novo_orcamento", "fluxo"], "acoes": {}}
        jorge = {**anna, "acoes": {"novo_orcamento": ["criar"]}}
        for nome, perfil in (("Anna", anna), ("Jorge", jorge)):
            self.assertTrue(acao_na_ficha(perfil, nome, "novo_orcamento", "criar"))
            self.assertTrue(acao_na_ficha(perfil, nome, "fluxo", "editar"))
        self.assertFalse(acao_na_ficha(anna, "Visitante", "fluxo", "editar"))
        self.assertFalse(acao_na_ficha({**anna, "acoes": {"fluxo": ["visualizar"]}}, "Anna", "fluxo", "editar"))
        self.assertFalse(acao_na_ficha({**anna, "abas": []}, "Anna", "fluxo", "editar"))

    def test_baixa_automatica_na_ficha_funciona_sem_materiais_e_e_idempotente(self):
        self.assertTrue(registrar_baixa_automatica(self.pedido, momento="09/12/2026 15:00", usuario="Anna"))
        self.assertFalse(registrar_baixa_automatica(self.pedido, momento="09/12/2026 15:15", usuario="Jorge"))
        self.assertEqual(self.pedido["baixa_ficha_materiais"], {"em": "09/12/2026 15:00", "por": "Anna"})

    def test_erro_de_fluxo_nao_baixa_cancelado_ou_sem_um_dos_status(self):
        for alteracao in ({"pago": False}, {"aprovado": False}, {"cancelado_cliente": True}):
            pedido = {**self.pedido, **alteracao}
            self.assertFalse(registrar_baixa_automatica(pedido, momento="09/12/2026 15:00", usuario="Anna"))
            self.assertNotIn("baixa_ficha_materiais", pedido)

    def test_custo_parcial_nao_gera_margem_e_zero_informado_e_valido(self):
        parcial = {"materiais": "5,00", "embalagem": 0, "mao_obra": 5}
        self.assertEqual(apurar_custo(parcial, 25), (None, None, None))
        ficha = {**parcial, "producao": "1,50"}
        self.assertEqual(apurar_custo(ficha, "R$ 25,00"), (Decimal("11.50"), Decimal("13.50"), Decimal("54.00")))
        self.assertEqual(apurar_custo(ficha, 0), (Decimal("11.50"), None, None))

    def test_criacao_concorrente_da_primeira_ficha_nao_sobrescreve(self):
        sessao = Mock()
        sessao.get.return_value.json.return_value = []
        sessao.post.return_value.json.return_value = []
        with patch.object(cloud_db, "_config", return_value=("https://fixture.invalid", "fixture")), \
             patch.object(cloud_db, "_SESSION", sessao), patch.object(cloud_db, "_write_local") as local:
            ok, motivo = cloud_db.save_document_cas("ficha", {}, {"materiais": 10}, "ficha.json")
        self.assertFalse(ok)
        self.assertIn("conflito", motivo)
        self.assertIn("resolution=ignore-duplicates", sessao.post.call_args.kwargs["headers"]["Prefer"])
        local.assert_not_called()
