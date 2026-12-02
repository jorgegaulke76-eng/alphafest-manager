"""HF206: comparacao de inventarios ficticios em arquivos privados."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).parent / "scripts" / "auditar_cobertura_recuperacao_hf206.py"
spec = importlib.util.spec_from_file_location("auditar_cobertura_recuperacao_hf206", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class CoberturaHF206(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.private = self.root / "privado"
        self.private.mkdir(mode=0o700)
        self.exp = self.private / "esperado.json"
        self.ev = self.private / "evidencias.json"
        self.projeto = "projeto_ficticio"
        self.snapshot = "a" * 64
        self.e = {"versao": 1, "projeto": self.projeto,
                  "snapshot": self.snapshot, "itens": [
                      {"dominio": "dados_aplicacao", "id": "pedidos"},
                      {"dominio": "auth_usuarios", "id": "usuarios"},
                      {"dominio": "storage_bytes", "id": "fotos"},
                  ]}
        self.v = {"versao": 1, "projeto": self.projeto,
                  "snapshot": self.snapshot, "itens": [
                      {"dominio": "dados_aplicacao", "id": "pedidos", "sha256": "b" * 64},
                      {"dominio": "storage_bytes", "id": "fotos", "sha256": "c" * 64},
                  ]}
        self.save()

    def save(self):
        for path, doc in ((self.exp, self.e), (self.ev, self.v)):
            path.write_text(json.dumps(doc), encoding="utf-8")
            path.chmod(0o600)

    def audit(self):
        return mod.auditar_cobertura_hf206(
            self.exp, self.ev, projeto_esperado=self.projeto,
            snapshot_esperado=self.snapshot)

    def test_diferenca_entre_esperado_e_evidencia(self):
        out = self.audit()
        self.assertEqual(out["itens_esperados"], 3)
        self.assertEqual(out["evidencias_declaradas"], 2)
        self.assertEqual(out["lacunas"], 1)
        self.assertEqual(out["dominios"]["auth_usuarios"]["ausentes"], 1)
        self.assertEqual(out["dominios"]["dados_aplicacao"]["ausentes"], 0)
        self.assertGreater(out["dominios_sem_escopo"], 0)
        self.assertFalse(out["origem_auditada"])
        self.assertFalse(out["cobertura_integral_comprovada"])
        self.assertFalse(out["backup_completo"])
        self.assertFalse(out["restauracao_comprovada"])

    def test_inventarios_iguais_ainda_nao_provam_backup(self):
        self.v["itens"].append({
            "dominio": "auth_usuarios", "id": "usuarios", "sha256": "d" * 64})
        self.save()
        out = self.audit()
        self.assertEqual(out["lacunas"], 0)
        self.assertFalse(out["cobertura_integral_comprovada"])
        self.assertFalse(out["restauracao_comprovada"])

    def test_evidencia_extra_nao_oculta_lacuna(self):
        self.v["itens"].append({
            "dominio": "storage_metadados", "id": "inesperado", "sha256": "e" * 64})
        self.save()
        out = self.audit()
        self.assertEqual(out["lacunas"], 1)
        self.assertEqual(out["evidencias_extras"], 1)

    def test_snapshot_divergente_bloqueia(self):
        self.v["snapshot"] = "f" * 64
        self.save()
        with self.assertRaisesRegex(ValueError, "identidade_divergente"):
            self.audit()

    def test_item_duplicado_bloqueia(self):
        self.e["itens"].append(dict(self.e["itens"][0]))
        self.save()
        with self.assertRaisesRegex(ValueError, "item_duplicado"):
            self.audit()

    def test_arquivo_publico_bloqueia(self):
        self.ev.chmod(0o644)
        with self.assertRaisesRegex(ValueError, "arquivo_ou_pasta_nao_privada"):
            self.audit()

    def test_diretorio_publico_bloqueia(self):
        self.private.chmod(0o755)
        with self.assertRaisesRegex(ValueError, "arquivo_ou_pasta_nao_privada"):
            self.audit()

    def test_json_nao_objeto_bloqueia(self):
        self.exp.write_text("[]", encoding="utf-8")
        self.exp.chmod(0o600)
        with self.assertRaisesRegex(ValueError, "formato_invalido"):
            self.audit()

    def test_hash_invalido_bloqueia(self):
        self.v["itens"][0]["sha256"] = "invalido"
        self.save()
        with self.assertRaisesRegex(ValueError, "hash_invalido"):
            self.audit()

    def test_campos_inventados_bloqueiam(self):
        self.e["credencial"] = "nunca permitir"
        self.save()
        with self.assertRaisesRegex(ValueError, "campos_invalidos"):
            self.audit()


if __name__ == "__main__":
    unittest.main()
