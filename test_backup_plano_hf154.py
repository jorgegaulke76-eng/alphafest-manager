"""HF154: cobertura do plano nao equivale a recuperacao real."""
import unittest
from backup.backup_plano_hf154 import avaliar_plano_backup_hf154


class PlanoBackupHF154(unittest.TestCase):
    def test_free_exige_copia_externa(self):
        resultado = avaliar_plano_backup_hf154("free")
        self.assertFalse(resultado["backup_diario_gerenciado_incluido_no_plano"])
        self.assertFalse(resultado["backup_diario_gerenciado_executado"])
        self.assertFalse(resultado["recuperacao_comprovada"])
        self.assertIn("Preparar copia externa independente do banco PostgreSQL",
                      resultado["acoes_pendentes"])

    def test_plano_pago_nao_prova_execucao(self):
        for plano in ("pro", "team", "enterprise"):
            r = avaliar_plano_backup_hf154(plano)
            self.assertTrue(r["backup_diario_gerenciado_incluido_no_plano"])
            self.assertFalse(r["backup_diario_gerenciado_executado"])
            self.assertFalse(r["recuperacao_comprovada"])
            self.assertIn("Validar copia dos bytes dos objetos Storage",
                          r["acoes_pendentes"])

    def test_plano_desconhecido_falha_fechado(self):
        for plano in (None, "", "qualquer"):
            r = avaliar_plano_backup_hf154(plano)
            self.assertEqual(r["plano"], "nao_verificado")
            self.assertFalse(r["backup_diario_gerenciado_incluido_no_plano"])

    def test_evidencias_parciais_nao_provam_restauracao(self):
        r = avaliar_plano_backup_hf154(
            "free", evidencia_backup_banco=True,
            evidencia_backup_storage=False,
            evidencia_restauracao_isolada=True
        )
        self.assertFalse(r["recuperacao_comprovada"])
        self.assertIn("Validar copia dos bytes dos objetos Storage",
                      r["acoes_pendentes"])

    def test_sinais_explicitos_nao_executam_backup(self):
        r = avaliar_plano_backup_hf154(
            "pro", evidencia_backup_banco=True,
            evidencia_backup_storage=True,
            evidencia_restauracao_isolada=True
        )
        self.assertTrue(r["recuperacao_comprovada"])
        self.assertFalse(r["backup_diario_gerenciado_executado"])


if __name__ == "__main__":
    unittest.main()
