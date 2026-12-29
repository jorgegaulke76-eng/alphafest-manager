"""HF152: preflight puro, sem credenciais nem dados de producao."""
import unittest
from backup.backup_readiness_hf152 import avaliar_prontidao_hf152


class ProntidaoHF152(unittest.TestCase):
    def test_repositorio_publico_e_branch_aberta_bloqueiam(self):
        r = avaliar_prontidao_hf152(
            repositorio_privado=False, main_protegida=False
        )
        self.assertFalse(r["apto_a_avaliar_ativacao_hf86"])
        self.assertFalse(r["protecao_completa_comprovada"])
        self.assertEqual(len(r["bloqueios"]), 4)
        self.assertFalse(r["backup_executado"])

    def test_repo_privado_sem_branch_protegida_bloqueia(self):
        r = avaliar_prontidao_hf152(
            repositorio_privado=True, main_protegida=False
        )
        self.assertFalse(r["apto_a_avaliar_ativacao_hf86"])

    def test_privacidade_e_protecao_nao_comprovam_recuperabilidade(self):
        r = avaliar_prontidao_hf152(
            repositorio_privado=True, main_protegida=True
        )
        self.assertTrue(r["apto_a_avaliar_ativacao_hf86"])
        self.assertFalse(r["protecao_completa_comprovada"])
        self.assertIn("restauracao_isolada_validada", r["bloqueios"])

    def test_criterios_teoricos_sem_ativacao(self):
        r = avaliar_prontidao_hf152(
            repositorio_privado=True, main_protegida=True,
            armazenamento_externo_independente=True,
            restauracao_isolada_validada=True,
        )
        self.assertTrue(r["protecao_completa_comprovada"])
        self.assertFalse(r["backup_executado"])

    def test_valores_nao_booleanos_nao_habilitam(self):
        r = avaliar_prontidao_hf152(
            repositorio_privado="true", main_protegida=1
        )
        self.assertFalse(r["apto_a_avaliar_ativacao_hf86"])


if __name__ == "__main__":
    unittest.main()
