"""HF219: evidencias comerciais ficticias, sem banco, PII ou campanhas."""
import ast
import copy
from pathlib import Path
import unittest

from demanda_organica_produtos_hf219 import sinais_demanda_organica_hf219


def produto(nome, *, aliases=None, publicar=True, ativo=True):
    return {
        "Nome": nome, "Aliases": aliases or [],
        "PublicarSite": publicar, "Ativo": ativo,
    }


def atendimento(id_, interesse, etapa="Nova captação"):
    return {"id": id_, "produto_interesse": interesse, "etapa_captacao": etapa}


def relatorio(*linhas):
    return {"por_produto": [
        {"Produto": nome, "Pedidos aprovados": pedidos}
        for nome, pedidos in linhas
    ]}


class DemandaOrganicaHF219(unittest.TestCase):
    def setUp(self):
        self.catalogo = [
            produto("Topo de bolo", aliases=["Topper bolo"]),
            produto("Caneca", aliases=["Caneca personalizada"]),
        ]
        self.atendimentos = [
            atendimento("A1", "Topo de bolo"),
            atendimento("A2", "Topper bolo"),
            atendimento("A3", "topo de bolo"),
        ]
        self.vendas = relatorio(("Topo de bolo", 3))

    def analisar(self):
        return sinais_demanda_organica_hf219(
            self.atendimentos, self.vendas, self.catalogo
        )

    def test_interesses_e_pedidos_aprovados_em_produto_unico(self):
        out = self.analisar()
        self.assertEqual(len(out["destaques"]), 1)
        destaque = out["destaques"][0]
        self.assertEqual(destaque["Produto"], "Topo de bolo")
        self.assertEqual(destaque["Atendimentos com interesse"], 3)
        self.assertEqual(destaque["Pedidos aprovados (limite inferior)"], 3)
        self.assertEqual(destaque["Sinal"], "Interesse + histórico de aprovação")
        self.assertIn("post orgânico", destaque["Próxima ação manual"])
        self.assertFalse(out["publicacao_automatica"])
        self.assertFalse(out["contato_automatico"])
        self.assertFalse(out["conversao_por_produto_comprovada"])

    def test_interesse_3_sem_aprovacao_nao_e_venda(self):
        self.vendas = relatorio()
        out = self.analisar()
        destaque = out["destaques"][0]
        self.assertIn("sem amostra", destaque["Sinal"])
        self.assertNotIn("post orgânico", destaque["Próxima ação manual"])

    def test_interesse_isolado_ou_duplo_nao_vira_tendencia(self):
        self.atendimentos = self.atendimentos[:2]
        self.assertEqual(self.analisar()["destaques"], [])

    def test_contatos_com_id_repetido_globalmente_sao_excluidos(self):
        self.atendimentos.append(atendimento("A2", "Caneca"))
        out = self.analisar()
        self.assertEqual(out["destaques"], [])
        self.assertEqual(out["qualidade"]["atendimentos_id_duplicado"], 2)

    def test_numero_duplicado_sem_interesse_tambem_exclui(self):
        self.atendimentos.append(atendimento("A1", ""))
        out = self.analisar()
        self.assertEqual(out["destaques"], [])
        self.assertEqual(out["qualidade"]["atendimentos_id_duplicado"], 1)

    def test_id_vazio_nunca_e_sinal(self):
        self.atendimentos = [
            atendimento(None, "Topo de bolo"),
            atendimento(" ", "Topo de bolo"),
            atendimento("A1", "Topo de bolo"),
        ]
        out = self.analisar()
        self.assertEqual(out["destaques"], [])
        self.assertEqual(out["qualidade"]["atendimentos_sem_id"], 2)

    def test_normalizacao_exata_de_aliases_sem_fuzzy(self):
        self.atendimentos = [
            atendimento("A1", "topper bolo"),
            atendimento("A2", " TOPPER BÓLO "),
            atendimento("A3", "Topo de bolo"),
            atendimento("A4", "Topper boloo"),
        ]
        out = self.analisar()
        self.assertEqual(out["destaques"][0]["Atendimentos com interesse"], 3)
        self.assertEqual(out["qualidade"]["interesses_sem_correspondencia"], 1)

    def test_mesmo_alias_em_dois_produtos_e_bloqueado(self):
        self.catalogo.append(produto("Lembrança 3D", aliases=["Topper bolo"]))
        self.atendimentos = [
            atendimento("A1", "Topper bolo"),
            atendimento("A2", "Topper bolo"),
            atendimento("A3", "Topper bolo"),
        ]
        out = self.analisar()
        self.assertEqual(out["destaques"], [])
        self.assertEqual(out["qualidade"]["interesses_com_alias_ambiguo"], 3)

    def test_nomes_iguais_em_produtos_diferentes_sao_ambiguos(self):
        self.catalogo.append(produto("Topo de bolo"))
        out = self.analisar()
        self.assertEqual(out["destaques"], [])
        self.assertEqual(out["qualidade"]["interesses_com_alias_ambiguo"], 2)

    def test_nome_nao_publicado_ou_inativo_nao_e_destacado(self):
        self.catalogo = [
            produto("Topo de bolo", publicar=False),
            produto("Caneca", ativo=False),
        ]
        out = self.analisar()
        self.assertEqual(out["produtos_catalogo_publico"], 0)
        self.assertEqual(out["destaques"], [])
        self.assertEqual(out["qualidade"]["interesses_sem_correspondencia"], 3)

    def test_texto_livre_pessoal_nao_e_retornado(self):
        self.atendimentos.append(atendimento(
            "A4", "Cliente ficticio 11999991111 deseja arte personalizada"
        ))
        out = self.analisar()
        self.assertNotIn("Cliente ficticio", str(out))
        self.assertNotIn("11999991111", str(out))
        self.assertEqual(out["qualidade"]["interesses_sem_correspondencia"], 1)

    def test_descartados_spam_e_recusados_nao_entram(self):
        self.atendimentos = [
            atendimento("A1", "Topo de bolo", "Spam"),
            atendimento("A2", "Topo de bolo", "Recusada"),
            atendimento("A3", "Topo de bolo", "Descartada"),
            atendimento("A4", "Topo de bolo", "Duplicada"),
        ]
        out = self.analisar()
        self.assertEqual(out["destaques"], [])
        self.assertEqual(out["qualidade"]["interesses_em_etapas_descartadas"], 4)

    def test_alias_aprovados_nao_sao_somados_porque_podem_repetir_pedidos(self):
        self.vendas = relatorio(
            ("Topo de bolo", 3),
            ("Topper bolo", 2),
        )
        self.assertEqual(
            self.analisar()["destaques"][0]["Pedidos aprovados (limite inferior)"], 3
        )

    def test_sem_prova_de_pedidos_com_aliases_parciais(self):
        self.vendas = relatorio(("Topo de bolo", 2), ("Topper bolo", 2))
        out = self.analisar()
        self.assertEqual(
            out["destaques"][0]["Pedidos aprovados (limite inferior)"], 2
        )
        self.assertIn("sem amostra", out["destaques"][0]["Sinal"])

    def test_contagens_invalidas_nao_criam_aprovacoes(self):
        for count in (True, -1, 2.5, "999", None):
            self.vendas = relatorio(("Topo de bolo", count))
            self.assertEqual(
                self.analisar()["destaques"][0]["Pedidos aprovados (limite inferior)"], 0
            )

    def test_evidencia_aprovada_de_produto_nao_publico_nao_vaza(self):
        self.vendas = relatorio(("Nome de cliente ficticio", 200))
        out = self.analisar()
        self.assertNotIn("Nome de cliente ficticio", str(out))
        self.assertEqual(
            out["destaques"][0]["Pedidos aprovados (limite inferior)"], 0
        )

    def test_ordem_estavel_e_limite_de_cinco_sugestoes(self):
        self.catalogo = [produto(f"Produto {n}") for n in range(7)]
        self.atendimentos = [
            atendimento(f"A{n}_{i}", f"Produto {n}")
            for n in range(7) for i in range(3)
        ]
        self.vendas = relatorio(*[(f"Produto {n}", 3) for n in range(7)])
        out = self.analisar()
        self.assertEqual(out["produtos_com_interesse_minimo"], 7)
        self.assertEqual(len(out["destaques"]), 5)
        self.assertEqual(
            [p["Produto"] for p in out["destaques"]],
            [f"Produto {n}" for n in range(5)]
        )

    def test_nao_altera_entradas(self):
        before = copy.deepcopy(
            (self.atendimentos, self.catalogo, self.vendas)
        )
        self.analisar()
        self.assertEqual(
            (self.atendimentos, self.catalogo, self.vendas), before
        )

    def test_vazio_nao_sugere_vendas(self):
        out = sinais_demanda_organica_hf219(None, None, None)
        self.assertEqual(out["destaques"], [])
        self.assertEqual(out["produtos_catalogo_publico"], 0)
        self.assertFalse(out["publicacao_automatica"])

    def test_integracao_na_aba_resultados_sem_criar_campanhas(self):
        body = Path("operacao/central_oportunidades.py").read_text(encoding="utf-8")
        ast.parse(body)
        self.assertIn("sinais_demanda_organica_hf219(", body)
        self.assertIn("##### 🔎 Produtos procurados e pedidos aprovados — HF219", body)
        self.assertIn('hf219_demanda["destaques"]', body)
        self.assertIn("sem tentar atribuir visitas anônimas", body)


if __name__ == "__main__":
    unittest.main()
