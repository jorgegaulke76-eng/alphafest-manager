"""HF246–HF250: regressão offline, sintética e sem persistência."""
from __future__ import annotations
import ast
from copy import deepcopy
from pathlib import Path
import unittest
from unittest.mock import patch
from operacao.operacao_foco_hf246_250 import (
    separar_urgencias_hf246, abrir_prioridade_segura_hf247,
    preparar_prioridades_visiveis_hf247,
    resumo_comercial_hf248, pagina_lista_hf249, conferencias_etapas_hf250,
)


class TestesHF246HF250(unittest.TestCase):
    def test_hf246_passagem_unica_sem_mutacao(self):
        itens = [{"prioridade_hf41": i} for i in (3, 0, 1, 2, 0, 5)]
        copia = deepcopy(itens)
        resumo = separar_urgencias_hf246(iter(itens))
        self.assertEqual([len(resumo["grupos"][g]) for g in ("vencidos","hoje","proximos")], [2,1,1])
        self.assertEqual(resumo["total_linhas_criticas"], 4)
        self.assertEqual(itens, copia)

    def test_hf247_nao_abre_duplicados_ou_ausentes(self):
        linhas = [
            {"numero_proposta":"1","prioridade_hf41":0,"cliente_nome":"FICTICIO"},
            {"numero_proposta":"2","prioridade_hf41":1},
            {"numero_proposta":"1","prioridade_hf41":2},
            {"numero_proposta":"","prioridade_hf41":0},
            {"numero_proposta":"3","prioridade_hf41":3},
        ]
        copia=deepcopy(linhas)
        seguros=abrir_prioridade_segura_hf247(linhas,frozenset(("1","3")))
        self.assertEqual([x["numero_proposta"] for x in seguros],["1"])
        self.assertEqual(abrir_prioridade_segura_hf247(linhas,frozenset(("1","3")),limite=0),[])
        self.assertEqual(linhas,copia)

    def test_hf247_exibe_urgencias_sem_id_com_atalho_bloqueado(self):
        linhas = [
            {"numero_proposta": "", "prioridade_hf41": 0},
            {"numero_proposta": "DUP", "prioridade_hf41": 0},
            {"numero_proposta": "UNICO", "prioridade_hf41": 1},
            {"numero_proposta": "UNICO", "prioridade_hf41": 2},
            {"numero_proposta": "FUTURO", "prioridade_hf41": 3},
        ]
        original = deepcopy(linhas)
        painel = preparar_prioridades_visiveis_hf247(linhas, frozenset({"UNICO"}))
        self.assertEqual(painel["total_linhas_criticas"], 4)
        self.assertEqual(len(painel["itens"]), 4)
        self.assertEqual([x["pode_abrir_hf247"] for x in painel["itens"]],
                         [False, False, True, False])
        self.assertEqual(painel["linhas_nao_navegaveis_exibidas"], 3)
        self.assertTrue(all(x["motivo_bloqueio_hf247"] for x in painel["itens"] if not x["pode_abrir_hf247"]))
        self.assertEqual(linhas, original)
        so_ambiguas = preparar_prioridades_visiveis_hf247(linhas[:2], frozenset())
        self.assertEqual(so_ambiguas["total_linhas_criticas"], 2)
        self.assertEqual(len(so_ambiguas["itens"]), 2)
        self.assertFalse(any(x["pode_abrir_hf247"] for x in so_ambiguas["itens"]))
        limitado = preparar_prioridades_visiveis_hf247(linhas, frozenset({"UNICO"}), limite=2)
        self.assertEqual(limited_total := limitado["total_linhas_criticas"], 4)
        self.assertEqual(limited_total - len(limitado["itens"]), limitado["linhas_fora_da_previa"])

    def test_hf248_sem_inferir_completude(self):
        itens=[{"nivel":"normal"},{"nivel":"urgente"},{"nivel":"aguardar"},{"nivel":"alta"}]
        dados=resumo_comercial_hf248(iter(itens),limite_consulta=4)
        self.assertEqual((dados["pendentes"],dados["aguardando"],dados["prioritarios"]),(3,1,2))
        self.assertTrue(dados["consulta_possivelmente_limitada"])
        self.assertEqual(len(dados["para_acao"]),3)
        self.assertFalse(resumo_comercial_hf248(itens,limite_consulta=200)["consulta_possivelmente_limitada"])

    def test_hf249_paginacao_sem_perda(self):
        itens=[{"id":i} for i in range(57)]
        pagina1=pagina_lista_hf249(itens,1,tamanho=25)
        pagina2=pagina_lista_hf249(itens,2,tamanho=25)
        pagina3=pagina_lista_hf249(itens,3,tamanho=25)
        self.assertEqual([p["id"] for p in pagina1["itens"]],list(range(25)))
        self.assertEqual([p["id"] for p in pagina2["itens"]],list(range(25,50)))
        self.assertEqual([p["id"] for p in pagina3["itens"]],list(range(50,57)))
        self.assertEqual((pagina3["total"],pagina3["paginas"],pagina3["fim"]),(57,3,57))
        self.assertEqual(pagina_lista_hf249(itens,500,tamanho=25)["pagina"],3)
        self.assertEqual(pagina_lista_hf249([],1)["inicio"],0)

    def test_hf250_matriz_por_linha_sem_dados_pessoais(self):
        linhas=[
            {"fase_nome_hf41":"Em produção","prioridade_hf41":0,"cliente_nome":"PESSOA-PRIVADA"},
            {"fase_nome_hf41":"Em produção","prioridade_hf41":2},
            {"fase_nome_hf41":"Pronto para entrega","prioridade_hf41":1},
            {"fase_nome_hf41":"Fase nova","prioridade_hf41":2},
        ]
        copia=deepcopy(linhas)
        resultado=conferencias_etapas_hf250(linhas)
        por_fase={r["Etapa indicada"]:r for r in resultado["linhas"]}
        self.assertEqual(por_fase["Em produção"]["Prazo vencido"],1)
        self.assertEqual(por_fase["Em produção"]["Próximos 2 dias"],1)
        self.assertEqual(por_fase["Pronto para entrega"]["Entrega hoje"],1)
        self.assertEqual(resultado["etapas_nao_classificadas"],1)
        self.assertNotIn("PESSOA-PRIVADA",str(resultado))
        self.assertFalse(resultado["comprovacao_de_trabalho_real"])
        self.assertEqual(linhas,copia)

    def test_hf246_hf250_sem_rede(self):
        with patch("socket.create_connection",side_effect=AssertionError("rede")):
            separar_urgencias_hf246([])
            resumo_comercial_hf248([])
            conferencias_etapas_hf250([])

    def test_integracao_anna_central_e_versao(self):
        app=Path("app.py").read_text(encoding="utf-8")
        ast.parse(app)
        anna=app.split("def renderizar_workspace_anna_isolado():",1)[1].split(
            "\n_hf53_processar_abertura_pendente()",1)[0]
        self.assertIn('_resumo_comercial_anna_hf248 = _hf248_resumo_comercial(',anna)
        self.assertIn('_hf249_pagina_lista(lista, _pagina_escolhida_hf249, tamanho=25)',anna)
        self.assertIn('for idx, prop in enumerate(_pagina_hf249["itens"]):',anna)
        self.assertIn("st.number_input(",anna)
        central=app.split('st.markdown("#### 🏭 Produção e entregas · Central unificada")',1)[1].split(
            '    # HF65.24.48 — planejamento da semana',1)[0]
        self.assertIn('_hf246_separar_urgencias(fila_producao_hf41)',app)
        self.assertIn('_anna_numeros_unicos_hf241(historico_central)',central)
        self.assertIn('_hf247_preparar_prioridades_visiveis(',central)
        self.assertIn('disabled=not pode_abrir_hf247',central)
        self.assertIn('if not _visibilidade_prioridades_hf247["total_linhas_criticas"]:',central)
        self.assertIn('_hf250_conferencias_etapas(fila_producao_hf41)',central)
        self.assertIn('_hf41_preparar(central_prod_central_i8128, hoje=hoje_local())',app)
        self.assertGreaterEqual(int(Path("VERSAO").read_text().strip().rsplit("-HF", 1)[-1]), 250)
        self.assertEqual(Path("VERSAO").read_text(),Path("VERSAO.txt").read_text())


if __name__=="__main__":
    unittest.main()
