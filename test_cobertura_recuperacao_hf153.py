"""HF153 — testes com apenas contagens artificiais, sem rede."""
import unittest
from backup.cobertura_recuperacao_hf153 import avaliar_cobertura_hf153

INVENTARIO = {
    "documentos_app_data": 45,
    "eventos_metricas": 1185,
    "buckets": 3,
    "objetos_storage": 543,
}


class CoberturaHF153(unittest.TestCase):
    def test_inventario_sozinho_nao_prova_backup(self):
        r = avaliar_cobertura_hf153(INVENTARIO)
        self.assertTrue(r["inventario_valido"])
        self.assertFalse(r["recuperacao_comprovada"])
        self.assertFalse(r["snapshot_real_criado"])
        self.assertEqual(len(r["cobertura_pendente"]), 5)

    def test_copia_banco_sem_storage_e_insuficiente(self):
        r = avaliar_cobertura_hf153(INVENTARIO, banco_exportado=True)
        self.assertFalse(r["recuperacao_comprovada"])
        self.assertIn("storage_exportado", r["cobertura_pendente"])

    def test_backup_provedor_nao_substitui_restauracao(self):
        r = avaliar_cobertura_hf153(INVENTARIO, backup_provedor_verificado=True,
                                   banco_exportado=True, arquivos_storage_exportados=True,
                                   destino_independente_validado=True)
        self.assertFalse(r["recuperacao_comprovada"])
        self.assertIn("restauracao_isolada", r["cobertura_pendente"])

    def test_dados_invalidos_nao_validam(self):
        for d in (None, {}, {"documentos_app_data": True},
                  {"documentos_app_data": -1}):
            self.assertFalse(avaliar_cobertura_hf153(d)["inventario_valido"])

    def test_todos_os_controles_sinteticos(self):
        r = avaliar_cobertura_hf153(
            INVENTARIO, banco_exportado=True, arquivos_storage_exportados=True,
            destino_independente_validado=True, restauracao_isolada_comprovada=True,
            backup_provedor_verificado=True,
        )
        self.assertTrue(r["recuperacao_comprovada"])
        self.assertFalse(r["snapshot_real_criado"])


if __name__ == "__main__":
    unittest.main()
