"""HF178: fila de propostas sem registro de envio, sem escrita ou contatos."""
import copy
import unittest
from pathlib import Path
from paginacao_captacao_hf177 import pagina_fila_hf177


class SemEnvioHF178(unittest.TestCase):
    def test_65_propostas_paginadas_30_em_30(self):
        dados = [{"numero_proposta": f"ORC-{i:03}", "cliente_nome": f"Ficticio-{i}"} for i in range(65)]
        original = copy.deepcopy(dados)
        paginas = [pagina_fila_hf177(dados, p, tamanho=30) for p in (1, 2, 3)]
        self.assertEqual([len(p["registros"]) for p in paginas], [30, 30, 5])
        self.assertEqual(paginas[2]["paginas"], 3)
        self.assertEqual([x for pagina in paginas for x in pagina["registros"]], dados)
        self.assertEqual(dados, original)

    def test_filtro_aplicado_antes_da_paginacao(self):
        todos = [{"numero_proposta": f"ORC-{i:03}", "cliente_nome": "Leste" if i % 2 else "Oeste"}
                 for i in range(80)]
        filtrados = [p for p in todos if "Leste" in p["cliente_nome"]]
        resultado = pagina_fila_hf177(filtrados, 2, tamanho=30)
        self.assertEqual(resultado["total"], 40)
        self.assertEqual(resultado["inicio"], 30)
        self.assertEqual(len(resultado["registros"]), 10)
        self.assertTrue(all(p["cliente_nome"] == "Leste" for p in resultado["registros"]))

    def test_pagina_antiga_fora_intervalo_nao_exibe_lista_vazia(self):
        filtrados = [{"numero_proposta": "P-1"}, {"numero_proposta": "P-2"}]
        resultado = pagina_fila_hf177(filtrados, 9, tamanho=30)
        self.assertEqual(resultado["pagina"], 1)
        self.assertEqual(len(resultado["registros"]), 2)

    def test_interface_reutiliza_paginacao_e_preserva_confirmacao(self):
        code = Path("operacao/central_oportunidades.py").read_text(encoding="utf-8")
        self.assertIn('previa_sem_envio_hf178 = pagina_fila_hf177(filtradas_sem_envio, tamanho=30)', code)
        self.assertIn('for proposta_sem in paginacao_sem_envio_hf178["registros"]:', code)
        self.assertIn('st.session_state[chave_pagina_hf178] = 1', code)
        self.assertIn('"✅ Registrar envio já realizado"', code)
        self.assertIn('disabled=not ciente_sem', code)


if __name__ == "__main__":
    unittest.main()
