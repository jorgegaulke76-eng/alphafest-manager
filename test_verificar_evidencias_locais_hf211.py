"""HF211: testes de comprovantes locais 100% ficticios."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

p = Path(__file__).parent / "scripts" / "verificar_evidencias_locais_hf211.py"
spec = importlib.util.spec_from_file_location("hf211", p)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class IntegridadeEvidenciasHF211(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name) / "priv"
        self.dir.mkdir(mode=0o700)
        self.files = self.dir / "comprovantes"
        self.files.mkdir(mode=0o700)
        self.plan = self.dir / "plano.json"
        self.manifest = self.dir / "manifesto.json"
        self.project = "alpha_ficticio"
        self.snapshot = "a" * 64
        self.name = "isolamento_destino"
        self.blob = b"comprovante fake de teste"
        self.digest = hashlib.sha256(self.blob).hexdigest()
        self.evidence = self.files / "comprovante.bin"
        self.evidence.write_bytes(self.blob)
        self.evidence.chmod(0o600)
        self.plano = {"versao": 1, "projeto": self.project,
                      "snapshot": self.snapshot, "ambiente": "homologacao_isolada",
                      "controles": [{"controle": self.name, "estado": "declarado",
                                    "evidencia_sha256": self.digest}]}
        self.m = {"versao": 1, "projeto": self.project,
                  "snapshot": self.snapshot,
                  "arquivos": [{"controle": self.name, "arquivo": "comprovante.bin",
                                "sha256": self.digest}]}
        self.save()

    def save(self):
        for path, doc in ((self.plan, self.plano), (self.manifest, self.m)):
            path.write_text(json.dumps(doc), encoding="utf-8")
            path.chmod(0o600)

    def check(self):
        return mod.verificar_evidencias_hf211(
            self.plan, self.manifest, self.files,
            projeto=self.project, snapshot=self.snapshot)

    def test_bytes_correspondem_mas_nao_autorizam_restauracao(self):
        out = self.check()
        self.assertEqual(out["comprovantes_validos_em_bytes"], 1)
        self.assertEqual(out["comprovantes_divergentes"], 0)
        self.assertEqual(out["bytes_verificados"], len(self.blob))
        self.assertEqual(out["pendencias_plano"], 17)
        self.assertFalse(out["origem_autenticada"])
        self.assertFalse(out["restauracao_autorizada"])
        self.assertFalse(out["backup_completo"])

    def test_bytes_corrompidos(self):
        self.evidence.write_bytes(b"alterado")
        self.evidence.chmod(0o600)
        out = self.check()
        self.assertEqual(out["comprovantes_divergentes"], 1)
        self.assertEqual(out["comprovantes_validos_em_bytes"], 0)

    def test_manifesto_sha_incorreto(self):
        self.m["arquivos"][0]["sha256"] = "f" * 64
        self.save()
        self.assertEqual(self.check()["comprovantes_divergentes"], 1)

    def test_plano_sha_incorreto(self):
        self.plano["controles"][0]["evidencia_sha256"] = "e" * 64
        self.save()
        self.assertEqual(self.check()["comprovantes_divergentes"], 1)

    def test_comprovante_ausente(self):
        self.m["arquivos"] = []
        self.save()
        self.assertEqual(self.check()["comprovantes_ausentes"], 1)

    def test_arquivo_fisico_ausente(self):
        self.evidence.unlink()
        self.assertEqual(self.check()["comprovantes_divergentes"], 1)

    def test_arquivo_publico(self):
        self.evidence.chmod(0o644)
        self.assertEqual(self.check()["comprovantes_divergentes"], 1)

    def test_symlink(self):
        self.evidence.unlink()
        self.evidence.symlink_to(self.plan)
        self.assertEqual(self.check()["comprovantes_divergentes"], 1)

    def test_manifesto_publico_rejeitado(self):
        self.manifest.chmod(0o644)
        with self.assertRaisesRegex(ValueError, "arquivo_ou_pasta_nao_privada"):
            self.check()

    def test_diretorio_publico_rejeitado(self):
        self.files.chmod(0o755)
        with self.assertRaisesRegex(ValueError, "diretorio_nao_privado"):
            self.check()

    def test_manifesto_aponta_para_outro_projeto(self):
        self.m["projeto"] = "outro_ficticio"
        self.save()
        with self.assertRaisesRegex(ValueError, "identidade_divergente"):
            self.check()

    def test_path_traversal_bloqueado(self):
        self.m["arquivos"][0]["arquivo"] = "../secreto"
        self.save()
        with self.assertRaisesRegex(ValueError, "caminho_invalido"):
            self.check()

    def test_mesmo_arquivo_em_dois_controles(self):
        self.m["arquivos"].append({"controle": "usuarios_auth",
                                    "arquivo": "comprovante.bin",
                                    "sha256": self.digest})
        self.save()
        with self.assertRaisesRegex(ValueError, "duplicidade"):
            self.check()

    def test_controle_extra_nao_conta_como_prova(self):
        self.m["arquivos"].append({"controle": "usuarios_auth",
                                    "arquivo": "outro.bin",
                                    "sha256": "a" * 64})
        self.save()
        self.assertEqual(self.check()["comprovantes_extras"], 1)

    def test_todos_declarados_ainda_nao_autorizam(self):
        self.plano["controles"] = [
            {"controle": x, "estado": "declarado",
             "evidencia_sha256": self.digest} for x in mod.hf210._CONTROLES]
        self.m["arquivos"] = [
            {"controle": x, "arquivo": "file%02d.bin" % n,
             "sha256": self.digest} for n, x in enumerate(mod.hf210._CONTROLES)]
        for n in range(len(mod.hf210._CONTROLES)):
            f = self.files / ("file%02d.bin" % n)
            f.write_bytes(self.blob)
            f.chmod(0o600)
        self.save()
        out = self.check()
        self.assertEqual(out["comprovantes_validos_em_bytes"], 18)
        self.assertEqual(out["pendencias_plano"], 0)
        self.assertFalse(out["restauracao_autorizada"])
        self.assertFalse(out["homologacao_executada"])


if __name__ == "__main__":
    unittest.main()
