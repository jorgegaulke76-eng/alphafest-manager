from copy import deepcopy
from decimal import Decimal
from unittest import TestCase
from unittest.mock import Mock, patch

import cloud_db
from fichas_operacionais import acao_na_ficha, apurar_custo, baixa_liberada, baixas_do_pedido, planejar_baixa


class FichaOperacionalTests(TestCase):
    def setUp(self):
        self.pedido = {"numero_proposta": "42", "Aprovado": "Sim", "pago": True}
        self.estoque = {
            "materiais": [{"id": "M1", "nome": "Balões", "unidade": "un"},
                          {"id": "M2", "nome": "Fita", "unidade": "m"}],
            "movimentacoes": [{"id": "entrada", "material_id": "M1", "delta": 5}],
        }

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

    def planejar(self, quantidades, consumos=(), consumo=None):
        return planejar_baixa(
            self.pedido, self.estoque, consumos, quantidades, consumo,
            lambda estoque, mid: sum(m.get("delta", 0) for m in estoque["movimentacoes"] if m.get("material_id") == mid),
        )

    def test_pedido_sem_receita_aceita_os_materiais_informados_sem_reserva(self):
        self.assertEqual(self.planejar({"M1": 2}), [(self.estoque["materiais"][0], 2)])

    def test_saldo_insuficiente_em_uma_linha_rejeita_o_lote_inteiro(self):
        original = deepcopy(self.estoque)
        with self.assertRaisesRegex(ValueError, "Saldo disponível insuficiente para Fita"):
            self.planejar({"M1": 2, "M2": 1})
        self.assertEqual(self.estoque, original)

    def test_baixa_legada_e_baixa_direta_contam_ate_o_estorno(self):
        baixa = {"id": "baixa", "material_id": "M1", "delta": -1, "origem_tipo": "Pedido", "origem_id": "legado"}
        self.estoque["movimentacoes"].append(baixa)
        consumos = [{"id": "legado", "numero_proposta": "42"}]
        with self.assertRaisesRegex(ValueError, "Já existe baixa"):
            self.planejar({"M1": 2}, consumos)
        baixa["origem_id"] = "ficha:42"
        self.assertEqual(baixas_do_pedido("42", [], self.estoque["movimentacoes"]), [baixa])
        self.estoque["movimentacoes"].append({"estorno_de": "baixa", "material_id": "M1", "delta": 1})
        self.assertEqual(baixas_do_pedido("42", [], self.estoque["movimentacoes"]), [])

    def test_reserva_de_outro_pedido_continua_protegida(self):
        reserva = {"id": "C1", "numero_proposta": "outro", "reservas": [{"material_id": "M1", "quantidade": 3}]}
        with self.assertRaisesRegex(ValueError, "2 un"):
            self.planejar({"M1": 3}, [reserva])
        reserva["numero_proposta"] = "42"
        self.assertTrue(self.planejar({"M1": 3}, [reserva], reserva))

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
