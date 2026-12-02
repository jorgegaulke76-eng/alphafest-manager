"""HF210: testes sintéticos sem conexão externa ou restauracao."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

p = Path(__file__).parent / "scripts" / "avaliar_prontidao_homologacao_hf210.py"
spec = importlib.util.spec_from_file_location("hf210", p)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class ProntidaoHF210(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name) / "privado"
        self.dir.mkdir(mode=0o700)
        self.path = self.dir / "plano.json"
        self.projeto = "alpha_ficticio"
        self.snapshot = "a" * 64
        self.doc = {"versao": 1, "projeto": self.projeto,
                    "snapshot": self.snapshot,
                    "ambiente": "homologacao_isolada", "controles": []}
        self.save()

    def save(self):
        self.path.write_text(json.dumps(self.doc), encoding="utf-8")
        self.path.chmod(0o600)

    def check(self):
        return mod.avaliar_prontidao_hf210(
            self.path, projeto=self.projeto, snapshot=self.snapshot)

    def test_sem_controles_retorna_bloqueios(self):
        o = self.check()
        self.assertEqual(o["pendencias"], len(mod._CONTROLES))
        self.assertFalse(o["autorizacao_de_restauracao"])
        self.assertFalse(o["backup_completo"])

    def test_todos_declarados_nao_autorizam_restauracao(self):
        self.doc["controles"] = [
            {"controle": n, "estado": "declarado", "evidencia_sha256": "b" * 64}
            for n in mod._CONTROLES]
        self.save()
        o = self.check()
        self.assertEqual(o["pendencias"], 0)
        self.assertFalse(o["evidencias_verificadas_independentemente"])
        self.assertFalse(o["restauracao_comprovada"])
        self.assertFalse(o["autorizacao_de_restauracao"])

    def test_um_controle_declarado_nao_esconde_demais(self):
        self.doc["controles"] = [{"controle": "isolamento_destino",
                                  "estado": "declarado", "evidencia_sha256": "c" * 64}]
        self.save()
        self.assertEqual(self.check()["pendencias"], len(mod._CONTROLES) - 1)

    def test_pendente_mantem_bloqueio(self):
        self.doc["controles"] = [{"controle": "isolamento_destino",
                                  "estado": "pendente", "evidencia_sha256": None}]
        self.save()
        self.assertIn("isolamento_destino", self.check()["pendentes"])

    def test_declarado_sem_hash_rejeita(self):
        self.doc["controles"] = [{"controle": "isolamento_destino",
                                  "estado": "declarado", "evidencia_sha256": None}]
        self.save()
        with self.assertRaisesRegex(ValueError, "evidencia_ausente"):
            self.check()

    def test_hash_invalido(self):
        self.doc["controles"] = [{"controle": "isolamento_destino",
                                  "estado": "declarado", "evidencia_sha256": "invalido"}]
        self.save()
        with self.assertRaisesRegex(ValueError, "hash_invalido"):
            self.check()

    def test_duplicado_rejeitado(self):
        item = {"controle": "isolamento_destino", "estado": "pendente",
                "evidencia_sha256": None}
        self.doc["controles"] = [item, dict(item)]
        self.save()
        with self.assertRaisesRegex(ValueError, "controle_duplicado"):
            self.check()

    def test_controle_desconhecido_rejeitado(self):
        self.doc["controles"] = [{"controle": "reiniciar_producao",
                                  "estado": "pendente", "evidencia_sha256": None}]
        self.save()
        with self.assertRaisesRegex(ValueError, "controle_desconhecido"):
            self.check()

    def test_ambiente_incorreto_rejeitado(self):
        self.doc["ambiente"] = "producao"
        self.save()
        with self.assertRaisesRegex(ValueError, "identidade_ou_ambiente_invalido"):
            self.check()

    def test_snapshot_incorreto_rejeitado(self):
        self.doc["snapshot"] = "f" * 64
        self.save()
        with self.assertRaisesRegex(ValueError, "identidade_ou_ambiente_invalido"):
            self.check()

    def test_arquivo_publico_rejeitado(self):
        self.path.chmod(0o644)
        with self.assertRaisesRegex(ValueError, "plano_nao_privado"):
            self.check()

    def test_diretorio_publico_rejeitado(self):
        self.dir.chmod(0o755)
        with self.assertRaisesRegex(ValueError, "plano_nao_privado"):
            self.check()

    def test_symlink_rejeitado(self):
        self.path.unlink()
        self.path.symlink_to(self.dir / "nao_existe")
        with self.assertRaisesRegex(ValueError, "plano_nao_privado"):
            self.check()

    def test_json_nao_objeto_rejeitado(self):
        self.path.write_text("[]")
        self.path.chmod(0o600)
        with self.assertRaisesRegex(ValueError, "campos_invalidos"):
            self.check()

    def test_versao_booleana_rejeitada(self):
        self.doc["versao"] = True
        self.save()
        with self.assertRaisesRegex(ValueError, "versao_invalida"):
            self.check()


if __name__ == "__main__":
    unittest.main()
